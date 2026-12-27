"""Data for the large-model section, /industry/llm/ (gen_industry_llm.py): who leads, how fast models change, what they
cost, which are open, what they can read and draw, and what goes into training and serving them.

    python scripts/update_llm_dev.py          # refetch if the data is a day old
    python scripts/update_llm_dev.py --force

Writes data/llm_dev.json. Every source is fetched on its own; one that fails
keeps the previous run's block, so a bad day never blanks the page.

Sources (no keys)
- Epoch AI, Notable AI Models (CC BY 4.0): language models with their training
  compute, parameters, tokens, hardware, run length and Epoch's cost estimate.
- Epoch AI, ML Hardware (CC BY 4.0): accelerator specs for the chip table.
- Epoch AI, Benchmarking Hub (CC BY 4.0): every model's score on GPQA Diamond,
  SWE-bench Verified, FrontierMath and ARC-AGI-2, reduced to the best score
  reached by each date.
- Epoch AI, Epoch Capabilities Index and METR's time horizons (same archive, CC BY 4.0).
- LMArena leaderboards (CC BY 4.0) from their dataset on Hugging Face: people's votes between two answers.
- OpenRouter model list: current API prices per million tokens, context, what goes in and comes out, open weights.
- Hugging Face: downloads of open models in the last 30 days.
- Common Crawl's blog: size of each monthly crawl.
Explanations, laws, deals and privacy terms are hand-kept in content/llm_dev.json and content/llm.json.
"""
import csv
import datetime
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "llm_dev.json")
UA = "static-site-build/1.0 (python-urllib)"
EPOCH = "https://epoch.ai/data/"

CHIPS = ["NVIDIA A100 SXM4 80 GB", "NVIDIA H100 SXM5 80GB", "NVIDIA H800 SXM5", "NVIDIA B200", "NVIDIA GB200",
         "NVIDIA GB300 (Blackwell Ultra)", "AMD Instinct MI355X", "Google TPU v6e Trillium", "Google TPU v7 Ironwood",
         "Amazon Trainium2", "Amazon Trainium3"]
# file in the benchmark zip, score column, label
BENCH = [("gpqa", "gpqa_diamond.csv", "Best score (across scorers)", "GPQA Diamond"),
         ("swe", "swe_bench_verified.csv", "Best score (across scorers)", "SWE-bench Verified"),
         ("fm", "frontiermath.csv", "Best score (across scorers)", "FrontierMath"),
         ("arc", "arc_agi_2_external.csv", "Score", "ARC-AGI-2")]
# OpenRouter vendor prefix -> display names
LABS = [("openai", "OpenAI", "OpenAI"), ("anthropic", "Anthropic", "Anthropic"), ("google", "Google", "谷歌"),
        ("x-ai", "xAI", "xAI"), ("meta", "Meta", "Meta"), ("mistralai", "Mistral", "Mistral"),
        ("deepseek", "DeepSeek", "深度求索"), ("qwen", "Qwen (Alibaba)", "通义千问（阿里）"),
        ("moonshotai", "Moonshot (Kimi)", "月之暗面（Kimi）"), ("z-ai", "Zhipu (GLM)", "智谱（GLM）"), ("tencent", "Tencent (Hy)", "腾讯（混元）"), ("minimax", "MiniMax", "MiniMax")]

# specialised variants are not a lab's general-purpose flagship or cheapest model
SKIP = ("cyber", "code", "pixtral", "vision", "guard", "legal", "omni", "-exp", "audio", "image", "search", "embed")


# one row a benchmark in the table on the ranking page: key, file, column
MATRIX = [("gpqa", "gpqa_diamond.csv", "Best score (across scorers)"), ("fm", "frontiermath_tiers_1_3_v2.csv", "Best score (across scorers)"), ("fm4", "frontiermath_tier_4_v2.csv", "Best score (across scorers)"),
          ("arc", "arc_agi_2_external.csv", "Score"), ("crit", "critpt_v2_external.csv", "Accuracy"), ("cursor", "cursorbench_external.csv", "Score"), ("fswe", "frontierswe_external.csv", "Score"),
          ("apex", "apex_agents_external.csv", "Pass@1 score"), ("fact", "simpleqa_verified.csv", "Best score (across scorers)"), ("rli", "rli_external.csv", "Score")]
