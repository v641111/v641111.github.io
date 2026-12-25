"""The 今日行情 / Markets today board on the home page.

Ten tiles: the three US indexes, bitcoin, gold, four A-share indexes and the
Hang Seng. The page is built a few times a day, so the numbers baked in here
are only a fallback; the browser refreshes everything while the page is open:

  * Tencent quotes (qt.gtimg.cn, GBK text, CORS *) for the eight indexes,
    every 30 seconds, and Tencent minute bars (web.ifzq.gtimg.cn) for each
    index's intraday line, every minute
  * Coinbase Exchange (stats + 15-minute candles) for bitcoin and for PAXG,
    a token backed by one troy ounce of gold, which gives gold's 24-hour move
    and line; the gold price itself is spot from gold-api.com
Each index shows whether its market is trading now, from the session hours
in its own time zone (holidays show as closed because the quote date is old).
"""
import json
import urllib.request

UA = {"User-Agent": "static-site-build/1.0 (python-urllib)"}

# key, tencent quote code, minute code, market, zh name, en name, link (no lang prefix)
IDX = [
    ("spx", "usINX", "us.INX", "us", "标普 500", "S&P 500", "/valuation/"),
    ("ndx", "usIXIC", "us.IXIC", "us", "纳斯达克", "Nasdaq", "/valuation/"),
    ("dji", "usDJI", "us.DJI", "us", "道琼斯", "Dow Jones", "/valuation/"),
    ("sh", "sh000001", "sh000001", "cn", "上证指数", "Shanghai Composite", "/a-share/"),
    ("sz", "sz399001", "sz399001", "cn", "深证成指", "Shenzhen Component", "/a-share/"),
    ("cy", "sz399006", "sz399006", "cn", "创业板指", "ChiNext", "/a-share/"),
    ("hs300", "sh000300", "sh000300", "cn", "沪深 300", "CSI 300", "/a-share/"),
    ("hsi", "hkHSI", "hkHSI", "hk", "恒生指数", "Hang Seng", "/hk/"),
]
ORDER = ["spx", "ndx", "dji", "btc", "gold", "sh", "sz", "cy", "hs300", "hsi"]
MKT = {"us": ("美股", "US"), "cn": ("A股", "China"), "hk": ("港股", "HK"),
       "btc": ("加密", "Crypto"), "gold": ("商品", "Commodity")}
TZL = {"us": ("美东", "ET"), "cn": ("北京", "Beijing"), "hk": ("香港", "HK")}


def _get(url, timeout=12):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def snapshot():
    """Last values at build time; any part that fails is simply left out."""
    out = {}
    try:
        s = _get("https://qt.gtimg.cn/q=" + ",".join(x[1] for x in IDX)).decode("gbk", "replace")
        for key, code, _m, mk, *_ in IDX:
            i = s.find(f"v_{code}=\"")
            if i < 0:
                continue
            j = i + len(code) + 4  # past v_<code>="
            f = s[j:s.index('"', j)].split("~")
            d = "".join(ch for ch in f[30] if ch.isdigit())
            out[key] = dict(p=float(f[3]), chg=float(f[31]), pct=float(f[32]),
                            tm=f"{d[4:6]}-{d[6:8]} {d[8:10]}:{d[10:12]}", mk=mk)
    except Exception as e:  # noqa: BLE001
        print(f"  market board: index snapshot failed ({str(e)[:60]})")
    for key, prod in (("btc", "BTC-USD"), ("gold", "PAXG-USD")):
        try:
            st = json.loads(_get(f"https://api.exchange.coinbase.com/products/{prod}/stats"))
            last, op = float(st["last"]), float(st["open"])
            p = last
            if key == "gold":
                try:
                    p = float(json.loads(_get("https://api.gold-api.com/price/XAU"))["price"])
                except Exception:  # noqa: BLE001
                    pass
            pct = (last / op - 1) * 100
            out[key] = dict(p=p, chg=p - p / (1 + pct / 100), pct=pct, tm="", mk=key)
        except Exception as e:  # noqa: BLE001
            print(f"  market board: {key} snapshot failed ({str(e)[:60]})")
    return out


