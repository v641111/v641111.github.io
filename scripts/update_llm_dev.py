"""Data for /industry/llm/: how large language models are built, what they cost to train and serve.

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
- OpenRouter model list: current API prices per million tokens.
Explanations of each step of development, with their sources, are hand-kept
in content/llm_dev.json.
"""
import csv
import datetime
import io
import json
import os
import sys
import urllib.request
import zipfile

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
        ("x-ai", "xAI", "xAI"), ("meta-llama", "Meta", "Meta"), ("mistralai", "Mistral", "Mistral"),
        ("deepseek", "DeepSeek", "深度求索"), ("qwen", "Qwen (Alibaba)", "通义千问（阿里）"),
        ("moonshotai", "Moonshot (Kimi)", "月之暗面（Kimi）"), ("z-ai", "Zhipu (GLM)", "智谱（GLM）")]

# specialised variants are not a lab's general-purpose flagship or cheapest model
SKIP = ("cyber", "code", "pixtral", "vision", "guard", "legal", "omni", "-exp", "audio", "image", "search", "embed")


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


def benchmarks():
    z = zipfile.ZipFile(io.BytesIO(get(EPOCH + "benchmark_data.zip", raw=True)))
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
    for k, f in (("models", models), ("hardware", hardware), ("bench", benchmarks), ("prices", prices)):
        try:
            D[k] = f()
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
