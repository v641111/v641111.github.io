# -*- coding: utf-8 -*-
"""Reads the four charts of a State Department Visa Bulletin PDF.

parse(bytes) -> {"FA": {cat: {area: value}}, "DF": {...}}: final action dates and dates for filing.
value is "YYYY-MM-DD", "C" (current) or "U" (unavailable). Areas: ROW, CN, IN, MX, PH.
"""
import re

MON = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
VAL = re.compile(r"^(?:[\dO]?\d[A-Z]{2,4}\d{2}|C|U)$")
TAIL = re.compile(r"^(.*?\S)((?:\s+(?:[\dO]?\d[A-Z]{2,4}\d{2}|C|U))+)$")
HEAD = [("ROW", "ALL CHARGE"), ("CN", "CHINA"), ("CA", "EL SALVADOR"), ("IN", "INDIA"), ("MX", "MEXICO"), ("PH", "PHILIPPINES"), ("VN", "VIETNAM")]
FAM = [("F1", r"^(1st|F1)$"), ("F2A", r"^(2A|F2A)$"), ("F2B", r"^(2B|F2B)$"), ("F3", r"^(3rd|F3)$"), ("F4", r"^(4th|F4)$")]
EMP = [("EB1", r"^1st$"), ("EB2", r"^2nd$"), ("EB3", r"^3rd$"), ("EW", r"^Other"), ("EB4", r"^4th$"), ("SR", r"^Certain"),
       ("EB5", r"^5th\b(?!.*(Set|Rural))(?!\s+Regional)"), ("EB5R", r"^5th.*(Set.?Aside|Rural)|^Rural"), ("EB5H", r"High Unemp"), ("EB5I", r"Infrastructure")]


def iso(v):
    if v in ("C", "U"):
        return v
    d, w, y = re.match(r"(\d+)([A-Z]+)(\d\d)$", re.sub(r"^O", "0", v)).groups()
    # the bulletin has typing slips such as 15UL24
    m = next(i for i, x in enumerate(MON, 1) if x == w or (len(w) == 2 and x.endswith(w)) or x == w[:3])
    d, y = int(d), int(y)
    return f"{1900 + y if y > 60 else 2000 + y}-{m:02}-{d:02}"


def table(lines, cats):
    """One chart: header words name the columns, then a label and one value per column for each row."""
    first = next((i for i, x in enumerate(lines) if VAL.match(x)), None)
    if first is None:
        return {}
    head = re.sub(r"[\s-]+", " ", " ".join(lines[:first]).upper())
    head = head[max(head.rfind("ALL CHARGE"), 0):]
    cols = [k for _, k in sorted((head.find(w), k) for k, w in HEAD if w in head)]
    out, i, label = {}, 0, []
    while i < len(lines):
        run = []
        while i < len(lines) and VAL.match(lines[i]):
            run.append(lines[i])
            i += 1
        if run:
            text = " ".join(label[-7:])
            if len(run) >= len(cols):
                hit = None
                for k, rx in cats:                     # the label may be split over lines; the last match wins
                    if any(re.search(rx, x) for x in label[-7:]) or re.search(rx, text):
                        hit = k if hit is None or k not in out else hit
                if hit and hit not in out:
                    out[hit] = {c: iso(v) for c, v in zip(cols, run) if c in ("ROW", "CN", "IN", "MX", "PH")}
            label = []
        else:
            label.append(lines[i])
            i += 1
    return out


def parse(data):
    import fitz
    with fitz.open(stream=data, filetype="pdf") as d:
        text = "\n".join(p.get_text() for p in d)
    text = re.sub(r"[\u00a0\u200b]", " ", text)
    lines = []
    for x in text.split("\n"):
        x = x.strip()
        # two values on one line happen in older files
        m = TAIL.match(x)
        if x and all(VAL.match(w) for w in x.split()):
            lines += x.split()
        elif m and not VAL.match(m[1]):
            lines += [m[1], *m[2].split()]
        elif x:
            lines.append(x)
    marks = []
    for i, x in enumerate(lines):
        t = " ".join(lines[i:i + 3]).upper()
        if re.match(r"^(A\.\s+)?(APPLICATION )?FINAL ACTION DATES FOR (FAMILY|EMPLOYMENT)", t):
            marks.append((i, "FA"))
        elif re.match(r"^(B\.\s+)?DATES FOR FILING (OF )?(FAMILY|EMPLOYMENT)", t):
            marks.append((i, "DF"))
    # "B." and its heading can sit on two lines
    marks = [m for n, m in enumerate(marks) if n == 0 or m[0] - marks[n - 1][0] > 4]
    out = {"FA": {}, "DF": {}}
    for n, (i, k) in enumerate(marks[:4]):
        end = marks[n + 1][0] if n + 1 < len(marks) else min(len(lines), i + 260)
        got = table(lines[i:end], FAM if n < 2 else EMP)
        for c, v in got.items():
            out[k].setdefault(c, v)
    return out


if __name__ == "__main__":
    import sys
    for f in sys.argv[1:]:
        r = parse(open(f, "rb").read())
        print(f)
        for k in r:
            for c, v in r[k].items():
                print("  ", k, c, v)
