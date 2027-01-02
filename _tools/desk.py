"""The editor's desk in the private chat with the bot (Alimbek, 1 Jan 2027). Buttons at the bottom: Waiting, Stats, Repost, Pause or Resume. Buttons under a draft: Approve, Reject, Later, Breaking.
A press is only written down (and saved) at once; the work is done after that, his stories first. State, in _state/queue.json (public: only numbers, names of pages and times, never text):
line {draft: {sha, how}}   later {draft: {sha, at}}   paused true   again {slug: state}   pin {message, until}   brief day   desk version"""
import datetime as D, html, json, os, re
import ads, find, fix
VERSION = '6'; WAIT, STATS, AGAIN, PAUSE, RESUME, MAIN, TOPIC = '📋 Waiting', '📊 Stats', '🔁 Repost', '⏸ Pause', '▶️ Resume', '⭐ Main story', '🏷 Topics'
SCRIPT = '📝 Update script'
TIMES = ('08:00', '12:00', '18:00', '21:00')
PRESS = r'([ynblt]):(\d+):([0-9a-f]{40})(?::(\d\d:\d\d))?'
e = lambda t: html.escape(str(t), quote=False)
def keys(pub): return [[WAIT, STATS], [MAIN, TOPIC], [fix.FIX, find.HIDE], [find.FIND, ads.ADS], [SCRIPT, AGAIN], [RESUME if pub.st.get('paused') else PAUSE]]
def under(n, sha): return [[('✅ Approve', f'y:{n}:{sha}'), ('❌ Reject', f'n:{n}:{sha}')], [('🕗 Later', f'l:{n}:{sha}'), ('⚡ Breaking', f'b:{n}:{sha}')]]
def open_(pub): return [(n, a['sha']) for n, a in sorted(pub.st.get('asked', {}).items(), key=lambda x: int(x[0])) if a.get('sha') and n not in pub.st['pulls'] and n not in pub.st.get('line', {})]
def hello(pub):
    if pub.st.get('desk') == VERSION or not hasattr(pub.io, 'menu'): return
    pub.io.menu('A new button is below: 📝 Update script. Press it in the evening before you record: you get the script once more, with every story that came since.', keys=keys(pub)); pub.st['desk'] = VERSION; pub.save('The desk has new buttons')

def word(pub, t):
    """What he wrote or pressed at the bottom. True if it was for the desk."""
    if t == WAIT: waiting(pub)
    elif t == STATS: pub.io.menu(stats(pub), keys=keys(pub))
    elif t == AGAIN: repost(pub)
    elif t == MAIN: main_list(pub)
    elif t == TOPIC: topic_list(pub)
    elif t == fix.FIX: fix.start(pub, keys(pub))
    elif t == find.FIND: find.ask(pub, keys(pub))
    elif t == find.HIDE: find.hide_list(pub, keys(pub))
    elif t == SCRIPT: new_script(pub)
    elif t == ads.ADS: ads.menu(pub, keys(pub))
    elif re.match(r'(?i)(?:topic|tema)[: ]', t or ''): topic_new(pub, re.sub(r'(?i)^(?:topic|tema)[: ]+', '', t).strip())
    elif t in (PAUSE, RESUME):
        on = t == PAUSE
        if on: pub.st['paused'] = True
        else: pub.st.pop('paused', None)
        pub.save('Paused' if on else 'Resumed')
        pub.io.menu('⏸ Paused. Nothing goes out by itself now. New stories wait for you in the list. What you approve yourself still goes out. Press Resume to go on.' if on else f'▶️ Going on. Stories wait for you: {len(open_(pub))}.', keys=keys(pub))
    else: return fix.word(pub, t, keys(pub)) or find.word(pub, t, keys(pub))
    return True
def new_script(pub):
    """evening.py waits for this while it waits for his voice (1 Jan 2027)."""
    now = pub.io.now()
    if not (18, 0) <= (now.hour, now.minute) < (20, 35): pub.io.menu('📝 This button works from 18:00 to 20:35, while the evening video waits for your voice.', keys=keys(pub)); return
    pub.st['script_new'] = int(now.timestamp()); pub.save('A new script, please')
    pub.io.menu('📝 Got it. The new script comes in one or two minutes. The computer voice needs about 45 minutes after the first script. If it is not ready yet, the new script comes right after that.\nIf I already told you that your voice is good, nothing changes: the newest stories are shown at the end without a voice.', keys=keys(pub))
