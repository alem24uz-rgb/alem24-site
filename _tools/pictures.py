"""Checks a photo, and draws the blue ÁLEM 24 picture for a story without a photo."""
import html, io, json, math, os, re, subprocess, tempfile
from PIL import Image, ImageOps
def save_photo(data, path):
    try: im = Image.open(io.BytesIO(data)); im.load()
    except Exception: raise ValueError('the photo file is broken')
    im = ImageOps.exif_transpose(im).convert('RGB')
    if im.width < 800 or im.height < 500: raise ValueError(f'the photo is too small ({im.width}x{im.height})')
    im.thumbnail((1600, 1600)); im.save(path, 'JPEG', quality=84)
# The card of a story without a photo (Alimbek, 31 Dec 2026): a globe of dots, our name in the corner, an orange line and the headline with its first words in light blue.
COLOURS = {'Ekonomika': ('#0a4a5c', '#031a2a'), 'Sport': ('#0f5a48', '#03211f'), 'Ilim hám texnologiya': ('#3a2a8c', '#0d0a33'), 'Densawlıq': ('#0b5a78', '#032436'), 'Paydalı': ('#1b56c9', '#08184a'), 'Qaraqalpaqstan': ('#0b5a8c', '#05203f'), 'Экономика': ('#0a4a5c', '#031a2a'), 'Спорт': ('#0f5a48', '#03211f'), 'Илим ҳәм технология': ('#3a2a8c', '#0d0a33'), 'Денсаўлық': ('#0b5a78', '#032436'), 'Пайдалы': ('#1b56c9', '#08184a'), 'Қарақалпақстан': ('#0b5a8c', '#05203f')}
HOME = (59.6, 42.5)
PLACES = [('túrkiya түркия', 33, 39), ('kuba куба', -79, 22), ('aqsh ақш tramp трамп', -95, 39), ('rossiya россия moskva москва putin путин', 45, 56), ('ukraina украина kiev киев', 31, 49), ('qıtay қытай pekin пекин', 105, 35), ('hindstan ҳиндстан kashmir кашмир', 78, 23), ('iran иран', 53, 32), ('izrail израиль gaza газа livan ливан', 35, 32), ('evropa европа germaniya германия franciya франция', 10, 49), ('britaniya британия london лондон', -1, 52), ('koreya корея', 127, 38), ('yaponiya япония', 138, 36), ('qazaqstan қазақстан', 68, 48), ('qırǵız қырғыз', 74, 41), ('tájik тәжик', 70, 38.5), ('túrkmen түркмен', 59, 39), ('ózbek өзбек tashkent ташкент', 66, 41), ('awǵan аўған', 66, 34), ('kongo конго afrika африка', 22, 0), ('braziliya бразилия', -52, -12), ('venesuela венесуэла', -66, 7), ('avstraliya австралия', 134, -25)]
def globe(title, r):
    """The dots of the land, seen from above the place that the headline names, and one or two lines from home. No borders are drawn."""
    low, seed = title.lower(), sum(map(ord, title)); spot = next(((lo, la) for words, lo, la in PLACES if any(re.search(r'(?<!\w)' + w, low) for w in words.split())), None)
    c = (spot[0], max(-20, min(34, spot[1] - 9))) if spot else (HOME[0] - 14 + seed % 14, 32); rad = math.radians; sin0, cos0 = math.sin(rad(c[1])), math.cos(rad(c[1]))
    def see(lo, la):
        a, d = rad(la), rad(lo - c[0]); k = sin0 * math.sin(a) + cos0 * math.cos(a) * math.cos(d); return r * math.cos(a) * math.sin(d), -r * (cos0 * math.sin(a) - sin0 * math.cos(a) * math.cos(d)), k
    out = []
    for lo, la in json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/globe.json')):
        x, y, k = see(lo, la)
        if k > .07: out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * .0062 * (.45 + .6 * k):.2f}" fill-opacity="{.25 + .75 * k:.2f}"/>')
    ends = [spot] if spot else [[(-.1, 51.5), (37.6, 55.7), (28.9, 41)][seed % 3], [(77, 28), (116, 40), (55, 25)][seed // 3 % 3]]; line = []
    vec = lambda lo, la: (math.cos(rad(la)) * math.cos(rad(lo)), math.cos(rad(la)) * math.sin(rad(lo)), math.sin(rad(la)))
    for e in ends:
        A, B = vec(*HOME), vec(*e); w = math.acos(max(-1, min(1, sum(p * q for p, q in zip(A, B))))); P = []
        for i in range(41):
            t = i / 40; v = [(math.sin((1 - t) * w) * p + math.sin(t * w) * q) / math.sin(w) for p, q in zip(A, B)] if w > .01 else A; x, y, k = see(math.degrees(math.atan2(v[1], v[0])), math.degrees(math.asin(max(-1, min(1, v[2]))))); h = 1 + math.sin(math.pi * t) * w * .22
            if k > .02 or not P: P.append((x * h, y * h, k))
        if see(*HOME)[2] > .15 and w > .05: line.append('<path d="M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y, k in P) + f'" fill="none" stroke="#ff9a4d" stroke-width="{r * .007:.1f}" stroke-linecap="round"/>')
        for q in (HOME, e):
            x, y, k = see(*q)
            if k > .15: line.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * .032:.1f}" fill="#ff9a4d" fill-opacity=".28"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{r * .014:.1f}" fill="#ffd9b8"/>')
    return ''.join(out), ''.join(line)
def first(title):
    """The first words, for the light blue: what stands in quotes, else one word, or two when the first is short."""
    m = re.match(r'«[^»]{2,30}»\S*', title)
    if m: return m.group()
    w = title.split(' '); n = 2 if len(w) > 3 and (len(w[0]) < 5 or w[0] in ('Жасалма', 'Jasalma')) else 1; return ' '.join(w[:n])
def shot(page, W, H, path):
    with tempfile.TemporaryDirectory() as d:
        open(d + '/c.html', 'w').write(page)
        subprocess.run([os.environ.get('CHROME', 'google-chrome'), '--headless=new', '--no-sandbox', '--allow-file-access-from-files', '--hide-scrollbars', f'--window-size={W},{H + 200}', '--virtual-time-budget=3000', f'--screenshot={d}/c.png', f'file://{d}/c.html'], check=True, capture_output=True, timeout=90)
        Image.open(d + '/c.png').convert('RGB').crop((0, 0, W, H)).save(path, 'JPEG', quality=88)
def draw(root, title, section, path, tall):
    W, H = (1080, 1350) if tall else (1200, 800); a, b = COLOURS.get(section, ('#0a2a6b', '#041031')); r, cx, cy = (560, 670, 470) if tall else (470, 888, 336); n = len(title); dots, lines = globe(title, r)
    size = (104 if n < 45 else 90 if n < 65 else 78) if tall else (86 if n < 45 else 74 if n < 65 else 64); keep = lambda t: re.sub(r'([^\s-]+-[^\s-]+)', r'<span style="white-space:nowrap">\1</span>', html.escape(t)); hot = first(title); at = os.path.abspath(root)
    stars = ''.join(f'<circle cx="{i * 7919 % 997 / 997 * W:.0f}" cy="{i * 6101 % 991 / 991 * H:.0f}" r="{.6 + i % 4 * .45:.2f}" fill="#fff" opacity="{.12 + i % 5 * .1:.2f}"/>' for i in range(90)); p = lambda x, y: x if tall else y
    shot(f'''<!DOCTYPE html><meta charset=utf-8><style>{open(root + "/fonts.css").read().replace("url(/fonts/", "url(file://" + at + "/fonts/")}*{{margin:0;box-sizing:border-box}}body{{width:{W}px;height:{H}px;overflow:hidden;position:relative;background:{b};color:#fff;font-family:"Libre Franklin"}}svg{{position:absolute;inset:0}}
.l{{position:absolute;right:{p(56, 48)}px;top:{p(56, 44)}px;display:flex;align-items:center;gap:14px;background:#0b3fa8;border-radius:20px;padding:10px 24px 10px 12px;font-size:{p(40, 32)}px;font-weight:800;letter-spacing:-.03em;box-shadow:0 6px 30px #0006}}.l img{{width:{p(64, 52)}px;height:{p(64, 52)}px;border-radius:50%}}
.t{{position:absolute;left:{p(64, 56)}px;right:{p(64, 70)}px;bottom:{p(150, 62)}px;padding-left:34px;border-left:8px solid #ff8a3c}}p{{font-size:{p(38, 30)}px;font-weight:700;color:#ffb27a;margin-bottom:12px}}h1{{font-size:{size}px;line-height:1.1;font-weight:800;letter-spacing:-.025em;text-wrap:balance;text-shadow:0 4px 26px {b}}}em{{font-style:normal;color:#8fd0ff}}
.f{{position:absolute;left:64px;right:64px;bottom:56px;display:{p('flex', 'none')};justify-content:space-between;font-size:32px;font-weight:600;color:#cfe0ff}}</style>
<svg width="{W}" height="{H}"><defs><radialGradient id="bg" cx="{cx / W}" cy="{cy / H}" r=".95"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></radialGradient><radialGradient id="o" cx=".36" cy=".3" r=".8"><stop offset="0" stop-color="#2f7fe6"/><stop offset=".55" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></radialGradient><radialGradient id="h"><stop offset=".78" stop-color="#5fb4ff" stop-opacity=".55"/><stop offset=".86" stop-color="#3f8cff" stop-opacity=".2"/><stop offset="1" stop-color="#3f8cff" stop-opacity="0"/></radialGradient><linearGradient id="d" x1="0" y1="0" x2="0" y2="1"><stop offset=".3" stop-color="{b}" stop-opacity="0"/><stop offset=".72" stop-color="{b}" stop-opacity=".86"/><stop offset="1" stop-color="{b}"/></linearGradient></defs>
<rect width="{W}" height="{H}" fill="url(#bg)"/>{stars}<g transform="translate({cx} {cy})"><circle r="{r * 1.26}" fill="url(#h)"/><circle r="{r}" fill="url(#o)"/><g fill="#cfe8ff">{dots}</g>{lines}</g><rect width="{W}" height="{H}" fill="url(#d)"/></svg>
<div class=l><img src="file://{at}/icon-512.png">ÁLEM 24</div><div class=t><p>{html.escape(section)}</p><h1><em>{keep(hot)}</em>{keep(title[len(hot):])}</h1></div><div class=f><span>alem24.uz</span><span>t.me/alem24_uz</span></div>''', W, H, path)
def save_card(root, title, section, path): draw(root, title, section, path, False)
def save_tall(root, title, section, path, photo=None, pos='50%', credit=''):
    """The picture for Instagram, 1080 x 1350: the photo with its author, and the headline under it. Without a photo it is the tall card with the globe."""
    if not photo: return draw(root, title, section, path, True)
    head = re.sub(r'([^\s-]+-[^\s-]+)', r'<span style="white-space:nowrap">\1</span>', html.escape(title)); n = len(title); size = (86 if n < 45 else 74 if n < 65 else 66) if photo else (118 if n < 45 else 100 if n < 65 else 88)
    top = f'<div class="f"><img src="file://{os.path.abspath(photo)}" style="object-position:{html.escape(pos)}"><i>{html.escape(credit)}</i></div>' if photo else ''
    page = f'''<!DOCTYPE html><meta charset=utf-8><style>{open(root + "/fonts.css").read().replace("url(/fonts/", "url(file://" + os.path.abspath(root) + "/fonts/")}*{{margin:0;box-sizing:border-box}}body{{width:1080px;height:1350px;background:#0b2f66;color:#fff;font-family:"Libre Franklin";position:relative;overflow:hidden}}
.f{{height:760px;position:relative}}img{{width:1080px;height:760px;object-fit:cover;display:block;background:#fff}}i{{position:absolute;right:0;bottom:0;background:#0b2f66;font-style:normal;font-size:22px;font-weight:400;padding:8px 18px;max-width:1080px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.t{{padding:{44 if photo else 110}px 64px 0}}p{{font-size:{36 if photo else 46}px;font-weight:700;color:#ffb27a}}h1{{font-size:{size}px;line-height:1.08;font-weight:800;letter-spacing:-.025em;margin-top:16px;text-wrap:balance}}
.b{{position:absolute;left:64px;right:64px;bottom:44px;display:flex;justify-content:space-between;align-items:baseline}}b{{font-size:52px;font-weight:800;letter-spacing:-.045em}}s{{text-decoration:none;font-size:32px;font-weight:400}}</style>{top}<div class="t"><p>{html.escape(section)}</p><h1>{head}</h1></div><div class="b"><b>ÁLEM 24</b><s>alem24.uz</s></div>'''
    with tempfile.TemporaryDirectory() as d:
        open(d + '/c.html', 'w').write(page)
        subprocess.run([os.environ.get('CHROME', 'google-chrome'), '--headless=new', '--no-sandbox', '--allow-file-access-from-files', '--hide-scrollbars', '--window-size=1080,1550', '--virtual-time-budget=3000', f'--screenshot={d}/c.png', f'file://{d}/c.html'], check=True, capture_output=True, timeout=90)
        Image.open(d + '/c.png').convert('RGB').crop((0, 0, 1080, 1350)).save(path, 'JPEG', quality=88)
def stamp(root, photo, m, folder):
    """The photo as the channel gets it: our logo, name and website below on the left, the photographer and the licence small on the right (Alimbek, 1 Jan 2027). The website keeps the clean photo. With any problem the clean photo goes out."""
    import cyr
    try:
        im = Image.open(photo); w, h = im.size; k = 1280 / max(w, h); W, H = round(w * k), round(h * k); s = W / 1080 if w >= h else W / 900; at = os.path.abspath(root); px = lambda v: f'{v * s:.1f}px'
        ours = lambda x: cyr.cyr(x, cyr.names(m), m.get('cyr')) if re.search('[ǵı]', x) and not re.search(r"[^\w\s.,:;'’()/-]|[^\x00-\x7fáÁǵǴıÍóÓúÚńŃ’]", x) else x      # only our own words go to Cyrillic, never a foreign name
        who = ', '.join(x for x in (ours(str(m.get(f) or '')) for f in ('image_author', 'image_license')) if x); out = f'{folder}/{os.path.basename(photo)}'
        shot(f'''<!DOCTYPE html><meta charset=utf-8><style>{open(root + "/fonts.css").read().replace("url(/fonts/", "url(file://" + at + "/fonts/")}*{{margin:0;box-sizing:border-box}}body{{width:{W}px;height:{H}px;overflow:hidden;position:relative;font-family:"Libre Franklin";color:#fff;line-height:1}}.p{{display:block;width:{W}px;height:{H}px}}
.l{{position:absolute;left:{px(24)};bottom:{px(24)};height:{px(80)};border-radius:{px(40)};background:rgba(7,30,68,.82);padding:{px(11)} {px(32)} 0 {px(92)}}}.l img{{position:absolute;left:{px(2)};top:{px(2)};width:{px(76)};height:{px(76)};border-radius:50%;background:#fff;padding:{px(5)}}}b{{display:block;font-size:{px(33)};font-weight:800;letter-spacing:-.02em}}u{{display:block;text-decoration:none;font-size:{px(21)};font-weight:600;color:#ffc08f;margin-top:{px(5)}}}
i{{position:absolute;right:0;bottom:0;max-width:60%;text-align:right;font-style:normal;font-size:{px(19)};font-weight:500;line-height:1.3;background:rgba(7,30,68,.66);padding:{px(5)} {px(14)}}}</style><img class=p src="file://{os.path.abspath(photo)}"><div class=l><img src="file://{at}/icon-512.png"><b>ÁLEM 24</b><u>alem24.uz</u></div>{f"<i>Фото: {html.escape(who)}</i>" if who else ""}''', W, H, out)
        return out
    except Exception as x: print('the photo goes out without our logo:', type(x).__name__); return photo
