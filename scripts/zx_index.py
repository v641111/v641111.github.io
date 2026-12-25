"""ZX Home-Buying Index (珍兴买房指数): is now a good time to buy a home to rent out, with 20% down?

Two inputs, joined the way a buyer actually feels them:

  carry  - first-year cash return on the cash put in (20% down + 3% closing costs), counting the
           principal paid down as return. Net rent (rent less 10% vacancy/management, less property
           tax, insurance and upkeep as a share of value) minus mortgage interest on the 80% loan:
               carry = (net rent yield - 0.8 x mortgage rate) / 0.23
           Cheap prices raise the rent yield, low rates cut the interest: both push carry up.
  pct    - where today's price-to-rent ratio sits in its own history (0 = cheapest ever, 1 = dearest).
           Prices well above their usual multiple of rent have tended to grow slowly afterwards.

  expected 10-year annual return on equity = B0 + B1 x carry + B2 x pct

B was fitted on realised 10-year returns of a simulated buyer (20% down, 30-year fixed at the
Freddie Mac rate, refinance when rates fall 1 point, real rents and prices, sell after 10 years
with 6% costs). Price-to-rent levels are single-family (Case-Shiller is a single-family index,
scaled to Zillow's single-family value / single-family rent), so the index scores single-family
homes. Condos are not scored: HOA fees and special assessments, often the reason condos are cheap,
are not in any public series, and Zillow only has apartment (not condo) rents for every month 1987-2016 in nine Case-Shiller metros with a local CPI rent
series (NY, Boston, Chicago, Detroit, Atlanta, Miami, Dallas, San Francisco, Seattle).
The score (0-100) places that expected return among all months 1987-2026 of the US and those
nine metros: 95 = early 2012, 13 = mid-2006. Constants are frozen so the score does not drift.
"""
import bisect
import math

B0, B1, B2 = 0.194, 0.683, -0.13
DOWN, CLOSE, VAC = 0.20, 0.03, 0.10
# yearly costs as a share of value: property tax 1.0%, insurance, upkeep (+HOA for condos)
FIXED = {"sfr": 0.024}
QUANT = [-0.1066, -0.0254, -0.002, 0.0134, 0.025, 0.0331, 0.0422, 0.0508, 0.062, 0.0755, 0.0899, 0.1049, 0.1181, 0.1345, 0.1514, 0.1631, 0.1724, 0.1863, 0.2156, 0.2617, 0.362]
# fit (2880 metro-months, 1987-2016 starts): R2 0.66; national alone R2 0.89. Buyers in the
# lowest-scoring fifth averaged -2.5%/yr over 10 years (61% lost money); the top fifth +22.5% (none did).
FIT = dict(n=2880, r2=0.66, r2_us=0.89, quint=[-2.5, 2.7, 11.7, 16.7, 22.5], loss=[61, 36, 5, 0, 0])
MID = QUANT[10]   # expected return that scores 50

REGION = {}
for _r, _s in (("0100", "CT ME MA NH RI VT NJ NY PA"), ("0200", "IL IN MI OH WI IA KS MN MO NE ND SD"),
               ("0300", "DE DC FL GA MD NC SC VA WV AL KY MS TN AR LA OK TX"),
               ("0400", "AZ CO ID MT NV NM UT WY AK CA HI OR WA")):
    for _st in _s.split():
        REGION[_st] = f"CUUR{_r}SEHA"   # CPI rent of primary residence by census region


def carry(pr, rate, fixed=0.024):
    """first-year cash return on the 23% put in, principal paydown counted"""
    return ((1 - VAC) / pr - fixed - (1 - DOWN) * rate / 100) / (DOWN + CLOSE)


def pct_rank(hist, x):
    return sum(1 for h in hist if h < x) / len(hist) if hist else 0.5


def fitted(c, p):
    return B0 + B1 * c + B2 * p


def score(f):
    if f <= QUANT[0]:
        return 0.0
    if f >= QUANT[-1]:
        return 100.0
    i = bisect.bisect_right(QUANT, f) - 1
    return round(5 * (i + (f - QUANT[i]) / (QUANT[i + 1] - QUANT[i])), 1)


def zone(s):
    """0..4: very poor, expensive, neutral, good, excellent"""
    return 0 if s < 20 else 1 if s < 40 else 2 if s < 60 else 3 if s < 80 else 4


def need_rate(pr, p, fixed=0.024, target=MID):
    """mortgage rate at which today's price scores 50"""
    c = (target - B0 - B2 * p) / B1
    return ((1 - VAC) / pr - fixed - c * (DOWN + CLOSE)) / (1 - DOWN) * 100


def need_drop(pr, hist, rate, fixed=0.024, target=MID, rel=1.0):
    """price fall (rent unchanged) at which today's rate scores 50; 0 if already there"""
    f = lambda x: fitted(carry(pr * (1 - x), rate, fixed), pct_rank(hist, pr * (1 - x) * rel)) - target
    if f(0) >= 0:
        return 0.0
    if f(0.9) < 0:
        return None
    lo, hi = 0.0, 0.9
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < 0 else (lo, mid)
    return hi


def evaluate(pr, hist, rate, fixed=0.024, rel=1.0):
    """hist: the national price-to-rent history (1975-). rel maps a metro's ratio onto it (see metro_rel)"""
    p = pct_rank(hist, pr * rel)
    c = carry(pr, rate, fixed)
    f = fitted(c, p)
    return dict(pr=round(pr, 2), pct=round(p * 100, 1), carry=round(c * 100, 2), fit=round(f * 100, 2),
                score=score(f), need_rate=round(need_rate(pr, p, fixed), 2),
                need_drop=None if (x := need_drop(pr, hist, rate, fixed, rel=rel)) is None else round(x * 100, 1))


