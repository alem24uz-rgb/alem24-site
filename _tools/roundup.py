"""The morning roundup (Alimbek, 29 Dec 2026): once a day, from 08:00 Tashkent, one Telegram post with links to yesterday's main stories, and a page /juwmaq/<day>/.
Only titles that were already approved are used. State: _state/roundup.json {day: {"slugs", "state", "tries", "message"}}; the pages are built from it again and again.
A post is never sent twice: "sending" is saved and pushed before Telegram is called; a day found in "sending" later is never sent again."""
import datetime as D, html, json, os, re
import cyr
from story import SECTIONS
FIRST, LAST, MOST, LEAST = 8, 10, 5, 3      # from 8:00, before 10:00; at most 5 stories, at least 3
TOP = 'https://alem24-xabar.alem24-uz.workers.dev/site.json'
HEAD = 'Keshegi eń áhmiyetli jańalıqlar'; NAME = 'Kún juwmaǵı'
SMALL = {'penen', 'menen', 'ushin', 'boyin', 'arasi', 'biraq', 'keyin', 'qaray', 'berdi', 'boldi', 'jasad'}
file = lambda root: root + '/_state/roundup.json'
def days(root): return json.load(open(file(root), encoding='utf-8')) if os.path.exists(file(root)) else {}
def said(day): y, m, d = day.split('-'); import pages; return f'{int(d)}-{pages.MO[int(m)-1]}'
def title(day): return f'{NAME}: {said(day)} {day[:4]}-jıl'

# ---- which stories ----
def words(t):
    t = t.lower().translate(str.maketrans('áǵíńóúı', 'aginoui')); return {w[:4] for w in re.findall(r'[a-z]+', t) if len(w) > 3 and w[:5] not in SMALL}
def alike(a, b):
    """Nearly the same subject: a common tag, or two or more common words in the titles."""
    tags = lambda x: {str(t).casefold() for t in (x.get('tags') or [])}
    return bool(tags(a) & tags(b)) or len(words(a['title']) & words(b['title'])) >= 2
def most_read(raw):
    """Slugs from the counter, best first. Any trouble there = an empty list."""
    try: top = json.loads(raw)['top']
    except Exception: return []
    if isinstance(top, dict): top = [k for k, v in sorted(top.items(), key=lambda p: -p[1] if isinstance(p[1], (int, float)) else 0)]
    out = []
    for x in top if isinstance(top, list) else []:
        if isinstance(x, dict): x = x.get('slug') or x.get('path') or x.get('url')
        elif isinstance(x, list): x = x[0] if x else None
        if isinstance(x, str): out.append(x.split('?')[0].strip('/').split('/')[-1])
    return out
def choose(xs, top=()):
    """xs: yesterday's stories, newest first."""
    by = {x['slug']: x for x in xs}; order = [by[s] for s in dict.fromkeys(top) if s in by]
    groups = [[x for x in xs if x['section'] == n and x not in order] for n in SECTIONS]      # Qaraqalpaqstan and Orta Aziya stand first there
    while any(groups): order += [g.pop(0) for g in groups if g]
    out = []
    for x in order:
        if len(out) < MOST and not any(alike(x, y) for y in out): out.append(x)
    return out

# ---- the website ----
def add(root, X, out, today):
    """Called by pages.build: puts the page of every day and the list of days into out."""
    import pages as P
    by = {x['slug']: x for x in X}; R = days(root); links = []
    back = f'<p class="s"><a href="/juwmaq/">Barlıq kúnler</a></p>'
    for day in sorted(R, reverse=True):
        xs = [by[s] for s in R[day]['slugs'] if s in by]      # a deleted story simply disappears
        if not xs: continue
        t = title(day); links.append(f'<li><a href="/juwmaq/{day}/">{t}</a></li>')
        out[f'/juwmaq/{day}/'] = P.page(f'/juwmaq/{day}/', f'{t} | ÁLEM 24', f'{HEAD}: ' + '; '.join(x['title'] for x in xs[:2]) + '.', f'<main id="main" class="w pg">{back}<h1>{t}</h1>' + ''.join(P.card(x, True, 'h2') for x in xs) + P.JOIN + '</main>', today, img=next((x['photo'] for x in xs if x.get('photo')), '/img/alem24.jpg'))
    body = f'<section class="src"><ul>{"".join(links)}</ul></section>' if links else '<p class="none">Dáslepki kún juwmaǵı jaqında shıǵadı.</p>'
    out['/juwmaq/'] = P.page('/juwmaq/', f'{NAME} | ÁLEM 24', 'Hár kúnniń eń áhmiyetli jańalıqları bir bette.', f'<main id="main" class="w pg"><h1>{NAME}</h1>{body}{P.JOIN}</main>', today)
