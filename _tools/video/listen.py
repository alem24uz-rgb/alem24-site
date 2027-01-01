"""The Listen button of the website (Alimbek, 1 Jan 2027): a story is read aloud by a computer copy of his voice, one sentence at a time.
python3 listen.py pick | lines SLUG WORK | say WORK REF.wav | save WORK... | gone (takes the sound of GONE out of the storage, after the list is saved)
The sound lies in Cloudflare R2 (audio.alem24.uz, bucket alem24-audio; list: "r2": true), audio/list.json says which stories have one; site.js shows the button only for those. config.json: "listen_button": false takes the button and all the sound away.
REF.wav (listen.wav) comes from the private repository. It must never be put into this public one.
The model is built on k2-fsa/OmniVoice (CC BY-NC, not for commercial use): ask its makers before the website sells ads, or switch this off."""
import datetime as D, hashlib, json, os, re, subprocess, sys, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE + '/../..'); sys.path[:0] = [HERE, HERE + '/..']
import spoken, story
SAID = 'Usı altı wálayatta jámi bes júz bir bala dúnyaǵa keldi. Qalǵan tórt júz bir bala basqa aymaqlarda tuwıldı.'      # what he says in listen.wav
TZ = D.timezone(D.timedelta(hours=5)); HOME = ('Qaraqalpaqstan', 'Ózbekstan'); AT_ONCE, DAILY, KEEP = 8, 64, 30      # stories in one run, in one day, and days that a sound in audio/ of the website is kept (in the storage it stays)
DOOR = 'https://alem24-audio.alem24-uz.workers.dev/'; GONE = os.environ.get('RUNNER_TEMP', '/tmp') + '/gone.json'
def read(f, other):
    try: return json.load(open(f, encoding='utf-8'))
    except FileNotFoundError: return other
def load(root, slug): m = story.parse(open(f'{root}/_stories/{slug}.md', encoding='utf-8').read()); m['slug'] = slug; return m
def clean(t):
    t = re.sub(r'https?://\S+|\b(?:t\.me|www\.)\S*', '', t); t = re.sub(r'\s*\(([^()]*)\)', r', \1,', t); t = re.sub(r'\s+[–—]\s+', ', ', t)
    t = re.sub(r'(\d)\.(?=\d)', r'\1 ', t); t = re.sub(r'(\d:\d\d) (?=(?:[gk]e|[ǵq]a|[dt][ea]n?|[dt][ea]gi)\b)', r'\1', t)      # 5.6; 17:00 ge
    t = t.replace('+', ' hám ').replace('·', ' ').replace('/', ' ').replace('@', '').replace('_', ' ').replace('—', ' ')
    t = re.sub(r'(\d):00(?=[a-z])', r'\1', t); t = re.sub(r'\b(\d{1,2}):(\d\d)(?=[a-z])', r'\1 \2', t)
    t = spoken.spoken(t); t = re.sub(r'["“”]|(?<=\w)-(?=[\s,.]|$)', '', t); t = re.sub(r'\s+([,.!?:;])', r'\1', t); t = re.sub(r',\s*(?=[,.!?:;])', '', t).strip(' ,')
    return t[:1].upper() + t[1:]
def lines(m):
    """[words, pause after them]: the title, then the story, sentence by sentence. A paragraph ends with a longer pause."""
    out = [[clean(m['title']), .9]]
    for p in m['body']:
        S = [clean(x) for x in re.split(r'(?<=[.!?])\s+(?=[A-ZÁǴÍŃÓÚ«"\d])', str(p).strip())]; S = [x for x in S if re.search(r'\w', x)]
        out += [[x, .5] for x in S]
        if S: out[-1][1] = .8
    return [[(x if x[-1] in '.!?' else x.rstrip(',:;') + '.'), q] for x, q in out]