def waiting(pub):
    have = {str(p['number']): p for p in pub.io.open_pulls()}; rows, L = [], []
    for n, sha in open_(pub):
        p = have.get(n)
        if not p or p['head_sha'] != sha: continue      # closed or changed since
        try: m = pub.load(p['files'], sha)[2]
        except ValueError: continue
        at = pub.st.get('later', {}).get(n); L.append(f'<b>{n}.</b> {e(m["title"])}' + (f'\n🕗 {D.datetime.fromisoformat(at["at"]):%d.%m, %H:%M}' if at else ''))
        rows.append([(f'✅ {n}', f'y:{n}:{sha}'), (f'❌ {n}', f'n:{n}:{sha}'), (f'🕗 {n}', f'l:{n}:{sha}'), (f'⚡ {n}', f'b:{n}:{sha}')])
    if not L: pub.io.menu('Nothing is waiting for you. ✅', keys=keys(pub)); return
    for i in range(0, len(L), 15):
        k = rows[i:i+15]; pub.io.menu((f'📋 Waiting for you: {len(L)}\n\n' if not i else '') + '\n\n'.join(L[i:i+15]), rows=k + ([[(f'✅ Approve all {len(k)}', 'z:ask:0')]] if len(k) > 1 else []))
def every(pub, what, i, c):
    """Approve all (Alimbek, 1 Jan 2027). It takes only the drafts of the message that he pressed, in exactly the versions that stood there, and asks once more. A draft with its own time (Later) keeps it."""
    st = pub.st; free = dict(open_(pub))
    if what == 'ask':
        L = [b['callback_data'].split(':')[1:3] for r in (c['message'].get('reply_markup') or {}).get('inline_keyboard', []) for b in r if re.fullmatch(r'y:\d+:[0-9a-f]{40}', b.get('callback_data') or '')]
        L = [x for x in L if free.get(x[0]) == x[1] and x[0] not in st.get('later', {})]
        if not L: return 'Nothing in this list is waiting any more.'
        st['every'] = {'id': str(int(pub.io.now().timestamp())), 'L': L}; pub.save('Approve all: asked once more')
        pub.io.menu(f'Publish all {len(L)} now? Drafts: {", ".join(n for n, _ in L)}', rows=[[(f'✅ Yes, publish all {len(L)}', f'z:yes:{st["every"]["id"]}'), ('No', f'z:no:{st["every"]["id"]}')]]); return None
    a = st.get('every') or {}
    if a.get('id') != i: return 'This button is old. Press 📋 Waiting again.'
    del st['every']
    if what == 'no': pub.save('Approve all: no'); return 'OK, nothing was approved.'
    ok = [n for n, sha in a['L'] if free.get(n) == sha]
    for n, sha in a['L']:
        if n in ok: st.setdefault('line', {})[n] = {'sha': sha, 'how': 'y'}; st.get('later', {}).pop(n, None)
    pub.save(f'{len(ok)} drafts are in line')
    return f'✅ Got it. In line now: {len(ok)}.' + (f' Not taken, because they changed or you decided before: {len(a["L"]) - len(ok)}.' if len(ok) < len(a['L']) else '')

def press(pub, what, n, sha, at=None):
    """Writes the press down. Returns what he reads at once, or None when a question with buttons was sent."""
    st = pub.st
    if n in st['pulls'] or n in st.get('line', {}): return 'You already decided about this draft.'
    if st.get('asked', {}).get(n, {}).get('sha') != sha: return 'This is an old version. Please use the newest message.'
    if what == 'n': st['pulls'][n] = 'rejected'; st.get('later', {}).pop(n, None); pub.save(f'Draft {n} rejected'); return f'❌ Draft {n} is rejected. It will not be published.'
    if what == 'l':
        pub.io.menu(f'🕗 When should draft {n} go out?', rows=[[(t, f't:{n}:{sha}:{t}') for t in TIMES[:2]], [(t, f't:{n}:{sha}:{t}') for t in TIMES[2:]]]); return None
    if what == 't':
        now = pub.io.now(); h, mi = map(int, at.split(':')); when = now.replace(hour=h, minute=mi, second=0, microsecond=0); when += D.timedelta(days=when <= now)
        st.setdefault('later', {})[n] = {'sha': sha, 'at': when.isoformat(timespec='minutes')}; pub.save(f'Draft {n} goes out later'); return f'🕗 Draft {n} goes out {"today" if when.date() == now.date() else "tomorrow"} at {at}.'
    st.setdefault('line', {})[n] = {'sha': sha, 'how': what}; st.get('later', {}).pop(n, None); pub.save(f'Draft {n} is in line')
    return f'✅ Draft {n}: got it. It is first in line now.' if what == 'y' else f'⚡ Draft {n}: got it. It goes out as breaking news.'