ARENA = "https://datasets-server.huggingface.co/filter?dataset=lmarena-ai/leaderboard-dataset"
BOARDS = ["text", "webdev", "vision", "search", "document", "text_to_image", "image_edit", "text_to_video", "image_to_video", "video_edit"]
HF_ORGS = ["deepseek-ai", "Qwen", "meta-llama", "google", "mistralai", "openai", "moonshotai", "zai-org", "nvidia", "microsoft", "tencent", "MiniMaxAI", "thinkingmachines", "XiaomiMiMo", "stepfun-ai", "PrimeIntellect"]
_zip = []


def get(url, timeout=120, raw=False):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    b = urllib.request.urlopen(req, timeout=timeout).read()
    return b if raw else b.decode("utf-8", "ignore")


def num(x):
    try:
        v = float(str(x).replace(",", ""))
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def models():
    rows = list(csv.DictReader(io.StringIO(get(EPOCH + "notable_ai_models.csv"))))
    out = []
    for r in rows:
        c = num(r.get("Training compute (FLOP)"))
        d = (r.get("Publication date") or "")[:10]
        if not c or c < 1e21 or "Language" not in (r.get("Domain") or "") or d < "2017":
            continue
        out.append({"name": r["Model"].strip(), "org": (r.get("Organization") or "").strip(), "date": d,
                    "country": (r.get("Country (of organization)") or "").strip(), "flop": c,
                    "params": num(r.get("Parameters")), "active": num(r.get("Active parameters")),
                    "tokens": num(r.get("Training dataset size (total)")), "hw": (r.get("Training hardware") or "").strip(),
                    "chips": num(r.get("Hardware quantity")), "hours": num(r.get("Training time (hours)")),
                    "mfu": num(r.get("Hardware utilization (MFU)")), "cost": num(r.get("Training compute cost (2023 USD)")),
                    "conf": (r.get("Confidence") or "").strip(), "open": (r.get("Open model weights?") or "").startswith("Yes"),
                    "frontier": r.get("Frontier model") == "True"})
    out.sort(key=lambda m: m["date"])
    if len(out) < 100:
        raise ValueError(f"only {len(out)} language models")
    return out


def hardware():
    rows = {r["Hardware name"]: r for r in csv.DictReader(io.StringIO(get(EPOCH + "ml_hardware.csv")))}
    out = []
    for n in CHIPS:
        r = rows.get(n)
        if not r:
            continue
        out.append({"name": n, "maker": r.get("Manufacturer", ""), "date": (r.get("Release date") or "")[:10],
                    "bf16": num(r.get("Tensor-FP16/BF16 performance (FLOP/s)")), "fp8": num(r.get("FP8 performance (FLOP/s)")),
                    "fp4": num(r.get("FP4 performance (FLOP/s)")), "mem": num(r.get("Memory (bytes)")),
                    "bw": num(r.get("Memory bandwidth (byte/s)")), "tdp": num(r.get("TDP (W)")),
                    "price": num(r.get("Release price (USD)"))})
    if len(out) < 6:
        raise ValueError("chip table too short")
    return out


def archive():
    if not _zip:
        _zip.append(zipfile.ZipFile(io.BytesIO(get(EPOCH + "benchmark_data.zip", raw=True))))
    return _zip[0]


def sheet(name):
    z = archive()
    return list(csv.DictReader(io.StringIO(z.read(name).decode("utf-8", "ignore"))))


def eci():
    """Every model on Epoch's index: name, maker, country, date, score, low, high, how it can be used."""
    out = []
    for r in sheet("epoch_capabilities_index/eci_scores.csv"):
        a = r["Model accessibility"]
        v = num(r["eci"])
        if v is None or len(r["date"]) < 10:
            continue
        out.append([r["Display name"], r["Organization"], r["Country (of organization)"], r["date"][:10], round(v, 1), round(num(r["eci_ci_low"]) or v, 1), round(num(r["eci_ci_high"]) or v, 1),
                    "open" if a.startswith("Open") else "limited" if "imited" in a else "api"])
    out.sort(key=lambda r: -r[4])
    if len(out) < 200:
        raise ValueError(f"only {len(out)} models on the index")
    return out


