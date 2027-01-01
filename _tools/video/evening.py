"""The evening video "Kún juwmaǵı" (Alimbek, 29 Dec 2026): every story of the day, every day at 21:00, by itself.
The script goes to him in the bot. If he sends it back as a voice message before 20:45, his real voice is in the video. If not, a copy of his voice made by a computer.
python3 evening.py plan WORK - | ask WORK HOW | voice WORK REF.wav PART OF | his WORK HOW | make WORK OUT.mp4 | wait WORK OUT.mp4 | show WORK OUT.mp4 | post WORK OUT.mp4
Karakalpakstan first, then Uzbekistan, then the world. Only the titles, all of them, fast (Alimbek, 31 Dec 2026). Only stories that were approved and are in the channel.
His voice (REF.wav) comes from the private repository and is used only for ÁLEM 24. It must never be put into this public repository."""
import base64, datetime as D, html, json, os, re, subprocess, sys, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import choose, cyr, film, spoken
from film import ROOT, TRIM, dur, run
SAID = 'Arqa aymaqlarda túnde on gradustan on bes gradusqa shekem suwıq boladı. Ayırım jerlerde duman túsip, jollar muzlawı múmkin.'      # what he says in REF.wav
MONTH = 'yanvar fevral mart aprel may iyun iyul avgust sentyabr oktyabr noyabr dekabr'.split(); LEAST = 5
NAME, BRAND, END = 'Kún juwmaǵı', 'Álem jigirma tórt.', 'Nókisten, Álem jigirma tórt. Álem jigirma tórtke jazılıń!'      # the sign-off: the place and the channel, without a name (Alimbek, 1 Jan 2027)
JOIN = [(r'(\S+) ushırıw maydanshasına', r'\1, ushırıwmaydanshasına')]      # words that belong together: the voice must not stop between them
now = lambda: D.datetime.now(choose.TZ)
key = lambda t: 'evening-' + t.strftime('%Y-%m-%d')
def came(m, queue):      # when it went out; a story that waited for his tap has an older date
    try: return D.datetime.fromisoformat(queue[m['slug']]['since']).astimezone(choose.TZ)
    except (KeyError, ValueError): return D.datetime.strptime(str(m['date'])[:16], '%Y-%m-%d %H:%M').replace(tzinfo=choose.TZ)
def pick(stories, queue, t, since=None):
    """Every story since the script of the day before (or of the last 24 hours). First Karakalpakstan, then Uzbekistan, then the world; in each part first the glad ones with a photo, the newest first, and a part never ends with a sad one if it can be."""
    ok = [m for m in stories if queue.get(m['slug'], {}).get('state') == 'posted' and m.get('status') == 'approved' and (since or t - D.timedelta(hours=24)) < came(m, queue) <= t]
    ok.sort(key=lambda m: (bool(m.get('image_url')), str(m['date'])), reverse=True); out = []; sad = lambda m: film.mood(m) == 'serious'; home = ('Qaraqalpaqstan', 'Ózbekstan')
    for part in (*home, None):
        A = [m for m in ok if m['section'] == part or part is None and m['section'] not in home]; glad = [m for m in A if not sad(m)]; h = (len(glad) + 1) // 2; out += glad[:h] + [m for m in A if sad(m)] + glad[h:]
    return out
def date(t): return f'{t.day}-{MONTH[t.month - 1]}'
def script(S, t): return [f'Assalawma áleykum! Búgin {date(t)}, {len(S)} jańalıq!'] + [m['title'].rstrip('.') + ('' if m['title'].endswith(('?', '!')) else '.') for m in S]      # what is said, line by line
SKY = {'clear': 'hawa ashıq boladı', 'partly': 'hawa az bultlı boladı', 'cloud': 'hawa bultlı boladı', 'fog': 'duman boladı', 'rain': 'jawın jawadı', 'sleet': 'qar aralas jawın jawadı', 'snow': 'qar jawadı', 'thunder': 'gúldirmama boladı'}
def weather(t):
    """Tomorrow in Nókis city, before the sign-off (Alimbek, 1 Jan 2027). None when the numbers are not there or old."""
    try:
        J = json.load(open(ROOT + '/_state/weather.json')); d = next(x for x in J['places']['Nókis']['days'] if x['d'] == (t + D.timedelta(days=1)).strftime('%Y-%m-%d'))
        if t - D.datetime.fromisoformat(J['at']).astimezone(choose.TZ) > D.timedelta(hours=12): return None
        return {'max': round(d['max']), 'min': round(d['min']), 's': d['s'], 'text': f'Erteń Nókis qalasında {SKY[d["s"]]}. Kúndiz {deg(d["max"])}, túnde {deg(d["min"])} gradus.'}
    except Exception as x: print('no weather:', type(x).__name__); return None
