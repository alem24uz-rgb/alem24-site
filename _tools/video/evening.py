"""The evening video "Kún juwmaǵı" (Alimbek, 29 Dec 2026): eight stories of the day, every day at 21:00, by itself.
The script goes to him in the bot. If he sends it back as a voice message before 20:50, his real voice is in the video. If not, a copy of his voice made by a computer.
python3 evening.py plan WORK - | ask WORK HOW | voice WORK REF.wav PART OF | his WORK HOW | make WORK OUT.mp4 | wait WORK OUT.mp4 | show WORK OUT.mp4 | post WORK OUT.mp4
Karakalpakstan first, then Uzbekistan, then the world. Three stories in full, five as one line. Only stories that were approved and are in the channel.
His voice (REF.wav) comes from the private repository and is used only for ÁLEM 24. It must never be put into this public repository."""
import datetime as D, html, json, os, re, subprocess, sys, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import choose, cyr, film, spoken
from film import ROOT, TRIM, dur, run
SAID = 'Arqa aymaqlarda túnde on gradustan on bes gradusqa shekem suwıq boladı. Ayırım jerlerde duman túsip, jollar muzlawı múmkin.'      # what he says in REF.wav
MONTH = 'yanvar fevral mart aprel may iyun iyul avgust sentyabr oktyabr noyabr dekabr'.split(); FULL, ALL, LEAST = 3, 8, 5
NAME, BRAND, END, QUICK = 'Kún juwmaǵı', 'Álem jigirma tórt.', 'Qalǵan jańalıqlar Álem jigirma tórt saytında.', 'Endi qısqasha.'
JOIN = [(r'(\S+) ushırıw maydanshasına', r'\1, ushırıwmaydanshasına')]      # words that belong together: the voice must not stop between them
now = lambda: D.datetime.now(choose.TZ)
key = lambda t: 'evening-' + t.strftime('%Y-%m-%d')
def about(m): return {x[:4] for x in re.findall(r'\b[A-ZÁǴÍŃÓÚ][a-zıáǵńóú]{3,}', m['title'])} - {'Jańa', 'Qara', 'Ózbe', 'Álem'}      # the names in a title: they show when two stories tell the same thing
def pick(stories, queue, t):
    """The stories in full and the short ones. First those with a photo, the newest first, and never two about the same place."""
    ok = [m for m in stories if queue.get(m['slug'], {}).get('state') == 'posted' and m.get('status') == 'approved' and D.timedelta(0) <= t - D.datetime.strptime(str(m['date'])[:16], '%Y-%m-%d %H:%M').replace(tzinfo=choose.TZ) <= D.timedelta(hours=24)]
    ok.sort(key=lambda m: (bool(m.get('image_url')), str(m['date'])), reverse=True); out, seen, n = [], set(), {}
    def take(sections, most, each):
        for m in ok:
            s = m['section']
            if most <= 0 or len(out) >= ALL: return
            if m in out or (s in home if sections == 'world' else s != sections) or about(m) & seen or n.get(s, 0) >= each: continue
            out.append(m); seen.update(about(m)); n[s] = n.get(s, 0) + 1; most -= 1
    home = ('Qaraqalpaqstan', 'Ózbekstan')
    take(home[0], 1, 9); take(home[1], 1, 9); take('world', FULL - len(out), 1); full = out[:]
    take(home[0], 2, 9); take(home[1], 2, 9)
    for each in (1, 2, 3): take('world', ALL, each)
    return full, [m for m in out if m not in full]
def script(full, quick, t):
    """What is said, scene by scene: (story, its sentences)."""
    day = f'{t.day}-{MONTH[t.month - 1]}'; card = {'slug': '-', 'title': NAME, 'section': day, 'date': t.strftime('%Y-%m-%d %H:%M'), 'summary': '', 'sources': []}
    out = [(card, [f'Assalawma áleykum! Búgin {day}.', 'Kúnniń tiykarǵı jańalıqları.'])] + [(m, spoken.lines(m, 3)) for m in full]
    return out + [(m, [(QUICK + ' ' if k == 0 else '') + m['title'].rstrip('.') + '.']) for k, m in enumerate(quick)]
def say(x):
    x = spoken.spoken(x)
    for a, b in JOIN: x = re.sub(a, b, x)
    return x[:1].upper() + x[1:]
