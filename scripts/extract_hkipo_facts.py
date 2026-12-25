#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Read the four prospectus-only fields out of the prospectus itself, with Claude.

Cornerstone share, the over-allotment option, the Hong Kong public tranche and
the underwriting syndicate are not in any free data feed — they are in the
prospectus, in prose. A regex cannot tell "this company has no cornerstone
investors" from "it has some and my pattern missed them", and the same fact is
written several ways across issuers (回撥 vs 重新分配, 保薦人 vs 整體協調人), so
the read is done by a model and the answer is cached.

    python scripts/extract_hkipo_facts.py                 # up to --max-new new codes
    python scripts/extract_hkipo_facts.py --code 03275     # one, re-reading it
    python scripts/extract_hkipo_facts.py --dry-run        # select pages, no API call

Extraction happens ONCE per stock. A prospectus is final the day it is
published, so re-reading it on a daily schedule would only spend money and give
the model fresh chances to differ from itself. Everything already in
data/hkipo_facts.json is skipped unless --code names it.

Sources
  Prospectus index : HKEX New Listing Information (column 4 = 招股章程)
                    https://www2.hkexnews.hk/New-Listings/New-Listing-Information/Main-Board
  Prospectus PDF  : www1.hkexnews.hk/listedco/listconews/sehk/YYYY/MMDD/*_c.pdf

Needs ANTHROPIC_API_KEY (repo secret in CI), `anthropic`, and PyMuPDF.
"""
import argparse
import datetime
import html
import json
import os
import re
import sys
import tempfile
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FACTS = os.path.join(ROOT, "data", "hkipo_facts.json")
HKIPO = os.path.join(ROOT, "data", "hkipo.json")
INDEX_URL = ("https://www2.hkexnews.hk/New-Listings/New-Listing-Information/"
             "Main-Board?sc_lang=zh-HK")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")
MODEL = "claude-opus-5-5"

# Each keyword contributes its own best pages, so no single field can be crowded
# out of the slice by a chattier one.
KEYWORDS = [
    ("基石投資者", 3),
    ("超額配股權", 2),
    ("香港公開發售", 2),
    ("重新分配", 2),
    ("回撥", 2),
    ("保薦人", 2),
    ("整體協調人", 2),
    ("包銷商", 1),
    ("發售股份數目", 1),
]
MAX_PAGES = 16

SCHEMA = {
    "type": "object",
    "properties": {
        "cornerstone_pct": {
            "type": ["number", "null"],
            "description": "基石投资者认购股份占全球发售股份的百分比。无基石投资者则为 null。"},
        "cornerstone_count": {
            "type": ["integer", "null"],
            "description": "基石投资者数量。无则 0，招股书未披露则 null。"},
        "cornerstone_names": {
            "type": "array", "items": {"type": "string"},
            "description": "基石投资者名称，无则空数组。"},
        "has_greenshoe": {
            "type": ["boolean", "null"],
            "description": "是否设有超额配股权（绿鞋）。招股书未提及则 null。"},
        "greenshoe_pct": {
            "type": ["number", "null"],
            "description": "超额配股权可发行股份占全球发售股份的百分比，通常为 15。"},
        "public_tranche_shares": {
            "type": ["integer", "null"],
            "description": "香港公开发售项下初步可供认购的股份数目（股，不是手）。"},
        "public_tranche_pct": {
            "type": ["number", "null"],
            "description": "香港公开发售占全球发售的初步百分比，通常为 10。"},
        "clawback": {
            "type": ["string", "null"],
            "description": "回拨/重新分配机制的简述，含触发倍数与回拨后比例。无则 null。"},
        "sponsors": {
            "type": "array", "items": {"type": "string"},
            "description": "保荐人（Sponsor）名称。"},
        "overall_coordinators": {
            "type": "array", "items": {"type": "string"},
            "description": "整体协调人（Overall Coordinator）名称。"},
        "confidence": {
            "type": "string", "enum": ["high", "medium", "low"],
            "description": "对以上提取结果的整体把握。关键字段靠推断得出时应为 low。"},
        "notes": {
            "type": "string",
            "description": "不确定之处、口径差异，或为何某字段为 null。没有则空字符串。"},
    },
    "required": ["cornerstone_pct", "cornerstone_count", "cornerstone_names",
                 "has_greenshoe", "greenshoe_pct", "public_tranche_shares",
                 "public_tranche_pct", "clawback", "sponsors",
                 "overall_coordinators", "confidence", "notes"],
    "additionalProperties": False,
}

PROMPT = """你在读一份香港联交所的正式招股章程（全球發售）。下面是从中挑出的若干页，每页前标注了原始页码。

请只依据这些页面的内容提取字段。严格遵守：

1. **找不到就填 null，不要推断、不要用常见值代替。** 例如很多新股的超额配股权是 15%、公开发售是 10%，但如果这份章程没写，就不要填 15 或 10。
2. 「没有基石投资者」和「没找到基石投资者的信息」是两回事。若章程明确说明没有基石配售，`cornerstone_count` 填 0；若只是这几页里没写到，填 null，并在 notes 里说明。
3. 注意区分**初步**比例和**回拨后**比例，`public_tranche_pct` 要填初步比例。
4. 保荐人与整体协调人常有重叠，但按章程的称谓分别归类，不要互相填充。
5. 百分比只填数字，不带百分号；股份数目填股数，不要填手数。
6. 如果这些页面看起来是「申請版」或「聆訊後資料集」（发售价、基石等处为空白或 [REDACTED]），把 confidence 设为 low 并在 notes 中指出。

公司：{name}（{code}）

---
{pages}
"""


def fetch(url, timeout=60):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept-Language": "zh-HK,zh;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def new_listing_index():
    """{code(5-digit): {name, prospectus, allotment}} from the HKEX index page."""
    doc = fetch(INDEX_URL).decode("utf-8", errors="replace")
    out = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", doc, re.S):
        if "listconews/sehk" not in row:
            continue
        cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)
        if len(cells) < 4:
            continue

        def txt(c):
            return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()

        def pdfs(c):
            return [("https:" + u if u.startswith("//") else u) for u in
                    re.findall(r'(?:https?:)?//[^"\']*listconews/sehk/\d{4}/\d{4}/[^"\']*\.pdf', c)]

        code = re.sub(r"\D", "", txt(cells[0]))
        if not code:
            continue
        # column 4 is 招股章程; its first link is the most recent filing
        pros = pdfs(cells[3])
        out[code.zfill(5)] = {
            "name": txt(cells[1]),
            "prospectus": pros[0] if pros else None,
            "allotment": (pdfs(cells[4])[0] if len(cells) > 4 and pdfs(cells[4]) else None),
        }
    return out


def select_pages(pdf_path):
    """Page text for the slice worth sending, as [(page_no, text), ...]."""
    import fitz
    doc = fitz.open(pdf_path)
    pages = [doc[i].get_text() for i in range(doc.page_count)]
    total = doc.page_count
    doc.close()

    picked = set()
    for kw, take in KEYWORDS:
        scored = sorted(((t.count(kw), i) for i, t in enumerate(pages) if kw in t),
                        reverse=True)
        for _, i in scored[:take]:
            picked.add(i)
    chosen = sorted(picked)[:MAX_PAGES]
    return [(i + 1, pages[i]) for i in chosen], total


def extract(code, name, pdf_url, dry_run=False):
    print(f"  [{code}] {name}", flush=True)
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, f"{code}.pdf")
        with open(path, "wb") as f:
            f.write(fetch(pdf_url, timeout=240))
        size = os.path.getsize(path) / 1e6
        slices, total = select_pages(path)

    chars = sum(len(t) for _, t in slices)
    print(f"       {size:.1f}MB, {total} 页 -> 选 {len(slices)} 页 "
          f"({chars:,} 字符): {[p for p, _ in slices]}", flush=True)
    if dry_run:
        return None

    body = "\n\n".join(f"=== 第 {p} 頁 ===\n{t.strip()}" for p, t in slices)
    import anthropic
    client = anthropic.Anthropic()
    resp = client.messages.create(
        model=MODEL,
        max_tokens=8000,
        thinking={"type": "adaptive"},
        output_config={"effort": "high", "format": {"type": "json_schema",
                                                    "schema": SCHEMA}},
        messages=[{"role": "user",
                   "content": PROMPT.format(name=name, code=code, pages=body)}],
    )
    if resp.stop_reason == "refusal":
        print(f"       [REFUSED] {resp.stop_details}", file=sys.stderr)
        return None
    text = next(b.text for b in resp.content if b.type == "text")
    data = json.loads(text)

    data.update({
        "_source_pages": [p for p, _ in slices],
        "_total_pages": total,
        "_pdf": pdf_url,
        "_model": MODEL,
        "_extracted_at": datetime.datetime.now(datetime.timezone.utc)
                                 .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "_input_tokens": resp.usage.input_tokens,
        "_output_tokens": resp.usage.output_tokens,
    })
    cost = resp.usage.input_tokens / 1e6 * 4 + resp.usage.output_tokens / 1e6 * 20
    print(f"       in {resp.usage.input_tokens:,} / out {resp.usage.output_tokens:,} "
          f"tok  ~${cost:.3f}  confidence={data.get('confidence')}", flush=True)
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", help="只处理这一只，且忽略缓存")
    ap.add_argument("--max-new", type=int, default=3,
                    help="单次运行最多新抽取几只（默认 3）")
    ap.add_argument("--dry-run", action="store_true", help="只选页不调用 API")
    args = ap.parse_args()

    facts = {}
    if os.path.exists(FACTS):
        facts = json.load(open(FACTS, encoding="utf-8")).get("facts", {})

    print("Fetching HKEX new-listing index ...", flush=True)
    index = new_listing_index()
    print(f"  {len(index)} 家公司有招股章程链接")

    if args.code:
        wanted = [args.code.zfill(5)]
    else:
        # only the stocks the site actually shows
        try:
            d = json.load(open(HKIPO, encoding="utf-8"))
            wanted = [r["code"] for r in d.get("upcoming", [])] + \
                     [r["code"] for r in d.get("listed", [])]
        except Exception:  # noqa: BLE001
            wanted = list(index)
        wanted = [c for c in dict.fromkeys(wanted) if c not in facts]

    todo = [c for c in wanted if index.get(c, {}).get("prospectus")]
    missing = [c for c in wanted if c not in index or not index.get(c, {}).get("prospectus")]
    if missing:
        print(f"  索引里没有招股章程的: {missing}")
    if not args.code:
        todo = todo[:args.max_new]
    print(f"  本次处理 {len(todo)} 只: {todo}\n")

    changed = 0
    for code in todo:
        info = index[code]
        try:
            got = extract(code, info["name"], info["prospectus"], args.dry_run)
        except Exception as e:  # noqa: BLE001
            print(f"       [FAIL] {str(e)[:120]}", file=sys.stderr)
            continue
        if got:
            got["_name"] = info["name"]
            facts[code] = got
            changed += 1

    if changed:
        os.makedirs(os.path.dirname(FACTS), exist_ok=True)
        with open(FACTS, "w", encoding="utf-8") as f:
            json.dump({"updated": datetime.datetime.now(datetime.timezone.utc)
                                        .strftime("%Y-%m-%dT%H:%M:%SZ"),
                       "facts": facts}, f, ensure_ascii=False, separators=(",", ":"))
        print(f"\nwrote {FACTS}  （新增/更新 {changed} 只，累计 {len(facts)} 只）")
    else:
        print("\n没有新增内容。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