CSS = """
.mb{margin:-8px 0 56px}
.mb-h{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;margin-bottom:16px;flex-wrap:wrap}
.mb-h h2{font-size:26px;letter-spacing:-.02em;color:#f1f5f9}
.mb-h p{font-size:13px;color:#64748b;margin-top:6px;max-width:720px;line-height:1.7}
.mb-h .rf{font:12px 'Space Mono',monospace;color:#64748b;white-space:nowrap}
.mb-g{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px}
.mbt{--c:#94a3b8;display:flex;flex-direction:column;min-width:0;padding:14px 16px 12px;border:1px solid #161d2a;border-radius:14px;
 background:linear-gradient(180deg,#0e131b,#0b0f16);color:inherit;transition:border-color .15s}
.mbt:hover{border-color:#2a3446}
.mbt.up{--c:var(--mb-up)}.mbt.dn{--c:var(--mb-dn)}
.mbt-h{display:flex;justify-content:space-between;align-items:center;font-size:10.5px;color:#64748b;letter-spacing:.06em}
.mbt-h .st{display:inline-flex;align-items:center;gap:5px}
.mbt-h .st::before{content:"";width:6px;height:6px;border-radius:50%;background:#334155}
.mbt-h .st.on{color:#94a3b8}.mbt-h .st.on::before{background:#00dc82;box-shadow:0 0 0 3px rgba(0,220,130,.15)}
.mbt .nm{font-size:13.5px;color:#cbd5e1;font-weight:600;margin-top:8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mbt .v{font:700 21px/1.2 'Space Mono',monospace;color:#f1f5f9;letter-spacing:-.03em;margin-top:4px;white-space:nowrap}
.mbt .c{font:12.5px 'Space Mono',monospace;color:var(--c);margin-top:2px;white-space:nowrap}
.mbt svg{display:block;width:100%;height:42px;margin-top:10px;overflow:visible}
.mbt svg .ln{fill:none;stroke:var(--c);stroke-width:1.6;stroke-linejoin:round;vector-effect:non-scaling-stroke}
.mbt svg .ar{fill:var(--c);opacity:.08}
.mbt svg .bs{stroke:#334155;stroke-width:1;stroke-dasharray:3 3;vector-effect:non-scaling-stroke}
.mbt svg .cx{stroke:#64748b;stroke-width:1;vector-effect:non-scaling-stroke}
.mbt .tm{font:11px 'Space Mono',monospace;color:#4b5567;margin-top:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
@media(max-width:980px){.mb-g{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:620px){.mb-g{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.mbt{padding:12px}.mbt .v{font-size:18px}
 .mbt .c{font-size:11.5px}.mb-h h2{font-size:22px}}
"""

