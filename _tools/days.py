"""The page /dem-alis-kunleri/ (Alimbek, 30 Dec 2026): public holidays and days off of 2027 in Uzbekistan.
Labour Code (nine holidays, article 208) and the decree of the President PF-286 of 29 December 2026 (gazeta.uz, spot.uz, anhor.uz, 30 Dec 2026). The two hayits are EXPECTED dates: change them here when the Muslim Board says the day."""
import datetime as D, html, json, os
TZ = D.timezone(D.timedelta(hours=5)); PATH = '/dem-alis-kunleri/'; FILE = '/_state/days.json'; YEAR = 2027
from weather import MO
SHORT = 'Dú Si Sá Pi Ju She Ek'.split(); d = lambda m, n, y=YEAR: D.date(y, m, n)
# name, the holiday itself, days off for five days a week (first, last), for six days a week (first, last), is it only expected, a note
H = [('Jańa jıl', d(1, 1), (d(12, 31, 2026), d(1, 3)), (d(12, 31, 2026), d(1, 3)), False, ''),
     ('Hayal-qızlar kúni', d(3, 8), (d(3, 6), d(3, 8)), (d(3, 7), d(3, 8)), False, ''),
     ('Oraza hayıt', d(3, 9), (d(3, 9), d(3, 10)), (d(3, 9), d(3, 10)), True, '10-mart – hámme ushın qosımsha dem alıs kúni.'),
     ('Nawrız', d(3, 21), (d(3, 20), d(3, 22)), (d(3, 21), d(3, 22)), False, 'Bayram ekshembige tuwra keledi, dem alıs 22-martqa kóshirilgen.'),
     ('Eske alıw hám qádirlew kúni', d(5, 9), (d(5, 8), d(5, 10)), (d(5, 9), d(5, 10)), False, 'Bayram ekshembige tuwra keledi, dem alıs 10-mayǵa kóshirilgen.'),
     ('Qurban hayıt', d(5, 16), (d(5, 15), d(5, 19)), (d(5, 16), d(5, 19)), True, '18-may – hámme ushın qosımsha dem alıs kúni. Hayıt 16-mayda, ekshembide bolsa, dem alıs 17-mayǵa kóshedi.'),
     ('Ǵárezsizlik kúni', d(9, 1), (d(9, 1), d(9, 5)), (d(9, 1), d(9, 5)), False, ''),
     ('Oqıtıwshı hám ustazlar kúni', d(10, 1), (d(10, 1), d(10, 3)), (d(10, 1), d(10, 1)), False, ''),
     ('Konstituciya kúni', d(12, 8), (d(12, 8), d(12, 8)), (d(12, 8), d(12, 8)), False, ''),
     ('Jańa jıl aldı', d(12, 31), (d(12, 31), d(12, 31)), (d(12, 31), d(12, 31)), False, 'Hámme ushın qosımsha dem alıs kúni.')]
WORK5 = (d(5, 22), d(8, 28))      # these Saturdays are working days for five days a week
def update(root, get, now):
    f = root + FILE; t = now.date().isoformat()
    if os.path.exists(f) and json.load(open(f))['day'] == t: return False
    os.makedirs(os.path.dirname(f), exist_ok=True); json.dump({'day': t}, open(f, 'w')); return True
def lab(x): return f'{x.day}-{MO[x.month-1]}'
def span(a, b): return lab(a) if a == b else f'{a.day}–{b.day}-{MO[a.month-1]}' if a.month == b.month else f'{lab(a)} – {lab(b)}'
def off(week):
    """Every day of the year: h holiday, o day off by the decree, w weekend, x working Saturday."""
    out = {}; t = d(1, 1)
    while t.year == YEAR: out[t] = 'w' if t.weekday() == 6 or week == 5 and t.weekday() == 5 else ''; t += D.timedelta(days=1)
    for _, day, five, six, soon, _ in H:
        a, b = five if week == 5 else six; t = a
        while t <= b:
            if t.year == YEAR and not out[t]: out[t] = 'o'
            t += D.timedelta(days=1)
        out[day] = 'e' if soon else 'h'
    if week == 5:
        for t in WORK5: out[t] = 'x'
    out[d(12, 31)] = 'o'; return out
