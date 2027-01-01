"""The post "This day" (Alimbek, 1 Jan 2027): every day at 7:00 a card and what happened on this day, first at home, then in the world. No AI: the days are written and checked before, in thisday.json, a month at a time; the photos are the files thisday-MM-DD.jpg.
A person from home stands on the card when there is one, on our own ornament, or with a photo that we may use ("portrait"); else a free photo with its author. A day that is not in the file has no post.
Never twice: "sending" is saved and pushed before Telegram is called."""
import datetime as D, html, json, os, tempfile
import cyr
from pictures import shot
from weather import MO, WD
W, H = 1080, 1350
FILE = '/_state/thisday.json'; FIRST, LAST = 7, 21
def ornament(n=0):
    """Our own drawing in the manner of a woven band: stepped diamonds and horns. It copies no real carpet."""
    def dia(x, y, s, col): return f'<path fill="{col}" d="' + ''.join(f'M{x-(s-abs(i))*14-7} {y+i*14-7}h{(s-abs(i))*28+14}v14h-{(s-abs(i))*28+14}z' for i in range(-s, s + 1)) + '"/>'
    def horn(x, y, k, col): return f'<path fill="none" stroke="{col}" stroke-width="13" d="M{x} {y}v{-52*k}h-44v{34*k}h22M{x} {y-52*k}h44v{34*k}h-22"/>'
    out = ''
    for i, x in enumerate(range(0, W + 220, 216)):
        out += dia(x, 190, 9, '#c8452e') + dia(x, 190, 6, '#f3dcb4') + dia(x, 190, 4, '#0b2f66') + dia(x, 190, 1, '#ff9a4d') + horn(x + 108, 108, 1, '#f3dcb4') + horn(x + 108, 272, -1, '#f3dcb4') + dia(x + 108, 190, 2, '#ff9a4d')
    teeth = lambda y, up: ''.join(f'<path fill="#f3dcb4" d="M{x} {y}h36l-18 {-22 if up else 22}z"/>' for x in range(0, W, 36))
    return f'<g><rect width="{W}" height="380" fill="{("#8e2420", "#17493f", "#4a1f4d")[n % 3]}"/>{out}<rect width="{W}" height="16" fill="#f3dcb4"/><rect y="364" width="{W}" height="16" fill="#f3dcb4"/>{teeth(16, False)}{teeth(364, True)}</g>'