def deg(v): v = round(v); return ('minus ' if v < 0 else '') + str(abs(v))
def hook(S):
    """The story that opens the video, before the logo: the one that was read most in Telegram, glad and with a photo (Alimbek, 1 Jan 2027)."""
    import types, urllib.request
    st = json.load(open(ROOT + '/_state/queue.json')); Q = st['stories']; main = (st.get('main') or {}).get('slug'); ok = [m for m in S if m.get('image_url') and film.mood(m) != 'serious'] or S[:1]; V = {}
    if any(m['slug'] == main for m in ok): return next(m for m in ok if m['slug'] == main)      # he chose the main story of the website himself
    try:
        import desk
        io = types.SimpleNamespace(download=lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30).read()); V = desk.views(types.SimpleNamespace(cfg=json.load(open(ROOT + '/_tools/config.json')), io=io), min(Q[m['slug']]['message'] for m in ok))
    except Exception as x: print('no views:', type(x).__name__)
    return max(ok, key=lambda m: V.get(Q.get(m['slug'], {}).get('message'), 0))
def order(n, k):
    """In which order the lines are read. n: the greeting and the titles; then the name, the sign-off and, if it is there, the weather. First the hook, then the name and the greeting, the other titles, the weather, the sign-off."""
    return [1, n, 0, *range(2, n), *([n + 2] if k > n + 2 else []), n + 1]
def write(w, j, S, t):
    sky = j.get('weather'); L = [say(x) for x in script(S, t)] + [BRAND, say(END)] + ([say(sky['text'])] if sky else []); j['slugs'] = [m['slug'] for m in S]; json.dump(j, open(w + '/evening.json', 'w')); json.dump(L, open(w + '/lines.json', 'w'), ensure_ascii=False, indent=1); return L
def first(S, slug): return sorted(S, key=lambda m: m['slug'] != slug)
def say(x):
    x = spoken.spoken(x)
    for a, b in JOIN: x = re.sub(a, b, x)
    return x[:1].upper() + x[1:]
def plan(w):
    """Which stories, and what is said. Twelve computers speak at the same time, so the list is made once."""
    t = now(); os.makedirs(w, exist_ok=True); since = None
    try:      # nothing is lost between two scripts when one of them came earlier
        old = [x['at'] for k, x in choose.read()[0].items() if k.startswith('evening-') and k != key(t) and x.get('at')]
        if old and t.timestamp() - max(old) < 30 * 3600: since = D.datetime.fromtimestamp(max(old), choose.TZ)
    except (Exception, SystemExit) as x: print('the last 24 hours:', type(x).__name__)
    S = pick(*stories(), t, since)
    if len(S) < LEAST: raise SystemExit('Too few stories for the evening video')
    top = hook(S)['slug']; print(*write(w, {'day': t.strftime('%Y-%m-%d'), 'at': int(t.timestamp()), 'since': int((since or t - D.timedelta(hours=24)).timestamp()), 'hook': top, 'weather': weather(t)}, first(S, top), t), sep='\n')
