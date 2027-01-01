"""The editor's desk in the private chat with the bot (Alimbek, 1 Jan 2027). Buttons at the bottom: Waiting, Stats, Repost, Pause or Resume. Buttons under a draft: Approve, Reject, Later, Breaking.
A press is only written down (and saved) at once; the work is done after that, his stories first. State, in _state/queue.json (public: only numbers, names of pages and times, never text):
line {draft: {sha, how}}   later {draft: {sha, at}}   paused true   again {slug: state}   pin {message, until}   brief day   desk version"""
import datetime as D, html, os, re
VERSION = '2'; WAIT, STATS, AGAIN, PAUSE, RESUME = '📋 Waiting', '📊 Stats', '🔁 Repost', '⏸ Pause', '▶️ Resume'
TIMES = ('08:00', '12:00', '18:00', '21:00')
PRESS = r'([ynblt]):(\d+):([0-9a-f]{40})(?::(\d\d:\d\d))?'
e = lambda t: html.escape(str(t), quote=False)
def keys(pub): return [[WAIT, STATS], [AGAIN, RESUME if pub.st.get('paused') else PAUSE]]
def under(n, sha): return [[('✅ Approve', f'y:{n}:{sha}'), ('❌ Reject', f'n:{n}:{sha}')], [('🕗 Later', f'l:{n}:{sha}'), ('⚡ Breaking', f'b:{n}:{sha}')]]
def open_(pub): return [(n, a['sha']) for n, a in sorted(pub.st.get('asked', {}).items(), key=lambda x: int(x[0])) if a.get('sha') and n not in pub.st['pulls'] and n not in pub.st.get('line', {})]
def hello(pub):
    if pub.st.get('desk') == VERSION or not hasattr(pub.io, 'menu'): return
    pub.io.menu('Your new buttons are below: Waiting, Stats, Repost and Pause.', keys=keys(pub)); pub.st['desk'] = VERSION; pub.save('The desk has new buttons')

def word(pub, t):
    """What he wrote or pressed at the bottom. True if it was for the desk."""
    if t == WAIT: waiting(pub)
    elif t == STATS: pub.io.menu(stats(pub), keys=keys(pub))
    elif t == AGAIN: repost(pub)
    elif t in (PAUSE, RESUME):
        on = t == PAUSE
        if on: pub.st['paused'] = True
        else: pub.st.pop('paused', None)
        pub.save('Paused' if on else 'Resumed')
        pub.io.menu('⏸ Paused. Nothing goes out by itself now. New stories wait for you in the list. What you approve yourself still goes out. Press Resume to go on.' if on else f'▶️ Going on. Stories wait for you: {len(open_(pub))}.', keys=keys(pub))
    else: return False
    return True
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
    for i in range(0, len(L), 15): pub.io.menu((f'📋 Waiting for you: {len(L)}\n\n' if not i else '') + '\n\n'.join(L[i:i+15]), rows=rows[i:i+15])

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
    for _ in range(6):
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
def stats(pub):
    now = pub.io.now(); S = {s: r for s, r in pub.st['stories'].items() if r.get('message') and now - D.datetime.fromisoformat(r['since']) < D.timedelta(hours=24)}
    if not S: return '📊 No posts in the last 24 hours.'
    try: V = views(pub, min(r['message'] for r in S.values()))
    except Exception as x: print('Views:', type(x).__name__); return '📊 Telegram did not show the views now. Please try again in a few minutes.'
    L = sorted(((V[r['message']], s) for s, r in S.items() if r['message'] in V), reverse=True)
    if not L: return '📊 Telegram did not show the views now. Please try again in a few minutes.'
    old = [x for x in L if now - D.datetime.fromisoformat(S[x[1]]['since']) > D.timedelta(hours=3) and x not in L[:3]]      # a young post had no time to be read
    line = lambda x: f'{x[0]} 👁 {e(title(pub, x[1]))}'
    return f'📊 <b>The last 24 hours in Telegram</b>\nPosts: {len(S)}. Views: {sum(x[0] for x in L)}, about {round(sum(x[0] for x in L) / len(L))} for one post.\n\n<b>Read most</b>\n' + '\n'.join(map(line, L[:3])) + ('\n\n<b>Read least</b> (older than 3 hours)\n' + '\n'.join(map(line, old[-3:][::-1])) if old else '')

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
        pub.st['again'][slug] = 'sending'; pub.save(f'{slug}: sending')
        try: pub.io.send(img, post(slug, m)); pub.st['again'][slug] = 'posted'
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
    pub.io.menu(f'☀️ <b>Good morning!</b>\n\nPublished since 22:00: {len(out)}\n' + ''.join(f'• {e(title(pub, s))}\n' for s in out[:12]) + (f'…and {len(out) - 12} more\n' if len(out) > 12 else '') + f'\nWaiting for you: {len(w)}' + (f'\n\n⚠️ Not posted: {len(bad)}\n' + '\n'.join(f'• {e(title(pub, s))}' for s in bad) if bad else '\nProblems: none'), keys=keys(pub))
