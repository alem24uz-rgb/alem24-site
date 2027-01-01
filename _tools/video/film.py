"""Makes one short video of a story, 1080 x 1920: the ticking intro, the news with its photo, captions and voice, and the ending.
python3 film.py text SLUG WORK   writes what the voice has to say; python3 film.py make SLUG WORK OUT.mp4   needs s0.wav, s1.wav ... in WORK."""
import glob, html, json, math, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE + '/../..'); sys.path[:0] = [HERE, HERE + '/..']
import cyr, spoken, story
from PIL import Image, ImageDraw, ImageFilter
W, H, FPS = 1080, 1920, 30; BG = (11, 47, 102); BRAND = 'Álem jigirma tórt.'; END = 'Tolıq maǵlıwmat Álem jigirma tórt saytında!'
SAD = re.compile(r'qaytıs|óldi|óltir|soqqı|(?<!\w)urıs|apat|qulap|qurban|jaralan|jaraqat|kesellik|ebola|dawıl|órt(?!a)|hújim|partla|jarılıw|avariya|qamaq|jer silkin|suw bas', re.I)
def load(slug):
    m = story.parse(open(f'{ROOT}/_stories/{slug}.md', encoding='utf-8').read()); m['slug'] = slug; return m
def mood(m):
    if SAD.search(' '.join([m['title'], m['summary'], str(m.get('telegram_text'))])): return 'serious'
    return 'upbeat' if m['section'] in ('Sport', 'Ilim hám texnologiya') else 'calm'
