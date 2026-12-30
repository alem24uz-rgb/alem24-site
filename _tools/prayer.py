"""The page /namaz-waqitlari/ (Alimbek, 30 Dec 2026): prayer times of Nókis and the districts for 30 days. We calculate them; nobody's table is copied.
Sun 15.5 degrees under the horizon for bamdat and quptan, Hanafi asir, 4 minutes added to sunset: the same as in the program alem24-xabar.
Compared on 30 Dec 2026: Nókis, every day from June 2026 to June 2027, never more than 1 minute away from namoz-vaqti.uz; the differences from Tashkent for Nókis, Moynaq, Qońırat, Taxtakópir and Tórtkúl
agree within about 4 minutes with the Ramadan calendars of the Muslim Board of Uzbekistan (2023, 2025)."""
import datetime as D, html, json, math as M, os
from weather import PLACES, MO, WD
TZ = D.timezone(D.timedelta(hours=5)); PATH = '/namaz-waqitlari/'; FILE = '/_state/prayer.json'; DAYS = 30
NAMES = ('Bamdat', 'Quyash', 'Pesin', 'Asır', 'Aqsham', 'Quptan')
def times(day, la, lo):
    """Minutes after midnight, Tashkent time."""
    zero = (D.datetime(day.year, day.month, day.day, tzinfo=TZ) - D.datetime(2000, 1, 1, 12, tzinfo=D.timezone.utc)).total_seconds() / 86400; R = M.pi / 180; p = la * R
    def sun(h):
        d = zero + h / 24; g = (357.529 + .98560028 * d) * R; q = 280.459 + .98564736 * d; L = (q + 1.915 * M.sin(g) + .02 * M.sin(2 * g)) * R; e = 23.439 * R
        E = M.fmod(q - M.atan2(M.cos(e) * M.sin(L), M.cos(L)) / R, 360); E += -360 if E > 180 else 360 if E < -180 else 0; return M.asin(M.sin(e) * M.sin(L)), 17 - lo / 15 - E / 15
    def at(alt, side, h):
        for _ in range(5): d, noon = sun(h); h = noon + side * M.acos((M.sin(alt(d)) - M.sin(p) * M.sin(d)) / (M.cos(p) * M.cos(d))) / R / 15
        return h
    low = lambda x: lambda d: -x * R
    T = at(low(15.5), -1, 6), at(low(.833), -1, 7), sun(13)[1], at(lambda d: M.atan(1 / (2 + M.tan(abs(p - d)))), 1, 16), at(low(.833), 1, 18) + 4 / 60, at(low(15.5), 1, 19)
    return [M.floor(x * 60 + .5) for x in T]
def update(root, get, now):
    """Once a day the page is written again. Nothing is asked from anybody."""
    f = root + FILE; d = now.date().isoformat()
    if os.path.exists(f) and json.load(open(f))['day'] == d: return False
    os.makedirs(os.path.dirname(f), exist_ok=True); json.dump({'day': d}, open(f, 'w')); return True
