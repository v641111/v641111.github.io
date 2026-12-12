"""Read every price table on the DRAMeXchange home page and TrendForce's public
contract-price pages.

    tables(raw_html) -> [{"title", "date", "rows": [[item, average, change%], ...]}]

Both sites print each table as a title ("DRAM Spot Price", "Module Spot Price",
"DRAM Contract Price (2H Oct)", ...), a "Last Update" date, a header row and
then one row per item: the item name, two to four high/low prices, the
average, and a % change. Used by update_memory_spot.py every day and by the
one-off Wayback back-fill.
"""
import datetime
import html as H
import re

MON = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
# title words that can precede "Last Update"
TITLE = re.compile(r"((?:DRAM|Module|Flash|NAND Flash|GDDR|LPDDR|Wafer|eMMC|Memory Card|Mobile DRAM|SSD|PC-Client OEM SSD|Specialty DRAM)"
                   r"[A-Za-z /-]*?(?:Spot|Contract|Street)? ?Price(?: in Memory Card/UFD)?(?: \([^)]{2,12}\))?)\s*(?:Nov\.|[A-Z][a-z]{2}\.)?[^L]{0,60}?Last ?Update", re.S)
NUM = r"([\d,]+\.\d+)"
ROW = re.compile(r"(\d*[A-Za-z][A-Za-z0-9 .()/+_-]{2,60}?)\s+((?:[\d,]+\.\d+\s+){1,4})" + NUM + r"\s*[▲▼—]?\s*(-?[\d.]+)\s*%")


def text_of(raw):
    t = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", " ", raw, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", H.unescape(t))


def _date(s):
    m = re.search(r"Last ?Update:?\s*([A-Z][a-z]{2})\.?\s*(\d{1,2}),?\s+(\d{4})", s)
    if m and m.group(1) in MON:
        return datetime.date(int(m.group(3)), MON[m.group(1)], int(m.group(2))).isoformat()
    m = re.search(r"Last ?Update:?\s*(\d{4})-(\d{2})-(\d{2})", s)
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else None


def tables(raw):
    t = text_of(raw)
    marks = [m.start() for m in re.finditer(r"Last ?Update", t)]
    out = []
    for k, i in enumerate(marks):
        end = marks[k + 1] if k + 1 < len(marks) else len(t)
        head = t[max(0, i - 160):i]
        tm = None
        for tm in TITLE.finditer(head + "Last Update"):
            pass
        title = re.sub(r"\s+", " ", tm.group(1)).strip() if tm else head[-40:].strip()
        body = t[i:end]
        d = _date(body[:80])
        h = body.find("History")
        body = body[h + 7:] if 0 <= h < 400 else body
        # stop where the next table's title starts
        nxt = TITLE.search(body + " Last Update")
        rows = []
        for m in ROW.finditer(body[:nxt.start()] if nxt else body):
            name = re.sub(r"^(?:History|Change|Average|Low|High)\s+", "", m.group(1).strip())
            try:
                avg = float(m.group(3).replace(",", ""))
                chg = float(m.group(4))
            except ValueError:
                continue
            rows.append([name, avg, chg])
        half = re.findall(r"\((1H|2H) ([A-Z][a-z]{2})\.?\)", head)
        if d and rows:
            out.append({"title": title, "date": d, "half": half[-1][0] if half else None, "half_mon": MON.get(half[-1][1]) if half else None, "rows": rows})
    return out


def flat(tabs, source):
    """{key: (date, average)} with key 'source|title-kind|item' (half-month labels dropped from the title)."""
    out = {}
    for tb in tabs:
        kind = re.sub(r"\s*\((?:1H|2H)?\s*[A-Za-z]{3}'?\d*\)|\s*\([0-9QH' ]+\)", "", tb["title"]).strip()
        for name, avg, _ in tb["rows"]:
            out[f"{source}|{kind}|{name}"] = (tb["date"], avg, tb["title"])
    return out