CSS = '''<style>.dk{max-width:1040px;padding-bottom:56px}.dk h1{margin-bottom:22px}.dk :is(.nx,.hl,.wk,.cal,h2,.at,.key){font-family:"Libre Franklin",Arial,sans-serif}.dk .nx{background:var(--mast);color:#fff;border-radius:4px;padding:24px 28px;margin:0 0 28px}.dk .nx p{margin:0;font-size:17px;color:#d5e1f5}.dk .nx b{display:block;color:#fff;font-size:34px;line-height:1.15;letter-spacing:-.02em;margin:4px 0 6px}
.dk .wk{display:flex;flex-wrap:wrap;gap:0;border:0;padding:0;margin:0 0 20px}.dk .wk legend{font-weight:700;font-size:18px;margin:0 0 10px;padding:0}.dk .wk label{position:relative;display:flex;align-items:center;min-height:48px;padding:0 20px;border:1px solid light-dark(#0b2f66,#a9c6f5);font-size:17px;font-weight:600;color:var(--blue);cursor:pointer}.dk .wk label:first-of-type{border-radius:4px 0 0 4px}.dk .wk label:last-of-type{border-radius:0 4px 4px 0;border-left:0}.dk .wk input{position:absolute;inset:0;opacity:0;margin:0;width:100%;height:100%;cursor:pointer}.dk .wk label:has(:checked){background:light-dark(#0b2f66,#a9c6f5);color:light-dark(#fff,#0b1626)}.dk .wk label:has(:focus-visible){outline:3px solid var(--or);outline-offset:2px}
.dk .hl{list-style:none;margin:0 0 14px;padding:0}.dk .hl li{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,auto);gap:4px 24px;padding:16px 0;border-bottom:1px solid var(--line);align-items:baseline}.dk .hl h2{font-size:21px;margin:0;line-height:1.25}.dk .hl b{font-size:20px;text-align:right;font-variant-numeric:tabular-nums}.dk .hl b small{font-weight:500;font-size:15px;color:var(--mut);margin-left:8px;white-space:nowrap}.dk .hl p{grid-column:1/-1;margin:0;color:var(--mut);font-size:16px;line-height:1.45}.dk .hl .past{opacity:.55}.dk .hl .ex{color:var(--or);font-weight:600}
.dk .at{color:var(--mut);font-size:16px;line-height:1.5;margin:0 0 40px}.dk h2.hd{font-size:26px;margin:0 0 12px}.dk .key{list-style:none;display:flex;flex-wrap:wrap;gap:8px 22px;margin:0 0 22px;padding:0;font-size:15px;color:var(--mut)}.dk .key li{display:flex;align-items:center;gap:8px;border:0;padding:0}.dk .key i{width:26px;height:26px;border-radius:4px;font-style:normal;display:grid;place-items:center;font-size:13px;box-sizing:border-box}
.dk .cal{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:32px 36px;margin:0 0 30px}.dk .cal h3{font:700 18px "Libre Franklin",Arial,sans-serif;margin:0 0 8px}.dk .cal table{width:100%;border-collapse:separate;border-spacing:2px;table-layout:fixed;font-size:15px;font-variant-numeric:tabular-nums}.dk .cal th{font-weight:500;color:var(--mut);font-size:13px;padding:2px 0}.dk .cal td{text-align:center;height:34px;padding:0;border-radius:4px}
.dk .h{background:light-dark(#b84300,#ff9d52);color:light-dark(#fff,#1b0d02);font-weight:700}.dk .o{background:light-dark(#fbdcc4,#5b3417);color:light-dark(#5a2100,#ffe2cb);font-weight:700}.dk .e{background:light-dark(#fff,#10151d);color:light-dark(#a03a00,#ffb47c);box-shadow:inset 0 0 0 2px light-dark(#b84300,#ff9d52);font-weight:700}.dk .w{color:light-dark(#a03a00,#ffb47c)}.dk .x{box-shadow:inset 0 0 0 2px var(--blue);color:var(--blue);font-weight:700}
.dk main,.dk.w{color:inherit}.dk[data-w="5"] .six,.dk[data-w="6"] .five{display:none}
@media(max-width:820px){.dk .cal{grid-template-columns:repeat(2,minmax(0,1fr));gap:26px 24px}}@media(max-width:560px){.dk .cal{grid-template-columns:minmax(0,1fr)}.dk .cal td{height:40px;font-size:16px}.dk .hl li{grid-template-columns:minmax(0,1fr)}.dk .hl b{text-align:left}.dk .nx{padding:20px 18px}.dk .nx b{font-size:28px}}</style>'''
JS = '''<script>(function(){var m=document.querySelector(".dk"),R=m.querySelectorAll(".wk input"),z=new Date(Date.now()+18e6).toISOString().slice(0,10),n=(Date.parse(document.getElementById("dn").dataset.d)-Date.parse(z))/864e5,q=document.getElementById("dq"),set=function(v){m.dataset.w=v;R.forEach(function(r){r.checked=r.value==v})};try{var o=localStorage.hapte;if(o=="5"||o=="6")set(o)}catch(e){}R.forEach(function(r){r.onchange=function(){set(r.value);try{localStorage.hapte=r.value}catch(e){}}});m.querySelector(".wk").hidden=false;if(n>0)q.textContent=n+" "+document.getElementById("dw").textContent;})()</script>'''
def body(today):
    def item(x):
        n, day, five, six, soon, note = x; cnt = lambda s: (s[1] - s[0]).days + 1
        when = lambda s, c: f'<span class="{c}">{span(*s)}<small>{cnt(s)} kún</small></span>'
        dates = when(five, 'five') + when(six, 'six') if five != six else f'{span(*five)}<small>{cnt(five)} kún</small>'
        ex = f'<span class="ex">Kútilip atırǵan sáne: {lab(day)}.</span> Anıq kúndi Ózbekstan musılmanları basqarması járiyalaydı. ' if soon else ''
        return f'<li{" class=past" if max(five[1], six[1]) < today else ""}><h2>{n}</h2><b>{dates}</b>' + (f'<p>{ex}{note}</p>' if ex or note else '') + '</li>'
    nxt = next((x for x in H if x[1] >= today), None); left = (nxt[1] - today).days if nxt else 0
    top = f'<section class="nx" id="dn" data-d="{nxt[1]}"><p>Eń jaqın bayram</p><b>{nxt[0]}, {lab(nxt[1])}</b><p id="dq">{f"{left} kún qaldı" if left else "Búgin"}</p></section>' if nxt else '<section class="nx" id="dn" data-d="2000-01-01"><p id="dq"></p></section>'
    def month(m, days):
        first = d(m, 1); cells = [''] * first.weekday(); t = first
        while t.month == m and t.year == YEAR: cells.append((t.day, days[t])); t += D.timedelta(days=1)
        cells += [''] * (-len(cells) % 7)
        return '<table><thead><tr>' + ''.join(f'<th scope="col">{s}</th>' for s in SHORT) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td class="{c[1]}">{c[0]}</td>' if c and c[1] else f'<td>{c[0]}</td>' if c else '<td></td>' for c in cells[i:i+7]) + '</tr>' for i in range(0, len(cells), 7)) + '</tbody></table>'
    A, B = off(5), off(6)
    cal = ''.join(f'<section><h3>{MO[m-1].capitalize()}</h3><div class="five">{month(m, A)}</div><div class="six">{month(m, B)}</div></section>' for m in range(1, 13))
    return CSS + f'''<main id="main" class="w pg dk" data-w="5"><h1>{YEAR}-jıl: bayramlar hám dem alıs kúnleri</h1>{top}
<fieldset class="wk" hidden><legend>Háptesine neshe kún isleysiz?</legend><label><input type="radio" name="wk" value="5" checked>5 kún</label><label><input type="radio" name="wk" value="6">6 kún</label></fieldset>
<span id="dw" hidden>kún qaldı</span><ul class="hl">{"".join(item(x) for x in H)}</ul>
<p class="at five">Bes kúnlik jumıs háptesinde 22-may hám 28-avgust, shembi – jumıs kúnleri: olardıń ornına 19-may hám 2-sentyabr dem alıs.</p><p class="at six">Altı kúnlik jumıs háptesinde 2-yanvar, 19-may, 2-sentyabr hám 4-sentyabr – qosımsha dem alıs kúnleri.</p>
<h2 class="hd">Kalendar</h2><ul class="key"><li><i class="h">8</i>Bayram</li><li><i class="o">10</i>Qosımsha yamasa kóshirilgen dem alıs</li><li><i class="e">9</i>Hayıt, kútilip atırǵan sáne</li><li class="five"><i class="x">22</i>Jumıs kúni bolǵan shembi</li></ul>
<div class="cal">{cal}</div><p class="cred">Tiykarı: Miynet kodeksi hám Prezidenttiń 2026-jıl 29-dekabrdegi PF-286 sanlı pármanı. Derekler: <a href="https://www.gazeta.uz/oz/2026/12/30/holidays/">gazeta.uz</a>, <a href="https://www.spot.uz/oz/2026/12/30/days-off-2027">spot.uz</a>.</p></main>''' + JS
def add(root, out, page, today):
    f = root + FILE
    if os.path.exists(f): out[PATH] = page(PATH, f'{YEAR}-jıl: bayramlar hám dem alıs kúnleri | ÁLEM 24', f'Ózbekstanda {YEAR}-jılǵı bayramlar, qosımsha dem alıs kúnleri hám kóshirilgen kúnler: 5 hám 6 kúnlik jumıs háptesi ushın kalendar.', body(D.date.fromisoformat(json.load(open(f))['day'])), today)