TAGS = '#күнжуўмағы #жаңалықлар #қарақалпақстан #өзбекстан #дүнья #alem24'
LAST = (20, 45)      # his voice message must be here by then
def ask(w, how):
    """The script goes to him. He may read it aloud and send it back as one voice message."""
    from show import bot, owner
    f = w + '/evening.json'; j = json.load(open(f)); cfg = json.load(open(ROOT + '/_tools/config.json')); S = script([film.load(s) for s in j['slugs']], D.datetime.strptime(j['day'], '%Y-%m-%d'))
    if how == 'post' and (cfg.get('live') is not True or cfg.get('evening') is not True): return
    sky = [j['weather']['text']] if j.get('weather') else []; X = [S[1], 'Álem 24.', S[0], *S[2:], *sky]
    L = [re.sub(r'\b(\d+)[–-](\d+) gradus\b(?!\w)', r'\1 gradustan \2 gradusqa shekem', x) for x in X] + [END.replace('Álem jigirma tórtke', 'Álem 24 ke').replace('Álem jigirma tórt', 'Álem 24')]; parts = ['']
    for x in L:      # Telegram takes 4096 letters in one message
        if len(parts[-1]) + len(x) > 3600: parts.append('')
        parts[-1] += ('\n\n' if parts[-1] else '') + x
    until = '%d:%d' % LAST if how == 'post' else (now() + D.timedelta(minutes=25)).strftime('%H:%M')
    bot('sendMessage', {'chat_id': owner(), 'text': ('🎙 The script for tonight' if how == 'post' else '🎙 A test script, only for you') + f'. Read all of it aloud and send it here as one voice message before {until}. Read every line, in this order, quickly and with energy, with a short stop between the lines. It is {len(L)} lines, about {max(1, round(len(" ".join(L)) / 14 / 60))} minutes.\nThe first line opens the video, before the logo: say it with the most energy.\nIf you send nothing, the computer voice reads it.\nStories that come later are shown at the end of the video, without a voice. To get them into the script too, press «📝 Update script» before you record.'})
    for x in parts: bot('sendMessage', {'chat_id': owner(), 'text': x})
    j['asked'] = int(time.time()); json.dump(j, open(f, 'w')); print('the script was sent')
def his(w, how):
    """Waits for his voice message and cuts it into sentences. The copied voice stays where it is if nothing good comes."""
    import base64, his as cutter, urllib.request
    from show import T, bot, owner
    f = w + '/evening.json'; j = json.load(open(f)); L = json.load(open(w + '/lines.json')); n = len(j['slugs']) + 1; R = order(n, len(L)); tried = None; old = []
    if not j.get('asked'): return
    end = now().replace(hour=LAST[0], minute=LAST[1], second=0).timestamp() if how == 'post' else j['asked'] + 25 * 60; tell = lambda t: bot('sendMessage', {'chat_id': owner(), 'text': t})
    while True:
        try: q = json.loads(base64.b64decode(choose.api('contents/_state/queue.json?ref=main')['content']))
        except (Exception, SystemExit) as x: print('the state could not be read:', type(x).__name__); q = {}
        if q.get('script_new', 0) > j['asked'] and q['script_new'] not in old and time.time() < end - 300:
            old.append(q['script_new'])
            try: new = again(w, how)
            except (Exception, SystemExit) as x: print('no new script:', type(x).__name__); back(w); tell('⚠️ The new script did not work. Please read the script that you have.')
            else: tell('There is nothing new since your script. Please read the one that you have.') if not new else None
            j = json.load(open(f)); L = json.load(open(w + '/lines.json')); n = len(j['slugs']) + 1; R = order(n, len(L))
        q = q.get('recording') or q.get('voice') or {}
        if q.get('at', 0) >= j['asked'] and q['id'] != tried:
            tried = q['id']
            try:
                gone = []; fetch(tried, '/tmp/voice.in'); os.makedirs('/tmp/hisown', exist_ok=True); bad = cutter.split('/tmp/voice.in', [L[i] for i in R], '/tmp/hisown', gone=gone)
                mute = [R[k] for k in gone if not os.path.exists(f'{w}/s{R[k]}.wav')] if not bad else []      # new lines after «Update script»: no computer voice has read them
                if any(not 1 < i < n for i in mute): bad = 'I did not hear "' + L[next(i for i in mute if not 1 < i < n)][:40] + '..."'
            except (Exception, SystemExit) as x: bad = f'a problem with the file ({type(x).__name__})'      # never show the address: it holds the token
            if not bad:
                for k, i in enumerate(R):
                    if k not in gone: os.replace(f'/tmp/hisown/s{k}.wav', f'{w}/s{i}.wav')      # a missing line keeps the computer voice (Alimbek, 31 Dec 2026)
                lost = [L[i] for i in mute]; said = [L[R[k]] for k in gone if R[k] not in mute]; filled = len(gone) - len(mute)
                for i in sorted(mute, reverse=True):      # such a story goes to the end of the video, without a voice
                    del j['slugs'][i - 1]; del L[i]
                    for z in range(i + 1, len(L) + 1): os.replace(f'{w}/s{z}.wav', f'{w}/s{z - 1}.wav')
                json.dump(L, open(w + '/lines.json', 'w'), ensure_ascii=False); j.update(his=True, filled=filled); json.dump(j, open(f, 'w')); tell('✅ Your voice is good. The video will have your real voice.' + (f' {filled} lines were missing or not clear, so the computer voice reads them:\n' + '\n'.join('• ' + x[:60] for x in said[:20]) if filled else '') + ('\nThese were not clear, so they come at the end without a voice:\n' + '\n'.join('• ' + x[:60] for x in lost[:20]) if lost else '')); print('his real voice'); return
            print('not used:', bad); tell(f'⚠️ I could not use this voice message: {bad}.' + (' Please read all of it once more and send it.' if time.time() < end - 120 else ' The computer voice will read it.'))
        if time.time() > end: back(w); print('the copied voice'); return
        time.sleep(20)
