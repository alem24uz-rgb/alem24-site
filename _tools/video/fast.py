"""The pictures and the sound of the evening video: every story only as a title, fast (Alimbek, 31 Dec 2026). A new photo jumps in, the title flies in, a counter and a line show how far we are."""
import math, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import cyr, film
from film import FPS, H, RADIO, ROOT, W, draw, dur, e, run, size
import re
HIT, SR, PH = 1.3, 48000, 1040; COLOR = {'Qaraqalpaqstan': '#ff9a4d', 'Ózbekstan': '#35c79a'}; WORLD = '#5fb0ff'; OGG = os.path.dirname(os.path.abspath(__file__)) + '/'; QUIET = 2.6; GAP = .12
def photo(m):
    f = f'{ROOT}/img/{m["slug"]}.jpg'; return f if m.get('image_url') and os.path.exists(f) else None
def crop(m, w, h):
    im = Image.open(photo(m)).convert('RGB'); r = max(w / im.width, h / im.height); im = im.resize((math.ceil(im.width * r), math.ceil(im.height * r)), Image.LANCZOS)
    px, py = ([float(x) for x in re.findall(r'(\d+(?:\.\d+)?)%', str(m.get('image_position') or ''))] + [50, 50])[:2]; x, y = int((im.width - w) * px / 100), int((im.height - h) * py / 100); return im.crop((x, y, x + w, y + h))
