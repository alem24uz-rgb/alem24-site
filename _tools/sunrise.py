"""The picture of the morning post: the weather of Nókis and all districts, the rates, the prayer times of Nókis. Drawn from our own numbers."""
import datetime as D, html, json, os
import cyr, prayer
from pictures import shot
from weather import ART, MO, WD, WORDS, PLACES
W, H = 1080, 1500
c = lambda t: html.escape(cyr.cyr(t), quote=False)
deg = lambda x: '0°' if round(x) == 0 else f'{round(x):+d}°'.replace('-', '−')
num = lambda x: f'{x:,.0f}'.replace(',', '\u00a0') if x >= 1000 else f'{x:.2f}'.replace('.', ',')
def draw(root, now, path):
    day = now.date(); J = lambda f: json.load(open(root + '/_state/' + f, encoding='utf-8')); at = os.path.abspath(root)
    X = J('weather.json'); P = X['places']; rows = ''
    if now - D.datetime.fromisoformat(X['at']) >= D.timedelta(hours=8): raise ValueError('the weather is old')      # then the post goes out as text
    for n in PLACES:
        x = next(x for x in P[n]['days'] if x['d'] == day.isoformat())
        rows += f'<tr{" class=n" if n == "Nókis" else ""}><th>{c("Nókis qalası" if n == "Nókis" else n)}</th><td class=s><svg class=wi viewBox="0 0 48 48">{ART[x["s"]]}</svg>{c(WORDS[x["s"]])}</td><td class=d>{deg(x["max"])}</td><td class=m>{deg(x["min"])}</td><td class=w>{round(x["w"])}</td></tr>'
    R = J('money.json')['rates']; d = max(k for k in R if k <= day.isoformat()); r = R[d]
    if (day - D.date.fromisoformat(d)).days > 14: raise ValueError('the rates are old')
    money = ''.join(f'<li><span>{c(n)}</span><b>{num(r[k])}</b></li>' for k, n in (('USD', 'Dollar'), ('EUR', 'Evro'), ('RUB', 'Rubl')))
    pray = ''.join(f'<li><span>{c(n)}</span><b>{prayer.hm(t)}</b></li>' for n, t in zip(prayer.NAMES, prayer.times(day, *PLACES['Nókis'])))
    shot(f'''<!DOCTYPE html><meta charset=utf-8><style>{open(root + "/fonts.css").read().replace("url(/fonts/", "url(file://" + at + "/fonts/")}*{{margin:0;padding:0;box-sizing:border-box}}body{{width:{W}px;height:{H}px;overflow:hidden;position:relative;background:#08204f;color:#fff;font-family:"Libre Franklin";font-variant-numeric:tabular-nums}}.sky{{position:absolute;left:0;top:0}}
.hd{{position:absolute;left:56px;top:46px}}.hd p{{font-size:32px;font-weight:600;color:#ffd2a6}}h1{{font-size:66px;line-height:1.04;font-weight:800;letter-spacing:-.03em;margin-top:10px}}.l{{position:absolute;right:48px;top:44px;display:flex;align-items:center;gap:12px;font-size:32px;font-weight:800;letter-spacing:-.03em}}.l img{{width:56px;height:56px;border-radius:50%}}
table{{position:absolute;left:40px;top:282px;width:1000px;border-collapse:collapse;background:#fff;color:#0b2146;font-size:28px}}thead td{{background:#0b3fa8;color:#fff;font-size:24px;font-weight:600;height:48px}}td,th{{height:46px;padding:0 12px;text-align:right}}th{{text-align:left;font-weight:700;padding-left:24px}}thead td:first-child{{text-align:left;padding-left:24px}}tbody tr:nth-child(even){{background:#edf3fc}}.n th,.n td{{background:#ffe2c4;height:56px;font-size:32px}}
.s{{text-align:left;color:#3d5278;font-size:25px;white-space:nowrap}}thead .s{{color:#fff;font-size:24px;text-align:left}}.wi{{width:38px;height:38px;vertical-align:middle;margin-right:12px}}.wi .c{{fill:#8fa3bf}}.wi .n{{fill:#e07b00}}.wi path.r,.wi path.f,.wi path.g{{fill:none;stroke:#1f66c1;stroke-width:2.6;stroke-linecap:round}}.d{{font-weight:800}}.m{{color:#3d5278}}.w{{color:#3d5278;padding-right:24px}}
.b{{position:absolute;left:40px;right:40px;top:1142px}}.b h2{{font-size:26px;font-weight:700;color:#ffb27a;margin-bottom:6px}}ul{{list-style:none;display:grid;margin-bottom:22px}}.u{{grid-template-columns:repeat(3,1fr)}}.v{{grid-template-columns:repeat(6,1fr)}}li span{{display:block;font-size:24px;color:#c3d6f5}}li b{{font-size:38px;font-weight:800;letter-spacing:-.02em}}
.f{{position:absolute;left:40px;right:40px;bottom:34px;display:flex;justify-content:space-between;align-items:baseline;font-size:28px;font-weight:700}}.f i{{font-style:normal;font-weight:400;font-size:20px;color:#9fb8e0}}</style>
<svg class=sky width="{W}" height="300"><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b2a6e"/><stop offset=".6" stop-color="#2b4f9c"/><stop offset="1" stop-color="#e58a4a"/></linearGradient><radialGradient id="s"><stop offset=".3" stop-color="#ffd59a"/><stop offset=".34" stop-color="#ffb35c" stop-opacity=".55"/><stop offset="1" stop-color="#ff9a4d" stop-opacity="0"/></radialGradient></defs><rect width="{W}" height="300" fill="url(#g)"/><circle cx="890" cy="268" r="230" fill="url(#s)"/></svg>
<div class=hd><p>{day.day}-{c(MO[day.month-1])}, {c(WD[day.weekday()]).lower()}</p><h1>{c("Qayırlı tań,")}<br>{c("Qaraqalpaqstan!")}</h1></div><div class=l><img src="file://{at}/icon-512.png">ÁLEM 24</div>
<table><thead><tr><td>{c("Hawa rayı")}</td><td class=s></td><td>{c("Kúndiz")}</td><td>{c("Túnde")}</td><td class=w style="color:#fff">{c("Samal")}, м/с</td></tr></thead><tbody>{rows}</tbody></table>
<div class=b><h2>{c("Orayıq bank kursı, sum")}</h2><ul class=u>{money}</ul><h2>{c("Namaz waqıtları, Nókis")}</h2><ul class=v>{pray}</ul></div><div class=f><span>t.me/alem24_uz</span><i>{c("Hawa rayı")}: MET Norway</i></div>''', W, H, path)