def work(pub):
    """Publishes what he approved, and what he planned for a time that has come."""
    now = pub.io.now(); st = pub.st; did = False
    for n, a in list(st.get('later', {}).items()):
        if n in st['pulls']: del st['later'][n]; continue
        if now >= D.datetime.fromisoformat(a['at']): st.setdefault('line', {})[n] = {'sha': a['sha'], 'how': 'y'}; del st['later'][n]; pub.save(f'Draft {n}: its time has come')
    for n, a in list(st.get('line', {}).items()):
        if n in st['pulls']: del st['line'][n]; continue
        files = pub.io.files_at(n, a['sha'])
        if files is None: del st['line'][n]; pub.save(f'Draft {n} was changed'); pub.io.tell(f'Draft {n} was changed after you got it, so it did not go out. The new version will come soon.'); continue
        before = len(pub.alerts); pub.mine = a['how']
        try: pub.accept(n, files, a['sha'])
        finally: pub.mine = None
        st['line'].pop(n, None); did = True
        if len(pub.alerts) > before: pub.save(f'Draft {n} left the line'); pub.io.tell(f'Draft {n} was not published: {pub.alerts[-1]}')
        else: pub.save(f'Draft {n} left the line'); pub.io.tell(f'🌐 Draft {n} is going on the website: https://alem24.uz/kr/{st["pulls"][n]}/\nThe channel gets it as soon as the page is open.')
    return did

# ---- stats ----
def views(pub, least):
    """{number of the post: views}, from the public page of the channel."""
    out, url = {}, 'https://t.me/s/' + pub.cfg['channel'][1:]
    for _ in range(20):      # a week is about 15 pages
        t = pub.io.download(url).decode('utf-8', 'replace'); got = {}
        for x in t.split('data-post="')[1:]:
            n = re.match(r'[^/"]+/(\d+)"', x); v = re.search(r'message_views">([\d.]+)([KM]?)<', x)
            if n and v: got[int(n[1])] = round(float(v[1]) * {'': 1, 'K': 1000, 'M': 1000000}[v[2]])
        if not got or set(got) <= set(out): break
        out.update(got)
        if min(got) <= least: break
        url = f'https://t.me/s/{pub.cfg["channel"][1:]}?before={min(got)}'
    return out
def title(pub, slug):
    from story import parse
    try: return parse(open(f'{pub.root}/_stories/{slug}.md', encoding='utf-8').read())['title']
    except Exception: return slug
def members(pub):
    """How many members the channel has now, and how that changed. The older numbers come from the ranking of channels, which is read every day at 5:00."""
    try: n = pub.io.members()
    except Exception as x: print('Members:', type(x).__name__); return '👥 Members: Telegram did not say it now.'
    try: H = {d: v['alem24_uz'][2] for d, v in json.load(open(pub.root + '/_state/rank.json', encoding='utf-8'))['history'].items() if 'alem24_uz' in v}
    except (OSError, ValueError, KeyError, IndexError): H = {}
    today = pub.io.now().date(); ago = lambda d: (today - D.date.fromisoformat(d)).days; part = []
    if str(today) in H: part.append(f'{n - H[str(today)]:+d} since 5:00 today')
    week = [d for d in H if 1 <= ago(d) <= 7]
    if week: d = min(week); part.append(f'{n - H[d]:+d} in {ago(d)} day{"s" if ago(d) > 1 else ""}')
    return f'👥 <b>Members: {n}</b>' + (f' ({", ".join(part)})' if part else '')