def again(w, how):
    """«Update script»: the same script with every story that came since. The computer voice has read only the first one, so that is kept for the case that he sends nothing."""
    import shutil
    subprocess.run(['git', 'pull', '-q', 'origin', 'main'], cwd=ROOT); j = json.load(open(w + '/evening.json')); t = now(); S = pick(*stories(), t, D.datetime.fromtimestamp(j['since'], choose.TZ))
    if {m['slug'] for m in S} == set(j['slugs']) or len(S) < LEAST: return False
    keep = w + '/first'
    if not os.path.exists(keep): os.makedirs(keep); [shutil.copy(f'{w}/{x}', keep) for x in os.listdir(w) if re.fullmatch(r's\d+\.wav|lines\.json|evening\.json', x)]
    A = json.load(open(keep + '/lines.json')); [os.remove(f'{w}/{x}') for x in os.listdir(w) if re.fullmatch(r's\d+\.wav', x)]; j['hook'] = j['hook'] if any(m['slug'] == j['hook'] for m in S) else hook(S)['slug']; L = write(w, j, first(S, j['hook']), t)
    for i, x in enumerate(L):
        if x in A and os.path.exists(f'{keep}/s{A.index(x)}.wav'): shutil.copy(f'{keep}/s{A.index(x)}.wav', f'{w}/s{i}.wav')
    ask(w, how); return True
def back(w):
    """No good voice message came: the first script, which the computer voice has read."""
    import shutil
    if not os.path.exists(w + '/first'): return
    asked = json.load(open(w + '/evening.json')).get('asked'); [os.remove(f'{w}/{x}') for x in os.listdir(w) if re.fullmatch(r's\d+\.wav', x)]; [shutil.copy(f'{w}/first/{x}', w) for x in os.listdir(w + '/first')]; j = json.load(open(w + '/evening.json')); j['asked'] = asked; json.dump(j, open(w + '/evening.json', 'w'))
def fetch(i, to):
    import urllib.request
    from show import T, bot
    for turn in range(7):
        try: g = bot('getFile', {'file_id': i}); d = urllib.request.urlopen(f'https://api.telegram.org/file/bot{T}/{g["file_path"]}', timeout=60).read(); break
        except (Exception, SystemExit) as x:
            if turn == 6: raise SystemExit(f'the file did not come ({type(x).__name__})') from None
            time.sleep(3 + 3 * turn)
    open(to, 'wb').write(d)
