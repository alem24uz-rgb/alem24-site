"""The page /valyuta/ (Alimbek, 30 Dec 2026): the official rates of the Central Bank of Uzbekistan (cbu.uz) with the last 30 days, and a converter. The rates are asked for once an hour."""
import datetime as D, html, json, os
TZ = D.timezone(D.timedelta(hours=5)); PATH = '/valyuta/'; FILE = '/_state/money.json'; API = 'https://cbu.uz/uz/arkhiv-kursov-valyut/json/'
MO = 'yanvar fevral mart aprel may iyun iyul avgust sentyabr oktyabr noyabr dekabr'.split()
MAIN = {'USD': 'AQSh dolları', 'EUR': 'Evro', 'RUB': 'Rossiya rubli'}
MORE = {'KZT': 'Qazaqstan teńgesi', 'KRW': 'Qubla Koreya vonı', 'TRY': 'Túrkiya lirası', 'CNY': 'Qıtay yuanı', 'KGS': 'Qırǵızstan somı', 'TJS': 'Tájikstan somonısı', 'TMT': 'Túrkmenstan manatı', 'AED': 'BAÁ dirhamı', 'GBP': 'Britaniya funtı'}
ALL = {**MAIN, **MORE}
def read(text):
    """One answer of the bank: the day of the rates and the rate of one unit of each currency."""
    J = {x['Ccy']: x for x in json.loads(text)}; day = {J[c]['Date'] for c in ALL}
    if len(day) != 1: raise ValueError('different days')
    out = {c: round(float(J[c]['Rate']) / float(J[c]['Nominal']), 4) for c in ALL}
    if not (1000 < out['USD'] < 1e6 and all(v > 0 for v in out.values())): raise ValueError('a strange rate')
    return D.datetime.strptime(day.pop(), '%d.%m.%Y').date().isoformat(), out
def update(root, get, now):
    """True if there is a new rate. If the bank does not answer, the last page stays, with its date."""
    f = root + FILE; old = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
    if old and now - D.datetime.fromisoformat(old['tried']) < D.timedelta(minutes=55): return False
    R = dict(old.get('rates', {})); today = now.date(); first = (today - D.timedelta(days=30)).isoformat()
    try:
        if not R:      # the first time: the days before
            for n in range(31, 0, -1):
                d, x = read(get(f'{API}all/{today - D.timedelta(days=n)}/')); R[d] = x
        d, x = read(get(API)); R[d] = x
        if (today - D.date.fromisoformat(d)).days > 14: raise ValueError('old rates')
    except Exception as x:
        print('The rates were not renewed:', type(x).__name__)
        if not old: return False
        R = old['rates']
    before = max((k for k in R if k < first), default=''); R = {k: R[k] for k in sorted(R) if k >= first or k == before}
    os.makedirs(os.path.dirname(f), exist_ok=True); json.dump({'tried': now.isoformat(timespec='minutes'), 'rates': R}, open(f, 'w', encoding='utf-8')); return R != old.get('rates')
def num(x, n=2): a, b = f'{abs(x):,.{n}f}'.split('.'); return a.replace(',', '\u00a0') + ',' + b
def day(d): d = D.date.fromisoformat(d); return f'{d.day}-{MO[d.month-1]}'
def move(a, b):
    c = round(b - a, 2); return '<span class="mv">ózgermedi</span>' if not c else f'<span class="mv"><i aria-hidden="true">{"▲" if c > 0 else "▼"}</i> {"+" if c > 0 else "−"}{num(c)}</span>'