def plan(w):
    """Which stories, and what is said. Six computers speak at the same time, so the list is made once."""
    t = now(); os.makedirs(w, exist_ok=True)
    full, quick = pick([film.load(f[:-3]) for f in os.listdir(ROOT + '/_stories') if f.endswith('.md')], json.load(open(ROOT + '/_state/queue.json'))['stories'], t)
    if len(full + quick) < LEAST: raise SystemExit('Too few stories for the evening video')
    json.dump({'day': t.strftime('%Y-%m-%d'), 'full': len(full), 'slugs': [m['slug'] for m in full + quick]}, open(w + '/evening.json', 'w'))
    L = [say(x) for _, xs in script(full, quick, t) for x in xs] + [BRAND, say(END)]; json.dump(L, open(w + '/lines.json', 'w'), ensure_ascii=False, indent=1); print(*L, sep='\n')
LAST = (20, 50)      # his voice message must be here by then
def ask(w, how):
    """The script goes to him. He may read it aloud and send it back as one voice message."""
    from show import bot, owner
    f = w + '/evening.json'; j = json.load(open(f)); cfg = json.load(open(ROOT + '/_tools/config.json')); A = [film.load(s) for s in j['slugs']]; S = script(A[:j['full']], A[j['full']:], D.datetime.strptime(j['day'], '%Y-%m-%d'))
    if how == 'post' and (cfg.get('live') is not True or cfg.get('evening') is not True): return
    text = '\n\n'.join(['Álem 24.'] + [re.sub(r'\b(\d+)[–-](\d+) gradus\b(?!\w)', r'\1 gradustan \2 gradusqa shekem', '\n'.join(xs)) for _, xs in S] + [END.replace('Álem jigirma tórt', 'Álem 24')]); until = '20:50' if how == 'post' else (now() + D.timedelta(minutes=25)).strftime('%H:%M')
    bot('sendMessage', {'chat_id': owner(), 'text': ('🎙 The script for tonight' if how == 'post' else '🎙 A test script, only for you') + f'. Read all of it aloud and send it here as one voice message before {until}. Read every line, in this order, with a short stop between the lines.\nIf you send nothing, the computer voice reads it.'})
    bot('sendMessage', {'chat_id': owner(), 'text': text}); j['asked'] = int(time.time()); json.dump(j, open(f, 'w')); print('the script was sent')
def kept(w, order, cutter):
    """No new voice message: a recording that he made earlier the same day, with its own stories, goes before the computer voice (_state/voice.json)."""
    import urllib.request
    from show import T, bot, owner
    f = ROOT + '/_state/voice.json'; j = json.load(open(w + '/evening.json')); k = json.load(open(f)) if os.path.exists(f) else {}
    if k.get('day') != j['day']: print('the copied voice'); return
    A = [film.load(s) for s in k['slugs']]; L = [say(x) for _, xs in script(A[:k['full']], A[k['full']:], D.datetime.strptime(k['day'], '%Y-%m-%d')) for x in xs]; n = len(L); L += [BRAND, say(END)]; order = [n, *range(n), n + 1]
    try:
        g = bot('getFile', {'file_id': k['id']}); open('/tmp/voice.in', 'wb').write(urllib.request.urlopen(f'https://api.telegram.org/file/bot{T}/{g["file_path"]}', timeout=120).read()); os.makedirs('/tmp/hisown', exist_ok=True); bad = cutter.split('/tmp/voice.in', [L[i] for i in order], '/tmp/hisown')
    except (Exception, SystemExit) as x: bad = type(x).__name__
    if bad: print('the copied voice; the earlier recording did not work:', bad); return
    for q, i in enumerate(order): os.replace(f'/tmp/hisown/s{q}.wav', f'{w}/s{i}.wav')
    j.update(slugs=k['slugs'], full=k['full'], his=True); json.dump(j, open(w + '/evening.json', 'w')); json.dump(L, open(w + '/lines.json', 'w'), ensure_ascii=False); print('his earlier recording of today')
def his(w, how):
    """Waits for his voice message and cuts it into sentences. The copied voice stays where it is if nothing good comes."""
    import base64, his as cutter, urllib.request
    from show import T, bot, owner
    f = w + '/evening.json'; j = json.load(open(f)); L = json.load(open(w + '/lines.json')); n = len(L) - 2; order = [n, *range(n), n + 1]; tried = None
    if not j.get('asked'): return
    end = now().replace(hour=LAST[0], minute=LAST[1], second=0).timestamp() if how == 'post' else j['asked'] + 25 * 60; tell = lambda t: bot('sendMessage', {'chat_id': owner(), 'text': t})
    while True:
        q = json.loads(base64.b64decode(choose.api('contents/_state/queue.json?ref=main')['content'])).get('voice') or {}
        if q.get('at', 0) >= j['asked'] and q['id'] != tried:
            tried = q['id']
            try:
                g = bot('getFile', {'file_id': tried}); open('/tmp/voice.in', 'wb').write(urllib.request.urlopen(f'https://api.telegram.org/file/bot{T}/{g["file_path"]}', timeout=120).read()); os.makedirs('/tmp/hisown', exist_ok=True); bad = cutter.split('/tmp/voice.in', [L[i] for i in order], '/tmp/hisown')
            except (Exception, SystemExit) as x: bad = f'a problem with the file ({type(x).__name__})'      # never show the address: it holds the token
            if not bad:
                for k, i in enumerate(order): os.replace(f'/tmp/hisown/s{k}.wav', f'{w}/s{i}.wav')
                j['his'] = True; json.dump(j, open(f, 'w')); tell('✅ Your voice is good. The video will have your real voice.'); print('his real voice'); return
            print('not used:', bad); tell(f'⚠️ I could not use this voice message: {bad}.' + (' Please read all of it once more and send it.' if time.time() < end - 120 else ' The computer voice will read it.'))
        if time.time() > end: kept(w, order, cutter) if how == 'post' else print('the copied voice'); return
        time.sleep(20)