def model(w):
    """The clearest lines of the voice message become the example for the computer voice, 9 to 15 seconds. The man said yes to it (31 Dec 2026). The example goes only to Alimbek's own chat with the bot: here only its number is passed on, never the sound."""
    import base64, his as cutter, numpy as np, soundfile as sf
    from show import bot, owner
    L = json.load(open(w + '/lines.json')); n = len(json.load(open(w + '/evening.json'))['slugs']) + 1; R = order(n, len(L)); q = json.loads(base64.b64decode(choose.api('contents/_state/queue.json?ref=main')['content'])); q = q.get('recording') or q.get('voice'); os.makedirs('/tmp/hisown', exist_ok=True); gone = []
    fetch(q['id'], '/tmp/voice.in'); bad = cutter.split('/tmp/voice.in', [L[i] for i in R], '/tmp/hisown', gone=gone)
    if bad: raise SystemExit('The recording cannot be the example: ' + bad)
    long = lambda k: sf.info(f'/tmp/hisown/s{k}.wav').duration; good = sorted((k for k in range(1, len(R)) if k not in gone and 2 < long(k) < 9), key=lambda k: -cutter.split.each[k]); use, t = [], 0
    for k in good:
        if t < 9 and t + long(k) <= 15: use.append(k); t += long(k)
    use.sort(); hz = sf.info(f'/tmp/hisown/s{use[0]}.wav').samplerate; x = np.concatenate([y for k in use for y in (sf.read(f'/tmp/hisown/s{k}.wav', dtype='float32')[0], np.zeros(int(.3 * hz), 'f4'))]); sf.write('/tmp/example.wav', x, hz)
    r = bot('sendDocument', {'chat_id': owner(), 'caption': 'The example of the voice for the AI copy. Only for you.'}, '/tmp/example.wav', 'document', True); i = (r.get('document') or r.get('audio') or r.get('voice'))['file_id']; print(f'{len(use)} lines, {t:.1f} seconds')
    open(os.environ['GITHUB_OUTPUT'], 'a').write(f'example={i}\nsaid={" ".join(L[R[k]] for k in use)}\n')
def wait(w, out, nap=15):
    """Until 21:00. If he read it himself, he gets the finished video with a button: one press puts it out at once. Without a press it goes out at 21:00 (Alimbek, 30 Dec 2026)."""
    import base64
    from show import bot, owner
    j = json.load(open(w + '/evening.json')); end = now().replace(hour=20, minute=59, second=30, microsecond=0); left = lambda: (end - now()).total_seconds(); mine = None
    if (j.get('his') is True or os.environ.get('BUTTON') == 'yes') and left() > 90:
        try: mine = bot('sendVideo', {'chat_id': owner(), 'width': 1080, 'height': 1920, 'supports_streaming': 'true', 'caption': '🎬 Your evening video is ready. Press the button to post it now. If you do not press, it goes out by itself at 21:00.', 'reply_markup': json.dumps({'inline_keyboard': [[{'text': '▶️ Post now', 'callback_data': 'e:' + j['day']}]]})}, out, again=True); j['file'] = mine['video']['file_id']; json.dump(j, open(w + '/evening.json', 'w'))      # the channel gets this same file: nothing is uploaded at 21:00
        except SystemExit as x: print('no button:', x)      # then simply 21:00
    while left() > 0:
        if mine:
            try: pressed = json.loads(base64.b64decode(choose.api('contents/_state/queue.json?ref=main')['content'])).get('evening_now') == j['day']
            except (Exception, SystemExit): pressed = False
            if pressed: print('he pressed the button'); return
        time.sleep(max(0, min(nap, left())))
    if mine:
        try: bot('editMessageReplyMarkup', {'chat_id': mine['chat']['id'], 'message_id': mine['message_id']})
        except SystemExit: pass
def stories(): return [film.load(f[:-3]) for f in os.listdir(ROOT + '/_stories') if f.endswith('.md')], json.load(open(ROOT + '/_state/queue.json'))['stories']
def late(w, t=None):
    """The stories that went out after the script was sent: they come at the end, without his voice (Alimbek said yes on 31 Dec 2026)."""
    f = w + '/evening.json'; j = json.load(open(f)); t = t or now(); subprocess.run(['git', 'pull', '-q', 'origin', 'main'], cwd=ROOT); L = []
    try: L = [m for m in pick(*stories(), t, D.datetime.fromtimestamp(j['at'], choose.TZ)) if m['slug'] not in j['slugs']][:20]; j.update(late=[m['slug'] for m in L], until=int(t.timestamp())); json.dump(j, open(f, 'w'))
    except Exception as x: print('no late stories:', type(x).__name__)
    return L
def make(w, out):
    import fast
    extra = late(w); j = json.load(open(w + '/evening.json')); t = D.datetime.strptime(j['day'], '%Y-%m-%d'); S = [film.load(s) for s in j['slugs']]
    if len(script(S, t)) + 2 + bool(j.get('weather')) != len(json.load(open(w + '/lines.json'))): raise SystemExit('A story was changed meanwhile')
    fast.make(S, cyr.cyr(NAME), cyr.cyr(date(t)), w, out, 1.0, extra, j.get('weather'))      # no voice is made quicker, the computer's neither (Alimbek, 31 Dec 2026)