CSS = '''<style>.vl{max-width:1040px;padding-bottom:56px}.vl h1{margin-bottom:12px}.vl .at{color:var(--mut);font:15px/1.4 "Libre Franklin",Arial,sans-serif;margin:0 0 26px}.vl :is(.big,.cv,table,h2,.hd){font-family:"Libre Franklin",Arial,sans-serif}.vl .big{list-style:none;margin:0 0 44px;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0 36px}
.vl .big h2{font-size:18px;margin:0 0 4px}.vl .big b{display:block;font-size:38px;line-height:1.1;letter-spacing:-.02em;font-variant-numeric:tabular-nums}.vl .big b small{font-size:17px;font-weight:500;letter-spacing:0}.mv{color:var(--mut);font-size:16px;font-variant-numeric:tabular-nums;white-space:nowrap}.mv i{font-style:normal;font-size:.75em}
.vl figure{margin:14px 0 0;padding:0}.vl figure svg{display:block;width:100%;height:96px;overflow:visible;touch-action:pan-y;cursor:crosshair}.vl .vln{fill:none;stroke:light-dark(#1f5fbf,#7fb0ff);stroke-width:2;stroke-linejoin:round;stroke-linecap:round;vector-effect:non-scaling-stroke}.vl .gr{stroke:var(--line);stroke-width:1;vector-effect:non-scaling-stroke}.vl .vch{position:relative}.vl .dot{position:absolute;box-sizing:border-box;width:12px;height:12px;margin:-6px 0 0 -6px;border-radius:50%;background:light-dark(#1f5fbf,#7fb0ff);border:2px solid var(--bg);pointer-events:none}
.vl figcaption{display:block;color:var(--mut);font-size:14px;line-height:1.45;margin-top:8px;min-height:41px;font-variant-numeric:tabular-nums}.vl .cv{background:var(--mast);color:#fff;border-radius:4px;padding:26px 28px 28px;margin:0 0 44px}.vl .cv h2{color:#fff;font-size:24px;margin:0 0 16px}.cv .g{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);gap:16px;align-items:end}.cv label{display:block;font-size:15px;margin:0 0 6px;color:#d5e1f5}.cv .o{display:flex}
.vl .cv input,.vl .cv select{box-sizing:border-box;height:56px;min-width:0;border:0;background:#fff;color:#15181d;color-scheme:light;font:600 20px "Libre Franklin",Arial,sans-serif;padding:0 14px;font-variant-numeric:tabular-nums}.vl .cv input{flex:1 1 0;width:100%;border-radius:4px}.vl .cv .o:has(select) input{border-radius:4px 0 0 4px}.vl .cv select{flex:0 1 auto;max-width:56%;font-size:16px;border-left:1px solid #cfd4db;border-radius:0 4px 4px 0}.cv .e{font-size:26px;line-height:56px}.vl .cv :is(input,select):focus-visible{outline:3px solid #ffb067;outline-offset:2px}
.vl table{width:100%;border-collapse:collapse;font-size:17px;font-variant-numeric:tabular-nums;margin:0 0 40px}.vl .hd{font-size:26px;line-height:1.2;margin:0 0 6px}.vl th,.vl td{padding:13px 0 13px 16px;border-bottom:1px solid var(--line);text-align:right;font-weight:400}.vl :is(th,td):first-child{text-align:left;padding-left:0}.vl thead th{color:var(--mut);font-size:15px;vertical-align:bottom}.vl td b{white-space:nowrap}.vl tbody th{font-weight:600}
@media(max-width:760px){.vl .big{grid-template-columns:minmax(0,1fr)}.vl .big li{border-bottom:1px solid var(--line);padding:0 0 18px;margin:0 0 20px}.cv .g{grid-template-columns:minmax(0,1fr);gap:12px}.cv .e{display:none}.vl .cv{padding:22px 18px 24px}.vl table{font-size:16px}.vl th,.vl td{padding-left:8px}.vl figcaption{min-height:0}.vl .big b{font-size:34px}}@media(max-width:370px){.vl table{font-size:14px}.vl th,.vl td{padding-left:6px}.vl .cv{padding:20px 14px 22px}.vl .cv select{max-width:64%;font-size:15px;padding:0 6px}}</style>'''
JS = '''<script>(function(){var f=function(x,n){var p=Math.abs(x).toFixed(n).split(".");return p[0].replace(/\\B(?=(\\d{3})+$)/g,"\\u00a0")+(p[1]?","+p[1]:"")},n=function(s){s=s.replace(/[\\s\\u00a0]/g,"").replace(",",".");return /^\\d{0,13}(\\.\\d*)?$/.test(s)&&s!=""&&s!="."?+s:null},a=document.getElementById("va"),c=document.getElementById("vc"),s=document.getElementById("vs"),back=false;
function go(){var r=+c.value,x=n(back?s.value:a.value),o=back?a:s;o.value=x===null?"":f(back?x/r:x*r,2)}a.oninput=function(){back=false;go()};s.oninput=function(){back=true;go()};c.onchange=go;document.querySelector(".cv").hidden=false;go();
document.querySelectorAll(".vch").forEach(function(p){var P=JSON.parse(p.dataset.p),d=p.querySelector(".dot"),k=p.parentNode.querySelector("figcaption"),old=k.innerHTML,L=P[P.length-1];function at(q){d.style.left=q[0]+"%";d.style.top=q[1]+"%"}
function mv(e){var b=p.getBoundingClientRect(),x=(e.clientX-b.left)/b.width*100,q=P.reduce(function(m,y){return Math.abs(y[0]-x)<Math.abs(m[0]-x)?y:m});at(q);k.textContent=p.querySelector('[data-d="'+q[2]+'"]').textContent}p.onpointermove=p.onpointerdown=mv;p.onpointerleave=function(){at(L);k.innerHTML=old}})})()</script>'''
def chart(R, c):
    K = sorted(R); first = (D.date.fromisoformat(K[-1]) - D.timedelta(days=30)).isoformat(); K = [k for k in K if k >= first]; v = [R[k][c] for k in K]; a, b = min(v), max(v); t = [D.date.fromisoformat(k).toordinal() for k in K]; w = max(1, t[-1] - t[0])
    P = [[round((x - t[0]) / w * 100, 2), round(94 - (y - a) / ((b - a) or 1) * 88, 2), k] for x, y, k in zip(t, v, K)]; low, high = K[v.index(a)], K[v.index(b)]
    text = f'Eń joqarı: {num(b)} ({day(high)})<br>Eń tómen: {num(a)} ({day(low)})'
    return f'<figure><div class="vch" data-p=\'{json.dumps(P)}\'><svg viewBox="0 0 100 100" preserveAspectRatio="none" role="img" aria-label="{ALL[c]}, sońǵı 30 kún"><path class="gr" d="M0 100H100"/><path class="vln" d="M{" L".join(f"{x} {y}" for x, y, _ in P)}"/></svg><span class="dot" style="left:{P[-1][0]}%;top:{P[-1][1]}%"></span>' + ''.join(f'<span hidden data-d="{k}">{day(k)}: {num(R[k][c])} sum</span>' for k in K) + f'</div><figcaption>{text}</figcaption></figure>'
