"""The pictures and the sound of the evening video: every story only as a title, fast (Alimbek, 31 Dec 2026). A new photo jumps in, the title flies in, a counter and a line show how far we are."""
import html, math, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import cyr, film, spoken
from film import FPS, H, RADIO, ROOT, W, draw, dur, e, run, size
import re
HIT, SR, PH = 1.3, 48000, 1040; COLOR = {'Qaraqalpaqstan': '#ff9a4d', 'Ózbekstan': '#35c79a'}; WORLD = '#5fb0ff'; OGG = os.path.dirname(os.path.abspath(__file__)) + '/'; QUIET = 2.6; GAP = .12
def photo(m):
    f = f'{ROOT}/img/{m["slug"]}.jpg'; return f if m.get('image_url') and os.path.exists(f) else None
def crop(m, w, h):
    im = Image.open(photo(m)).convert('RGB'); r = max(w / im.width, h / im.height); im = im.resize((math.ceil(im.width * r), math.ceil(im.height * r)), Image.LANCZOS)
    px, py = ([float(x) for x in re.findall(r'(\d+(?:\.\d+)?)%', str(m.get('image_position') or ''))] + [50, 50])[:2]; x, y = int((im.width - w) * px / 100), int((im.height - h) * py / 100); return im.crop((x, y, x + w, y + h))
def marks(title, top, css, w, k, c, talk):
    """The word that is being said stands on a colour (Alimbek, 1 Jan 2027: words for people without sound). [(file, x, y, from, to)]. One more picture is drawn: every word as a block of its own colour, and under it the same title in dark letters."""
    T = []; h = 1576 - top
    def one(m): T.append(m[0]); i = len(T); return f'<span style="background:rgb({i * 5},{255 - i * 5},0);color:transparent">{m[0]}</span>'
    parts = re.split(r'(<[^>]+>)', title); blocks = ''.join(x if x.startswith('<') else re.sub(r'\S+', one, x) for x in parts); dark = re.sub(r'color:#\w+;?', '', title)
    if len(T) < 2 or len(T) > 45: return []
    box = lambda y, x, col: f'<div style="position:absolute;left:0;top:{y}px;width:1080px;height:{h}px;overflow:hidden"><h1 style="{css};top:6px;color:{col}">{x}</h1></div>'; f = f'{w}/n{k}-w.png'
    if 2 * h <= H: draw(re.sub(r'color:#\w+;?', '', box(0, blocks, 'transparent')) + box(h, dark, '#07193b'), f); im = Image.open(f); A, B = im.crop((0, 0, W, h)), im.crop((0, h, W, 2 * h))
    else: draw(re.sub(r'color:#\w+;?', '', box(0, blocks, 'transparent')), f); A = Image.open(f).crop((0, 0, W, h)); draw(box(0, dark, '#07193b'), f); B = Image.open(f).crop((0, 0, W, h))
    a = np.asarray(A).astype(int); L = [max(1.5, sum(len(spoken.words(x)) if x.isdigit() else len(x) for x in re.findall(r'\d+|[^\W\d]+', html.unescape(t)))) + (2 if re.search(r'[,:;.?!]$', t) else 0) for t in T]; total = sum(L); out = []; s = 0
    for i, v in enumerate(L, 1):
        ys, xs = np.nonzero((abs(a[..., 0] - i * 5) < 2) & (abs(a[..., 1] - 255 + i * 5) < 2) & (a[..., 3] > 250)); s0 = s; s += v
        if not len(xs): continue
        x0, y0, x1, y1 = max(0, xs.min() - 8), max(0, ys.min() - 2), min(W, xs.max() + 9), min(h, ys.max() + 3); q = Image.new('RGBA', (x1 - x0, y1 - y0)); ImageDraw.Draw(q).rounded_rectangle((0, 0, x1 - x0 - 1, y1 - y0 - 1), 12, fill=c); q.alpha_composite(B.crop((int(x0), int(y0), int(x1), int(y1)))); g = f'{w}/n{k}-w{i}.png'; q.save(g); out.append((g, int(x0), int(y0) + top, .06 + talk * s0 / total, .06 + talk * s / total))
    os.remove(f); return out
