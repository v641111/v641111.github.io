"""FIRE city ranking: /calculator/fire-cities/ and /zh/calculator/fire-cities/.

    python scripts/gen_fire_cities.py

Inputs:
  content/fire_cities.json   hand-kept city facts with sources (rent, Numbeo
                             prices and indexes, PM2.5, transit, tax, notes)
  data/fire_cities_env.json  climate from ERA5 (scripts/fetch_fire_cities_env.py)
  data/globe_dots.json       land dots for the globe (Natural Earth 110m land)
  assets/fire-cities/        photos from Wikimedia Commons + credits.json

Every dimension is scored on a fixed scale (not relative to the other
cities), so adding a city never moves the others' scores.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
_argv, sys.argv = sys.argv, ["gen_fire_cities"]
import gen_tools as gt  # noqa: E402
import zx_ui  # noqa: E402
sys.argv = _argv
gh, g, esc, T = gt.gh, gt.g, gt.esc, gt.T

# key, zh, en, default weight, group colour
DIMS = [
    ("rent", "房租", "Rent", 25, "#00dc82"),
    ("food", "餐饮", "Food", 10, "#34d399"),
    ("transit", "交通", "Transport", 5, "#6ee7b7"),
    ("util", "水电网", "Utilities", 5, "#a7f3d0"),
    ("tax", "税负", "Tax", 5, "#d9f99d"),
    ("air", "空气", "Air", 10, "#60a5fa"),
    ("climate", "气候", "Climate", 15, "#93c5fd"),
    ("health", "医疗", "Health care", 15, "#a78bfa"),
    ("safety", "安全", "Safety", 10, "#f0a050"),
]
PROFILES = [
    ("base", "综合（默认）", "Balanced (default)", {d[0]: d[3] for d in DIMS}),
    ("cost", "省钱优先", "Cost first", dict(rent=35, food=15, transit=5, util=5, tax=10, air=5, climate=10, health=10, safety=5)),
    ("env", "环境优先", "Environment first", dict(rent=15, food=5, transit=5, util=5, tax=5, air=20, climate=25, health=10, safety=10)),
    ("care", "医疗安全优先", "Health & safety first", dict(rent=15, food=5, transit=5, util=5, tax=5, air=10, climate=10, health=25, safety=20)),
]


def h2(t, sub=""):
    s = f'<p class="tcap" style="margin:0 2px 10px">{sub}</p>' if sub else ""
    return f'<h2 style="font-size:21px;color:#f1f5f9;margin:38px 2px 6px">{t}</h2>{s}'


def lin(v, best, worst):
    """1 at `best` or better, 0 at `worst` or worse, straight line between."""
    f = (v - worst) / (best - worst)
    return max(0.0, min(1.0, f))


def score(c, env, fx):
    n, cl = c["numbeo"], env["climate"]
    r = c["rent"]
    rent_usd = r["amount"] / {"USD": 1, "CNY": fx["USDCNY"], "JPY": fx["USDJPY"]}[r["cur"]]
    food_idx = (n["groceries"] + n["restaurant"]) / 2
    if c["transit"]["kind"] == "metro":
        carfree = 1.0
    else:
        ts = c["transit"]["score"]
        carfree = 1.0 if ts >= 70 else 0.5 if ts >= 50 else 0.0
    util = n["util"] + n["net"]
    extremes = cl["hot_days"] + cl["frost_days"]
    f = {
        "rent": lin(rent_usd, 700, 3200),
        "food": lin(food_idx, 30, 95),
        "transit": 0.6 * carfree + 0.4 * lin(n["pass"], 18, 110),
        "util": lin(util, 60, 400),
        "tax": lin(c["tax"]["rate"], 0, 20),
        "air": lin(c["pm25"]["v"], 5, 35),
        "climate": (10 * lin(cl["comfy_days"], 200, 60) + 5 * lin(extremes, 0, 120)) / 15,
        "health": lin(n["hc"], 80, 50),
        "safety": lin(n["safety"], 85, 35),
    }
    raw = dict(rent_usd=round(rent_usd), food_idx=round(food_idx, 1), carfree=carfree, util=round(util),
               budget=round(rent_usd + 2 * n["single"]))
    return f, raw


def money(v, zh):
    return f"${v:,.0f}"


def wan(usd, zh):
    return T(zh, f"${usd / 1e4:,.0f} 万", f"${usd / 1e6:.2f}M")


def cny_of(zh, c, fx):
    """Chinese page, Chinese city: a dollar amount also gets its yuan value."""
    rate = fx["USDCNY"] if zh and c["rent"]["cur"] == "CNY" else None
    def usd(v, nd=0):
        s = f"${v:,.{nd}f}"
        return s + (f"（¥{v * rate:,.0f}）" if rate else "")
    return rate, usd


# the US cities' own house-price pages
METRO = {"los-angeles": "los-angeles-ca", "seattle": "seattle-wa", "portland": "portland-or", "houston": "houston-tx", "tampa": "tampa-fl", "jersey-city": "new-york-ny"}


def more(zh, c):
    """From a city to its house prices, and to what life there costs against home."""
    p, nm, r = ("/zh" if zh else ""), esc(c["zh"] if zh else c["en"]), c["region_en"]
    a = []
    if c["id"] in METRO:
        a.append(f'<a href="{p}/realestate/metros/{METRO[c["id"]]}/">' + (T(zh, "纽约都市区房价和租金", "New York metro house prices and rents") if c["id"] == "jersey-city" else T(zh, f"{nm}房价和租金", f"{nm} house prices and rents")) + " →</a>")
    here = "JPN" if r == "Japan" else "CHN" if r.endswith("China") else "USA"
    home = "CHN" if zh else "USA"
    if here == home:
        home = "USA" if zh else "GBR"
    a.append(f'<a href="{p}/calculator/cost-of-living.html?ca={home}&amp;cb={here}">' + T(zh, f"{dict(JPN='日本', CHN='中国', USA='美国')[here]}生活成本比较", f"Compare the cost of living in {dict(JPN='Japan', CHN='China', USA='the US')[here]}") + " →</a>")
    return '<p class="tcap fc-more">' + "".join(a) + "</p>"


def details(zh, c, env, raw, f, cred, src, fx):
    n, cl, r = c["numbeo"], env["climate"], c["rent"]
    rate, usd = cny_of(zh, c, fx)
    sym = {"USD": "$", "CNY": "¥", "JPY": "¥"}[r["cur"]]
    if r["basis"] == "zumper":
        rent_t = T(zh, f"两居室中位数 ${r['amount']:,}/月（Zumper，2026 年 12 月）", f"Two-bedroom median ${r['amount']:,}/month (Zumper, Dec 2026)")
    elif r["basis"] == "cric":
        rent_t = T(zh, f"{r['per_m2']} 元/㎡/月 × 90㎡ ≈ ¥{r['amount']:,}/月，约合 ${raw['rent_usd']:,}（中指研究院 2026 年 5 月）",
                   f"¥{r['per_m2']}/m²/month × 90 m² ≈ ¥{r['amount']:,}, about ${raw['rent_usd']:,} (CRIC, May 2026)")
    else:
        rent_t = T(zh, f"23 区 50–70㎡ 公寓平均 ¥{r['amount']:,}/月，约 ${raw['rent_usd']:,}（At Home 2026 年 10 月）",
                   f"23 wards, 50–70 m² flats ¥{r['amount']:,}/month, about ${raw['rent_usd']:,} (At Home, Oct 2026)")
    tr = c["transit"]
    tr_t = (T(zh, f"月票 ${n['pass']:.0f} · Walk Score 公交分 {tr['score']}", f"Pass ${n['pass']:.0f}/month · Walk Score transit {tr['score']}")
            + (T(zh, "（不用买车）", " (car-free)") if raw["carfree"] == 1 else T(zh, "（多数人要开车）", " (most people drive)") if raw["carfree"] == 0 else T(zh, "（部分区域可不开车）", " (car-free in parts)"))
            if tr["kind"] == "ws" else T(zh, f"月票约 {usd(n['pass'])} · {tr['zh']}", f"Pass about ${n['pass']:.0f}/month · {tr['en']}"))
    pm = c["pm25"]
    rows = [
        ("rent", rent_t),
        ("food", T(zh, f"便宜餐馆一顿 {usd(n['meal'], 2)} · 中档餐厅两人三道菜 {usd(n['meal2'])} · 食品杂货指数 {n['groceries']} / 餐馆指数 {n['restaurant']}（纽约 = 100）",
                   f"Inexpensive meal ${n['meal']:.2f} · three courses for two, mid-range ${n['meal2']:.0f} · groceries {n['groceries']} / restaurants {n['restaurant']} (New York = 100)")),
        ("transit", tr_t),
        ("util", T(zh, f"水电暖气 {usd(n['util'])} + 宽带 {usd(n['net'])} = {usd(raw['util'])}/月（85㎡）", f"Power, heat, water ${n['util']:.0f} + broadband ${n['net']:.0f} = ${raw['util']}/month (85 m²)")),
        ("tax", T(zh, f"约 {c['tax']['rate']:g}% · ", f"about {c['tax']['rate']:g}% · ") + esc(c["tax"]["zh" if zh else "en"])),
        ("air", T(zh, f"PM2.5 年均 {pm['v']:g} μg/m³（{pm['year']}，{src[pm['src']][0].split('（')[0].split(' (')[0]}）· 世卫指导值 5",
                  f"PM2.5 annual mean {pm['v']:g} μg/m³ ({pm['year']}) · WHO guideline 5")),
        ("climate", T(zh, f"年均 {cl['mean']}°C · 1 月最低 {cl['jan_low']}°C · 7 月最高 {cl['jul_high']}°C · 体感舒适 {cl['comfy_days']} 天/年 · 32°C 以上 {cl['hot_days']} 天 · 霜冻 {cl['frost_days']} 天 · 年降水 {cl['rain_mm']:,} 毫米",
                      f"Mean {cl['mean']}°C · Jan low {cl['jan_low']}°C · Jul high {cl['jul_high']}°C · {cl['comfy_days']} comfortable days a year · {cl['hot_days']} days over 32°C · {cl['frost_days']} frost days · {cl['rain_mm']:,} mm rain")),
        ("health", T(zh, f"Numbeo 医疗指数 {n['hc']:g}", f"Numbeo health care index {n['hc']:g}") + (" · " + esc(c["notes"]["hc" if zh else "hc_en"]) if c.get("notes", {}).get("hc") else "")),
        ("safety", T(zh, f"Numbeo 安全指数 {n['safety']:g}", f"Numbeo safety index {n['safety']:g}") + (" · " + esc(c["notes"]["safety" if zh else "safety_en"]) if c.get("notes", {}).get("safety") else "")),
    ]
    tb = "".join(f'<tr><td class="dn"><i style="background:{col}"></i>{z if zh else e}</td><td class="dv">{txt}</td>'
                 f'<td class="dp"><b data-d="{k}">{f[k] * w:.1f}</b><small>/<span data-w="{k}">{w}</span></small></td></tr>'
                 for (k, z, e, w, col) in DIMS for kk, txt in rows if kk == k)
    # monthly highs / lows mini chart
    hi, lo = cl["monthly_high"], cl["monthly_low"]
    W, H, top, bot = 300, 110, 40, -10
    y = lambda v: (top - v) / (top - bot) * (H - 20) + 6
    bars = "".join(f'<rect x="{i * 25 + 5}" y="{y(hi[i]):.1f}" width="15" height="{max(2, y(lo[i]) - y(hi[i])):.1f}" rx="3" fill="url(#tg-{c['id']})"/>'
                   f'<text x="{i * 25 + 12.5}" y="{H - 2}" text-anchor="middle">{i + 1}</text>' for i in range(12))
    zero = f'<line x1="0" x2="{W}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="#334155" stroke-dasharray="3 3"/>'
    chart = (f'<svg class="fc-temp" viewBox="0 0 {W} {H}"><defs><linearGradient id="tg-{c['id']}" x1="0" y1="0" x2="0" y2="1">'
             f'<stop offset="0" stop-color="#f0a050"/><stop offset=".55" stop-color="#00dc82"/><stop offset="1" stop-color="#60a5fa"/></linearGradient></defs>{zero}{bars}</svg>')
    budget = raw["budget"]
    cr = cred
    photo = (f'<figure class="fc-ph"><img src="/assets/fire-cities/{c["id"]}.jpg" alt="{esc(c["zh"] if zh else c["en"])}" loading="lazy" width="1280" height="800">'
             f'<figcaption><a href="{cr["page"]}" target="_blank" rel="noopener">{esc(cr["author"] or "Wikimedia Commons")}</a> · '
             f'<a href="{cr["license_url"] or cr["page"]}" target="_blank" rel="noopener">{esc(cr["license"])}</a></figcaption></figure>')
    return (f'<div class="fc-det">{photo}<div class="fc-dx"><p class="fc-take">{esc(c["take"]["zh" if zh else "en"])}</p>'
            f'<div class="fc-kp"><div><small>{T(zh, "两人每月预算", "Monthly budget for two")}</small><b>{money(budget, zh)}</b>{f'<em class="fc-cny">≈ ¥{budget * rate:,.0f}</em>' if rate else ''}'
            f'<span>{T(zh, "房租 + 2 × Numbeo 单人非房租开销", "rent + 2 × Numbeo single-person costs")}</span></div>'
            f'<div><small>{T(zh, "按 4% 法则需要本金", "Nest egg at 4%")}</small><b>{wan(budget * 12 * 25, zh)}</b>{f'<em class="fc-cny">≈ ¥{budget * 12 * 25 * rate / 1e4:,.0f} 万</em>' if rate else ''}'
            f'<span>{T(zh, "年开销 × 25，未含医疗保险", "yearly spend × 25, before health insurance")}</span></div>'
            f'<div><small>{T(zh, "月均最高/最低气温（°C）", "Monthly high / low (°C)")}</small>{chart}</div></div>'
            f'<div class="ut fc-tb"><table><tbody>{tb}</tbody></table></div>{more(zh, c)}</div></div>')


CSS = r"""
.old .fc-more{display:flex;flex-wrap:wrap;gap:4px 24px;margin:14px 0 0}.old .fc-tb td.dn{color:var(--mid)}
.fc-hero{position:relative;margin:4px 0 22px;border:1px solid #161d2a;border-radius:18px;overflow:hidden;
 background:radial-gradient(70% 90% at 50% 45%,rgba(0,220,130,.07),transparent 70%),radial-gradient(120% 120% at 100% 0,rgba(96,165,250,.08),transparent 60%),#05070b}
.fc-hero canvas{display:block;width:100%;height:470px;cursor:grab;touch-action:pan-y}
.fc-hero canvas:active{cursor:grabbing}
.fc-chip{position:absolute;left:18px;top:16px;background:rgba(11,15,22,.82);backdrop-filter:blur(6px);border:1px solid #1c2433;border-radius:14px;padding:10px 14px;min-width:190px;transition:opacity .3s}
.fc-chip small{display:block;color:#64748b;font-size:11.5px}.fc-chip b{display:block;color:#f1f5f9;font-size:17px;margin:2px 0}
.fc-chip span{font-family:'Space Mono',monospace;font-size:22px;font-weight:700}
.fc-hint{position:absolute;right:16px;bottom:12px;color:#475569;font-size:12px}
.fc-prof{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 14px}
.fc-prof button{font:inherit;font-size:13px;color:#94a3b8;background:#0b0f16;border:1px solid #1c2433;border-radius:999px;padding:7px 14px;cursor:pointer}
.fc-prof button.on{color:#04110a;background:#00dc82;border-color:#00dc82;font-weight:600}
.fc-legend{display:flex;flex-wrap:wrap;gap:12px;margin:0 0 12px;color:#94a3b8;font-size:12px}.fc-legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.fc-list{display:flex;flex-direction:column;gap:10px}
.fc-row{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;transition:border-color .25s,box-shadow .25s;scroll-margin-top:90px}
.fc-row.hot{border-color:#00dc82;box-shadow:0 0 0 1px rgba(0,220,130,.25),0 8px 30px rgba(0,220,130,.08)}
.fc-sum{display:grid;grid-template-columns:44px 96px 1fr 210px 64px;gap:14px;align-items:center;padding:12px 16px;cursor:pointer}
.fc-rk{font-family:'Space Mono',monospace;font-size:22px;font-weight:700;color:#475569;text-align:center}
.fc-row:nth-child(1) .fc-rk{color:#facc15}.fc-row:nth-child(2) .fc-rk{color:#cbd5e1}.fc-row:nth-child(3) .fc-rk{color:#f0a050}
.fc-th{width:96px;height:64px;border-radius:10px;object-fit:cover;display:block}
.fc-nm b{display:block;color:#f1f5f9;font-size:16.5px}.fc-nm small{color:#64748b;font-size:12.5px}
.fc-nm em{font-style:normal;display:block;color:#94a3b8;font-size:12.5px;margin-top:3px}
.fc-bar{display:flex;height:10px;border-radius:6px;overflow:hidden;background:#111827}.fc-bar i{display:block;height:100%;transition:width .5s}
.fc-sc{font-family:'Space Mono',monospace;font-size:24px;font-weight:700;text-align:right}
.fc-sc small{display:block;font-size:11px;color:#475569;font-weight:400}
.fc-det{display:none;grid-template-columns:1.05fr 1fr;gap:18px;padding:0 16px 16px}
.fc-row.open .fc-det{display:grid}
.fc-ph{margin:0}.fc-ph img{width:100%;height:auto;aspect-ratio:16/10;object-fit:cover;border-radius:12px;display:block}
.fc-ph figcaption{color:#475569;font-size:11px;margin-top:5px}.fc-ph figcaption a{color:#64748b}
.fc-take{color:#cbd5e1;font-size:14px;line-height:1.8;margin:0 0 12px}
.fc-kp{display:grid;grid-template-columns:1fr 1fr 1.3fr;gap:10px;margin-bottom:12px}
.fc-kp>div{background:#070a10;border:1px solid #161d2a;border-radius:12px;padding:10px 12px}
.fc-kp small{display:block;color:#64748b;font-size:11.5px}.fc-kp b{display:block;font-family:'Space Mono',monospace;color:#00dc82;font-size:19px;margin:3px 0}
.fc-kp em.fc-cny{display:block;font-style:normal;font-family:'Space Mono',monospace;color:#94a3b8;font-size:12.5px;margin:-2px 0 3px}
.fc-kp span{color:#475569;font-size:11px;line-height:1.5;display:block}
.fc-temp{width:100%;height:64px;margin-top:4px}.fc-temp text{fill:#475569;font-size:9px}
.fc-tb td{font-family:inherit!important;font-size:12.5px;vertical-align:top}
.fc-tb td.dn{white-space:nowrap;color:#e2e8f0;text-align:left}.fc-tb td.dn i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:6px}
.fc-tb td.dv{color:#94a3b8;text-align:left;white-space:normal;line-height:1.65}
.fc-tb td.dp{white-space:nowrap;text-align:right}.fc-tb td.dp b{font-family:'Space Mono',monospace;color:#f1f5f9}.fc-tb td.dp small{color:#475569}
.mm-note{background:#0b0f16;border:1px solid #161d2a;border-radius:14px;padding:16px 18px;margin:6px 0 16px;font-size:13.5px;line-height:1.8;color:#94a3b8}
.mm-note b{color:#e2e8f0}.mm-src{font-size:12px;line-height:1.9;color:#64748b;margin:8px 2px 0;padding-left:18px}.mm-src a{color:#94a3b8}.mm-src a:hover{color:#00dc82}
.fc-meth td{font-family:inherit!important;font-size:13px;text-align:left!important;white-space:normal!important;color:#94a3b8}
.fc-meth td:first-child{color:#e2e8f0;white-space:nowrap!important}
@media(max-width:860px){.fc-hero canvas{height:330px}.fc-sum{grid-template-columns:30px 64px 1fr 54px;gap:10px;padding:10px 12px}
 .fc-th{width:64px;height:46px}.fc-barw{grid-column:2/-1;grid-row:2}.fc-sc{grid-column:4;grid-row:1;font-size:20px}.fc-det{grid-template-columns:1fr}.fc-kp{grid-template-columns:1fr 1fr}.fc-kp>div:last-child{grid-column:1/-1}
 .fc-chip{left:10px;top:10px;min-width:0;padding:8px 11px}.fc-chip span{font-size:18px}.fc-rk{font-size:18px}}
"""

JS = r"""
(function(){var F=window.FC,Z=F.zh,$=function(i){return document.getElementById(i)};
var list=$('fc-list'),rows={};F.c.forEach(function(c){rows[c.id]=$('c-'+c.id)});
var W=F.w0;function ga(n,o){try{window.gtag&&gtag('event',n,o)}catch(e){}}function tot(c){var s=0;F.d.forEach(function(d){s+=c.f[d[0]]*W[d[0]]});return s}
function col(s){return s>=60?'#a684e6':s>=45?'#7cd6f0':'#f2b56b'}
function rank(){var o=F.c.slice().sort(function(a,b){return tot(b)-tot(a)});
 o.forEach(function(c,i){var r=rows[c.id],s=tot(c);c.rank=i+1;c.s=s;list.appendChild(r);r.querySelector('.fc-rk').textContent=i+1;
  var sc=r.querySelector('.fc-sc b');sc.textContent=s.toFixed(1);sc.style.color=col(s);
  F.d.forEach(function(d){var k=d[0],seg=r.querySelector('.fc-bar i[data-k="'+k+'"]');if(seg)seg.style.width=(c.f[k]*W[k])+'%';
   var b=r.querySelector('b[data-d="'+k+'"]');if(b)b.textContent=(c.f[k]*W[k]).toFixed(1);var w=r.querySelector('span[data-w="'+k+'"]');if(w)w.textContent=W[k]})})}
document.querySelectorAll('.fc-prof button').forEach(function(b){b.addEventListener('click',function(){
 document.querySelectorAll('.fc-prof button').forEach(function(x){x.classList.toggle('on',x===b)});W=F.p[b.dataset.p];rank();ga('fire_weights',{profile:b.dataset.p})})});
function open(id,scroll,via){var r=rows[id];if(!r)return;if(!r.classList.contains('open'))ga('fire_city_open',{city:id,via:via||'list'});r.classList.add('open');if(scroll)r.scrollIntoView({behavior:'smooth',block:'start'})}
F.c.forEach(function(c){rows[c.id].querySelector('.fc-sum').addEventListener('click',function(){var r=rows[c.id];if(r.classList.contains('open')){r.classList.remove('open')}else{open(c.id,false,'list');spinTo(c)}})});
rank();
/* ---------------- globe ---------------- */
var cv=$('fc-globe');if(!cv||!cv.getContext)return;var ctx=cv.getContext('2d'),dots=F.g,D2R=Math.PI/180;
var lon0=-100,lat0=22,auto=true,vel=0.09,drag=null,target=null,resume=0,hot=null,run=true,Wd,Hd,R,cx,cy,dpr;
function size(){dpr=Math.min(2,window.devicePixelRatio||1);Wd=cv.clientWidth;Hd=cv.clientHeight;cv.width=Wd*dpr;cv.height=Hd*dpr;ctx.setTransform(dpr,0,0,dpr,0,0);
 R=Math.min(Wd*0.46,Hd*0.43);cx=Wd/2;cy=Hd/2+4}
size();window.addEventListener('resize',size);
function proj(lo,la){var l=(lo-lon0)*D2R,p=la*D2R,p0=lat0*D2R,cp=Math.cos(p),cl=Math.cos(l);
 var k=Math.sin(p0)*Math.sin(p)+Math.cos(p0)*cp*cl;return[cx+R*cp*Math.sin(l),cy-R*(Math.cos(p0)*Math.sin(p)-Math.sin(p0)*cp*cl),k]}
var chip=$('fc-chip'),cn=chip.querySelector('b'),cs=chip.querySelector('span'),cr=chip.querySelector('small');
function setHot(c){if(hot===c)return;if(hot&&rows[hot.id])rows[hot.id].classList.remove('hot');hot=c;
 if(c){rows[c.id].classList.add('hot');cr.textContent=(Z?'第 ':'#')+c.rank+(Z?' 名 · ':' · ')+c.rg;cn.textContent=c.n;cs.textContent=c.s.toFixed(1);cs.style.color=col(c.s);chip.style.opacity=1}}
function frame(t){if(!run){requestAnimationFrame(frame);return}
 if(target){var dl=((target[0]-lon0+540)%360)-180,dt=target[1]-lat0;lon0+=dl*0.08;lat0+=dt*0.08;if(Math.abs(dl)<0.2&&Math.abs(dt)<0.2)target=null}
 else if(auto&&!drag)lon0+=vel;else if(!drag&&t>resume)auto=true;
 lon0=((lon0+540)%360)-180;
 ctx.clearRect(0,0,Wd,Hd);
 var hl=ctx.createRadialGradient(cx,cy,R*0.98,cx,cy,R*1.16);hl.addColorStop(0,'rgba(166,132,230,0.30)');hl.addColorStop(0.35,'rgba(0,220,130,0.07)');hl.addColorStop(1,'rgba(0,220,130,0)');
 ctx.beginPath();ctx.arc(cx,cy,R*1.16,0,7);ctx.fillStyle=hl;ctx.fill();
 var gr=ctx.createRadialGradient(cx-R*0.38,cy-R*0.42,R*0.05,cx,cy,R);gr.addColorStop(0,'#2a2d63');gr.addColorStop(0.55,'#171938');gr.addColorStop(1,'#0e1026');
 ctx.beginPath();ctx.arc(cx,cy,R,0,7);ctx.fillStyle=gr;ctx.fill();ctx.lineWidth=1;ctx.strokeStyle='rgba(166,132,230,0.35)';ctx.stroke();
 ctx.strokeStyle='rgba(96,165,250,0.08)';ctx.lineWidth=1;
 for(var la=-60;la<=60;la+=30){ctx.beginPath();var st=false;for(var lo=-180;lo<=180;lo+=4){var q=proj(lo,la);if(q[2]>0){st?ctx.lineTo(q[0],q[1]):ctx.moveTo(q[0],q[1]);st=true}else st=false}ctx.stroke()}
 for(var lo2=-180;lo2<180;lo2+=30){ctx.beginPath();var st2=false;for(var la2=-80;la2<=80;la2+=4){var q2=proj(lo2,la2);if(q2[2]>0){st2?ctx.lineTo(q2[0],q2[1]):ctx.moveTo(q2[0],q2[1]);st2=true}else st2=false}ctx.stroke()}
 var s=Math.max(1.1,R/190);
 for(var i=0;i<dots.length;i+=2){var p=proj(dots[i],dots[i+1]);if(p[2]<=0)continue;ctx.fillStyle='rgba(166,150,235,'+(0.10+0.6*p[2]).toFixed(2)+')';ctx.fillRect(p[0]-s/2,p[1]-s/2,s,s)}
 var best=null,bk=0.55,pul=(Math.sin(t/380)+1)/2;
 F.c.forEach(function(c){var p=proj(c.lon,c.lat);c.px=p;if(p[2]<=0.02)return;if(p[2]>bk){bk=p[2];best=c}});
 F.c.slice().sort(function(a,b){return a.px[2]-b.px[2]}).forEach(function(c){var p=c.px;if(p[2]<=0.02)return;var a=Math.min(1,p[2]*1.6),on=c===best,cc=col(c.s);
  ctx.globalAlpha=a;ctx.beginPath();ctx.arc(p[0],p[1],(on?9:6)+pul*(on?9:4),0,7);ctx.fillStyle=cc+'22';ctx.fill();
  ctx.beginPath();ctx.arc(p[0],p[1],on?6:4,0,7);ctx.fillStyle=cc;ctx.fill();ctx.lineWidth=1.5;ctx.strokeStyle='#05070b';ctx.stroke();
  ctx.globalAlpha=1});
 var boxes=[],vis=F.c.filter(function(c){return c.px[2]>0.02}).sort(function(a,b){return (b===best)-(a===best)||a.rank-b.rank});
 vis.forEach(function(c){var p=c.px,on=c===best,t=c.rank+' '+c.n;
  ctx.font=(on?'600 13px ':'12px ')+'system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif';var w=ctx.measureText(t).width,hh=15;
  var opts=[[p[0]+10,p[1]-6],[p[0]+10,p[1]+16],[p[0]-10-w,p[1]-6],[p[0]-10-w,p[1]+16]],ok=null;
  for(var j=0;j<opts.length&&!ok;j++){var o=opts[j],bx=[o[0]-2,o[1]-hh+3,w+4,hh];
   if(!boxes.some(function(b){return bx[0]<b[0]+b[2]&&b[0]<bx[0]+bx[2]&&bx[1]<b[1]+b[3]&&b[1]<bx[1]+bx[3]}))ok=[o,bx]}
  if(!ok)return;boxes.push(ok[1]);ctx.globalAlpha=Math.min(1,p[2]*1.6);
  if(on){ctx.fillStyle='rgba(5,7,11,0.7)';ctx.fillRect(ok[1][0]-3,ok[1][1]-1,ok[1][2]+6,ok[1][3]+2)}
  ctx.fillStyle=on?'#f1f5f9':'#94a3b8';ctx.fillText(t,ok[0][0],ok[0][1]);ctx.globalAlpha=1});
 setHot(best);requestAnimationFrame(frame)}
requestAnimationFrame(frame);
function spinTo(c){target=[c.lon,Math.max(-30,Math.min(50,c.lat))];auto=false;resume=performance.now()+6000}
window.__fcSpin=spinTo;
var down=null;
cv.addEventListener('pointerdown',function(e){down={x:e.clientX,y:e.clientY,l:lon0,a:lat0,m:false};drag=true;target=null;auto=false;cv.setPointerCapture(e.pointerId)});
cv.addEventListener('pointermove',function(e){if(!down)return;var dx=e.clientX-down.x,dy=e.clientY-down.y;if(Math.abs(dx)+Math.abs(dy)>4)down.m=true;
 if(e.pointerType==='touch'&&Math.abs(dy)>Math.abs(dx)*1.5&&!down.m2)return;down.m2=true;
 lon0=down.l-dx*0.35;lat0=Math.max(-60,Math.min(70,down.a+dy*0.3))});
var dragged=0;function up(e){if(!down)return;var m=down.m;if(m&&!dragged){dragged=1;ga('fire_globe_drag',{})}down=null;drag=false;resume=performance.now()+3000;
 if(!m){var r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top,hit=null,bd=400;
  F.c.forEach(function(c){var p=c.px;if(!p||p[2]<=0.02)return;var d=(p[0]-x)*(p[0]-x)+(p[1]-y)*(p[1]-y);if(d<bd){bd=d;hit=c}});
  if(hit){spinTo(hit);open(hit.id,true,'globe')}}}
cv.addEventListener('pointerup',up);cv.addEventListener('pointercancel',function(){down=null;drag=false});
chip.addEventListener('click',function(){if(hot)open(hot.id,true,'chip')});
if('IntersectionObserver'in window)new IntersectionObserver(function(e){run=e[0].isIntersecting}).observe(cv);
var h=location.hash.replace('#c-','');if(rows[h]){open(h,false,'link');var c0=F.c.filter(function(c){return c.id===h})[0];if(c0)spinTo(c0)}
})();
"""


def page(lang, C, E, dots, cred):
    zh = lang == "zh"
    p = "/zh" if zh else ""
    path = f"{p}/calculator/fire-cities/"
    fx, src = C["fx"], C["sources"]
    title = T(zh, "FIRE 城市榜", "FIRE city ranking")
    lede = T(zh, "提前退休去哪儿住？把房租、吃饭、交通、水电、税、空气、气候、医疗、治安九个维度换成同一把尺子打分，满分 100。转动地球找城市，点开看每一项的真实数字。",
             "Where to live once you stop working? Rent, food, transport, utilities, tax, air, climate, health care and safety, each scored on one fixed scale out of 100. Spin the globe to find a city and open it for the real numbers behind every score.")
    ml = T(zh, f"<b>{len(C['cities'])} 个城市</b> · 房租 Zumper / 中指 / At Home · 物价与医疗、治安 Numbeo · 空气 EPA 与各地公报 · 气候 ERA5 2016–2025 · 汇率 {fx['date']}",
           f"<b>{len(C['cities'])} cities</b> · rent Zumper / CRIC / At Home · prices, health care, safety Numbeo · air EPA and local bulletins · climate ERA5 2016–2025 · FX {fx['date']}")
    rows, js_c = [], []
    for c in C["cities"]:
        env = E["cities"][c["id"]]
        f, raw = score(c, env, fx)
        js_c.append(dict(id=c["id"], n=c["zh"] if zh else c["en"], rg=c["region_zh"] if zh else c["region_en"], lat=c["lat"], lon=c["lon"],
                         f={k: round(v, 4) for k, v in f.items()}))
        rows.append((sum(f[k] * w for k, _, _, w, _ in DIMS), c, env, f, raw))
    rows.sort(key=lambda r: -r[0])
    h = gt.shell(lang, f"{title} | ZX Capital", lede, path)
    h = h.replace("</head>", f"<style>{CSS}</style></head>")
    h += '<div class="fct">' + gt.header(zh, p, title, lede, ml)
    h += (f'<div class="fc-hero"><canvas id="fc-globe" aria-label="{T(zh, "可旋转的地球，标出各城市", "Rotating globe with the cities marked")}"></canvas>'
          f'<div class="fc-chip" id="fc-chip" style="opacity:0;cursor:pointer"><small></small><b></b><span></span></div>'
          f'<div class="fc-hint">{T(zh, "拖动旋转 · 点城市看详情", "Drag to spin · tap a city for details")}</div></div></div>' + gt.tnav("fire-cities/", zh, p))
    h += '<div class="fc-prof">' + "".join(f'<button data-p="{k}" class="{"on" if k == "base" else ""}">{z if zh else e}</button>' for k, z, e, _ in PROFILES) + "</div>"
    h += '<div class="fc-legend">' + "".join(f'<span><i style="background:{col}"></i>{z if zh else e}</span>' for _, z, e, _, col in DIMS) + "</div>"
    h += '<div class="fc-list" id="fc-list">'
    for i, (s, c, env, f, raw) in enumerate(rows):
        nm = c["zh"] if zh else c["en"]
        rent_s = f"${raw['rent_usd']:,}" + (f"（¥{c['rent']['amount']:,}）" if cny_of(zh, c, fx)[0] else "")
        sub = T(zh, f"两居 {rent_s}/月 · PM2.5 {c['pm25']['v']:g} · 舒适 {env['climate']['comfy_days']} 天",
                f"2-bed ${raw['rent_usd']:,}/mo · PM2.5 {c['pm25']['v']:g} · {env['climate']['comfy_days']} comfy days")
        bar = "".join(f'<i data-k="{k}" style="width:{f[k] * w:.2f}%;background:{col}" title="{z if zh else e} {f[k] * w:.1f}/{w}"></i>' for k, z, e, w, col in DIMS)
        h += (f'<div class="fc-row" id="c-{c["id"]}"><div class="fc-sum"><div class="fc-rk">{i + 1}</div>'
              f'<img class="fc-th" src="/assets/fire-cities/{c["id"]}-s.jpg" alt="" width="360" height="240" loading="lazy">'
              f'<div class="fc-nm"><b>{esc(nm)}</b><small>{esc(c["region_zh"] if zh else c["region_en"])}</small><em>{sub}</em></div>'
              f'<div class="fc-barw"><div class="fc-bar">{bar}</div></div><div class="fc-sc"><b>{s:.1f}</b><small>/100</small></div></div>'
              + details(zh, c, env, raw, f, cred[c["id"]], src, fx) + "</div>")
    h += "</div>"
    # method
    rules = [
        ("rent", T(zh, "两居室月租折美元：≤700 满分，≥3,200 零分", "Two-bedroom rent in USD: full marks at ≤$700, zero at ≥$3,200")),
        ("food", T(zh, "Numbeo 食品杂货指数与餐馆指数的平均（纽约 = 100）：≤30 满分，≥95 零分", "Average of Numbeo's groceries and restaurant indexes (New York = 100): full at ≤30, zero at ≥95")),
        ("transit", T(zh, "60% 看能否不买车（Walk Score 公交分 ≥70 或有大规模地铁网为是，50–69 算一半），40% 看月票价格（≤$18 满分，≥$110 零分）",
                      "60% whether you can live without a car (Walk Score transit ≥70 or a large metro network; 50–69 counts half), 40% the monthly pass ($18 full, $110 zero)")),
        ("util", T(zh, "85㎡ 公寓水电暖气 + 宽带：≤$60 满分，≥$400 零分", "Utilities for 85 m² plus broadband: full at ≤$60, zero at ≥$400")),
        ("tax", T(zh, "一对夫妻靠 6 万美元投资收入（长期资本利得与股息）生活时，联邦以外要交的税占比：0% 满分，≥20% 零分",
                  "Tax beyond the US federal level on $60k a year of investment income (long-term gains and dividends) for a couple: 0% full, ≥20% zero")),
        ("air", T(zh, "PM2.5 年均浓度：≤5 μg/m³（世卫指导值）满分，≥35 零分", "Annual PM2.5: full at ≤5 μg/m³ (WHO guideline), zero at ≥35")),
        ("climate", T(zh, "三分之二看体感舒适天数（体感最高温 18–30°C 且日雨量 <5 毫米；≥200 天满分，≤60 天零分），三分之一看极端天数（32°C 以上 + 霜冻；0 天满分，≥120 天零分）",
                      "Two thirds comfortable days (feels-like high 18–30°C and under 5 mm of rain; 200+ full, 60 or fewer zero), one third extreme days (over 32°C plus frost; 0 full, 120+ zero)")),
        ("health", T(zh, "Numbeo 医疗指数：≥80 满分，≤50 零分", "Numbeo health care index: full at ≥80, zero at ≤50")),
        ("safety", T(zh, "Numbeo 安全指数：≥85 满分，≤35 零分", "Numbeo safety index: full at ≥85, zero at ≤35")),
    ]
    h += h2(T(zh, "怎么打分", "How the score works"),
                  T(zh, "每一项都用固定标尺打分，不和其他城市比较，所以以后加城市不会改变已有城市的分数。上面的按钮只改各项权重，不改原始数据。",
                    "Each item is scored on a fixed scale rather than against the other cities, so adding cities later never moves the existing scores. The buttons above change only the weights, not the data."))
    h += ('<div class="ut fc-meth"><table><thead><tr><th>' + T(zh, "维度", "Item") + "</th><th>" + T(zh, "默认权重", "Weight") + "</th><th>" + T(zh, "标尺", "Scale")
          + "</th></tr></thead><tbody>" + "".join(f"<tr><td>{z if zh else e}</td><td>{w}</td><td>{dict(rules)[k]}</td></tr>" for k, z, e, w, _ in DIMS) + "</tbody></table></div>")
    h += ('<div class="mm-note" style="margin-top:12px">' + T(zh,
          "<b>没算进去的：</b>签证与居留资格（对多数读者这是第一道门槛）、医疗保险（美国 ACA 保费随收入变化很大，退休前几年可能每月上千美元）、买房、子女教育、语言和离亲友的距离。房租口径各国不同：美国是 Zumper 两居室挂牌中位数，中国按中指研究院每平米均价 × 90㎡ 估算，东京是 23 区 50–70㎡ 公寓（2LDK 的常见面积）挂牌均价。汇率按 1 美元 = 6.676 元人民币 = 161.56 日元。",
          "<b>Left out:</b> visas and residence rights (for most readers the first gate), health insurance (US ACA premiums swing with income and can top $1,000 a month before Medicare), buying a home, schooling, language and distance from family. Rent bases differ by country: Zumper two-bedroom listing medians in the US, CRIC's per-m² average × 90 m² in China, and Tokyo's 23-ward average for 50–70 m² flats (the usual 2LDK size). FX: $1 = ¥6.676 = ¥161.56.") + "</div>")
    h += h2(T(zh, "数据来源", "Sources"))
    h += '<ul class="mm-src">' + "".join(f'<li><a href="{u}" target="_blank" rel="noopener">{esc(t)}</a></li>' for t, u in src.values()) + "</ul>"
    data = dict(zh=zh, c=js_c, d=[[k, w] for k, _, _, w, _ in DIMS], w0={k: w for k, _, _, w, _ in DIMS},
                p={k: wts for k, _, _, wts in PROFILES}, g=[x for pt in dots for x in pt])
    h += gt.disc(zh) + "</div>"
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": title, "description": lede,
          "url": "https://zxcapitalgroup.com" + path, "author": {"@type": "Organization", "name": "ZX Capital"}}
    out = gh.close(h, lang, ld)
    out = out.replace("</body>", "<script>window.FC=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + f";</script><script>{JS}</script></body>")
    g.page(path.lstrip("/") + "index.html", zx_ui.reskin(out, lang, path, path.replace("/zh/", "/"), css=("tools.css",), js=("tools.js", "pshare.js")))
    return path


def main():
    g.OUT = ROOT
    C = json.load(open(os.path.join(ROOT, "content", "fire_cities.json"), encoding="utf-8"))
    E = json.load(open(os.path.join(ROOT, "data", "fire_cities_env.json"), encoding="utf-8"))
    dots = json.load(open(os.path.join(ROOT, "data", "globe_dots.json"), encoding="utf-8"))
    cred = json.load(open(os.path.join(ROOT, "assets", "fire-cities", "credits.json"), encoding="utf-8"))
    print("wrote", *[page(lang, C, E, dots, cred) for lang in ("zh", "en")])


if __name__ == "__main__":
    main()