def scene(m, k, n, secs, w, late=0):
    """One title. k of n (late: a story that came after the script, without a voice); exactly round(secs * 30) pictures."""
    p = lambda f: f'{w}/n{k}-{f}'; N = round(secs * FPS); kr = lambda x: cyr.cyr(x, cyr.names(m), m.get('cyr')); c = COLOR.get(m['section'], WORLD); title = e(kr(m['title'])); ph = photo(m); sad = film.mood(m) == 'serious'
    title = re.sub(r'(?<![\w&#])(\d+(?:[ \u00a0,.:–-]\d+)*%?)', rf'<span style="color:{c};white-space:nowrap">\1</span>', title) if not re.search(r'<span', title) else title; top = 1130 if ph else 520
    num = f'+{late}' if late else f'{k}<span style="opacity:.6;font-size:34px"> / {n}</span>'; tag = ' · ' + cyr.cyr('sońǵı jańalıq') if late else ''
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
        crop(m, 2160, PH * 2).save(p('p.jpg'), quality=92); ins += ['-i', p('p.jpg')]; jump = .05 if sad else .22; flash = '' if sad else ',fade=t=in:st=0:d=0.16:color=white'
        F = f"[3:v]zoompan=z='1.03+{jump}*exp(-on/4)+0.07*on/{N}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={N}:s=1080x{PH}:fps=30{flash}[p];[0:v][p]overlay=0:0[b];"; last = 'b'
    F += f"[{last}][1:v]overlay=0:0[c];[c][2:v]overlay=x='{0 if sad else 900}*exp(-t*15)':y={box[1]}[o]"
    run(*ins, '-filter_complex', F, '-map', '[o]', '-frames:v', str(N), '-r', '30', '-threads', '2', '-c:v', 'libx264', '-crf', '23', '-maxrate', '1350k', '-bufsize', '2700k', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', p('m.mp4'))
    for f in ('all.png', 't.png', 'o.png', 'bg.png', 'p.jpg'):
        if os.path.exists(p(f)): os.remove(p(f))
    return f'n{k}-m.mp4'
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
def sound(w, V, C, B, E, sad, out):
    """V: voice files with their times. C: (time of a new picture, 'pop', 'hit' or 'soft'). B: the end card, E: the end."""
    p = lambda f: f'{w}/{f}'; n = int(E * SR); voc, bed, fx = np.zeros((2, n)), np.zeros((2, n)), np.zeros((2, n))
    def put(L, x, at, g):
        i = int(at * SR); s = max(0, -i); i = max(0, i); k = min(x.shape[1] - s, n - i)
        if k > 0: L[:, i:i + k] += x[:, s:s + k] * g
    for f, at in V: x = wav(f, 1); a = np.abs(x); x *= .13 / max(1e-3, np.sqrt(np.mean(x[a > a.max() * .06] ** 2))); put(voc, np.repeat(x, 2, 0), at, 1)      # every line equally loud
    m = wav(OGG + 'theme.ogg'); a, z = int((HIT + 2) * SR), int((E if sad else B + .75) * SR); r = np.tile(m, (1, (z - a) // m.shape[1] + 1))[:, :z - a]; r[:, -int(.8 * SR):] *= np.linspace(1, 0, int(.8 * SR)); bed[:, a:z] = r * .3
    put(bed, wav(OGG + 'sting.ogg'), 0, .62); W_ = {f: wav(OGG + f + '.ogg') for f in ('whoosh', 'boom', 'last', 'ding0', 'ding1', 'ding2', 'ding3')}
    for q, (at, kind) in enumerate(C):
        put(fx, W_['whoosh'], at - .27, .05 if kind == 'soft' else .11)
        if kind != 'soft': put(fx, W_[f'ding{q % 4}'], at, .17)      # a small bright bell, one step higher each time
        if kind == 'hit': put(fx, W_['boom'], at, .45)
    if not sad: put(bed, W_['last'], B - .9, .6)
    s = 480; v = np.sqrt(np.add.reduceat((voc ** 2).mean(0), np.arange(0, n, s)) / s) > .012; g, G = 0., np.zeros(len(v))      # the music steps back while somebody speaks
    for i, on in enumerate(v): g += ((1. if on else 0.) - g) * (.35 if on else .035); G[i] = g
    G = np.interp(np.arange(n), np.arange(len(G)) * s, G); mix = voc * 2.3 + (bed * (1 - .6 * G) + fx * (1 - .35 * G)) * .8; mix.T.astype('<f4').tofile(p('mix.raw'))
    run('-i', p('v.mp4'), '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', p('mix.raw'), '-map', '0:v', '-map', '1:a', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-t', f'{E:.3f}', '-c:v', 'copy', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', p('tmp.mp4')); os.replace(p('tmp.mp4'), out); os.remove(p('mix.raw'))
def make(S, name, day, w, out, fast, late=()):
    """S: the stories. w has s0.wav (greeting), s1.wav ... (titles), then the name of the site and the last sentence. fast: how much quicker the voice may be, at most."""
    gap = .3 if fast <= 1 else GAP      # a real voice is not made quicker, and it may breathe (Alimbek, 31 Dec 2026)
    p = lambda f: f'{w}/{f}'; n = len(S); K = n + 3; raw = [p(f's{i}.wav') for i in range(K)]
    with ThreadPoolExecutor(4) as T:
        list(T.map(lambda i: run('-i', raw[i], '-af', film.TRIM, '-ar', '48000', '-ac', '1', p(f'q{i}.wav')), range(K))); D = [dur(p(f'q{i}.wav')) for i in range(K)]; brand, end = D[n + 1], D[n + 2]; fixed = HIT + .1 + brand + .15 + .25 + .35 + end + .9 + n * gap
        x = min(fast, max(1.06, sum(D[:n + 1]) / max(20, 176 - fixed)))      # under three minutes if it can be (a YouTube Short), but never too quick to understand
        list(T.map(lambda i: run('-i', p(f'q{i}.wav'), '-af', f'atempo={x:.4f},{RADIO}', '-ar', '48000', p(f'a{i}.wav')), range(n + 1))); list(T.map(lambda i: (run('-i', p(f'q{i}.wav'), '-af', RADIO, '-ar', '48000', p(f'r{i}.wav')), os.replace(p(f'r{i}.wav'), p(f'q{i}.wav'))), (n + 1, n + 2))); D[:n + 1] = [dur(p(f'a{i}.wav')) for i in range(n + 1)]
        card = HIT + .1 + brand + .1; ni = round((card + .05 + max(D[0], 1.4) + .2) * FPS); at = ni / FPS; V = [(p(f'q{n + 1}.wav'), HIT + .1), (p('a0.wav'), card + .05)]; C, jobs, old = [], [], None
        for k, m in enumerate(S, 1):
            f = round((D[k] + gap) * FPS); home = m['section'] if m['section'] in COLOR else 'world'; C.append((at, 'soft' if film.mood(m) == 'serious' else 'hit' if home != old else 'pop')); old = home; V.append((p(f'a{k}.wav'), at + .06)); jobs.append(T.submit(scene, m, k, n, f / FPS, w)); at += f / FPS
        for q, m in enumerate(late, 1): C.append((at, 'soft' if film.mood(m) == 'serious' else 'hit' if q == 1 else 'pop')); f = round(QUIET * FPS); jobs.append(T.submit(scene, m, n + q, n, f / FPS, w, q)); at += f / FPS      # came after the script: only to read, with the music
        no = round((.35 + end + .9) * FPS); film.brand(w, 1, no, 'Жазылың: @alem24_uz'); opening(S, name, day, w, ni, card); files = ['i.mp4'] + [j.result() for j in jobs] + ['o.mp4']
    open(p('l.txt'), 'w').write(''.join(f'file {f}\n' for f in files)); run('-f', 'concat', '-i', p('l.txt'), '-c', 'copy', p('v.mp4')); E = at + no / FPS; V.append((p(f'q{n + 2}.wav'), at + .35)); sad = film.mood((*S, *late)[-1]) == 'serious'
    sound(w, V, C, at, E, sad, out); print(f'{n} titles and {len(late)} late ones, {E:.0f} seconds, the voice {x:.2f} times as quick, {os.path.getsize(out) / 1e6:.0f} MB')