def overall(pub):
    """All stories: how many, in which sections, about which topics (his wish of 1 Jan 2027)."""
    from story import parse, topics
    import collections
    X = []
    for s, r in pub.st['stories'].items():
        if r.get('state') not in ('posted', 'site only'): continue
        try: X.append(parse(open(f'{pub.root}/_stories/{s}.md', encoding='utf-8').read()))
        except Exception: continue
    if not X: return '📰 No posts yet.'
    now = pub.io.now().date(); day = collections.Counter(str(m['date'])[:10] for m in X); first = D.date.fromisoformat(min(day)); sec = collections.Counter(m['section'] for m in X); new = collections.Counter(m['section'] for m in X if str(m['date'])[:10] == str(now)); top = collections.Counter(a for m in X for a in topics(m))
    return f'📰 <b>All posts: {len(X)}</b>\nToday {day[str(now)]}, yesterday {day[str(now - D.timedelta(days=1))]}, about {round(len(X) / ((now - first).days + 1))} a day\n\n🗂 <b>Sections</b> (all, and today)\n' + '\n'.join(f'{k} – {e(a)}' + (f' (+{new[a]})' if new[a] else '') for a, k in sec.most_common()) + '\n\n🏷 <b>Topics written about most</b>\n' + '\n'.join(f'{k} – {e(a)}' for a, k in top.most_common(10))
FROM = {'telegram': 'Telegram', 'google': 'Google', 'yandex': 'Yandex', 'bing': 'Bing, DuckDuckGo', 'instagram': 'Instagram', 'threads': 'Threads', 'facebook': 'Facebook', 'youtube': 'YouTube', 'whatsapp': 'WhatsApp', 'other': 'Other websites', 'direct': 'Direct, or the app did not say'}
CLICKS = '2027-01-01T17:30:00+05:00'      # from this time on our links in Telegram carry their mark
def counter(pub): return json.loads(pub.io.download('https://alem24-xabar.alem24-uz.workers.dev/from.json'))
def readers(pub):
    """Where the readers of the website come from: today, and in the last 7 days. The website counts only these words."""
    try: J = counter(pub)
    except Exception as x: print('Readers:', type(x).__name__); return '🌐 Website: no numbers now.'
    today = str(pub.io.now().date()); R = J.get('days', {}); W = {}
    for d in R.values():
        for k, n in d.items():
            if k in FROM: W[k] = W.get(k, 0) + int(n)
    now = {k: int(n) for k, n in R.get(today, {}).items() if k in FROM}; site = int(J.get('site') or 0)
    return '🌐 <b>Website: where readers come from</b> (today, and 7 days)\n' + ('\n'.join(f'{now.get(k, 0)} / {n} – {FROM[k]}' for k, n in sorted(W.items(), key=lambda x: -x[1])) or 'No visits counted yet. The counting began on 1 January 2027.') + (f'\nPages opened since the start: {site}' if site else '')
def listens(pub):
    """How many times the stories were listened to (his wish of 2 Jan 2027). The website counts a listen when the sound starts, once a day for one phone."""
    try:
        J = json.loads(pub.io.download('https://alem24-listens.alem24-uz.workers.dev/')); day = {x['day']: int(x['n']) for x in J['days']}; L = [(int(x['n']), x['slug']) for x in J['stories'] if re.fullmatch(r'[a-z0-9-]{3,60}', x['slug'])]
    except Exception as x: print('Listens:', type(x).__name__); return '🎧 Listening: no numbers now.'
    if not L: return '🎧 <b>Listening</b>\nNobody has listened yet. The counting began on 2 January 2027.'
    now = pub.io.now().date(); week = sum(day.get(str(now - D.timedelta(days=i)), 0) for i in range(7))
    return f'🎧 <b>Listening</b>\nToday {day.get(str(now), 0)}, 7 days {week}, all time {sum(n for n, _ in L)}\n' + '\n'.join(f'{n} – {e(title(pub, s))}' for n, s in sorted(L, key=lambda x: (-x[0], x[1]))[:3])
def short(t):
    """Telegram refuses a message of more than 4096 letters, so the last lines of a long one are left out."""
    size = lambda t: len(html.unescape(re.sub('<[^>]+>', '', t)).encode('utf-16-le')) // 2
    if size(t) <= 4000: return t
    while size(t) > 3990: t = t.rpartition('\n')[0]
    return t + '\n…'