def scene(m, k, n, secs, w, late=0, talk=0, head=False):
    """One title. k of n (late: a story that came after the script, without a voice); exactly round(secs * 30) pictures."""
    p = lambda f: f'{w}/n{k}-{f}'; N = round(secs * FPS); kr = lambda x: cyr.cyr(x, cyr.names(m), m.get('cyr')); c = COLOR.get(m['section'], WORLD); title = e(kr(m['title'])); ph = photo(m); sad = film.mood(m) == 'serious'
    title = re.sub(r'(?<![\w&#])(\d+(?:[ \u00a0,.:–-]\d+)*%?)', rf'<span style="color:{c};white-space:nowrap">\1</span>', title) if not re.search(r'<span', title) else title; top = 1130 if ph else 520
    raw = title; num = f'+{late}' if late else f'{k}<span style="opacity:.6;font-size:34px"> / {n}</span>'; tag = ' · ' + cyr.cyr('sońǵı jańalıq') if late else ' · ' + cyr.cyr('bas jańalıq') if head else ''
    credit = f'<i style="top:{PH - 128}px;font-size:22px;background:rgba(7,30,68,.78)">Фото: {e(m["image_author"])}. {e(kr(m.get("image_caption") or ""))}</i>' if ph else ''
    draw(f'{credit}<div style="position:absolute;left:64px;top:{top - 92}px;background:{c};color:#07193b;font-size:38px;font-weight:800;padding:10px 24px;border-radius:12px">{e(kr(m["section"]))}{tag}</div><div style="position:absolute;right:64px;top:{top - 88}px;font-size:46px;font-weight:800">{num}</div>'
         f'<h1 style="position:absolute;left:64px;right:90px;top:{top + 6}px;font-size:{size(m["title"], (45, 92), (62, 78), (999, 70)) if ph else size(m["title"], (45, 128), (65, 112), (999, 96))}px">{title}</h1><div style="position:absolute;left:0;top:1580px;height:12px;width:1080px;background:#ffffff26"></div><div style="position:absolute;left:0;top:1580px;height:12px;width:{min(1080, 1080 * k / n):.0f}px;background:{c}"></div><b>ÁLEM 24</b><s>alem24.uz</s>', p('all.png'))
    a = Image.open(p('all.png')); box = (0, top + 2, W, 1576); a.crop(box).save(p('t.png')); a.paste((0, 0, 0, 0), box); g = Image.new('RGBA', (W, H))      # the title lies apart: it flies in
    if ph:
        s = np.zeros((H, W, 4), 'u1'); s[..., :3] = film.BG; s[PH - 260:PH, :, 3] = (np.linspace(0, 1, 260) ** 1.5 * 255).astype('u1')[:, None]; g = Image.fromarray(s)
    g.alpha_composite(a); g.save(p('o.png')); bg = Image.new('RGB', (W, H), film.BG)
    if not ph: d = ImageDraw.Draw(bg); d.ellipse((560, 900, 1500, 1840), fill=(20, 66, 136)); d.ellipse((-420, -260, 420, 580), fill=(16, 57, 120)); bg = bg.filter(ImageFilter.GaussianBlur(60))
    bg.save(p('bg.png')); still = lambda f: ['-loop', '1', '-framerate', '30', '-i', p(f)]; ins = still('bg.png') + still('o.png') + still('t.png'); F, last = '', '0:v'
    if ph:
        crop(m, 2160, PH * 2).save(p('p.jpg'), quality=92); ins += ['-i', p('p.jpg')]; jump = .05 if sad else .22; flash = '' if sad or head else ',fade=t=in:st=0:d=0.16:color=white'
        F = f"[3:v]zoompan=z='1.03+{jump}*exp(-on/4)+0.07*on/{N}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={N}:s=1080x{PH}:fps=30{flash}[p];[0:v][p]overlay=0:0[b];"; last = 'b'
    F += f"[{last}][1:v]overlay=0:0[c];[c][2:v]overlay=x='{0 if sad or head else 900}*exp(-t*15)':y={box[1]}[o]"
    css = f'position:absolute;left:64px;right:90px;font-size:{size(m["title"], (45, 92), (62, 78), (999, 70)) if ph else size(m["title"], (45, 128), (65, 112), (999, 96))}px'; M = []
    if talk and not sad:      # sad news stays quiet
        try: M = marks(raw, top, css, w, k, c, talk)
        except Exception as x: print(f'title {k}: no marked words ({type(x).__name__})')
    for i, (f, x, y, a_, b_) in enumerate(M): F += f";[{'o' if not i else f'w{i - 1}'}][{len([z for z in ins if z == '-i'])}:v]overlay=x='{x}+{0 if head else 900}*exp(-t*15)':y={y}:enable='gte(t,{a_:.3f})*lt(t,{b_:.3f})'[w{i}]"; ins += ['-i', f]
    run(*ins, '-filter_complex', F, '-map', f'[w{len(M) - 1}]' if M else '[o]', '-frames:v', str(N), '-r', '30', '-threads', '2', '-c:v', 'libx264', '-crf', '23', '-maxrate', '1350k', '-bufsize', '2700k', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', p('m.mp4'))
    for f, *_ in M: os.remove(f)
    for f in ('all.png', 't.png', 'o.png', 'bg.png', 'p.jpg'):
        if os.path.exists(p(f)): os.remove(p(f))
    return f'n{k}-m.mp4'
def tomorrow(x, secs, w):
    """The weather of tomorrow in Nókis city, before the sign-off (Alimbek, 1 Jan 2027)."""
    import weather
    p = lambda f: f'{w}/{f}'; N = round(secs * FPS); t = lambda v: ('−' if v < 0 else '+' if v else '') + f'{abs(v)}°'; u = lambda y, z, c, s: f'<u style="top:{y}px;font-size:{z}px;font-weight:800;color:{c}">{s}</u>'; k = lambda s: e(cyr.cyr(s)); cold = x['max'] <= 0
    bg = Image.new('RGB', (W, H), film.BG); d = ImageDraw.Draw(bg); d.ellipse((140, 460, 940, 1260), fill=(40, 110, 205) if cold else (200, 120, 50)); bg.filter(ImageFilter.GaussianBlur(150)).save(p('wb.png'))
    draw(u(330, 110, '#ffb27a', k('Erteń')) + u(470, 62, '#fff', k('Nókis qalası')) + u(1180, 64, '#fff', k(weather.WORDS[x['s']])) + f'<u style="top:1290px;font-size:54px;font-weight:700;color:#bcd4f5">{k("túnde")} {t(x["min"])}</u><u style="top:1590px;font-size:24px;font-weight:500;color:#ffffffa0">MET Norway, CC BY 4.0</u><b>ÁLEM 24</b><s>alem24.uz</s>', p('w1.png'))
    draw(u(650, 380, '#fff', t(x['max'])) + f'<u style="top:600px;font-size:48px;font-weight:700;color:#bcd4f5">{k("kúndiz")}</u>', p('w2.png'))
    run('-loop', '1', '-framerate', '30', '-i', p('wb.png'), '-loop', '1', '-framerate', '30', '-i', p('w1.png'), '-loop', '1', '-framerate', '30', '-i', p('w2.png'), '-filter_complex', "[0:v][1:v]overlay=0:0[a];[a][2:v]overlay=x=0:y='260*exp(-t*12)'[o]", '-map', '[o]', '-frames:v', str(N), '-r', '30', '-c:v', 'libx264', '-crf', '21', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', p('wx.mp4')); return 'wx.mp4'
def opening(S, name, day, w, n, card):
    """The photos of the day run by, the logo hits, then the name of the programme, the day and a counter that runs up. card: when the counter starts."""
    p = lambda f: f'{w}/{f}'; P = [crop(m, W, H).filter(ImageFilter.GaussianBlur(2)) for m in S if photo(m) and film.mood(m) != 'serious'][:5]; P = [Image.blend(x, Image.new('RGB', (W, H), film.BG), .35) for x in P]
    logo = Image.open(ROOT + '/icon-512.png').convert('RGBA').resize((520, 520), Image.LANCZOS); big = Image.new('RGBA', (556, 556)); ImageDraw.Draw(big).ellipse((0, 0, 555, 555), fill='white'); big.alpha_composite(logo, (18, 18))
    g = Image.new('L', (W // 8, H // 8), 0); ImageDraw.Draw(g).ellipse((5, 30, 130, 155), fill=170); base = Image.composite(Image.new('RGB', (W, H), (30, 96, 190)), Image.new('RGB', (W, H), film.BG), g.filter(ImageFilter.GaussianBlur(22)).resize((W, H)))
    u = lambda y, z, c, t: f'<u style="top:{y}px;font-size:{z}px;font-weight:800;color:{c}">{t}</u>'
    draw(u(1010, 150, '#fff', 'ÁLEM 24'), p('x1.png')); draw(u(1010, 122, '#fff', e(name)) + u(1160, 62, '#ffb27a', e(day)), p('x2.png')); draw(u(1520, 74, '#fff', cyr.cyr('jańalıq')), p('x3.png'))
    draw(''.join(f'<div style="position:absolute;left:{i * 100}px;top:0;width:100px;text-align:center;font-size:150px;line-height:200px;font-weight:800;color:#ffb27a">{i}</div>' for i in range(10)), p('x0.png')); X = [Image.open(p(f'x{i}.png')) for i in range(4)]; D = [X[0].crop((i * 100, 0, i * 100 + 100, 200)).resize((130, 260), Image.LANCZOS) for i in range(10)]; many = len(S)
    def on(f, im, k, dx=0, dy=0):
        if k <= 0: return
        if k < 1: im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * k)))
        f.paste(im, (int(dx), int(dy)), im)
    def frame(t):
        if t < HIT:
            i = min(int(t / HIT * max(1, len(P))), len(P) - 1); v = t / HIT * max(1, len(P)) - i; f = (P[i] if P else base); z = 1 + .18 * math.exp(-v * 5) + .05 * v; q = f.resize((int(W * z), int(H * z)), Image.BILINEAR); f = q.crop(((q.width - W) // 2, (q.height - H) // 2, (q.width - W) // 2 + W, (q.height - H) // 2 + H)); d = ImageDraw.Draw(f); d.rectangle((0, 1580, int(W * t / HIT), 1592), fill=(255, 154, 77)); return f
        v = t - HIT; f = base.copy(); d = ImageDraw.Draw(f)
        for s in (0, .18):
            r = 280 + max(0, v - s) * 1300; c = max(0, 1 - (v - s) * 1.6)
            if v > s and c: d.ellipse((540 - r, 640 - r, 540 + r, 640 + r), outline=tuple(int(a + (255 - a) * c * .6) for a in (24, 80, 160)), width=12)
        z = 1 + .5 * math.exp(-v * 10) * math.cos(v * 20); L = big.resize((int(556 * z),) * 2, Image.BILINEAR); f.paste(L, (540 - L.width // 2, 640 - L.height // 2), L); y = t - card
        if y < 0: on(f, X[1], min(1, max(0, v - .12) / .12), 0, 120 * math.exp(-max(0, v - .12) * 14))
        else:
            on(f, X[2], min(1, y / .1), 0, 120 * math.exp(-y * 14)); q = min(1, max(0, y - .15) / 1.1); num = str(round(many * (1 - (1 - q) ** 3)))
            for i, c in enumerate(num): f.paste(D[int(c)], (540 - 65 * len(num) + 130 * i, 1275), D[int(c)])
            on(f, X[3], min(1, y / .2))
        return Image.blend(f, Image.new('RGB', (W, H), 'white'), .8 * (1 - v / .14)) if v < .14 else f
    q = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '21', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', p('i.mp4')], stdin=subprocess.PIPE)
    for k in range(n): q.stdin.write(frame(k / FPS).convert('RGB').tobytes())
    q.stdin.close(); assert q.wait() == 0
def wav(f, ch=2): return np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', f, '-f', 'f32le', '-ac', str(ch), '-ar', str(SR), '-']), '<f4').reshape(-1, ch).T.copy()
def sound(w, V, C, B, E, sad, out, T0=0):
    """V: voice files with their times. C: (time of a new picture, 'pop', 'hit' or 'soft'). B: the end card, E: the end."""
    p = lambda f: f'{w}/{f}'; n = int(E * SR); voc, bed, fx = np.zeros((2, n)), np.zeros((2, n)), np.zeros((2, n))
    def put(L, x, at, g):
        i = int(at * SR); s = max(0, -i); i = max(0, i); k = min(x.shape[1] - s, n - i)
        if k > 0: L[:, i:i + k] += x[:, s:s + k] * g
    for f, at in V: x = wav(f, 1); a = np.abs(x); x *= .13 / max(1e-3, np.sqrt(np.mean(x[a > a.max() * .06] ** 2))); put(voc, np.repeat(x, 2, 0), at, 1)      # every line equally loud
    m = wav(OGG + 'theme.ogg'); a, z = int((T0 + HIT + 2) * SR), int((E if sad else B + .75) * SR); r = np.tile(m, (1, (z - a) // m.shape[1] + 1))[:, :z - a]; r[:, -int(.8 * SR):] *= np.linspace(1, 0, int(.8 * SR)); bed[:, a:z] = r * .3
    put(bed, wav(OGG + 'sting.ogg'), T0, .62); W_ = {f: wav(OGG + f + '.ogg') for f in ('whoosh', 'boom', 'last', 'ding0', 'ding1', 'ding2', 'ding3')}
    for q, (at, kind) in enumerate(C):
        put(fx, W_['whoosh'], at - .27, .05 if kind == 'soft' else .11)
        if kind != 'soft': put(fx, W_[f'ding{q % 4}'], at, .17)      # a small bright bell, one step higher each time
        if kind == 'hit': put(fx, W_['boom'], at, .45)
    if not sad: put(bed, W_['last'], B - .9, .6)
    s = 480; v = np.sqrt(np.add.reduceat((voc ** 2).mean(0), np.arange(0, n, s)) / s) > .012; g, G = 0., np.zeros(len(v))      # the music steps back while somebody speaks
    for i, on in enumerate(v): g += ((1. if on else 0.) - g) * (.35 if on else .035); G[i] = g
    G = np.interp(np.arange(n), np.arange(len(G)) * s, G); mix = voc * 2.3 + (bed * (1 - .6 * G) + fx * (1 - .35 * G)) * .8; mix.T.astype('<f4').tofile(p('mix.raw'))
    run('-i', p('v.mp4'), '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', p('mix.raw'), '-map', '0:v', '-map', '1:a', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-t', f'{E:.3f}', '-c:v', 'copy', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', p('tmp.mp4')); os.replace(p('tmp.mp4'), out); os.remove(p('mix.raw'))
def make(S, name, day, w, out, fast, late=(), sky=None):
    """S: the stories. w has s0.wav (greeting), s1.wav ... (titles), then the name of the site, the last sentence and, with sky, the weather. The first story opens the video, before the logo (Alimbek, 1 Jan 2027). fast: how much quicker the voice may be, at most."""
    gap = .3 if fast <= 1 else GAP      # a real voice is not made quicker, and it may breathe (Alimbek, 31 Dec 2026)
    p = lambda f: f'{w}/{f}'; n = len(S); K = n + 3 + bool(sky); raw = [p(f's{i}.wav') for i in range(K)]
    with ThreadPoolExecutor(4) as T:
        list(T.map(lambda i: run('-i', raw[i], '-af', film.TRIM, '-ar', '48000', '-ac', '1', p(f'q{i}.wav')), range(K))); D = [dur(p(f'q{i}.wav')) for i in range(K)]; brand, end = D[n + 1], D[n + 2]; fixed = HIT + .1 + brand + .15 + .25 + .35 + end + .9 + n * gap
        x = min(fast, max(1.06, sum(D[:n + 1]) / max(20, 176 - fixed)))      # under three minutes if it can be (a YouTube Short), but never too quick to understand
        list(T.map(lambda i: run('-i', p(f'q{i}.wav'), '-af', f'atempo={x:.4f},{RADIO}', '-ar', '48000', p(f'a{i}.wav')), range(n + 1))); list(T.map(lambda i: (run('-i', p(f'q{i}.wav'), '-af', RADIO, '-ar', '48000', p(f'r{i}.wav')), os.replace(p(f'r{i}.wav'), p(f'q{i}.wav'))), range(n + 1, K))); D[:n + 1] = [dur(p(f'a{i}.wav')) for i in range(n + 1)]
        nh = round((D[1] + .35) * FPS); T0 = nh / FPS; V = [(p('a1.wav'), .06)]; C = [(0, 'hit' if film.mood(S[0]) != 'serious' else 'soft')]; jobs = [T.submit(scene, S[0], 1, n, T0, w, 0, D[1], True)]; old = None
        card = HIT + .1 + brand + .1; ni = round((card + .05 + max(D[0], 1.4) + .2) * FPS); at = T0 + ni / FPS; V += [(p(f'q{n + 1}.wav'), T0 + HIT + .1), (p('a0.wav'), T0 + card + .05)]
        for k, m in enumerate(S[1:], 2):
            f = round((D[k] + gap) * FPS); home = m['section'] if m['section'] in COLOR else 'world'; C.append((at, 'soft' if film.mood(m) == 'serious' else 'hit' if home != old else 'pop')); old = home; V.append((p(f'a{k}.wav'), at + .06)); jobs.append(T.submit(scene, m, k, n, f / FPS, w, 0, D[k])); at += f / FPS
        for q, m in enumerate(late, 1): C.append((at, 'soft' if film.mood(m) == 'serious' else 'hit' if q == 1 else 'pop')); f = round(QUIET * FPS); jobs.append(T.submit(scene, m, n + q, n, f / FPS, w, q)); at += f / FPS      # came after the script: only to read, with the music
        if sky: f = round((D[n + 3] + .5) * FPS); C.append((at, 'pop')); V.append((p(f'q{n + 3}.wav'), at + .1)); jobs.append(T.submit(tomorrow, sky, f / FPS, w)); at += f / FPS
        no = round((.35 + end + .9) * FPS); film.brand(w, 1, no, 'Жазылың: @alem24_uz'); opening(S, name, day, w, ni, card); files = [j.result() for j in jobs]; files = [files[0], 'i.mp4', *files[1:], 'o.mp4']
    open(p('l.txt'), 'w').write(''.join(f'file {f}\n' for f in files)); run('-f', 'concat', '-i', p('l.txt'), '-c', 'copy', p('v.mp4')); E = at + no / FPS; V.append((p(f'q{n + 2}.wav'), at + .35)); sad = film.mood((*S, *late)[-1]) == 'serious'
    sound(w, V, C, at, E, sad, out, T0); print(f'{n} titles and {len(late)} late ones, {E:.0f} seconds, the voice {x:.2f} times as quick, {os.path.getsize(out) / 1e6:.0f} MB')