def texts(day, S, real=False):
    """What stands under the video, in Cyrillic. In Telegram without any link or @name: many groups delete posts with links (Alimbek, 31 Dec 2026)."""
    import reels
    d = f'{int(day[8:])}-{MONTH[int(day[5:7]) - 1]}'; head = f'{NAME}: {d}'; T = [cyr.cyr(m['title'], cyr.names(m), m.get('cyr')) for m in S]; tail = 'https://alem24.uz/kr/'; note = '' if real else cyr.cyr(reels.NOTE)
    tg, n, left = f'🎬 <b>{cyr.cyr(head)}</b>\n', len(cyr.cyr(head)) + 90 + len(TAGS), 0      # Telegram takes 1024 letters under a video: as many titles as fit
    for m, x in zip(S, T):
        if left or n + len(x) + 4 > 1010: left += 1; continue
        tg += f'\n🔹 {html.escape(x, quote=False)}'; n += len(x) + 4
    tg += (cyr.cyr(f'\n\n👉 Jáne {left} jańalıq saytta') if left else '') + f'\n\n{TAGS}\n\n' + cyr.cyr('ÁLEM 24 kanalına jazılıń!')
    def long(room, last):      # Instagram takes 2200 letters, YouTube 5000 bytes
        a, z, more = f'{cyr.cyr(head)}\n\n', f'\n\n{last}\n\n{note}\n\n{TAGS} #қарақалпақша', cyr.cyr('hám basqa jańalıqlar'); r = ''
        for x in T:
            if len(a + r + z + x) + 40 > room: r += '… ' + more; break
            r += '• ' + x + '\n'
        return re.sub(r'\n{3,}', '\n\n', a + r.rstrip() + z)
    th = cyr.cyr(head) + '\n'
    for x in T:
        if len(th) + len(x) + 3 + len(note) + len(tail) + 6 <= 490: th += '\n• ' + x
    clean = lambda t: re.sub(r'\n{3,}', '\n\n', t); return tg, {'instagram': long(2150, 'Толығырақ: alem24.uz'), 'facebook': long(9000, 'Толығырақ: ' + tail), 'threads': clean(f'{th}\n\n{note}\n\n{tail}')}, cyr.cyr(head), long(2200, 'Толық оқыў: ' + tail)
def cover(w, j, S):
    """The cover, and its number in Telegram (it goes to him first). A problem here never stops the video."""
    from show import bot, owner
    try:
        import cover as C
        tall, wide = C.make(S, j.get('hook'), cyr.cyr(NAME), cyr.cyr(date(D.datetime.strptime(j['day'], '%Y-%m-%d'))), len(S), w); r = bot('sendPhoto', {'chat_id': owner(), 'disable_notification': 'true', 'caption': '🖼 The cover of the evening video'}, tall, 'photo', True); return r['photo'][-1]['file_id'], wide
    except (Exception, SystemExit) as x: print('no cover:', type(x).__name__, x if isinstance(x, SystemExit) else ''); return None, None