def matrix():
    """Best score of each leading model on ten benchmarks, over all its effort settings."""
    plain = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")  # noqa: E731
    top = [r[0] for r in eci()[:40]]
    want = {plain(n): n for n in top}
    out = {}
    for key, fn, col in MATRIX:
        for r in sheet(fn):
            v = num(r.get(col))
            if v is None:
                continue
            m = re.sub(r"_[^_]*$", "", r["Model version"])
            m = re.sub(r"-20\d\d-?\d\d-?\d\d$", "", m)
            n = want.get(plain(m))
            if n:
                d = out.setdefault(n, {})
                d[key] = max(d.get(key, 0), round(v * 100, 1))
    if len(out) < 12:
        raise ValueError(f"matrix has only {len(out)} models")
    return out


def horizon():
    """Length of task (minutes of a person's work) a model finishes half the time, record holders by date."""
    best, out = 0, []
    for r in sorted(sheet("metr_time_horizons_external.csv"), key=lambda r: r["Release date"]):
        v = num(r.get("Time horizon"))
        if v and v > best and len(r["Release date"]) >= 10:
            best = v
            out.append([r["Release date"][:10], round(v, 1), re.sub(r"_[^_]*$", "", r["Model version"]), r["Organization"]])
    if len(out) < 8:
        raise ValueError("time horizons missing")
    return out


def rows(config, split, where, order, offset=0):
    u = f"{ARENA}&config={config}&split={split}&where={urllib.parse.quote(where)}&orderby={urllib.parse.quote(order)}&length=100&offset={offset}"
    for k in range(3):
        try:
            d = json.loads(get(u, 60))
            return [x["row"] for x in d["rows"]], d["num_rows_total"]
        except Exception:
            if k == 2:
                raise
            time.sleep(4)


def arena():
    out = {}

    def one(c):
        try:
            return c, rows(c, "latest", "\"category\"='overall'", '"rank" ASC')
        except Exception as e:
            print(f"llm_dev: arena {c}: {e!r}", file=sys.stderr)
            return c, ([], 0)
    with ThreadPoolExecutor(3) as ex:                      # ten seconds a board, so three at a time
        got = dict(ex.map(one, BOARDS))
    for c in BOARDS:
        R, n = got[c]
        if R:
            out[c] = {"n": n, "day": str(R[0]["leaderboard_publish_date"])[:10], "votes": int(sum(r["vote_count"] or 0 for r in R)),
                      "rows": [[r["model_name"], r["organization"], round(r["rating"]), round(r["rating_lower"]), round(r["rating_upper"]), int(r["vote_count"] or 0), r["license"]] for r in R[:40]]}
    if "text" not in out or len(out) < 6:
        raise ValueError(f"only {len(out)} boards")
    return out


def crown():
    """Who was first on the text board, each time it changed hands."""
    R, at = [], 0
    while True:
        r, n = rows("text", "full", "\"category\"='overall' AND \"rank\"=1", '"leaderboard_publish_date" ASC', at)
        R += r
        at += 100
        if at >= n or not r:
            break
    out = []
    for r in R:
        if not out or out[-1][2] != r["organization"]:
            out.append([str(r["leaderboard_publish_date"])[:10], r["model_name"], r["organization"], round(r["rating"])])
    if len(out) < 8:
        raise ValueError("board history missing")
    return out