def wait(w, out, nap=15):
    """Until 21:00. If he read it himself, he gets the finished video with a button: one press puts it out at once. Without a press it goes out at 21:00 (Alimbek, 30 Dec 2026)."""
    import base64
    from show import bot, owner
    j = json.load(open(w + '/evening.json')); end = now().replace(hour=21, minute=0, second=0, microsecond=0); left = lambda: (end - now()).total_seconds(); mine = None
    if j.get('his') is True and left() > 90:
        try: mine = bot('sendVideo', {'chat_id': owner(), 'width': 1080, 'height': 1920, 'supports_streaming': 'true', 'caption': '🎬 Your evening video is ready. Press the button to post it now. If you do not press, it goes out by itself at 21:00.', 'reply_markup': json.dumps({'inline_keyboard': [[{'text': '▶️ Post now', 'callback_data': 'e:' + j['day']}]]})}, out)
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
def tonight():
    """Only 30 Dec 2026: tonight's job was started with the old plan, which sleeps until 21:00. Its "sleep" is replaced by wait(), so he gets the button today too. If that fails, it sleeps as before."""
    if os.environ.get('GITHUB_PATH') and os.environ.get('HOW') == 'post' and now().strftime('%Y-%m-%d') == '2026-12-30':
        os.makedirs('/tmp/today', exist_ok=True); open('/tmp/today/sleep', 'w').write('#!/bin/sh\nPATH=$(echo "$PATH" | sed "s#/tmp/today:##"); export PATH\npython _tools/video/evening.py wait work evening.mp4 || /bin/sleep "$1"\n'); os.chmod('/tmp/today/sleep', 0o755); open(os.environ['GITHUB_PATH'], 'a').write('/tmp/today\n')
def make(w, out):
    p = lambda f: f'{w}/{f}'; j = json.load(open(p('evening.json'))); t = D.datetime.strptime(j['day'], '%Y-%m-%d'); all_ = [film.load(s) for s in j['slugs']]; full, quick = all_[:j['full']], all_[j['full']:]; S = script(full, quick, t); L = [x for _, xs in S for x in xs]
    if len(json.load(open(p('lines.json')))) != len(L) + 2: raise SystemExit('A story was changed meanwhile')
    n = len(L); cut = lambda a, b: run('-i', p(a), '-af', TRIM, '-ar', '48000', '-ac', '1', p(b)); cut(f's{n}.wav', 'vb.wav'); cut(f's{n + 1}.wav', 've.wav')
    subprocess.run([sys.executable, film.HERE + '/music.py'], cwd=w, check=True); ni, no = round(max(2.4, 1.05 + dur(p('vb.wav')) + .2) * film.FPS), round(max(3.4, .35 + dur(p('ve.wav')) + .9) * film.FPS); film.brand(w, ni, no)
    A = at = ni / film.FPS; k = 0; V = [(p('vb.wav'), 1.0, 1.25)]; files = ['i.mp4']
    for j, (m, xs) in enumerate(S):
        N, cues = film.scene(m, xs, [p(f's{k + i}.wav') for i in range(len(xs))], w, f'n{j}-', j == 0); V += [(p(f'n{j}-a{i}.wav'), at + a + .05, 1.2) for i, (a, _) in enumerate(cues)]; k += len(xs); at += N / film.FPS; files.append(f'n{j}-m.mp4')
    open(p('l.txt'), 'w').write(''.join(f'file {f}\n' for f in files + ['o.mp4'])); run('-f', 'concat', '-i', p('l.txt'), '-c', 'copy', p('v.mp4')); E = at + no / film.FPS
    md = 'serious' if any(film.mood(m) == 'serious' for m in full + quick[-1:]) else 'calm'; film.sound(w, V + [(p('ve.wav'), at + .35, 1.3)], A, at, E, md, out); print(f'{E:.0f} seconds, {md} music, {os.path.getsize(out) / 1e6:.0f} MB')
