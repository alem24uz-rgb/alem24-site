"""Search and Hide in the private chat with the bot (Alimbek, 1 Jan 2027).
Search: he writes a word in either alphabet and gets the stories with it; under each one stand Fix, Hide or Show, Repost and Main story.
Hide: the story leaves the website (its page, every list, the search, the site map). Nothing is deleted for good: Show brings it back. The posts in Telegram and in the other networks stay.
State, in _state/queue.json (public): search (only the time); stories[slug].state = hidden, was = the state before."""
import datetime as D, glob, html, os, re, shutil, unicodedata
import cyr, fix
e = lambda t: html.escape(str(t), quote=False)
FIND, HIDE = '🔎 Search', '🙈 Hide'; SHOWN = ('posted', 'site only')
def plain(t): return ''.join(c for c in unicodedata.normalize('NFD', cyr.low(fix.latin(str(t)) if fix.CYR.search(str(t)) else str(t))) if not unicodedata.combining(c)).replace('ı', 'i').replace('’', "'")
def state(pub, slug): return (pub.st['stories'].get(slug) or {}).get('state')
def ask(pub, keys): pub.st['search'] = pub.io.now().isoformat(timespec='minutes'); pub.save('A search'); pub.io.menu('🔎 <b>What are you looking for?</b>\nWrite a word, for example: <b>Beruniy</b> or <b>бензин</b>. Both alphabets are fine.', keys=keys)
def word(pub, t, keys):
    t = (t or '').strip(); k = re.match(r'(?i)(?:find|search|izle|изле)\b[: ]+(.+)$', t); on = pub.st.get('search')
    if not k and not (on and pub.io.now() - D.datetime.fromisoformat(on) < D.timedelta(hours=1)) or not t or t.startswith('/') or '\n' in t or len(t) > 80: return False
    q = k[1] if k else t; W = plain(q).split(); from story import parse; L = []
    for s, r in pub.st['stories'].items():
        if r.get('state') not in (*SHOWN, 'hidden') or len(s) > 57: continue
        try: m = parse(fix.read(pub, s))
        except Exception: continue
        P = [plain(m['title']), plain(m['summary']), plain(' '.join(m['body']))]
        if all(any(w in p for p in P) for w in W): L.append((sum(3 * (w in P[0]) + (w in P[1]) for w in W), r.get('since', ''), s, m['title']))
    L.sort(reverse=True); show = L[:8]
    if not L: pub.io.menu(f'🔎 No story with «{e(q)}». Try a shorter word, without its ending.', keys=keys); return True
    pub.io.menu(f'🔎 <b>«{e(q)}»: {len(L)} ' + ('story' if len(L) == 1 else 'stories') + '</b>' + (', the first 8:' if len(L) > 8 else '') + '\n\n' + '\n\n'.join(f'<b>{i}.</b> {e(t)}' + (' 🙈 hidden' if state(pub, s) == 'hidden' else '') + f'\n{at[8:10]}.{at[5:7]}' for i, (_, at, s, t) in enumerate(show, 1)) + '\n\nPress a number to work with a story.',
                rows=[[(str(i), f'q:{x[2]}') for i, x in enumerate(show, 1)][k:k+4] for k in range(0, len(show), 4)]); return True
def open_(pub, slug):
    from desk import title
    s = state(pub, slug); r = pub.st['stories'].get(slug) or {}
    if s == 'hidden': pub.io.menu(f'🙈 {e(title(pub, slug))}\n\nThis story is hidden. It is not on the website.', rows=[[('👁 Show it again', f'h:s:{slug}')]]); return None
    if s not in SHOWN: return 'This story is not published.'
    rows = [[('✏️ Fix', f'f:s:{slug}'), ('🙈 Hide', f'h:y:{slug}')]]
    if s == 'posted': rows.append([('🔁 Repost', f'r:{slug}'), ('⭐ Main story', f'm:{slug}')])
    pub.io.menu(f'<b>{e(title(pub, slug))}</b>\n\n🌐 https://alem24.uz/kr/{slug}/' + (f'\n📣 https://t.me/{pub.cfg["channel"][1:]}/{r["message"]}' if r.get('message') else ''), rows=rows); return None
def hide_list(pub, keys):
    from desk import title
    S = sorted(((r.get('since', ''), s) for s, r in pub.st['stories'].items() if r.get('state') == 'posted' and len(s) < 58), reverse=True)[:10]; H = [s for s, r in pub.st['stories'].items() if r.get('state') == 'hidden']
    if not S and not H: pub.io.menu('There is no published story yet.', keys=keys); return
    pub.io.menu('🙈 <b>Which story should leave the website?</b>\nYou can bring it back at any time.\n\n' + '\n\n'.join(f'<b>{i}.</b> {e(title(pub, s))}' for i, (_, s) in enumerate(S, 1)) + ('\n\n<b>Hidden now</b>\n' + '\n'.join(f'• {e(title(pub, s))}' for s in H[-8:]) if H else '') + f'\n\nAn older story? Press «{FIND}».',
                rows=[[(f'🙈 {i}', f'h:y:{s}') for i, (_, s) in enumerate(S, 1)][k:k+5] for k in range(0, len(S), 5)] + [[(f'👁 Show: {title(pub, s)[:28]}', f'h:s:{s}')] for s in H[-8:]])
def mark(pub, slug, word):
    t = re.sub(r'(?m)^status:.*$', f'status: "{word}"', fix.read(pub, slug), count=1)
    with open(f'{pub.root}/_stories/{slug}.md', 'w', encoding='utf-8') as f: f.write(t)
def press(pub, what, slug):
    import pages
    r = pub.st['stories'].get(slug) or {}; now = pub.io.now(); build = lambda: pages.build(pub.root, now.strftime('%Y-%m-%d'))
    if what == 'y':
        if r.get('state') not in SHOWN: return 'This story is hidden already.' if r.get('state') == 'hidden' else 'This story is not published.'
        mark(pub, slug, 'hidden'); r.update(was=r['state'], state='hidden'); r.pop('proof', None)
        if (pub.st.get('main') or {}).get('slug') == slug: pub.st.pop('main')
        pub.st.get('again', {}).pop(slug, None) if pub.st.get('again', {}).get(slug) == 'queued' else None
        for d in (f'{pub.root}/{slug}', f'{pub.root}/kr/{slug}'): shutil.rmtree(d, ignore_errors=True)
        build()
        for p in glob.glob(f'{pub.root}/tema/*/index.html') + glob.glob(f'{pub.root}/kr/tema/*/index.html') + glob.glob(f'{pub.root}/qaraqalpaqstan/*/index.html') + glob.glob(f'{pub.root}/kr/qaraqalpaqstan/*/index.html'):      # the page of a topic or district that has no story left
            if f'/{slug}/"' in open(p, encoding='utf-8').read(): shutil.rmtree(os.path.dirname(p))
        pub.save(f'Publish without {slug}')
        return '🙈 Hidden. It leaves the website in about two minutes.\nThe posts in Telegram, Instagram, Facebook, Threads and YouTube stay. If they must go too, please delete them there.' + (f'\nTelegram: https://t.me/{pub.cfg["channel"][1:]}/{r["message"]}' if r.get('message') else '') + f'\nTo bring the story back, press «{HIDE}» or find it with «{FIND}».'
    if r.get('state') != 'hidden': return 'This story is not hidden.'
    mark(pub, slug, 'approved'); r['state'] = r.pop('was', 'posted'); r['proof'] = now.isoformat(timespec='seconds'); build(); pub.save(f'Publish {slug}'); return f'👁 The story is back in about two minutes: https://alem24.uz/kr/{slug}/'