def router():
    """Every model on sale at OpenRouter, once each (free, batch and redirect entries left out)."""
    out = []
    for m in json.loads(get("https://openrouter.ai/api/v1/models"))["data"]:
        i, a, p = m["id"], m.get("architecture") or {}, m.get("pricing") or {}
        if ":" in i or i[0] == "~" or i.startswith("openrouter/"):
            continue
        out.append({"id": i, "n": (m.get("name") or i).split(": ", 1)[-1], "d": datetime.datetime.fromtimestamp(m.get("created") or 0, datetime.timezone.utc).date().isoformat(),
                    "in": round((num(p.get("prompt")) or 0) * 1e6, 4), "out": round((num(p.get("completion")) or 0) * 1e6, 4), "cache": round((num(p.get("input_cache_read")) or 0) * 1e6, 4), "ctx": m.get("context_length"),
                    "open": bool(m.get("is_open_weight")), "hf": m.get("hugging_face_id") or "", "i": a.get("input_modalities") or [], "o": a.get("output_modalities") or [],
                    "think": "reasoning" in (m.get("supported_parameters") or []) or bool(m.get("reasoning"))})
    if len(out) < 150:
        raise ValueError(f"only {len(out)} models on sale")
    out.sort(key=lambda r: r["d"], reverse=True)
    return out


def hub():
    """Downloads in the last 30 days of each open lab's language models."""
    out = {}
    for o in HF_ORGS:
        try:
            L = json.loads(get(f"https://huggingface.co/api/models?author={o}&sort=downloads&direction=-1&limit=200", 60))
        except Exception as e:
            print(f"llm_dev: hub {o}: {e!r}", file=sys.stderr)
            continue
        L = [m for m in L if m.get("pipeline_tag") in ("text-generation", "image-text-to-text", "any-to-any")]
        out[o] = {"sum": sum(m["downloads"] for m in L), "top": [[m["id"], m["downloads"], m.get("likes", 0), (m.get("createdAt") or "")[:10]] for m in L[:12]]}
    if len(out) < 8:
        raise ValueError(f"only {len(out)} labs")
    return out


def weights():
    """Open models of the last ten months: licence, parameters in the file, downloads in 30 days."""
    cut = (datetime.date.today() - datetime.timedelta(days=300)).isoformat()
    R = [r for r in router() if r["open"] and r["hf"] and r["d"] >= cut]

    def one(r):
        try:
            m = json.loads(get("https://huggingface.co/api/models/" + r["hf"], 40))
        except Exception:                                  # private or renamed
            return None
        c = m.get("cardData") or {}
        return {"n": r["n"], "hf": r["hf"], "d": r["d"], "lic": c.get("license_name") or c.get("license") or "", "b": round((m.get("safetensors") or {}).get("total", 0) / 1e9, 1), "dl": m.get("downloads", 0), "likes": m.get("likes", 0)}
    with ThreadPoolExecutor(4) as ex:
        out = [x for x in ex.map(one, R) if x]
    if len(out) < 20:
        raise ValueError(f"only {len(out)} open models")
    return out


def crawl():
    """Common Crawl's monthly crawls: billions of pages and TiB, added to the ones already kept."""
    old = {}
    if os.path.exists(OUT):
        old = {r[0]: r for r in json.load(open(OUT, encoding="utf-8")).get("crawl", [])}
    t = re.sub(r"<[^>]+>|\s+", " ", get("https://commoncrawl.org/blog"))
    got = 0
    for m in re.finditer(r"release of the (\w+) (20\d\d) crawl archive, consisting of ([\d.]+) billion (?:web )?pages[^.]{0,20}?([\d.]+) TiB", t):
        k = datetime.datetime.strptime(m[1] + m[2], "%B%Y").strftime("%Y-%m")
        old[k] = [k, float(m[3]), float(m[4])]
        got += 1
    if not got:
        raise ValueError("no crawl found")
    return [old[k] for k in sorted(old)]


def benchmarks():
    z = archive()
    names = {os.path.basename(n): n for n in z.namelist()}
    out = {}
    for key, fn, col, label in BENCH:
        if fn not in names:
            continue
        rows = list(csv.DictReader(io.StringIO(z.read(names[fn]).decode("utf-8", "ignore"))))
        pts = []
        for r in rows:
            s, d = num(r.get(col)), (r.get("Release date") or "")[:10]
            if s is None or len(d) < 10:
                continue
            pts.append((d, s * 100 if s <= 1.0001 else s, (r.get("Model version") or r.get("Name") or "").strip(), (r.get("Organization") or "").strip()))
        pts.sort()
        best, front = -1, []
        for d, s, m, o in pts:            # record-setting scores only: the frontier by date
            if s > best + 1e-9:
                best = s
                front.append([d, round(s, 1), m, o])
        if front:
            out[key] = {"label": label, "n": len(pts), "front": front}
    if len(out) < 3:
        raise ValueError("benchmarks missing")
    return out