JS = r"""
(function(){
var B=document.getElementById('mb');if(!B)return;
var zh=document.documentElement.lang==='zh';
var IDX=%IDX%;
var MIN={us:'UsMinute',cn:'minute',hk:'hkMinute'};
var SES={cn:[[570,690],[780,900]],hk:[[570,720],[780,960]],us:[[570,960]]};
var TZ={cn:'Asia/Shanghai',hk:'Asia/Hong_Kong',us:'America/New_York'};
var TZL=zh?{cn:'北京',hk:'香港',us:'美东'}:{cn:'Beijing',hk:'HK',us:'ET'};
var pc={},line={};
function T(k){return B.querySelector('[data-k="'+k+'"]')}
function nowIn(tz){var p={};new Intl.DateTimeFormat('en-US',{timeZone:tz,hourCycle:'h23',year:'numeric',month:'2-digit',
 day:'2-digit',hour:'2-digit',minute:'2-digit',weekday:'short'}).formatToParts(new Date()).forEach(function(x){p[x.type]=x.value});
 return {d:p.year+p.month+p.day,m:(+p.hour)*60+(+p.minute),wd:p.weekday}}
function pos(mk,m){var s=SES[mk],tot=0,acc=0,i,r;s.forEach(function(r){tot+=r[1]-r[0]});
 for(i=0;i<s.length;i++){r=s[i];if(m<=r[0])return acc/tot;if(m<=r[1])return (acc+m-r[0])/tot;acc+=r[1]-r[0]}return 1}
function isOpen(mk,qd){var n=nowIn(TZ[mk]);if(n.wd==='Sat'||n.wd==='Sun'||qd!==n.d)return false;
 return SES[mk].some(function(r){return n.m>=r[0]&&n.m<r[1]})}
function fmt(v,d){return v.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d})}
function sg(v){return v>0?'+':v<0?'−':''}
function show(k,o){var t=T(k);if(!t||!isFinite(o.p))return;
 t.querySelector('.v').textContent=fmt(o.p,o.dp);
 t.querySelector('.c').textContent=sg(o.chg)+fmt(Math.abs(o.chg),o.dp)+'  '+sg(o.pct)+Math.abs(o.pct).toFixed(2)+'%';
 t.classList.toggle('up',o.pct>0);t.classList.toggle('dn',o.pct<0);
 var st=t.querySelector('.st');st.textContent=o.st;st.className='st'+(o.open?' on':'');
 t.querySelector('.tm').textContent=t._tm=o.tm}
function draw(k){var t=T(k),L=line[k];if(!t||!L||L.pts.length<2)return;
 var svg=t.querySelector('svg'),ys=L.pts.map(function(p){return p[1]}).concat([L.base]),
  lo=Math.min.apply(null,ys),hi=Math.max.apply(null,ys),sp=(hi-lo)||1;
 function Y(v){return (40-(v-lo)/sp*36).toFixed(2)}
 var d=L.pts.map(function(p,i){return (i?'L':'M')+(p[0]*200).toFixed(2)+' '+Y(p[1])}).join('');
 var last=L.pts[L.pts.length-1];
 svg.innerHTML='<line class="bs" x1="0" x2="200" y1="'+Y(L.base)+'" y2="'+Y(L.base)+'"/>'+
  '<path class="ar" d="'+d+'L'+(last[0]*200).toFixed(2)+' 42L'+(L.pts[0][0]*200).toFixed(2)+' 42Z"/>'+
  '<path class="ln" d="'+d+'"/><line class="cx" x1="0" x2="0" y1="0" y2="42" style="display:none"/>'}
function hover(t){var svg=t.querySelector('svg');
 svg.addEventListener('mousemove',function(e){var L=line[t.getAttribute('data-k')];if(!L)return;
  var r=svg.getBoundingClientRect(),x=(e.clientX-r.left)/r.width,b=L.pts[0];
  L.pts.forEach(function(p){if(Math.abs(p[0]-x)<Math.abs(b[0]-x))b=p});
  var cx=svg.querySelector('.cx');if(cx){cx.setAttribute('x1',b[0]*200);cx.setAttribute('x2',b[0]*200);cx.style.display=''}
  t.querySelector('.tm').textContent=b[2]+' · '+fmt(b[1],L.dp)});
 svg.addEventListener('mouseleave',function(){var cx=svg.querySelector('.cx');if(cx)cx.style.display='none';
  t.querySelector('.tm').textContent=t._tm||''})}
B.querySelectorAll('.mbt').forEach(hover);
function quotes(){return fetch('https://qt.gtimg.cn/q='+IDX.map(function(x){return x[1]}).join(','),{cache:'no-store'})
 .then(function(r){return r.arrayBuffer()}).then(function(b){var s=new TextDecoder('gbk').decode(b);
  IDX.forEach(function(x){var m=s.match(new RegExp('v_'+x[1]+'="([^"]*)"'));if(!m)return;var f=m[1].split('~');
   var qd=(f[30]||'').replace(/\D/g,''),op=isOpen(x[3],qd.slice(0,8));pc[x[0]]=+f[4];
   show(x[0],{p:+f[3],chg:+f[31],pct:+f[32],dp:2,open:op,st:op?(zh?'交易中':'Open'):(zh?'已收盘':'Closed'),
    tm:qd.slice(4,6)+'-'+qd.slice(6,8)+' '+qd.slice(8,10)+':'+qd.slice(10,12)+' '+TZL[x[3]]})});
  var n=new Date();B.querySelector('.rf').textContent=(zh?'刷新于 ':'Refreshed ')+n.toTimeString().slice(0,8)})
 .catch(function(){})}
function minutes(){IDX.forEach(function(x){
 fetch('https://web.ifzq.gtimg.cn/appstock/app/'+MIN[x[3]]+'/query?code='+x[2],{cache:'no-store'}).then(function(r){return r.json()})
 .then(function(j){var a=j.data[x[2]].data.data,base=pc[x[0]];if(!a||!a.length)return;
  var pts=a.map(function(s){var f=s.split(' '),hm=f[0];return [pos(x[3],(+hm.slice(0,2))*60+(+hm.slice(2))),+f[1],hm.slice(0,2)+':'+hm.slice(2)]});
  if(!base){var q=j.data[x[2]].qt;base=q&&q[x[2]]?+q[x[2]][4]:pts[0][1]}
  line[x[0]]={pts:pts,base:base,dp:2};draw(x[0])}).catch(function(){})})}
function cb(prod){var u='https://api.exchange.coinbase.com/products/'+prod;
 return Promise.all([fetch(u+'/stats',{cache:'no-store'}).then(function(r){return r.json()}),
  fetch(u+'/candles?granularity=900',{cache:'no-store'}).then(function(r){return r.json()})])}
function hhmm(t){var d=new Date(t*1000);return ('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2)}
function series(c,dp){c=c.slice(0,96).reverse();var n=c.length;
 return c.map(function(x,i){return [n>1?i/(n-1):0,x[4],hhmm(x[0])]})}
function crypto(){var nowt=new Date().toTimeString().slice(0,5),lab=(zh?'近 24 小时 · ':'Last 24h · ')+nowt;
 cb('BTC-USD').then(function(r){var s=r[0],last=+s.last,op=+s.open,pct=(last/op-1)*100;
  show('btc',{p:last,chg:last-op,pct:pct,dp:0,open:true,st:zh?'24 小时':'24h',tm:lab});
  line.btc={pts:series(r[1]),base:op,dp:0};draw('btc')}).catch(function(){});
 Promise.all([cb('PAXG-USD'),fetch('https://api.gold-api.com/price/XAU',{cache:'no-store'}).then(function(r){return r.json()}).catch(function(){return null})])
 .then(function(r){var s=r[0][0],last=+s.last,op=+s.open,pct=(last/op-1)*100,p=r[1]&&r[1].price?+r[1].price:last;
  show('gold',{p:p,chg:p-p/(1+pct/100),pct:pct,dp:2,open:true,st:zh?'24 小时':'24h',tm:lab});
  line.gold={pts:series(r[0][1]),base:op,dp:2};draw('gold')}).catch(function(){})}
function tick(n){if(document.hidden)return;quotes().then(function(){if(n%2===0)minutes()});crypto()}
var n=0;tick(0);setInterval(function(){tick(++n)},30000);
document.addEventListener('visibilitychange',function(){if(!document.hidden)tick(0)});
})();
"""