hm = lambda m: f'{m // 60:02d}:{m % 60:02d}'
CSS = '''<style>.nz{max-width:1040px;padding-bottom:56px}.nz h1{margin-bottom:22px}.nz :is(.pk,.td,table,h2,.at){font-family:"Libre Franklin",Arial,sans-serif}.nz .pk{display:flex;flex-wrap:wrap;align-items:center;gap:10px 16px;margin:0 0 22px}.nz .pk label{font-weight:700;font-size:18px}.nz select{box-sizing:border-box;min-height:50px;min-width:220px;padding:0 12px;font:600 18px "Libre Franklin",Arial,sans-serif;color:var(--ink);background:light-dark(#fff,#171e29);border:1px solid light-dark(#7d8794,#66717f);border-radius:4px}.nz select:focus-visible{outline:3px solid var(--or);outline-offset:2px}
.nz .td{background:var(--mast);color:#fff;border-radius:4px;padding:24px 28px 28px;margin:0 0 16px}.nz .td h2{color:#fff;font-size:22px;margin:0 0 4px}.nz .td p{margin:0 0 18px;font-size:17px;color:#d5e1f5;min-height:24px}.nz .td ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:8px}.nz .td li{padding:12px 12px 14px;border-radius:4px;border:0;display:block}.nz .td span{display:block;font-size:16px;color:#d5e1f5}.nz .td b{font-size:32px;line-height:1.15;letter-spacing:-.01em;font-variant-numeric:tabular-nums}.nz .td .nx{background:#ffb067;color:#0b2146}.nz .td .nx span{color:#0b2146}
.nz .at{color:var(--mut);font-size:15px;line-height:1.5;margin:0 0 38px}.nz h2.hd{font-size:26px;margin:0 0 8px}.nz table{width:100%;border-collapse:collapse;font-size:17px;font-variant-numeric:tabular-nums}.nz :is(th,td){padding:11px 6px;border-bottom:1px solid var(--line);text-align:right;font-weight:400}.nz :is(th,td):first-child{text-align:left;padding-left:0}.nz :is(th,td):last-child{padding-right:0}.nz thead th{color:var(--mut);font-size:15px}.nz tbody th{font-weight:600;white-space:nowrap}.nz tbody th i{font-style:normal;font-weight:400;color:var(--mut);margin-left:10px}.nz .sm{display:none}.nz .cred{margin-top:28px}
@media(max-width:700px){.nz .td{padding:20px 16px}.nz .td ul{grid-template-columns:repeat(2,minmax(0,1fr))}.nz .td b{font-size:30px}.nz table{font-size:15px}.nz thead th{font-size:12px}.nz :is(th,td){padding:11px 3px}.nz tbody th i,.nz .lg{display:none}.nz .sm{display:inline}}@media(max-width:360px){.nz table{font-size:13px}.nz thead th{font-size:10px}.nz :is(th,td){padding:10px 2px}}</style>'''
JS = '''<script>(function(){var s=document.getElementById("nr"),P=JSON.parse(document.getElementById("nd").textContent),ul=document.querySelector(".nz .td ul"),L=ul.children,tb=document.querySelector(".nz tbody"),next=document.getElementById("nn"),f=function(m){return ("0"+Math.floor(m/60)).slice(-2)+":"+("0"+m%60).slice(-2)},names=[].map.call(L,function(l){return l.firstChild.textContent}),left=document.getElementById("nl").textContent.split("|");
function go(){var z=new Date(Date.now()+18e6),d=z.toISOString().slice(0,10),m=z.getUTCHours()*60+z.getUTCMinutes(),T=P.t[s.value],k=P.d.indexOf(d),off=k==-1?0:k,R=tb.rows,i,j;
for(i=0;i!=R.length;i++){R[i].hidden=i!=off&&!(i>off);for(j=0;j!=6;j++)R[i].cells[j+1].textContent=f(T[i][j])}
var n=-1;if(k!=-1)for(j=0;j!=6;j++)if(j!=1&&T[k][j]>m&&n==-1)n=j;
for(j=0;j!=6;j++){L[j].lastChild.textContent=f(T[off][j]);L[j].className=j==n?"nx":""}
document.getElementById("nt").textContent=s.options[s.selectedIndex].textContent+", "+R[off].cells[0].firstChild.textContent.trim();
if(n!=-1){var q=T[k][n]-m,h=Math.floor(q/60);next.textContent=names[n]+" "+left[0]+" "+(h?h+" "+left[1]+" ":"")+q%60+" "+left[2]}else next.textContent=""}
try{var o=localStorage.namaz;if(o&&P.t[o])s.value=o}catch(e){}s.onchange=function(){try{localStorage.namaz=s.value}catch(e){}go()};s.closest(".pk").hidden=false;go();setInterval(go,30000);document.addEventListener("visibilitychange",go)})()</script>'''
def body(start):
    days = [start + D.timedelta(days=n) for n in range(DAYS + 2)]; T = {n: [times(d, *xy) for d in days] for n, xy in PLACES.items()}; N = T['Nókis']
    lab = lambda d: f'{d.day}-{MO[d.month-1]}'
    opts = ''.join(f'<option value="{html.escape(n)}">{html.escape(n)}</option>' for n in PLACES)
    today = ''.join(f'<li><span>{a}</span><b>{hm(m)}</b></li>' for a, m in zip(NAMES, N[0]))
    rows = ''.join(f'<tr><th scope="row"><span class="lg">{lab(d)}</span><span class="sm">{d.day:02d}.{d.month:02d}</span><i>{WD[d.weekday()].lower()}</i></th>' + ''.join(f'<td>{hm(m)}</td>' for m in t) + '</tr>' for d, t in zip(days, N))
    data = json.dumps({'d': [d.isoformat() for d in days], 't': T}, ensure_ascii=False, separators=(',', ':'))
    return CSS + f'''<main id="main" class="w pg nz"><h1>Namaz waqıtları</h1><div class="pk" hidden><label for="nr">Rayon</label><select id="nr">{opts}</select></div>
<section class="td"><h2 id="nt">Nókis, {lab(start)}</h2><p id="nn"></p><ul>{today}</ul></section>
<p class="at">Waqıtlar quyashtıń jaǵdayı boyınsha esaplanǵan. Jergilikli meshittegi waqıt bir neshe minutqa basqasha bolıwı múmkin: sonda meshittiń waqtına ámel qılıń.</p>
<h2 class="hd">Aldaǵı 30 kún</h2><table><thead><tr><th scope="col">Kún</th>{"".join(f'<th scope="col">{a}</th>' for a in NAMES)}</tr></thead><tbody>{rows}</tbody></table>
<p class="cred">Quyash – quyashtıń shıǵıw waqtı. Asır hanafiy mázhabı boyınsha.</p><span id="nl" hidden>namazına|saat|minut qaldı</span><script type="application/json" id="nd">{data}</script></main>''' + JS
def add(root, out, page, today):
    f = root + FILE
    if os.path.exists(f): out[PATH] = page(PATH, 'Namaz waqıtları: Nókis hám Qaraqalpaqstan rayonları | ÁLEM 24', 'Nókis qalası hám Qaraqalpaqstan rayonları ushın búgingi hám aldaǵı 30 kúnlik namaz waqıtları: bamdat, pesin, asır, aqsham, quptan.', body(D.date.fromisoformat(json.load(open(f))['day'])), today)