def mark(m): return hashlib.sha256(json.dumps(lines(m), ensure_ascii=False).encode()).hexdigest()[:10]
def door(method, name, data=None):
    """Puts a sound into the storage or takes it out. GitHub signs a short pass for this workflow; there is no key to keep."""
    q = urllib.request.Request(os.environ['ACTIONS_ID_TOKEN_REQUEST_URL'] + '&audience=alem24-audio', headers={'Authorization': 'Bearer ' + os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']})
    word = json.loads(urllib.request.urlopen(q, timeout=30).read())['value']
    urllib.request.urlopen(urllib.request.Request(DOOR + name, data, {'Authorization': 'Bearer ' + word, 'Content-Type': 'audio/mp4', 'User-Agent': 'alem24-listen'}, method=method), timeout=60).read()
def old(root, now, on=True):
    """Takes away the sound of stories that are hidden, corrected or older than KEEP days. Gives the list that stays."""
    L = read(root + '/audio/list.json', {}); Q = read(root + '/_state/queue.json', {}).get('stories', {}); stay = {}; gone = []
    for s, a in L.items():
        name = f'{s}-{a["mark"]}.m4a'; f = f'{root}/audio/{name}'
        if on and Q.get(s, {}).get('state') == 'posted' and os.path.exists(f'{root}/_stories/{s}.md') and mark(load(root, s)) == a['mark'] and (a.get('r2') or now.date() - D.date.fromisoformat(a['day']) < D.timedelta(days=KEEP)): stay[s] = a
        elif a.get('r2'): gone.append(name)
        elif os.path.exists(f): os.remove(f)
    json.dump(gone, open(GONE, 'w')); return stay
def write(root, L): os.makedirs(root + '/audio', exist_ok=True); json.dump(L, open(root + '/audio/list.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
def pick(root, now):
    """The new stories of the last day without sound, home first; then, when there is room, the older ones, the newest first (Alimbek, 2 Jan 2027: 8 at a time, every story)."""
    c = read(root + '/_tools/config.json', {}); q = read(root + '/_state/queue.json', {}); L = read(root + '/audio/list.json', {})
    if c.get('live') is not True or c.get('listen_button') is not True or q.get('paused'): return []
    room = DAILY - sum(a['day'] == now.strftime('%Y-%m-%d') for a in L.values()); out = []
    for s, v in q.get('stories', {}).items():
        try: at = D.datetime.fromisoformat(v['since']); at = at if at.tzinfo else at.replace(tzinfo=TZ)
        except (KeyError, ValueError): continue
        if v.get('state') != 'posted' or not os.path.exists(f'{root}/_stories/{s}.md'): continue
        m = load(root, s)
        if m.get('status') == 'approved' and m.get('body') and L.get(s, {}).get('mark') != mark(m): fresh = now - at <= D.timedelta(hours=24); out.append((not fresh, fresh and m['section'] not in HOME, -at.timestamp(), s))
    return [s for *_, s in sorted(out)][:max(0, min(AT_ONCE, room))]
def join(w, out):
    import numpy as np, soundfile as sf
    J = read(w + '/story.json', None); all_ = []
    for k, (_, q) in enumerate(J['lines']):
        x, sr = sf.read(f'{w}/s{k}.wav', dtype='float32'); on = np.flatnonzero(abs(x) > .02)
        if not len(on): raise SystemExit(f'sentence {k} is silent')
        all_ += [x[max(0, on[0] - sr // 50):on[-1] + sr // 15], np.zeros(int(sr * q), 'float32')]
    x = np.concatenate(all_); sf.write(w + '/all.wav', x, sr)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', w + '/all.wav', '-af', 'loudnorm=I=-17:TP=-2:LRA=11', '-ar', '24000', '-ac', '1', '-c:a', 'aac', '-b:a', '32k', '-movflags', '+faststart', out], check=True); return round(len(x) / sr)
def save(root, works, now):
    L = old(root, now, read(root + '/_tools/config.json', {}).get('listen_button') is True); Q = read(root + '/_state/queue.json', {}).get('stories', {})
    for s, a in L.items():      # what still lies on the website itself moves to the storage
        f = f'{root}/audio/{s}-{a["mark"]}.m4a'
        if not a.get('r2') and os.path.exists(f): door('PUT', os.path.basename(f), open(f, 'rb').read()); os.remove(f); a['r2'] = True
    for w in works:
        J = read(w + '/story.json', None); s = J and J['slug']
        if not J or not os.path.exists(w + '/all.m4a') or Q.get(s, {}).get('state') != 'posted' or mark(load(root, s)) != J['mark']: print('not used:', w); continue      # corrected or hidden meanwhile
        door('PUT', f'{s}-{J["mark"]}.m4a', open(w + '/all.m4a', 'rb').read()); L[s] = {'mark': J['mark'], 'sec': J['sec'], 'day': now.strftime('%Y-%m-%d'), 'r2': True}
    write(root, L); print(len(L), 'stories have sound')
if __name__ == '__main__':
    do, *a = sys.argv[1:]; now = D.datetime.now(TZ)
    if do == 'pick': print('slugs=' + json.dumps(pick(ROOT, now)))
    elif do == 'lines': os.makedirs(a[1], exist_ok=True); m = load(ROOT, a[0]); json.dump({'slug': a[0], 'mark': mark(m), 'lines': lines(m)}, open(a[1] + '/story.json', 'w'), ensure_ascii=False, indent=1)
    elif do == 'say':
        import voice
        J = read(a[0] + '/story.json', None); voice.speak([x for x, _ in J['lines']], a[0], a[1], SAID, 32, (42, 7)); J['sec'] = join(a[0], a[0] + '/all.m4a'); json.dump(J, open(a[0] + '/story.json', 'w'), ensure_ascii=False, indent=1)
    elif do == 'save': save(ROOT, a, now)
    elif do == 'gone': [door('DELETE', x) for x in read(GONE, [])]