def metro_rel(rh, us_rh, us_now):
    """Metros only have price-to-rent history since 2000, mostly an expensive stretch, so their own
    percentile would flatter them. Instead: how far the metro sits from its own 2000+ average, less
    how far the US sits from its average over the same months, applied to today's US ratio and
    ranked in the US 1975+ history. Returns the multiplier from the metro's ratio to that point."""
    us = dict(us_rh)
    ms = [(m, v) for m, v in rh if m in us]
    if len(ms) < 60:
        return None
    lm = sum(math.log(v) for _, v in ms) / len(ms)
    lu = sum(math.log(us[m]) for m, _ in ms) / len(ms)
    dev = (math.log(rh[-1][1]) - lm) - (math.log(us_rh[-1][1]) - lu)
    return us_now * math.exp(dev) / rh[-1][1]


# ------------------------------------------------------------------ helpers on monthly series
def add(ym, n):
    y, m = int(ym[:4]), int(ym[5:7]) - 1 + n
    return f"{y + m // 12}-{m % 12 + 1:02d}"


def fill(s):
    """dict ym->v with gaps (e.g. Oct 2025 CPI was never published) linearly filled"""
    ks = sorted(s)
    out = dict(s)
    for a, b in zip(ks, ks[1:]):
        n, m = 0, a
        while (m := add(m, 1)) < b:
            n += 1
        for j in range(1, n + 1):
            out[add(a, j)] = s[a] + (s[b] - s[a]) * j / (n + 1)
    return out


def _pmt(loan, rate, n=360):
    i = rate / 1200
    return loan * i / (1 - (1 + i) ** -n) if i else loan / n


def _irr(cfs):
    def npv(x):
        i = (1 + x) ** (1 / 12) - 1
        return sum(c / (1 + i) ** k for k, c in enumerate(cfs))
    lo, hi = -0.99, 1.0
    if npv(lo) * npv(hi) > 0:
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if npv(lo) * npv(mid) <= 0 else (mid, hi)
    return (lo + hi) / 2


def realised(t, years, P, R, rate, pr, fixed=0.024):
    """annual return on equity actually earned by a buyer at month t who sold after `years`"""
    H = years * 12
    if add(t, H) not in P or add(t, H) not in R:
        return None
    r = rate[t]
    bal, pay = 1 - DOWN, _pmt(1 - DOWN, rate[t])
    cf = [-(DOWN + CLOSE)]
    rent0 = 1 / pr / 12
    for s in range(1, H + 1):
        m = add(t, s)
        v = P[m] / P[t]
        c = rent0 * R[m] / R[t] * (1 - VAC) - v * fixed / 12 - pay
        bal = bal * (1 + r / 1200) - pay
        if rate.get(m) and rate[m] <= r - 1.0 and s < H:      # refinance: 1% cost, new 30-year loan
            c -= bal * 0.01
            r = rate[m]
            pay = _pmt(bal, r)
        if s == H:
            c += v * 0.94 - bal
        cf.append(c)
    x = _irr(cf)
    return None if x is None else round(x * 100, 1)


def national(cs, fhfa, rent, mort, zv, zr):
    """monthly national series since 1987 + realised returns. Inputs are ym->value dicts.
    Price-to-rent = Case-Shiller / CPI rent, scaled to Zillow's level over the months both exist;
    FHFA (1975-) extends the history the percentile is taken against."""
    ov = sorted(m for m in zr if m in cs and m in zv and m in rent)[-12:]   # scaled to Zillow's level, last 12 months
    k = sum(zv[m] / (zr[m] * 12) / (cs[m] / rent[m]) for m in ov) / len(ov)
    pr = {m: k * cs[m] / rent[m] for m in cs if m in rent}
    first = min(pr)
    kf = pr[first] / (fhfa[first] / rent[first]) if first in fhfa else None
    hist_all = {m: kf * fhfa[m] / rent[m] for m in fhfa if m < first and m in rent} if kf else {}
    hist_all.update(pr)
    keys = sorted(hist_all)
    rows = []
    for t in sorted(pr):
        if t not in mort:
            continue
        hist = [hist_all[m] for m in keys if m <= t]
        p = pct_rank(hist, pr[t])
        c = carry(pr[t], mort[t])
        f = fitted(c, p)
        rows.append([t, round(pr[t], 2), round(mort[t], 2), round(c * 100, 2), round(p * 100, 1), round(f * 100, 2),
                     score(f), realised(t, 10, cs, rent, mort, pr[t]), realised(t, 5, cs, rent, mort, pr[t])])
    return rows, [hist_all[m] for m in keys]


def metro_ratio_history(hv, rv, reg_rent):
    """monthly price-to-rent since the home-value series starts. Before Zillow's rent series begins
    (2015) rent is carried back with the region's CPI rent index. hv, rv: [(ym, v)], reg_rent: dict."""
    if not hv or not rv:
        return []
    r = dict(rv)
    m0 = min(r)
    out = []
    for m, v in hv:
        if m in r:
            rent = r[m]
        elif m < m0 and m in reg_rent and m0 in reg_rent:
            rent = r[m0] * reg_rent[m] / reg_rent[m0]
        else:
            continue
        if rent:
            out.append((m, v / (rent * 12)))
    return out