def post(w, out, only_me):
    import reels, youtube
    j = json.load(open(w + '/evening.json')); S = [film.load(s) for s in j['slugs'] + j.get('late', [])]; real = j.get('his') is True and not j.get('filled'); tg, text, title, about_ = texts(j['day'], S, real); cfg = json.load(open(ROOT + '/_tools/config.json')); T = {'width': 1080, 'height': 1920, 'supports_streaming': 'true', 'parse_mode': 'HTML'}
    from show import bot, owner
    face, wide = cover(w, j, S); T |= {'cover': face} if face else {}
    if only_me: bot('sendVideo', T | {'chat_id': owner(), 'caption': '👀 Only for you, it is not posted anywhere.\n\n' + tg}, out, again=True); print('sent to the approver'); return
    if any(m.get('status') != 'approved' for m in S) or cfg.get('live') is not True or cfg.get('evening') is not True or j['day'] != now().strftime('%Y-%m-%d') or json.loads(base64.b64decode(choose.api('contents/_state/queue.json?ref=main')['content'])).get('paused'): print('The evening video is switched off or paused, or a story was taken back'); return
    k = 'evening-' + j['day']; v, sha = choose.read()
    if k in v: print('The evening video of this day was already sent. It is never sent twice.'); return
    v[k] = {'state': 'sending', 'day': j['day'], 'at': j.get('until') or j.get('at', 0)}; choose.save(v, sha, f'{k}: sending'); said = []; tell = lambda x: (print(x), said.append(x))      # saved BEFORE it is posted
    send = lambda T: bot('sendVideo', T | {'chat_id': cfg['channel'], 'caption': tg} | ({'video': j['file']} if j.get('file') else {}), None if j.get('file') else out)
    try: r = send(T)
    except SystemExit as x:
        if 'cover' not in T or not str(x).endswith(': 400'): raise      # 400: Telegram refused it, so nothing was posted; once more without the cover
        T.pop('cover'); r = send(T); tell('⚠️ Telegram did not take the cover, so the video went out without it.')
    v, sha = choose.read(); v[k].update(state='done', message=r['message_id']); choose.save(v, sha, f'{k}: done'); tell(f'Telegram: https://t.me/alem24_uz/{r["message_id"]}')
    if cfg.get('youtube') is True:
        try: i, _ = youtube.send(youtube.fields(title + ' | ÁLEM 24', about_ + ('' if real else '\n\n' + youtube.VOICE), ['қарақалпақша', 'жаңалықлар'], not real), out, 'public'); tell(f'YouTube: https://youtube.com/watch?v={i}')
        except SystemExit as x: i = None; tell(f'⚠️ {x}. Tell Claude, please.')
        try: youtube.cover(i, wide) if i and wide else None
        except (Exception, SystemExit) as x: tell(f'ℹ️ YouTube did not take the cover ({str(x).removeprefix("YouTube, ")}). The video is fine.')
    if cfg.get('reels') is True:
        run('-i', out, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-movflags', '+faststart', w + '/reel.mp4'); reels.go(k, w + '/reel.mp4', reels.Net(), tell, text)
        try: reels.shelf()
        except Exception as e: print('the shelf was not emptied:', type(e).__name__)
    bot('sendMessage', {'chat_id': owner(), 'text': '🎬 The evening video is out.\n' + '\n'.join(said)})
def text(w):
    """Writes the text under today's video in the channel once more, with today's rules. The video itself stays."""
    from show import bot
    j = json.load(open(w + '/evening.json')); v = choose.read()[0]['evening-' + j['day']]; late(w, D.datetime.fromtimestamp(v['at'], choose.TZ)); j = json.load(open(w + '/evening.json')); S = [film.load(s) for s in j['slugs'] + j.get('late', [])]
    bot('editMessageCaption', {'chat_id': json.load(open(ROOT + '/_tools/config.json'))['channel'], 'message_id': v['message'], 'caption': texts(j['day'], S)[0], 'parse_mode': 'HTML'}); print('the text is new:', len(S), 'stories')
if __name__ == '__main__':
    do, w, out = sys.argv[1:4]
    if do == 'plan': plan(w)
    elif do == 'ask': ask(w, out)
    elif do == 'needed':      # the script may be sent earlier by hand; then the timer must not start a second one
        try: done = key(now()) in choose.read()[0]
        except (Exception, SystemExit): done = False
        print('go=' + ('no' if out == 'post' and (done or (now().hour, now().minute) >= LAST) else 'yes'))
    elif do == 'model': model(w)
    elif do == 'text': text(w)
    elif do == 'his': his(w, out)
    elif do == 'voice':
        import voice
        part, of = int(sys.argv[4]), int(sys.argv[5]); L = json.load(open(w + '/lines.json')); said = os.environ.get('EXAMPLE_TEXT')
        if said: fetch(os.environ['EXAMPLE'], out)
        voice.speak(L, w, out, said or SAID, 16 if said else 20, (7, 42) if said else (7, 42, 99), True, range(part, len(L), of))
    elif do == 'make': make(w, out)
    elif do == 'wait': wait(w, out)
    elif do in ('show', 'post'): post(w, out, do == 'show')
    elif do == 'failed':
        from show import bot, owner
        bot('sendMessage', {'chat_id': owner(), 'text': '⚠️ The evening video did not work today. Tell Claude, please. The website and the channel are fine.'})