def home(root, X):
    """One line for the front page: the newest roundup."""
    have = {x['slug'] for x in X}; d = [k for k, r in days(root).items() if have & set(r['slugs'])]
    return f'<p class="join"><a href="/juwmaq/{max(d)}/">{title(max(d))}</a></p>' if d else ''

# ---- the channel ----
def text(day, xs):
    e = lambda t: html.escape(str(t), quote=False)
    lines = [f'{SECTIONS[x["section"]][1]} <a href="https://alem24.uz/kr/{x["slug"]}/">{e(cyr.cyr(x["title"], cyr.names(x), x.get("cyr")))}</a>' for x in xs]
    c = lambda t: cyr.cyr(t, set(), None)
    return f'☀️ <b>{c(HEAD)}</b>\n{c(said(day))}\n\n' + '\n\n'.join(lines) + f'\n\n{c("Hámmesi bir bette")}: https://alem24.uz/kr/juwmaq/{day}/\n\n{c("Jazılıń")}: @alem24_uz'
def step(pub):
    """Called by the publisher in every run, after the stories."""
    import pages
    if pub.cfg.get('roundup') is not True or pub.cfg.get('live') is not True: return
    from publish import Refused
    R = days(pub.root); now = pub.io.now(); day = (now - D.timedelta(days=1)).strftime('%Y-%m-%d')
    def save(msg):
        os.makedirs(pub.root + '/_state', exist_ok=True); json.dump(R, open(file(pub.root), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True); pub.io.push(msg)
    for k, r in R.items():
        if r['state'] == 'sending': r['state'] = 'uncertain'; pub.alert(f'roundup of {k}: a run ended while posting. Look at the channel. It will not be posted again.'); save(f'roundup {k}: needs a look')
        elif r['state'] == 'page' and (k != day or now.hour >= LAST): r['state'] = 'too late'; pub.alert(f'roundup of {k}: its page did not open in time, so it was not posted.'); save(f'roundup {k}: too late')
    if not FIRST <= now.hour < LAST: return
    def fresh():
        ok = ('posted', 'queued', 'site only', 'uncertain', 'refused')      # its page has been seen online
        return [x for x in pages.load(pub.root) if x['date'][:10] == day and pub.st['stories'].get(x['slug'], {}).get('state') in ok]
    if day not in R:
        xs = fresh()
        if len(xs) < LEAST: return
        try: raw = pub.io.download(TOP)
        except Exception: raw = b''
        xs = choose(xs, most_read(raw))
        if len(xs) < LEAST: return
        R[day] = {'slugs': [x['slug'] for x in xs], 'state': 'page', 'tries': 0}
        os.makedirs(pub.root + '/_state', exist_ok=True); json.dump(R, open(file(pub.root), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
        pages.build(pub.root, now.strftime('%Y-%m-%d')); save(f'Publish roundup {day}')
    r = R[day]
    if r['state'] != 'page': return
    if not pub.io.page_ok(f'juwmaq/{day}', title(day)): r['tries'] += 1; save(f'roundup {day}: page not ready'); return
    by = {x['slug']: x for x in pages.load(pub.root)}; xs = [by[s] for s in r['slugs'] if s in by]
    if len(xs) < LEAST: r['state'] = 'too few'; save(f'roundup {day}: too few stories left'); return
    r['state'] = 'sending'; save(f'roundup {day}: sending')      # saved and pushed before Telegram is called
    try: r['message'] = pub.io.send_text(text(day, xs)); r['state'] = 'posted'
    except Refused as x: r['state'] = 'refused'; pub.alert(f'roundup of {day}: Telegram refused the post ({x})')
    except Exception as x: r['state'] = 'uncertain'; pub.alert(f'roundup of {day}: no clear answer from Telegram ({type(x).__name__}). Look at the channel. It will not be posted again.')
    save(f'roundup {day}: {r["state"]}')