def texts(day, S, real=False):
    """What stands under the video: Telegram with links; everything in Cyrillic."""
    import reels
    d = f'{int(day[8:])}-{MONTH[int(day[5:7]) - 1]}'; head = f'{NAME}: {d}'; T = [cyr.cyr(m['title'], cyr.names(m), m.get('cyr')) for m in S]; tail = 'https://alem24.uz/kr/'; note = '' if real else cyr.cyr(reels.NOTE)
    tg = f'🎬 <b>{cyr.cyr(head)}</b>\n\n' + '\n'.join(f'• <a href="https://alem24.uz/kr/{m["slug"]}/">{html.escape(x, quote=False)}</a>' for m, x in zip(S, T)) + '\n\n@alem24_uz'
    long = f'{cyr.cyr(head)}\n\n' + '\n'.join('• ' + x for x in T) + '\n\n{}\n\n' + note + '\n\n#қарақалпақша #жаңалықлар #alem24'; th = cyr.cyr(head) + '\n'
    for x in T:
        if len(th) + len(x) + 3 + len(note) + len(tail) + 6 <= 490: th += '\n• ' + x
    clean = lambda t: re.sub(r'\n{3,}', '\n\n', t); return tg, {'instagram': clean(long.format('Толығырақ: alem24.uz')), 'facebook': clean(long.format('Толығырақ: ' + tail)), 'threads': clean(f'{th}\n\n{note}\n\n{tail}')}, cyr.cyr(head), clean(long.format('Толық оқыў: ' + tail))
def post(w, out, only_me):
    import reels, youtube
    j = json.load(open(w + '/evening.json')); S = [film.load(s) for s in j['slugs']]; real = j.get('his') is True; tg, text, title, about_ = texts(j['day'], S, real); cfg = json.load(open(ROOT + '/_tools/config.json')); T = {'width': 1080, 'height': 1920, 'supports_streaming': 'true', 'parse_mode': 'HTML'}
    from show import bot, owner
    if only_me: bot('sendVideo', T | {'chat_id': owner(), 'caption': '👀 Only for you, it is not posted anywhere.\n\n' + tg}, out); print('sent to the approver'); return
    if any(m.get('status') != 'approved' for m in S) or cfg.get('live') is not True or cfg.get('evening') is not True or j['day'] != now().strftime('%Y-%m-%d'): print('The evening video is switched off, or a story was taken back'); return
    k = 'evening-' + j['day']; v, sha = choose.read()
    if k in v: raise SystemExit('The evening video of this day was already sent. It is never sent twice.')
    v[k] = {'state': 'sending', 'day': j['day']}; choose.save(v, sha, f'{k}: sending'); said = []; tell = lambda x: (print(x), said.append(x))      # saved BEFORE it is posted
    r = bot('sendVideo', T | {'chat_id': cfg['channel'], 'caption': tg}, out); v, sha = choose.read(); v[k].update(state='done', message=r['message_id']); choose.save(v, sha, f'{k}: done'); tell(f'Telegram: https://t.me/alem24_uz/{r["message_id"]}')
    if cfg.get('youtube') is True:
        try: i, _ = youtube.send(youtube.fields(title + ' | ÁLEM 24', about_ + ('' if real else '\n\n' + youtube.VOICE), ['қарақалпақша', 'жаңалықлар'], not real), out, 'public'); tell(f'YouTube: https://youtube.com/watch?v={i}')
        except SystemExit as x: tell(f'⚠️ {x}. Tell Claude, please.')
    if cfg.get('reels') is True:
        run('-i', out, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-movflags', '+faststart', w + '/reel.mp4'); reels.go(k, w + '/reel.mp4', reels.Net(), tell, text)
        try: reels.shelf()
        except Exception as e: print('the shelf was not emptied:', type(e).__name__)
    bot('sendMessage', {'chat_id': owner(), 'text': '🎬 The evening video is out.\n' + '\n'.join(said)})
if __name__ == '__main__':
    do, w, out = sys.argv[1:4]
    if do == 'plan': plan(w)
    elif do == 'ask': ask(w, out)
    elif do == 'his': his(w, out)
    elif do == 'voice':
        import voice
        part, of = int(sys.argv[4]), int(sys.argv[5]); L = json.load(open(w + '/lines.json')); voice.speak(L, w, out, SAID, 20, (7, 42, 99), True, range(part, len(L), of))
    elif do == 'make': make(w, out); tonight()
    elif do == 'wait': wait(w, out)
    elif do in ('show', 'post'): post(w, out, do == 'show')
    elif do == 'failed':
        from show import bot, owner
        bot('sendMessage', {'chat_id': owner(), 'text': '⚠️ The evening video did not work today. Tell Claude, please. The website and the channel are fine.'})