def run(*a): subprocess.run(['ffmpeg', '-y', '-v', 'error', *a], check=True)
def dur(f): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]))
def draw(body, out, back=''):      # the browser draws all letters, with the site's own font
    css = open(ROOT + '/fonts.css').read().replace('url(/fonts/', f'url(file://{ROOT}/fonts/')
    with tempfile.TemporaryDirectory() as d:
        open(d + '/c.html', 'w').write(f'<!DOCTYPE html><meta charset=utf-8><style>{css}*{{margin:0;box-sizing:border-box}}body{{width:{W}px;height:{H}px;overflow:hidden;position:relative;color:#fff;font-family:"Libre Franklin";{back}}}{CSS}</style>{body}')
        c = os.environ.get('CHROME') or (glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome') + ['google-chrome'])[0]
        subprocess.run([c, '--headless=new', '--no-sandbox', '--allow-file-access-from-files', '--hide-scrollbars', '--window-size=1080,2100', '--default-background-color=00000000', '--virtual-time-budget=3000', f'--screenshot={d}/c.png', f'file://{d}/c.html'], check=True, capture_output=True, timeout=90)
        Image.open(d + '/c.png').convert('RGBA').crop((0, 0, W, H)).save(out)
CSS = '''.top{position:absolute;left:64px;right:64px;bottom:1420px}p{font-size:40px;font-weight:700;color:#ffb27a}h1{line-height:1.1;font-weight:800;letter-spacing:-.02em;margin-top:14px;text-wrap:balance}
.big{position:absolute;left:64px;right:64px;top:360px}.c{position:absolute;left:64px;right:150px;top:1310px;line-height:1.25;font-weight:600;text-wrap:balance}.c.low{top:1120px}i{position:absolute;right:0;font-style:normal;font-size:24px;background:#0b2f66;padding:8px 18px;max-width:1080px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
b{position:absolute;left:64px;top:1650px;font-size:58px;font-weight:800;letter-spacing:-.045em}s{position:absolute;left:330px;top:1672px;text-decoration:none;font-size:34px}u{position:absolute;width:1080px;text-align:center;text-decoration:none;letter-spacing:-.03em;line-height:1.1}'''
e = lambda x: re.sub(r'([^\s-]+-[^\s-]+)', r'<span style="white-space:nowrap">\1</span>', html.escape(str(x), quote=False))
size = lambda t, *L: next((s for n, s in L if len(t) < n), L[-1][1])
TRIM = 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse'
# The voice of a radio studio (Alimbek, 31 Dec 2026): no rumble, warm and deep below, no boxy middle, clear above, every word equally strong, soft s
RADIO = 'loudnorm=I=-20:TP=-3:LRA=11,aresample=48000,highpass=f=75,equalizer=f=130:t=q:w=0.9:g=4,equalizer=f=380:t=q:w=1.1:g=-3.5,acompressor=threshold=-26dB:ratio=3.5:attack=6:release=110:makeup=2.2,equalizer=f=3300:t=q:w=1:g=3.5,highshelf=f=9000:g=3,deesser=i=0.45:m=0.5:f=0.5,acompressor=threshold=-14dB:ratio=6:attack=2:release=60,alimiter=limit=0.9'
def said(m): return [spoken.spoken(x) for x in spoken.lines(m)]
def scene(m, L, wavs, w, tag='', first_caption=False):
    """One story: its photo, the title, the captions and the voice files a0.wav, a1.wav ... Gives the number of pictures and the time of each sentence."""
    slug, K, own, keep = m['slug'], len(L), m.get('cyr'), cyr.names(m); kr = lambda x: cyr.cyr(x, keep, own); p = lambda f: f'{w}/{tag}{f}'
    photo = f'{ROOT}/img/{slug}.jpg' if m.get('image_url') and os.path.exists(f'{ROOT}/img/{slug}.jpg') else None; title, sec = kr(m['title']), kr(m['section']); solid = 'background:#0b2f66;'; foot = '<b>ÁLEM 24</b><s>alem24.uz</s>'
    if photo:
        draw(f'<div class="top"><p>{e(sec)}</p><h1 style="font-size:{size(title, (45, 84), (62, 76), (999, 66))}px">{e(title)}</h1></div>{foot}', p('base.png'), solid)
        draw(f'<i style="top:1212px">{e(kr(m.get("image_caption") or ""))}. {e(m["image_author"])}</i>', p('credit.png'))
        im = Image.open(photo).convert('RGB'); r = max(3240 / im.width, 2160 / im.height); im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
        px, py = ([float(x) for x in re.findall(r'(\d+(?:\.\d+)?)%', str(m.get('image_position') or ''))] + [50, 50])[:2]; x, y = (im.width - 3240) * px / 100, (im.height - 2160) * py / 100; im.crop((round(x), round(y), round(x) + 3240, round(y) + 2160)).save(p('photo.jpg'), quality=93)
    else: draw(f'<div class="big"><p>{e(sec)}</p><h1 style="font-size:{size(title, (45, 118), (65, 102), (999, 88))}px">{e(title)}</h1></div>{foot}', p('base.png'), solid)
    caps = [kr(L[0]) if first_caption else ''] + [kr(x) for x in L[1:]]
    for k, t in enumerate(caps): draw(f'<div class="c{"" if photo else " low"}" style="font-size:{size(t, (95, 58), (150, 50), (999, 43))}px">{e(t)}</div>', p(f'c{k}.png'))
    # ---- the news
    t0, cues = 0, []
    for k in range(K): run('-i', wavs[k], '-af', TRIM + ',' + RADIO + ',apad=pad_dur=0.4', '-ar', '48000', '-ac', '1', p(f'a{k}.wav')); d = dur(p(f'a{k}.wav')); cues.append((t0, t0 + d)); t0 += d
    N = round((t0 + .25) * FPS); ins = ['-loop', '1', '-framerate', '30', '-i', p('base.png')]; F, last, first = '', '0:v', 1
    if photo:
        ins += ['-i', p('photo.jpg'), '-i', p('credit.png')]; F = f"[1:v]zoompan=z='1+0.09*on/{N}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={N}:s=1080x720:fps=30[p];[0:v][p]overlay=0:540[v0];[v0][2:v]overlay[b];"; last, first = 'b', 3
    for k, (a, b) in enumerate(cues): ins += ['-i', p(f'c{k}.png')]; F += f"[{last}][{k + first}:v]overlay=enable='gte(t,{a:.3f})*lt(t,{b if k < K - 1 else 999:.3f})'[o{k}];"; last = f'o{k}'
    run(*ins, '-filter_complex', F.rstrip(';'), '-map', f'[{last}]', '-frames:v', str(N), '-r', '30', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', p('m.mp4'))
    return N, cues
def sound(w, S, A, B, E, md, out):
    """Voice files with their times and loudness, the ticking intro, the music under the news and the lift at the end."""
    p = lambda f: f'{w}/{f}'; ms = lambda x: int(x * 1000); ins = ['-i', p('v.mp4')]; v = ''
    for k, (f, at, g) in enumerate(S): ins += ['-i', f]; v += f'[{k + 1}:a]aformat=channel_layouts=stereo,volume={g},adelay={ms(at)}:all=1[x{k}];'
    n = len(S) + 1; v += ''.join(f'[x{k}]' for k in range(len(S))) + f'amix={len(S)}:normalize=0,asplit[voc][key];'; ins += ['-i', p('intro.wav'), '-i', p(md + '.wav'), '-i', p('lift.wav')]; stop = E - A if md == 'serious' else B - A + .4      # sad news: the quiet music goes on to the end, without the happy lift
    v += f"[{n + 1}:a]aloop=-1:size=2e9,atrim=0:{stop:.3f},afade=t=in:d=0.6,afade=t=out:st={stop - .9:.3f}:d=0.9,volume=0.30,adelay={ms(A - .3)}:all=1[bed];[{n}:a]volume=0.75[in];[{n + 2}:a]volume={0 if md == 'serious' else .62},afade=t=out:st=3.4:d=1,adelay={ms(B - .9)}:all=1[li];[bed][li][in]amix=3:normalize=0[mus];[mus][key]sidechaincompress=threshold=0.05:ratio=5:attack=25:release=350[duck];[voc][duck]amix=2:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=9[a]"
    run(*ins, '-filter_complex', v, '-map', '0:v', '-map', '[a]', '-t', f'{E:.3f}', '-c:v', 'copy', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', p('tmp.mp4')); os.replace(p('tmp.mp4'), out)
def own(slug): f = f'{ROOT}/img/{slug}.mp4'; return f if os.path.exists(f) else None      # a video made by hand
def make(slug, w, out):
    if own(slug): import shutil; shutil.copy(own(slug), out); return
    m = load(slug); L = spoken.lines(m); K = len(L); p = lambda f: f'{w}/{f}'
    subprocess.run([sys.executable, HERE + '/music.py'], cwd=w, check=True)
    run('-i', p('brand.wav'), '-af', TRIM + ',' + RADIO, '-ar', '48000', '-ac', '1', p('vb.wav')); run('-i', p('end.wav'), '-af', TRIM + ',' + RADIO, '-ar', '48000', '-ac', '1', p('ve.wav'))
    ni, no = round(max(2.4, 1.05 + dur(p('vb.wav')) + .2) * FPS), round(max(3.4, .35 + dur(p('ve.wav')) + .9) * FPS); A = ni / FPS
    N, cues = scene(m, L, [p(f's{k}.wav') for k in range(K)], w); photo = os.path.exists(p('photo.jpg')); B = A + N / FPS; E = B + no / FPS
    brand(w, ni, no); open(p('l.txt'), 'w').write('file i.mp4\nfile m.mp4\nfile o.mp4\n'); run('-f', 'concat', '-i', p('l.txt'), '-c', 'copy', p('v.mp4'))
    md = mood(m); sound(w, [(p('vb.wav'), 1.0, 1.25)] + [(p(f'a{k}.wav'), A + cues[k][0] + .05, 1.2) for k in range(K)] + [(p('ve.wav'), B + .35, 1.3)], A, B, E, md, out)
    print(f'{slug}: {E:.1f} seconds, {md} music, {"photo" if photo else "headline"}')
def brand(w, ni, no, more=''):
    p = lambda f: f'{w}/{f}'; logo = Image.open(ROOT + '/icon-512.png').convert('RGBA').resize((620, 620), Image.LANCZOS); big = Image.new('RGBA', (660, 660)); ImageDraw.Draw(big).ellipse((0, 0, 659, 659), fill='white'); big.alpha_composite(logo, (20, 20))
    g = Image.new('L', (W // 8, H // 8), 0); ImageDraw.Draw(g).ellipse((12, 70, 122, 180), fill=150); base = Image.composite(Image.new('RGB', (W, H), (28, 88, 170)), Image.new('RGB', (W, H), BG), g.filter(ImageFilter.GaussianBlur(22)).resize((W, H)))
    for f, y, z, wt, c, t in (('n', 1290, 150, 800, '#fff', 'ÁLEM 24'), ('e1', 1240, 72, 600, '#fff', 'Толық мағлыўмат'), ('e2', 1340, 150, 800, '#ffb27a', 'alem24.uz')): draw(f'<u style="top:{y}px;font-size:{z}px;font-weight:{wt};color:{c}">{t}</u>', p(f + '.png'))
    if more: draw(f'<u style="top:1530px;font-size:58px;font-weight:700;color:#fff">{more}</u>', p('e3.png'))
    name, e1, e2 = (Image.open(p(f + '.png')) for f in ('n', 'e1', 'e2'))
    def film(out, n, frame):
        q = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for k in range(n): q.stdin.write(frame(k / FPS).convert('RGB').tobytes())
        q.stdin.close(); assert q.wait() == 0
    def fade(f, im, k, dy=0): im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * k))); f.paste(im, (0, dy), im)
    def pop(f, t, cy):
        L = big
        if .12 < t < .87:      # a light runs over the logo
            x = int(-300 + (t - .12) / .75 * 1300); s = Image.new('L', big.size, 0); ImageDraw.Draw(s).polygon([(x, 0), (x + 90, 0), (x - 110, 660), (x - 200, 660)], fill=120); L = Image.composite(Image.new('RGB', big.size, 'white'), big.convert('RGB'), s.filter(ImageFilter.GaussianBlur(14))); L.putalpha(big.getchannel('A'))
        s = 1 + .28 * math.exp(-t * 9) * math.cos(t * 22); L = L.resize((int(660 * s),) * 2, Image.LANCZOS); f.paste(L, ((W - L.width) // 2, cy - L.height // 2), L)
    def intro(t):
        cx, cy = W // 2, 860; f = base.copy() if t >= .84 else Image.new('RGB', (W, H), (7, 30, 68)); d = ImageDraw.Draw(f)
        if t < .84:
            c = int(255 * (.45 + .55 * math.exp(-(t if t < .42 else t - .42) * 7)))
            for k in range(12): a = math.pi * k / 6; r = 300 if k % 3 else 270; d.line((cx + r * math.sin(a), cy - r * math.cos(a), cx + 335 * math.sin(a), cy - 335 * math.cos(a)), fill=(c,) * 3, width=10 if k % 3 else 16)
            a = 2 * math.pi * (58 if t < .42 else 59) / 60; d.line((cx, cy, cx + 235 * math.sin(a), cy - 235 * math.cos(a)), fill=(255, 140, 40), width=14); d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=(255, 140, 40)); return f
        u = t - .84; r = 330 + u * 900; c = max(0, 1 - u * 1.7)
        if c: d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=tuple(int(b + (255 - b) * c * .6) for b in (20, 70, 140)), width=10)
        pop(f, u, cy)
        if u < .1: f = Image.blend(f, Image.new('RGB', (W, H), 'white'), .75 * (1 - u / .1))
        if u > .25: fade(f, name, min(1, (u - .25) / .2))
        return f
    def outro(t):
        f = base.copy(); pop(f, max(0, t - .05), 800)
        for im, s in ((e1, .45), (e2, .75), *([(Image.open(p('e3.png')), 1.1)] if more else [])):
            k = min(1, max(0, (t - s) / .25)); k = k * k * (3 - 2 * k)
            if k: fade(f, im, k, int(40 * (1 - k)))
        return f
    film(p('i.mp4'), ni, intro); film(p('o.mp4'), no, outro)
if __name__ == '__main__':
    do, slug, w = sys.argv[1:4]; os.makedirs(w, exist_ok=True)
    if do == 'text': json.dump(said(load(slug)), open(w + '/lines.json', 'w'), ensure_ascii=False, indent=1); print(open(w + '/lines.json').read())
    else: make(slug, w, sys.argv[4])