def prices():
    data = json.loads(get("https://openrouter.ai/api/v1/models"))["data"]
    now = datetime.datetime.now(datetime.timezone.utc).timestamp()
    cut = (datetime.date.today() - datetime.timedelta(days=180)).isoformat()
    out = []
    for pre, en, zh in LABS:
        ms = []
        for m in data:
            i = m["id"]
            if not i.startswith(pre + "/") or ":" in i or any(w in i for w in SKIP) or (m.get("architecture") or {}).get("output_modalities", ["text"]) != ["text"]:
                continue
            pr = m.get("pricing") or {}
            pi, po = num(pr.get("prompt")), num(pr.get("completion"))
            if not pi or not po or pi < 0 or po <= 0 or now - (m.get("created") or 0) > 365 * 86400:
                continue
            ms.append({"id": i, "name": m.get("name", i).split(": ", 1)[-1], "in": round(pi * 1e6, 4), "out": round(po * 1e6, 4),
                       "ctx": m.get("context_length"), "open": bool(m.get("is_open_weight")),
                       "date": datetime.datetime.fromtimestamp(m.get("created") or 0, datetime.timezone.utc).date().isoformat()})
        if not ms:
            continue
        recent = [x for x in ms if x["date"] >= cut] or ms
        hi = max(x["out"] for x in recent)              # flagship: the newest model at the lab's top recent price
        top = max((x for x in recent if x["out"] >= hi * 0.999), key=lambda x: x["date"])
        lo = min(x["out"] for x in recent)
        low = max((x for x in recent if x["out"] <= lo * 1.001), key=lambda x: x["date"])
        out.append({"lab": en, "lab_zh": zh, "n": len(ms), "top": top, "low": low if low["id"] != top["id"] else None,
                    "open": any(x["open"] for x in ms)})
    if len(out) < 6:
        raise ValueError("price table too short")
    return out


def main():
    force = "--force" in sys.argv
    old = {}
    if os.path.exists(OUT):
        old = json.load(open(OUT, encoding="utf-8"))
        if not force and old.get("fetched") == datetime.date.today().isoformat():
            print("llm_dev: fetched today, skipping")
            return
    D = dict(old)
    ok = []
    jobs = [("models", models), ("hardware", hardware), ("bench", benchmarks), ("prices", prices), ("eci", eci), ("matrix", matrix), ("horizon", horizon),
            ("arena", arena), ("crown", crown), ("router", router), ("hub", hub), ("weights", weights), ("crawl", crawl)]
    only = [a for a in sys.argv[1:] if a[0] != "-"]        # names of blocks, to refetch just those
    archive_ok = True
    try:
        archive()                                          # shared by four of the jobs
    except Exception as e:
        archive_ok = False
        print(f"llm_dev: archive failed: {e!r}", file=sys.stderr)
    with ThreadPoolExecutor(6) as ex:
        runs = [(k, ex.submit(f)) for k, f in jobs if (not only or k in only) and (archive_ok or k not in ("bench", "eci", "matrix", "horizon"))]
        for k, r in runs:
            try:
                D[k] = r.result()
                ok.append(k)
            except Exception as e:  # keep the last good block
                print(f"llm_dev: {k} failed: {e!r}", file=sys.stderr)
    if not ok:
        print("llm_dev: nothing fetched", file=sys.stderr)
        return
    D["fetched"] = datetime.date.today().isoformat()
    D["epoch_note"] = "Epoch AI, 'Data on AI Models', 'Machine Learning Hardware' and 'Benchmarking Hub', CC BY 4.0, epoch.ai"
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(D, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT)
    print("llm_dev:", ", ".join(f"{k} {len(D[k])}" for k in ok))


if __name__ == "__main__":
    main()
