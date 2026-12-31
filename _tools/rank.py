"""The page /reyting/ (Alimbek, 31 Dec 2026): Karakalpak Telegram channels by how many people read a usual post. Once a day the numbers are read from the public pages t.me/NAME and t.me/s/NAME; nothing is guessed.
The list of channels is rank-channels.json, the look is rank-page.html. A channel that can't be read keeps its last numbers for three days; if more than a third can't be read, nothing changes."""
import datetime as D, hashlib, html, io, json, os, re, statistics, time
from concurrent.futures import ThreadPoolExecutor
TZ = D.timezone(D.timedelta(hours=5)); PATH = '/reyting/'; FILE = '/_state/rank.json'; PIC = '/img/tg/'; HERE = os.path.dirname(os.path.abspath(__file__)); LIST = HERE + '/rank-channels.json'; HTML = HERE + '/rank-page.html'
NEED, LEAST, SUBS, PAGES, HOUR, LIMIT, PAUSE = 10, 5, 50, 6, 5, 420, .7      # posts counted, fewest posts, fewest subscribers, pages back, the hour of the day, seconds for one round, seconds between questions
DAY = D.timedelta(days=1); FRESH, FEW = 90, 2      # only posts of the last 90 days count (his yes, 31 Dec 2026: a quiet channel must not stand high because of old posts), and at least two of them
def num(s):
    m = re.fullmatch(r'([\d.]+)([KM]?)', re.sub(r'[\s,\u00a0]', '', s).upper()); return round(float(m[1]) * {'': 1, 'K': 1e3, 'M': 1e6}[m[2]]) if m else None
def posts(t):
    """Every post on a t.me/s page that shows its views: (number, views, time)."""
    out = []
    for b in re.split(r'(?=<div class="tgme_widget_message_wrap)', t):
        n = re.search(r'data-post="[^"/]+/(\d+)', b); v = re.search(r'tgme_widget_message_views">([^<]+)<', b); at = [x for x in re.findall(r'<time[^>]*>', b) if 'class="time"' in x]; at = at and re.search(r'datetime="([^"]+)"', at[-1])
        if n and v and at and num(v[1]) is not None: out.append((int(n[1]), num(v[1]), D.datetime.fromisoformat(at[1])))
    return out
def about(t):
    a = re.search(r'tgme_page_title[^>]*>(.*?)</div>', t, re.S); s = re.search(r'tgme_page_extra">\s*([\d\s\u00a0]+) subscribers?', t); i = re.search(r'tgme_page_photo_image[^>]*src="(https:[^"]+)"', t)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', a[1]))).strip() if a else None, num(s[1]) if s else None, i and html.unescape(i[1])
def read(c, ask, now):
    u = c['u']; title, subs, pic = about(ask('https://t.me/' + u).decode('utf-8', 'replace'))
    if not title or not subs: raise ValueError('no public channel page')
    all_, url = {}, 'https://t.me/s/' + u
    for _ in range(PAGES):
        got = posts(ask(url).decode('utf-8', 'replace')); size = len(all_); all_.update({n: (v, at) for n, v, at in got})
        if not got or len(all_) == size or sum(now - at >= DAY for _, at in all_.values()) >= NEED: break
        url = f'https://t.me/s/{u}?before={min(n for n, _, _ in got)}'
    if not all_: raise ValueError('no public posts')
    known = [all_[n] for n in sorted(all_) if now - all_[n][1] >= DAY][-NEED:]; old = [v for v, at in known if now - at <= FRESH * DAY]
    return {'u': u, 't': title, 'subs': subs, 'views': round(statistics.median(old)) if old else 0, 'posts': old, 'n': len(known), 'last': max(at for _, at in all_.values()).astimezone(TZ).strftime('%Y-%m-%d'), 'read': now.isoformat(timespec='minutes')}, pic
def picture(root, u, b):
    """The channel's own round picture, small; written only when it changed."""
    from PIL import Image
    o = io.BytesIO(); Image.open(io.BytesIO(b)).convert('RGB').resize((160, 160), Image.LANCZOS).save(o, 'JPEG', quality=80, optimize=True); f = f'{root}{PIC}{u}.jpg'; os.makedirs(os.path.dirname(f), exist_ok=True)
    if not os.path.exists(f) or open(f, 'rb').read() != o.getvalue(): open(f, 'wb').write(o.getvalue())