def draw(root, day, m, path):
    c = lambda t: html.escape(cyr.cyr(t, (), m.get('cyr')), quote=False); year, title, sub, local, credit = m['year'], m['title'], m['sub'], m['local'], m.get('credit', ''); photo = root + '/_tools/thisday-' + m['photo'] if m.get('photo') else None
    face = bool(photo and m.get('portrait')); css = 'width:800px;height:1000px;right:0;top:70px;object-position:50% 0;-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 30%)' if face else 'width:1000px;height:1000px;right:-250px;top:20px' if m.get('space') else 'width:1080px;height:900px;left:0;top:0;object-position:' + m.get('pos', '50% 50%')
    at = os.path.abspath(root); mon = day - D.timedelta(days=day.weekday()); n = len(title); size = 92 if n < 38 else 80 if n < 55 else 70
    week = ''.join(f'<li class="{"on" if d == day else "re" if d.weekday() > 4 else ""}{" out" if d.month != day.month else ""}"><span>{c(WD[d.weekday()])[:2]}</span><b>{d.day}</b></li>' for d in (mon + D.timedelta(days=i) for i in range(7)))
    back = f'<img class=ph src="file://{os.path.abspath(photo)}" ><div class=sh></div>' + (f'<svg class=or width="{W}" height="96" viewBox="0 142 {W} 96">{ornament(day.day)}</svg>' if face else '') if photo else f'<svg class=or width="{W}" height="380">{ornament(day.day)}</svg>'
    shot(f'''<!DOCTYPE html><meta charset=utf-8><style>{open(root + "/fonts.css").read().replace("url(/fonts/", "url(file://" + at + "/fonts/")}*{{margin:0;padding:0;box-sizing:border-box}}body{{width:{W}px;height:{H}px;overflow:hidden;position:relative;background:{"#0b2452" if face or not photo else "#000"};color:#fff;font-family:"Libre Franklin";font-variant-numeric:lining-nums}}
.ph{{position:absolute;object-fit:cover;{css}}}.sh{{position:absolute;inset:0;background:{'linear-gradient(180deg,#0b245200 46%,#0b2452e6 62%,#0b2452 70%)' if face else 'linear-gradient(180deg,#000000b8 0,#00000026 24%,#00000000 36%,#000000e6 58%,#000 66%)'}}}.or{{position:absolute;left:0;top:0}}
.d{{position:absolute;left:56px;top:{124 if face else 30 if photo else 404}px;display:flex;align-items:{"flex-start" if photo else "center"};gap:26px}}.d b{{font-size:{300 if photo else 210}px;line-height:.92;font-weight:800;letter-spacing:-.06em}}.d p{{font-size:46px;line-height:1.12;font-weight:700;padding-top:{44 if photo else 0}px}}.d p i{{font-style:normal;display:block;font-weight:400;font-size:36px;color:#c9d6ee}}
.l{{position:absolute;right:48px;top:{124 if face else 52 if photo else 440}px;display:flex;align-items:center;gap:12px;font-size:32px;font-weight:800;letter-spacing:-.03em}}.l img{{width:56px;height:56px;border-radius:50%}}
.t{{position:absolute;left:56px;right:56px;bottom:232px}}.y{{display:flex;align-items:baseline;gap:22px;font-size:64px;font-weight:800;color:#ff9a4d;letter-spacing:-.02em}}.y span{{font-size:32px;font-weight:600;color:#ffd2a6;letter-spacing:0}}h1{{font-size:{size}px;line-height:1.05;font-weight:800;letter-spacing:-.03em;margin-top:6px;text-wrap:balance}}.t p{{font-size:34px;line-height:1.35;color:#d5e0f4;margin-top:20px;text-wrap:pretty}}
ul{{position:absolute;left:56px;right:56px;bottom:84px;list-style:none;display:grid;grid-template-columns:repeat(7,1fr);border-top:2px solid #ffffff3d;padding-top:14px;text-align:center}}li{{padding:6px 0 8px}}li span{{display:block;font-size:24px;color:#a9badb}}li b{{font-size:38px;font-weight:700}}.re b{{color:#ff8f7a}}.out{{opacity:.5}}li.on{{background:#ff9a4d;border-radius:14px}}li.on span,li.on b{{color:#10192e}}
.f{{position:absolute;left:56px;right:56px;bottom:30px;display:flex;justify-content:space-between;align-items:baseline;font-size:26px;font-weight:700}}.f i{{font-style:normal;font-weight:400;font-size:19px;color:#93a5c8}}</style>
{back}<div class=d><b>{day.day}</b><p>{c(MO[day.month-1])}<i>{c(WD[day.weekday()]).lower()}</i></p></div><div class=l><img src="file://{at}/icon-512.png">ÁLEM 24</div>
<div class=t><div class=y>{year}<span>{c("Qaraqalpaqstan" if local else "Dúnya tariyxı")}</span></div><h1>{c(title)}</h1><p>{c(sub)}</p></div><ul>{week}</ul><div class=f><span>t.me/alem24_uz</span><i>{html.escape("Фото: " + credit if credit else "")}</i></div>''', W, H, path)
def text(day, m):
    c = lambda t: html.escape(cyr.cyr(t, (), m.get('cyr')), quote=False); part = lambda sign, name, L: [f'{sign} <b>{c(name)}</b>\n' + '\n'.join('• ' + c(x) for x in L)] if L else []
    return '\n\n'.join([f'🗓 <b>{day.day}-{c(MO[day.month-1])}. {c("Bul kúni ne bolǵan?")}</b>', *part('🎉', 'Belgili kún', m['days']), *part('🏠', 'Qaraqalpaqstan', m['home']), *part('🌍', 'Dúnya', m['world']),
        f'💬 {c("Rayonıńızdan shıqqan belgili adamdı bilesiz be? Atın hám tuwılǵan kúnin bizge jazıń")}: @alem24_xabar_bot', f'{c("Jazılıń")}: @alem24_uz'])
def step(pub):
    if pub.cfg.get('thisday') is not True or pub.cfg.get('live') is not True or pub.st.get('paused'): return
    from publish import Refused
    now = pub.io.now(); key = now.strftime('%Y-%m-%d'); f = pub.root + FILE; R = json.load(open(f)) if os.path.exists(f) else {}
    def save(msg): os.makedirs(pub.root + '/_state', exist_ok=True); json.dump(R, open(f, 'w')); pub.io.push(msg)
    if R.get('state') == 'sending': R['state'] = 'uncertain'; pub.alert(f'the post "This day" of {R["day"]}: a run ended while posting. Look at the channel. It will not be posted again.'); save('The post This day needs a look')
    if not FIRST <= now.hour < LAST or R.get('day') == key: return
    here = os.path.dirname(os.path.abspath(__file__)); m = json.load(open(here + '/thisday.json', encoding='utf-8')).get(now.strftime('%m-%d'))
    if not m: return
    img = tempfile.gettempdir() + '/alem24-thisday.jpg'
    try: draw(os.path.dirname(here), now.date(), m, img); t = text(now.date(), m)
    except Exception as x: print('The card This day was not made; the next run tries again:', type(x).__name__, x); return
    R.clear(); R.update(day=key, state='sending'); save(f'This day {key}: sending')
    try: R['message'] = pub.io.send(img, t, silent=True); R['state'] = 'posted'
    except Refused as x: R['state'] = 'refused'; pub.alert(f'the post "This day": Telegram refused it ({x})')
    except Exception as x: R['state'] = 'uncertain'; pub.alert(f'the post "This day": no clear answer from Telegram ({type(x).__name__}). Look at the channel. It will not be posted again.')
    save(f'This day {key}: {R["state"]}')
