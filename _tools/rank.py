"""The page /reyting/ (Alimbek, 31 Dec 2026): Karakalpak Telegram channels by how many people read a usual post. Once a day the numbers are read from the public pages t.me/NAME and t.me/s/NAME; nothing is guessed.
The list of channels is rank-channels.json, the look is rank-page.html. A channel that can't be read keeps its last numbers for three days; if more than a third can't be read, nothing changes."""
import datetime as D, html, io, json, os, re, statistics, time
from concurrent.futures import ThreadPoolExecutor
TZ = D.timezone(D.timedelta(hours=5)); PATH = '/reyting/'; FILE = '/_state/rank.json'; PIC = '/img/tg/'; HERE = os.path.dirname(os.path.abspath(__file__)); LIST = HERE + '/rank-channels.json'; HTML = HERE + '/rank-page.html'
NEED, LEAST, SUBS, PAGES, HOUR, LIMIT, PAUSE = 10, 5, 50, 6, 5, 420, .7      # posts counted, fewest posts, fewest subscribers, pages back, the hour of the day, seconds for one round, seconds between questions
DAY = D.timedelta(days=1)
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
    old = [all_[n][0] for n in sorted(all_) if now - all_[n][1] >= DAY][-NEED:]
    return {'u': u, 't': title, 'subs': subs, 'views': round(statistics.median(old)) if old else 0, 'posts': old, 'last': max(at for _, at in all_.values()).astimezone(TZ).strftime('%Y-%m-%d'), 'read': now.isoformat(timespec='minutes')}, pic
def picture(root, u, b):
    """The channel's own round picture, small; written only when it changed."""
    from PIL import Image
    o = io.BytesIO(); Image.open(io.BytesIO(b)).convert('RGB').resize((160, 160), Image.LANCZOS).save(o, 'JPEG', quality=80, optimize=True); f = f'{root}{PIC}{u}.jpg'; os.makedirs(os.path.dirname(f), exist_ok=True)
    if not os.path.exists(f) or open(f, 'rb').read() != o.getvalue(): open(f, 'wb').write(o.getvalue())
def update(root, get, now, pause=PAUSE):
    f = root + FILE; old = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}; L = json.load(open(LIST, encoding='utf-8')); names = sorted(c['u'] for c in L); today = now.strftime('%Y-%m-%d')
    if old.get('names') == names and (old['updated'][:10] == today or now.hour < HOUR): return False      # once a day, and at once when the list of channels was changed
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
    with ThreadPoolExecutor(3) as ex: got = list(ex.map(one, L))
    save = lambda d: (os.makedirs(os.path.dirname(f), exist_ok=True), json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')))
    if sum(x is None for x in got) > len(L) / 3:
        print('Ranking: too many channels could not be read, nothing changed')
        if old: save({**old, 'tried': now.isoformat(timespec='minutes')})
        return False
    kept = {x['u']: x for x in old.get('channels', [])}; X = []
    for c, x in zip(L, got):
        x = x or kept.get(c['u'])
        if x and now - D.datetime.fromisoformat(x['read']) < 3 * DAY and len(x['posts']) >= LEAST and x['subs'] >= SUBS and now - D.datetime.fromisoformat(x['last'] + 'T12:00+05:00') < 30 * DAY: X.append({k: v for k, v in x.items() if k != 'was'})
    X.sort(key=lambda x: (-x['views'], -x['subs'])); H = old.get('history', {}); prev = H.get(max((d for d in H if d < today), default=''), {})
    for x in X:
        if x['u'] in prev: x['was'] = prev[x['u']][0]
    H[today] = {x['u']: [i + 1, x['views'], x['subs']] for i, x in enumerate(X)}
    for d in sorted(H)[:-400]: del H[d]
    save({'updated': now.isoformat(timespec='minutes'), 'tried': now.isoformat(timespec='minutes'), 'names': names, 'channels': X, 'history': H}); print(f'Ranking: {len(X)} channels, {sum(x is None for x in got)} not read'); return True
def body(root, S):
    """The channels' names stay as their owners write them: they are data, not text of the page."""
    L = {c['u']: c for c in json.load(open(LIST, encoding='utf-8'))}; X = []
    for x in S['channels']:
        if x['u'] not in L: continue
        c = L[x['u']]; p = f'{PIC}{x["u"]}.jpg'; X.append({**{k: x[k] for k in ('u', 't', 'subs', 'views', 'posts', 'last', 'was') if k in x}, 'c': c['c'], 'd': c['d'], 'img': p if not c.get('nopic') and os.path.exists(root + p) else None})
    return open(HTML, encoding='utf-8').read().replace('/*DATA*/', json.dumps({'updated': S['updated'], 'channels': X}, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c'))
def add(root, out, page, today):
    f = root + FILE
    if os.path.exists(f): out[PATH] = page(PATH, 'Qaraqalpaq telegram kanalları reytingi | ÁLEM 24', 'Qaraqalpaq tilindegi telegram kanalları: qaysısı eń kóp oqıladı? Qaralıw, jazılıwshılar hám hár kanaldıń sońǵı postları, hár kúni jańalanadı.', body(root, json.load(open(f, encoding='utf-8'))), today)