def body(data):
    R = data['rates']; K = sorted(R); last, prev = K[-1], K[-2] if len(K) > 1 else K[-1]; N = R[last]
    big = ''.join(f'<li><h2>1 {n}</h2><b>{num(N[c])} <small>sum</small></b>{move(R[prev][c], N[c])}{chart(R, c)}</li>' for c, n in MAIN.items())
    opts = ''.join(f'<option value="{N[c]}">{n}</option>' for c, n in ALL.items())
    rows = ''.join(f'<tr><th scope="row">1 {n}</th><td><b>{num(N[c])}</b></td><td>{move(R[prev][c], N[c])}</td></tr>' for c, n in MORE.items())
    days = ''.join(f'<tr><th scope="row">{day(k)}</th>' + ''.join(f'<td>{num(R[k][c])}</td>' for c in MAIN) + '</tr>' for k in K[::-1][:7])
    return CSS + f'''<main id="main" class="w pg vl"><h1>Valyuta kursı</h1><p class="at">Ózbekstan Oraylıq bankiniń rásmiy kursı, {day(last)}. Ózgeris aldınǵı kursqa salıstırılǵan. Sızıqlar sońǵı 30 kúndi kórsetedi.</p><ul class="big">{big}</ul>
<section class="cv" hidden><h2>Esaplaw</h2><div class="g"><div><label for="va">Valyuta</label><div class="o"><input id="va" inputmode="decimal" autocomplete="off" maxlength="18" value="100"><select id="vc" aria-label="Valyutanı tańlań">{opts}</select></div></div><span class="e" aria-hidden="true">=</span><div><label for="vs">Ózbekstan sumı</label><div class="o"><input id="vs" inputmode="decimal" autocomplete="off" maxlength="22"></div></div></div></section>
<h2 class="hd">Basqa valyutalar</h2><table><thead><tr><th scope="col">Valyuta</th><th scope="col">Kurs, sum</th><th scope="col">Ózgeris</th></tr></thead><tbody>{rows}</tbody></table>
<h2 class="hd">Sońǵı kúnler</h2><table><thead><tr><th scope="col">Kún</th><th scope="col">Dollar</th><th scope="col">Evro</th><th scope="col">Rubl</th></tr></thead><tbody>{days}</tbody></table>
<p class="cred">Bankler hám almastırıw orınlarındaǵı kurs basqasha bolıwı múmkin. Derek: <a href="https://cbu.uz/">cbu.uz</a>.</p></main>''' + JS
def add(root, out, page, today):
    f = root + FILE
    if os.path.exists(f): out[PATH] = page(PATH, 'Valyuta kursı: dollar, evro, rubl | ÁLEM 24', 'Dollar, evro hám rubldiń Ózbekstan sumına búgingi rásmiy kursı, sońǵı 30 kúndegi ózgerisi hám valyuta esaplaǵıshı.', body(json.load(open(f, encoding='utf-8'))), today)