def stats(pub): return short('\n\n'.join(x for x in ('📊 <b>Statistics</b>\n\n' + members(pub), overall(pub), readers(pub), listens(pub), last_day(pub)) if x))
def week(pub, W, V, now):
    """The five most read stories of the last 7 days, and the hours in which a post is read most. Only posts that stood in the channel for a whole day are compared by the hour."""
    L = sorted(((V[r['message']], s) for s, r in W.items() if r['message'] in V), reverse=True); by = {}
    for v, s in L:
        at = D.datetime.fromisoformat(W[s]['since'])
        if now - at > D.timedelta(days=1): by.setdefault(at.hour // 3 * 3, []).append(v)
    from story import parse, topics
    sec, top = {}, {}
    for v, s in L:
        if now - D.datetime.fromisoformat(W[s]['since']) < D.timedelta(hours=3): continue      # a young post had no time to be read
        try: m = parse(open(f'{pub.root}/_stories/{s}.md', encoding='utf-8').read())
        except Exception: continue
        sec.setdefault(m['section'], []).append(v)
        for x in topics(m): top.setdefault(x, []).append(v)
    mean = lambda by, least: sorted(((round(sum(v) / len(v)), len(v), a) for a, v in by.items() if len(v) >= least), reverse=True)      # one or two posts say nothing
    show = lambda name, R: f'\n\n{name} (views for one post, last 7 days)\n' + '\n'.join(f'{v} 👁 {e(a)}, {k} posts' for v, k, a in R) if R else ''
    best = sorted(((round(sum(v) / len(v)), len(v), h) for h, v in by.items() if len(v) >= 5), reverse=True)
    return show('📈 <b>Sections read most</b>', mean(sec, 3)) + show('📈 <b>Topics read most</b>', mean(top, 3)[:7]) + ('\n\n🏆 <b>Top 5 of the last 7 days</b>\n' + '\n'.join(f'{v} 👁 {e(title(pub, s))}' for v, s in L[:5]) if len(L) > 5 else '') + ('\n\n🕒 <b>Best hours to post</b> (views for one post, last 7 days)\n' + '\n'.join(f'{h:02}:00–{h + 3:02}:00: {v} 👁, {k} posts' for v, k, h in best[:4]) + ('\nStill early: wait for two or three weeks before you trust it.' if len(pub.st['stories']) < 600 else '') if len(best) > 1 else '')
def clicked(pub, W, V, now):
    """Who wants to know more: how many of 100 views in Telegram ended in a press on the link (his wish of 1 Jan 2027)."""
    from story import parse, topics
    try: C = counter(pub).get('clicks', {})
    except Exception as x: print('Clicks:', type(x).__name__); return ''
    R = [(int(C.get(s, 0)), V[r['message']], s) for s, r in W.items() if r['since'] >= CLICKS and V.get(r['message']) and now - D.datetime.fromisoformat(r['since']) > D.timedelta(hours=3)]
    if len(R) < 5 or not sum(x[0] for x in R): return '\n\n👆 <b>Clicks from Telegram to the website</b>\nNot enough numbers yet. They come from posts after 17:30 on 1 January.'
    by = {}
    for c, v, s in R:
        try: T = topics(parse(open(f'{pub.root}/_stories/{s}.md', encoding='utf-8').read()))
        except Exception: continue
        for a in T: by.setdefault(a, []).append((c, v))
    rate = lambda L: 100 * sum(c for c, _ in L) / sum(v for _, v in L); best = sorted(((rate(L), len(L), a) for a, L in by.items() if len(L) >= 3), reverse=True)[:7]
    return f'\n\n👆 <b>Clicks from Telegram to the website</b> (from 100 views, last 7 days)\nAll posts: {rate([x[:2] for x in R]):.1f}' + ('\n\n<b>Topics people want to read more about</b>\n' + '\n'.join(f'{p:.1f} – {e(a)}, {k} posts' for p, k, a in best) if best else '') + '\n\n<b>Stories clicked most</b>\n' + '\n'.join(f'{100 * c / v:.0f} ({c} of {v}) – {e(title(pub, s))}' for c, v, s in sorted(R, key=lambda x: -x[0] / x[1])[:5] if c)
def last_day(pub):
    now = pub.io.now(); S = {s: r for s, r in pub.st['stories'].items() if r.get('message') and now - D.datetime.fromisoformat(r['since']) < D.timedelta(hours=24)}; no = '👁 Telegram did not show the views now. Please try again in a few minutes.'
    if not S: return '👁 No posts in the last 24 hours.'
    W = {s: r for s, r in pub.st['stories'].items() if r.get('message') and now - D.datetime.fromisoformat(r['since']) < D.timedelta(days=7)}
    try: V = views(pub, min(r['message'] for r in W.values()))
    except Exception as x: print('Views:', type(x).__name__); return no
    L = sorted(((V[r['message']], s) for s, r in S.items() if r['message'] in V), reverse=True)
    if not L: return no
    ripe = [x for x in L if now - D.datetime.fromisoformat(S[x[1]]['since']) > D.timedelta(hours=3)]; old = [x for x in ripe if x not in L[:3]]      # a young post had no time to be read
    line = lambda x: f'{x[0]} 👁 {e(title(pub, x[1]))}'
    return f'👁 <b>The last 24 hours in Telegram</b>\nPosts: {len(S)}. Views: {sum(x[0] for x in L)}, about {round(sum(x[0] for x in L) / len(L))} for one post.' + '\n\n<b>Read most</b>\n' + '\n'.join(map(line, L[:3])) + ('\n\n<b>Read least</b> (older than 3 hours)\n' + '\n'.join(map(line, old[-3:][::-1])) if old else '') + week(pub, W, V, now) + clicked(pub, W, V, now)

# ---- the main story of the website (1 Jan 2027) ----
def main_list(pub):
    now = pub.io.now(); cur = (pub.st.get('main') or {}).get('slug'); L = sorted(((r['since'], s) for s, r in pub.st['stories'].items() if r.get('state') == 'posted' and now - D.datetime.fromisoformat(r['since']) < D.timedelta(days=2) and len(s) < 60), reverse=True)[:10]
    if not L: pub.io.menu('There is no story of the last two days.', keys=keys(pub)); return
    pub.io.menu('⭐ <b>Which story should stand big at the top of the website?</b>\nNow: ' + (f'{e(title(pub, cur))} (you chose it)' if cur else 'the newest story, by itself') + '\n\n' + '\n\n'.join(f'<b>{i}.</b> {e(title(pub, s))}' for i, (_, s) in enumerate(L, 1)), rows=[[(f'⭐ {i}', f'm:{s}') for i, (_, s) in enumerate(L, 1)][k:k+5] for k in range(0, len(L), 5)] + ([[('🔄 The newest, by itself', 'm:auto')]] if cur else []))
def main(pub, slug):
    if slug == 'auto': pub.st.pop('main', None); pub.st['design'] = ''; pub.save('The main story is the newest one again'); return '🔄 The newest story stands at the top again. It takes about two minutes.'
    if (pub.st['stories'].get(slug) or {}).get('state') != 'posted': return 'This story is not on the website.'
    pub.st['main'] = {'slug': slug, 'at': pub.io.now().isoformat(timespec='minutes')}; pub.st['design'] = ''; pub.save(f'{slug}: the main story'); return '⭐ Done. It stands at the top of the website in about two minutes and stays there until you change it.'

# ---- topics that he adds himself (1 Jan 2027). State: topics_own [names], topics_no [names he refused], topic_ask {name, day} ----
COMMON = set('Jańa Jaqın Prezident Prezidenti Premer Keńes Keńesi Bas Milliy Gazeta Press Respublikası Respublika Ministrler Ministrligi Sırtqı Awqamı Social Oraylıq Xalıq Xalıqaralıq Kabineti Arqa Qubla Batıs Shıǵıs Birlesken Joqarı Ullı Maqtanıw Donald Shavkat Vladimir Ilon Time Times News Jazeera Reuters Qaraqalpaqstan Qaraqalpaq Ózbekstan Tashkent Nókis Rojdestvo Álem ÁLEM Instagram Telegram YouTube Internet Yanvar'.split())
def told(pub, days=None):
    from pages import load
    X = load(pub.root)
    if days: since = str(pub.io.now().date() - D.timedelta(days=days)); X = [x for x in X if x['date'][:10] > since]
    return X
def topic_list(pub):
    from pages import about
    own = pub.st.get('topics_own', []); X = told(pub) if own else []; from story import tag_slug
    pub.io.menu('🏷 <b>Your own topics</b>\n' + ('\n'.join(f'• {e(t)}: {sum(about(t, x) for x in X)} stories' for t in own) or 'None yet.') + '\n\nTo add one, write to me: <b>topic Venesuela</b>\nWrite the name in Latin letters, as it stands in the stories. Every story with this name in its title or summary goes on the page of the topic, the new ones too.', **({'rows': [[(f'❌ {t}', f't:del:{tag_slug(t)}')] for t in own]} if own else {'keys': keys(pub)}))
def topic_new(pub, name):
    from pages import about; from story import TOPICS, tag_slug
    own = pub.st.setdefault('topics_own', []); say = lambda x: pub.io.menu(x, keys=keys(pub))
    if not re.fullmatch(r"[A-ZÁÉÍÓÚÝǴŃ][A-Za-zÁÉÍÓÚÝǴŃáéíóúýǵńıİ’' -]{2,28}", name) or not tag_slug(name): return say('⚠️ Please write the name in Latin letters with a capital at the beginning, for example: <b>topic Venesuela</b>')
    if tag_slug(name) in {tag_slug(t) for t in TOPICS + own}: return say(f'The topic «{e(name)}» is there already.')
    if len(own) >= 40: return say('⚠️ There are 40 topics of yours already. Please take one away first.')
    n = sum(about(name, x) for x in told(pub))
    if n < 2: return say(f'I found {n} stories with «{e(name)}» in the title or summary. A topic needs at least 2. Is the name written as in the stories?')
    own.append(name); pub.st['design'] = ''; pub.save('A new topic'); say(f'✅ The topic «{e(name)}» is added with {n} stories. Its page is ready in about two minutes: https://alem24.uz/kr/tema/{tag_slug(name)}/')
def topic(pub, what, key):
    from story import tag_slug
    own = pub.st.setdefault('topics_own', []); ask = pub.st.get('topic_ask') or {}
    if what == 'del':
        t = next((t for t in own if tag_slug(t) == key), None)
        if not t: return 'This topic is gone already.'
        own.remove(t); pub.st.setdefault('topics_no', []).append(t); pub.st['design'] = ''; pub.save('A topic is taken away'); return f'❌ The topic {t} is taken away. The stories stay.'
    if what not in ('yes', 'no') or ask.get('done') or key != ask.get('day'): return 'This button is old.'
    ask['done'] = what
    if what == 'no': pub.st.setdefault('topics_no', []).append(ask['name']); pub.save('A topic is refused'); return f'OK. I will not ask about {ask["name"]} again.'
    topic_new(pub, ask['name']); return '✅'
def topic_idea(pub):
    """Once a day at noon: a name that stands in the titles or summaries of five or more stories of the week and has no topic yet."""
    now = pub.io.now(); day = now.strftime('%Y-%m-%d')
    if not hasattr(pub.io, 'menu') or not 12 <= now.hour < 15 or (pub.st.get('topic_ask') or {}).get('day') == day: return
    from pages import about; from story import TOPICS, DISTRICTS
    X = told(pub, 7); have = ' '.join([*TOPICS, *DISTRICTS, *pub.st.get('topics_own', []), *(t for x in X for t in x['tags'])]); no = COMMON | set(pub.st.get('topics_no', [])) | {w for x in X for s in x['sources'] for w in re.findall(r'\w+', str(s['name']))}; W = {}
    for x in X:
        for p in [x['summary'], *x['body']]:
            for w in re.findall(r'(?<=[a-záıǵńóúı,] )([A-ZÁÉÍÓÚÝǴŃ][a-záéíóúýǵńı]{3,})', p): W.setdefault(w, set()).add(x['slug'])
    names = [w for w in W if w not in no and w not in have and not any(w != k and w.startswith(k) for k in [*W, *no] if len(k) > 3)]
    best = max(((sum(about(w, x) for x in X), w) for w in names), default=(0, ''))
    pub.st['topic_ask'] = {'day': day, 'name': best[1]} if best[0] >= 5 else {'day': day, 'name': '', 'done': 'none'}; pub.save('An idea for a topic')
    if best[0] >= 5: pub.io.menu(f'🏷 <b>Add the topic «{e(best[1])}» to the website?</b>\n{best[0]} stories of the last 7 days are about it. It gets its own page under Temalar.', rows=[[('✅ Yes', f't:yes:{day}'), ('❌ No', f't:no:{day}')]])

# ---- the same story once more ----
def repost(pub):
    now = pub.io.now(); S = {s: r for s, r in pub.st['stories'].items() if r.get('state') == 'posted' and r.get('message') and now - D.datetime.fromisoformat(r['since']) > D.timedelta(days=1) and s not in pub.st.get('again', {})}
    try: V = views(pub, min(sorted(r['message'] for r in S.values())[-60:])) if S else {}
    except Exception as x: print('Views:', type(x).__name__); V = {}
    L = sorted(((V.get(r['message'], 0), r['since'], s) for s, r in S.items()), reverse=True)[:8]
    if not L: pub.io.menu('There is no older story to post again yet.', keys=keys(pub)); return
    L = [x for x in L if len(x[2].encode()) < 62]
    pub.io.menu('🔁 Which story should go to the channel once more? These were read most:\n\n' + '\n\n'.join(f'<b>{i}.</b> {e(title(pub, x[2]))} ({x[0]} 👁)' for i, x in enumerate(L, 1)), rows=[[(f'🔁 {i}', f'r:{x[2]}') for i, x in enumerate(L, 1)][k:k+4] for k in range(0, len(L), 4)])
def again(pub, slug):
    r = pub.st['stories'].get(slug) or {}; A = pub.st.setdefault('again', {})
    if r.get('state') != 'posted': return 'This story cannot be posted again.'
    if slug in A: return 'This story was already posted again.'
    A[slug] = 'queued'; pub.save(f'{slug}: once more, in line'); return '🔁 Got it. It goes to the channel now.'
def post_again(pub):
    from publish import Refused; from story import parse, post
    for slug, state in list(pub.st.get('again', {}).items()):
        if state == 'sending': pub.st['again'][slug] = 'uncertain'; pub.alert(f'{slug}: a run ended while posting it again. Look at the channel.'); pub.save(f'{slug}: once more, needs a look')
        if state != 'queued': continue
        m = parse(open(f'{pub.root}/_stories/{slug}.md', encoding='utf-8').read()); img = f'{pub.root}/img/{slug}.jpg'; img = img if os.path.exists(img) else f'{pub.root}/img/{slug}-card-kr.jpg'
        import pictures, tempfile; box = tempfile.TemporaryDirectory(); img = pictures.stamp(pub.root, img, m, box.name) if img.endswith(f'/{slug}.jpg') else img
        pub.st['again'][slug] = 'sending'; pub.save(f'{slug}: sending')
        try: pub.io.send(img, post(slug, m), silent=True); pub.st['again'][slug] = 'posted'
        except Refused as x: pub.st['again'][slug] = 'refused'; pub.alert(f'{slug}: Telegram refused the second post ({x})')
        except Exception as x: pub.st['again'][slug] = 'uncertain'; pub.alert(f'{slug}: no clear answer from Telegram ({type(x).__name__}). Look at the channel. It will not be posted again.')
        pub.save(f'{slug}: once more, {pub.st["again"][slug]}')

# ---- breaking news: a red line above the post, and one day at the top of the channel ----
URGENT = '🔴 <b>⚡ ШУҒЫЛ</b>\n\n'
def pin(pub, message):
    if pub.io.pin(message): pub.st['pin'] = {'message': message, 'until': (pub.io.now() + D.timedelta(days=1)).isoformat(timespec='minutes')}; pub.save('Breaking news is at the top')
    else: pub.alert('the breaking story is in the channel, but the bot could not pin it. Please pin it yourself.')
def unpin(pub):
    p = pub.st.get('pin')
    if p and pub.io.now() >= D.datetime.fromisoformat(p['until']): pub.io.unpin(p['message']); del pub.st['pin']; pub.save('Breaking news is no longer at the top')

# ---- 8 o'clock: what happened in the night ----
def brief(pub):
    now = pub.io.now(); day = now.strftime('%Y-%m-%d')
    if not 8 <= now.hour < 11 or pub.st.get('brief') == day: return
    since = (now.replace(hour=22, minute=0) - D.timedelta(days=1)).isoformat(); S = [(s, r) for s, r in pub.st['stories'].items() if r['since'] >= since]
    out = [s for s, r in S if r['state'] == 'posted']; bad = [s for s, r in S if r['state'] in ('uncertain', 'refused', 'page failed', 'photo failed')]; w = open_(pub); pub.st['brief'] = day; pub.save('The morning message')
    m = pub.st.get('main') or {}; top = f'\n\n⭐ Main story of the website: {e(title(pub, m["slug"]))}, since {m["at"][8:10]}.{m["at"][5:7]}. Press «{MAIN}» to change it.' if m else ''
    pub.io.menu(f'☀️ <b>Good morning!</b>\n\nPublished since 22:00: {len(out)}\n' + ''.join(f'• {e(title(pub, s))}\n' for s in out[:12]) + (f'…and {len(out) - 12} more\n' if len(out) > 12 else '') + f'\nWaiting for you: {len(w)}' + (f'\n\n⚠️ Not posted: {len(bad)}\n' + '\n'.join(f'• {e(title(pub, s))}' for s in bad) if bad else '\nProblems: none') + top, keys=keys(pub))