def board(zh, p):
    """The section. p is the language prefix ('' or '/zh') for links."""
    snap = snapshot()
    names = {x[0]: (x[4] if zh else x[5], x[6], x[3]) for x in IDX}
    names["btc"] = ("比特币" if zh else "Bitcoin", "/btc/", "btc")
    names["gold"] = ("黄金（美元/盎司）" if zh else "Gold (USD/oz)", "/gold/", "gold")
    tiles = ""
    for k in ORDER:
        nm, link, mk = names[k]
        s = snap.get(k)
        dp = 0 if k == "btc" else 2
        if s:
            sgn = "+" if s["pct"] > 0 else "−" if s["pct"] < 0 else ""
            v = f'{s["p"]:,.{dp}f}'
            c = f'{"+" if s["chg"] > 0 else chr(0x2212) if s["chg"] < 0 else ""}{abs(s["chg"]):,.{dp}f}  {sgn}{abs(s["pct"]):.2f}%'
            cls = " up" if s["pct"] > 0 else " dn" if s["pct"] < 0 else ""
            tm = (f'{s["tm"]} {TZL[mk][0 if zh else 1]}' if s["tm"] else
                  ("近 24 小时" if zh else "Last 24h"))
        else:
            v, c, cls, tm = "—", "", "", ""
        href = p + link
        tiles += (f'<a class="mbt{cls}" data-k="{k}" href="{href}"><div class="mbt-h"><span>{MKT[mk][0 if zh else 1]}</span>'
                  f'<span class="st">—</span></div><div class="nm">{nm}</div><div class="v">{v}</div>'
                  f'<div class="c">{c}</div><svg viewBox="0 0 200 42" preserveAspectRatio="none" aria-hidden="true"></svg>'
                  f'<div class="tm">{tm}</div></a>')
    up, dn = ("#f04a5a", "#16c784") if zh else ("#16c784", "#f04a5a")
    head = (f'<div class="mb-h"><div><h2>{"今日行情" if zh else "Markets today"}</h2><p>'
            + ("指数在交易时段内约 30 秒刷新一次，曲线是当天的分时走势，虚线是昨收；比特币和黄金 24 小时交易，涨跌按过去 24 小时计。"
               "行情来自腾讯财经、Coinbase 和 gold-api.com，可能有延迟，仅供参考。" if zh else
               "Indexes refresh about every 30 seconds while their markets trade; the line is today's intraday path and "
               "the dashed line the previous close. Bitcoin and gold trade around the clock, so their move is over the "
               "last 24 hours. Quotes from Tencent Finance, Coinbase and gold-api.com may be delayed.")
            + '</p></div><span class="rf"></span></div>')
    idx = json.dumps([[x[0], x[1], x[2], x[3]] for x in IDX])
    return (f'<style>{CSS}</style><section class="mb" id="mb" style="--mb-up:{up};--mb-dn:{dn}">{head}'
            f'<div class="mb-g">{tiles}</div></section><script>{JS.replace("%IDX%", idx)}</script>')