def update(root, get, now, pause=PAUSE):
    f = root + FILE; old = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}; L = json.load(open(LIST, encoding='utf-8')); names = sorted(c['u'] for c in L); today = now.strftime('%Y-%m-%d')
    if old.get('names') == names and old.get('fresh') == FRESH and (old['updated'][:10] == today or now.hour < HOUR): return False      # once a day, and at once when the list of channels was changed
    if old.get('tried') and now - D.datetime.fromisoformat(old['tried']) < D.timedelta(hours=1): return False
    end = time.monotonic() + LIMIT
    def ask(u):
        for n in range(3):
            if time.monotonic() > end: raise TimeoutError('no time left')
            time.sleep(pause * (1 + 6 * n))
            try: return get(u)
            except Exception as x:
                if n == 2 or getattr(x, 'code', 500) in (400, 403, 404): raise
    def one(c):
        try: x, pic = read(c, ask, now)
        except Exception as e: print('Ranking, not read:', c['u'], type(e).__name__); return None
        try:
            if pic and not c.get('nopic'): picture(root, c['u'], ask(pic))
        except Exception as e: print('Ranking, no picture:', c['u'], type(e).__name__)
        return x
    with ThreadPoolExecutor(4) as ex: got = list(ex.map(one, L))
    save = lambda d: (os.makedirs(os.path.dirname(f), exist_ok=True), json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')))
    if sum(x is None for x in got) > len(L) / 3:
        print('Ranking: too many channels could not be read, nothing changed')
        if old: save({**old, 'tried': now.isoformat(timespec='minutes')})
        return False
    kept = {x['u']: x for x in old.get('channels', [])}; X = []
    for c, x in zip(L, got):
        x = x or kept.get(c['u'])
        if x and now - D.datetime.fromisoformat(x['read']) < 3 * DAY and x.get('n', len(x['posts'])) >= LEAST and len(x['posts']) >= FEW and x['subs'] >= SUBS and now - D.datetime.fromisoformat(x['last'] + 'T12:00+05:00') < 30 * DAY: X.append({k: v for k, v in x.items() if k != 'was'})
    X.sort(key=lambda x: (-x['views'], -x['subs'])); H = old.get('history', {}); prev = H.get(max((d for d in H if d < today), default=''), {})
    for x in X:
        if x['u'] in prev: x['was'] = prev[x['u']][0]
    H[today] = {x['u']: [i + 1, x['views'], x['subs']] for i, x in enumerate(X)}
    save({'fresh': FRESH, 'updated': now.isoformat(timespec='minutes'), 'tried': now.isoformat(timespec='minutes'), 'names': names, 'channels': X, 'history': H}); stats(root, H, {x['u'] for x in X}); print(f'Ranking: {len(X)} channels, {sum(x is None for x in got)} not read'); return True
def stats(root, H, names):
    """/reyting/stats.json: the day-by-day numbers of the last year for the charts. The state file keeps every day (Alimbek, 31 Dec 2026)."""
    days = sorted(H)[-366:]; os.makedirs(root + PATH, exist_ok=True)
    json.dump({'days': days, 'ch': {u: [[H[d][u][k] if u in H[d] else None for d in days] for k in (2, 1)] for u in sorted(names)}}, open(root + PATH + 'stats.json', 'w'), separators=(',', ':'))
def growth(S):
    """New subscribers since the same weekday a week ago (at most nine days ago): {channel: number}. Empty until there is a week of numbers."""
    H = S.get('history', {}); now = D.date.fromisoformat(S['updated'][:10]); old = [d for d in H if 7 <= (now - D.date.fromisoformat(d)).days <= 9]
    return {x['u']: x['subs'] - H[max(old)][x['u']][2] for x in S['channels'] if x['u'] in H[max(old)]} if old else {}
def way(u): return f'{PATH}{u.lower()}/'
def body(root, S):
    """The channels' names stay as their owners write them: they are data, not text of the page."""
    L = {c['u']: c for c in json.load(open(LIST, encoding='utf-8'))}; X = []; G = growth(S)
    for x in S['channels']:
        if x['u'] not in L: continue
        c = L[x['u']]; p = f'{PIC}{x["u"]}.jpg'; X.append({**{k: x[k] for k in ('u', 't', 'subs', 'views', 'posts', 'last', 'was') if k in x}, **({'up': G[x['u']]} if G.get(x['u'], 0) > 0 else {}), 'c': c['c'], 'd': c['d'], 'img': p if not c.get('nopic') and os.path.exists(root + p) else None})
    return open(HTML, encoding='utf-8').read().replace('<!--ROWS-->', ''.join(f'<li><a href="{way(x["u"])}"><bdi>{html.escape(x["t"])}</bdi></a></li>' for x in X)).replace('/*DATA*/', json.dumps({'updated': S['updated'], 'channels': X}, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c'))
def add(root, out, page, today):
    f = root + FILE
    if not os.path.exists(f): return
    S = json.load(open(f, encoding='utf-8')); each(root, S, out, page, today); out[PATH] = page(PATH, 'Qaraqalpaq telegram kanalları reytingi | ÁLEM 24', 'Qaraqalpaq tilindegi telegram kanalları: qaysısı eń kóp oqıladı? Qaralıw, jazılıwshılar hám hár kanaldıń sońǵı postları, hár kúni jańalanadı.', body(root, S), today)

# A page for every channel (Alimbek, 31 Dec 2026): its own address, numbers and description, so that Google finds it by the channel's name. The look and the script are cut out of rank-page.html, so both pages stay alike.
CATS = {'news': 'Jańalıq', 'law': 'Huqıq', 'gov': 'Rásmiy', 'area': 'Rayonlar', 'faith': 'Din', 'sport': 'Sport', 'art': 'Mádeniyat', 'jobs': 'Jumıs', 'edu': 'Bilimlendiriw', 'health': 'Densawlıq', 'fun': 'Yumor', 'ads': 'Daǵaza'}
MONTHS = 'yanvar fevral mart aprel may iyun iyul avgust sentyabr oktyabr noyabr dekabr'.split()
def short(n): return str(n) if n < 1000 else (f'{n / 1000:.1f}'.replace('.0', '') if n < 1e4 else str(round(n / 1000))).replace('.', ',') + 'K'
def face(root, x, c):
    p = f'{PIC}{x["u"]}.jpg'; a = re.search(r'[^\W_]', x['t']); have = not c.get('nopic') and os.path.exists(root + p)
    return '<span class="av" aria-hidden="true">' + (f'<img src="{p}" alt="">' if have else f'<bdi>{html.escape(a[0].upper()) if a else "?"}</bdi>') + '</span>', p if have else None
def each(root, S, out, page, today):
    """One page for every channel of the ranking. A channel that left it keeps its address, with a line that says so."""
    H = open(HTML, encoding='utf-8').read(); css = re.search(r'<style>.*?</style>', H, re.S)[0]; dlg = re.search(r'<dialog.*?</dialog>', H, re.S)[0]; js = '\n'.join(re.findall(r'/\*SHARED\*/(.*?)/\*END\*/', H, re.S)); e = html.escape
    v = hashlib.sha256((css + js).encode()).hexdigest()[:8]; os.makedirs(root + PATH, exist_ok=True)
    for name, t in (('rank.css', css[7:-8]), ('rank.js', '{\n' + js + "\nt=T[L];$('mine').onclick=()=>card(D.channels[0].u);stat(D.channels[0].u);\n}")):
        if not os.path.exists(root + PATH + name) or open(root + PATH + name, encoding='utf-8').read() != t: open(root + PATH + name, 'w', encoding='utf-8').write(t)
    look = f'<link rel="stylesheet" href="/reyting/rank.css?{v}">'; L = {c['u']: c for c in json.load(open(LIST, encoding='utf-8'))}; X = [x for x in S['channels'] if x['u'] in L]; at = D.datetime.fromisoformat(S['updated']); day = lambda d: f'{int(d[8:10])}-{MONTHS[int(d[5:7]) - 1]}'
    for i, x in enumerate(X, 1):
        c = L[x['u']]; same = [(n, y) for n, y in enumerate(X, 1) if L[y['u']]['c'] == c['c']]; cr = [y['u'] for _, y in same].index(x['u']) + 1; cat = CATS[c['c']]; pic, img = face(root, x, c); mx = max(x['posts']) or 1; n = e(x['t']); u = x['u']; near = [q for q in same if q[1] is not x]; near = near[max(0, min(cr - 4, len(near) - 5)):][:5]
        data = {'updated': S['updated'], 'channels': [{**{k: x[k] for k in ('u', 't', 'subs', 'views')}, 'c': c['c'], 'img': img, 'vr': i, 'cr': cr}]}
        b = f'''<main id="main" class="rk rc"><section class="hero"><div class="w"><a class="back" href="{PATH}"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true"><path d="M20 12H5M11 5l-7 7 7 7"/></svg>Kanallar reytingi</a>
<div class="who"><div><div class="id">{pic}<div><h1><bdi>{n}</bdi></h1><p class="at"><bdi>@{u}</bdi>, telegram kanal</p></div></div><p class="ds">{e(c['d']['lt'])}</p></div>
<div><p class="pl"><b{' class="one"' if i == 1 else ''}>{i}<small>-orın</small></b><span>«{cat}» bóliminde {cr}-orın</span></p></div></div>
<div class="go"><a class="btn" href="https://t.me/{u}" target="_blank" rel="noopener">Kanaldı ashıw</a><button class="btn" id="mine"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 15V3.500M7.500 7.500 12 3l4.500 4.500M5 12v7.500h14V12"/></svg>Ornımdı bólisiw</button></div></div></section>
<div class="w"><dl class="fx"><div><dt>Bir posttıń qaralıwı</dt><dd>{said(x['views'])}</dd></div><div><dt>Jazılıwshılar</dt><dd>{said(x['subs'])}</dd></div><div><dt>Oqılıw úlesi</dt><dd>{int(x['views'] / x['subs'] * 100 + .5)}%</dd></div><div><dt>Sońǵı post</dt><dd>{day(x['last'])}</dd></div></dl>
<section class="bl"><h2>Sońǵı {len(x['posts'])} posttıń qaralıwı, eskisinen jańasına</h2><ul class="posts">{''.join(f'<li>{short(p)}<i style="height:{p / mx * 138:.1f}px"></i></li>' for p in x['posts'])}</ul></section>
<section class="bl hs" id="h-{u}"></section>
{f'''<section class="bl"><h2>«{cat}» bólimindegi basqa kanallar</h2><ul class="sib">{''.join(f'<li><a href="{way(y["u"])}"><i>{m}</i>{face(root, y, L[y["u"]])[0]}<b><bdi>{e(y["t"])}</bdi></b><span>{said(y["views"])}<small>qaralıw</small></span></a></li>' for m, y in near)}</ul></section>''' if near else ''}
<div class="end"><a class="all" href="{PATH}">Tolıq reytingti kóriw</a><p>Sanlar kanaldıń Telegramdaǵı ashıq betinen hár kúni alınadı. Sońǵı ret: {day(S['updated'])}, {at.astimezone(TZ):%H:%M}.</p></div></div>{dlg}</main>
<script type="application/json" id="data">{json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')}</script><script defer src="/reyting/rank.js?{v}"></script>'''
        out[way(u)] = page(way(u), f'{x["t"]}: telegram kanal reytingi hám statistikası | ÁLEM 24', f'{x["t"]} (@{u}) telegram kanalı: qaraqalpaq kanalları arasında {i}-orın, {said(x["subs"])} jazılıwshı, bir postı ádette {said(x["views"])} ret qaraladı. {c["d"]["lt"]}', b, today, extra=look)
    for d in sorted(os.listdir(root + PATH)):
        if os.path.isdir(root + PATH + d) and f'{PATH}{d}/' not in out: out[f'{PATH}{d}/'] = page(f'{PATH}{d}/', f'{d}: telegram kanal reytingi | ÁLEM 24', 'Bul kanal házir qaraqalpaq telegram kanalları reytinginde joq.', f'<main id="main" class="rk rc"><section class="hero"><div class="w"><h1><bdi>@{d}</bdi></h1><p>Bul kanal házir reytingte joq.</p><p class="go"><a class="btn" href="{PATH}">Tolıq reytingti kóriw</a></p></div></section></main>', today, extra=look + '<meta name="robots" content="noindex">')

# The box on the front page and the link in the top menu (Alimbek, 31 Dec 2026: "not very visible in our website").
HOMECSS = """<style>.t5{background:var(--mast);color:#fff;margin-top:34px;padding:26px 28px 24px}.t5>div{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px 24px}.t5 h2{font-size:26px;line-height:1.12}.t5>div a{display:inline-flex;align-items:center;min-height:44px;padding:0 18px;background:#fff;color:#0b2f66;font-weight:700;font-size:16px}.t5>div a:hover{text-decoration:underline;text-underline-offset:.2em}.t5 ol{list-style:none;display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:22px;margin-top:20px}.t5 li a{display:flex;flex-direction:column;gap:12px;height:100%}.t5 .tt{display:flex;align-items:center;gap:14px}.t5 li i{font:800 46px/1 "Libre Franklin",Arial,sans-serif;letter-spacing:-.04em;font-variant-numeric:tabular-nums}.t5 li:first-child i{color:#ff9d52}.t5 .pc{flex:none;width:64px;height:64px;border-radius:50%;border:2px solid #fff;background:#fff;color:#0b2f66;display:grid;place-items:center;font-weight:800;font-size:26px;overflow:hidden}.t5 .pc img{display:block;width:100%;height:100%;object-fit:cover}.t5 .md{display:flex;flex-direction:column;justify-content:space-between;gap:12px;flex:1;min-width:0}.t5 b{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-size:17px;line-height:1.28;font-weight:600;overflow-wrap:anywhere}.t5 li a:hover b{text-decoration:underline;text-underline-offset:.15em}.t5 s{display:block;height:6px;background:#ffffff26}.t5 s u{display:block;height:100%;background:#8db4f2}.t5 li:first-child s u{background:#f97316}.t5 small{font-size:15px;line-height:1.25;color:#c3d2ec}.t5 small span{font-weight:800;font-size:19px;color:#fff}@media(max-width:900px){.t5{margin:26px calc(-1*max(16px,2.5vw)) 0;padding:24px max(16px,2.5vw) 10px}.t5 h2{font-size:24px}.t5 ol{display:block;margin-top:10px}.t5 li{border-top:1px solid #4a689a}.t5 li a{flex-direction:row;align-items:center;padding:14px 0}.t5 .tt{gap:10px}.t5 li i{font-size:28px;width:24px}.t5 .pc{width:48px;height:48px;font-size:20px}.t5 .md{gap:9px}.t5 small{flex:none;text-align:right;font-size:14px}.t5 small span{display:block;font-size:18px}}</style>"""
def said(n): return str(round(n)) if n < 1000 else (str(round(n / 1000)) if n >= 1e5 else f'{int(n / 100 + .5) / 10}'.replace('.0', '').replace('.', ',')) + '\u00a0mıń'
def home(root):
    f = root + FILE
    if not os.path.exists(f): return ''
    L = {c['u']: c for c in json.load(open(LIST, encoding='utf-8'))}; X = [x for x in json.load(open(f, encoding='utf-8'))['channels'] if x['u'] in L][:5]; e = html.escape
    if len(X) < 5: return ''
    def one(i, x):
        p = f'{PIC}{x["u"]}.jpg'; pic = f'<img src="{p}" alt="" width="64" height="64" loading="lazy">' if not L[x['u']].get('nopic') and os.path.exists(root + p) else f'<bdi>{e(re.search(r"[^\W_]", x["t"] + "?")[0].upper()) if re.search(r"[^\W_]", x["t"]) else "?"}</bdi>'
        return f'<li><a href="{way(x["u"])}"><span class="tt"><i>{i}</i><span class="pc" aria-hidden="true">{pic}</span></span><span class="md"><b><bdi>{e(x["t"])}</bdi></b><s aria-hidden="true"><u style="width:{x["views"] / X[0]["views"] * 100:.1f}%"></u></s></span><small><span>{said(x["views"])}</span> qaralıw</small></a></li>'
    return HOMECSS + '<section class="t5"><div><h2>Eń kóp oqılatuǵın kanallar</h2><a href="/reyting/">Tolıq reyting</a></div><ol>' + ''.join(one(i + 1, x) for i, x in enumerate(X)) + '</ol></section>'
NAVCSS = '<style>.rkl a{gap:7px}.rkl svg{width:18px;height:18px;fill:none;stroke:#ff9d52;stroke-width:2.4;stroke-linejoin:round;flex:none}.mast nav{max-width:100%}@media(min-width:641px){.mast nav ul{overflow-x:auto;scrollbar-width:none;gap:clamp(14px,calc(14px + (100vw - 1200px)*.045),23px)}}@media(max-width:640px){.mast .rkl{order:-1}}</style>'
def link(path): return f'<li class="rkl"><a href="{PATH}"{" aria-current=page" if path == PATH else ""}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 20V5h6v15M9 11H3.500v9h17v-6H15"/></svg>Reyting</a></li>'
