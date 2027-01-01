"""Puts a finished short video on Instagram (Reels), the Facebook page (Reels) and Threads, once each: python3 reels.py SLUG FILE.mp4
Each one is saved in videos.json as "sending" BEFORE it is posted. A problem on one never stops the others. What happened goes to reels.txt for the message to Alimbek."""
import json, os, re, subprocess, sys, time, urllib.error, urllib.request
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import choose, cyr, film, social
from social import Meta, No, NETS, TH, call
cfg = json.load(open(film.ROOT + '/_tools/config.json')); NOTE = 'Videonıń dawısı kompyuter járdeminde jasalǵan.'      # Meta wants to know when a voice is made by a computer, and has no box for it here
class Net(Meta):
    ig = cfg.get('instagram_account'); page = cfg.get('facebook_page'); st = None
    def state(self):
        if self.st is None: self.st = json.load(open(film.ROOT + '/_state/queue.json'))
        return self.st
def push(url, file, token):
    """Sends the file itself. The key goes in a header; the address holds no key."""
    d = open(file, 'rb').read()
    try: q = json.loads(urllib.request.urlopen(urllib.request.Request(url, d, {'Authorization': 'OAuth ' + token, 'offset': '0', 'file_size': str(len(d)), 'Content-Type': 'application/octet-stream'}), timeout=300).read())
    except urllib.error.HTTPError as x:
        try: why = re.search(r'"(?:message|type)":\s*"((?:[^"\\]|\\.){1,160})', x.read().decode('utf-8', 'replace'))[1]
        except Exception: why = ''
        print('the answer:', re.sub(r'[A-Za-z0-9_-]{40,}', '...', why)); raise RuntimeError(f'the file was not taken, error {x.code}') from None      # a long word could be a key: never shown
    except Exception: raise RuntimeError('the file was not sent') from None
    if not q.get('success'): raise RuntimeError('the file was not taken')
BOX = 'https://alem24-xabar.alem24-uz.workers.dev/video/'      # our own small program shows the file from the shelf as a video
def shelf(file=None):
    """Puts the video on a shelf of the repository for some minutes (a file of the release "video-box") and gives its address. Without a file: the shelf is emptied."""
    repo, head = os.environ['GITHUB_REPOSITORY'], {'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'Accept': 'application/vnd.github+json'}
    b = choose.api('releases/tags/video-box') or choose.api('releases', {'tag_name': 'video-box', 'target_commitish': 'main', 'name': 'Box for videos', 'body': 'A video lies here for some minutes while Threads takes it.', 'prerelease': True, 'make_latest': 'false'}, 'POST')
    for a in b.get('assets', []): urllib.request.urlopen(urllib.request.Request(f'https://api.github.com/repos/{repo}/releases/assets/{a["id"]}', None, head, method='DELETE'), timeout=60).close()
    if not file: return
    name = f'v{int(time.time())}.mp4'; urllib.request.urlopen(urllib.request.Request(f'https://uploads.github.com/repos/{repo}/releases/{b["id"]}/assets?name={name}', open(file, 'rb').read(), head | {'Content-Type': 'video/mp4'}), timeout=300).close()
    for _ in range(10):
        try:
            with urllib.request.urlopen(urllib.request.Request(BOX + name, headers={'User-Agent': 'ALEM24-publisher/1.0', 'Range': 'bytes=0-99'}), timeout=60) as r:
                if r.headers.get_content_type() == 'video/mp4' and b'ftyp' in r.read(100): return BOX + name
        except urllib.error.URLError: pass
        time.sleep(3)
    raise RuntimeError('the video has no address')
def wait(ask, field, what, n=60):
    for _ in range(n):
        s = ask()[field]
        if s == 'FINISHED': return
        if s in ('ERROR', 'EXPIRED'): raise RuntimeError(what + ' could not read the video')
        time.sleep(6)
    raise RuntimeError(what + ' is slow')
def make(io, net, file, text, seen, turn=1):
    """Everything before the last step. Nothing is public yet."""
    if net == 'instagram' and turn > 1:      # Instagram did not take the file itself (the evening videos of 29 and 30 Dec 2026): it gets the address on the shelf, like Threads
        q = call(f'{io.ig}/media', {'media_type': 'REELS', 'video_url': shelf(file), 'caption': text, 'thumb_offset': 4000}); wait(lambda: call(f'{q["id"]}?fields=status_code'), 'status_code', 'Instagram'); return q['id']
    if net == 'instagram':
        q = call(f'{io.ig}/media', {'media_type': 'REELS', 'upload_type': 'resumable', 'caption': text, 'thumb_offset': 4000}); push(q['uri'], file, os.environ['META_PAGE_TOKEN'])
        wait(lambda: call(f'{q["id"]}?fields=status_code'), 'status_code', 'Instagram'); return q['id']
    if net == 'facebook' and film.dur(file) > 88: return shelf(file), call(f'{io.page}?fields=access_token')['access_token'], text, 'long'      # a Reel on Facebook may last 90 seconds; a longer one goes there as an ordinary video
    if net == 'facebook':
        t = call(f'{io.page}?fields=access_token')['access_token']; q = call(f'{io.page}/video_reels', {'upload_phase': 'start'}, t); push(q['upload_url'], file, t); return q['video_id'], t, text
    t = io.th_key(); url = shelf(file)      # Threads takes only an address, and not the address of Instagram
    n = call('me/threads', {'media_type': 'VIDEO', 'video_url': url, 'text': text}, t, TH)['id']; wait(lambda: call(f'{n}?fields=status', None, t, TH), 'status', 'Threads'); return n
def publish(io, net, made):
    if net == 'instagram': return io.ig_publish(made)
    if net == 'threads': t = io.th_key(); return call('me/threads_publish', {'creation_id': made}, t, TH)['id']
    if len(made) == 4:
        v = call(f'{io.page}/videos', {'file_url': made[0], 'description': made[2]}, made[1])['id']
        for _ in range(40):      # Facebook takes the file from the shelf first; then the shelf may be emptied
            try:
                if call(f'{v}?fields=status', None, made[1])['status'].get('video_status') != 'processing' and _ > 2: break
            except Exception: pass
            time.sleep(6)
        return v
    v, t, text = made; call(f'{io.page}/video_reels', {'upload_phase': 'finish', 'video_id': v, 'video_state': 'PUBLISHED', 'description': text}, t); return v
def words(slug, m, net):
    if film.own(slug): return social.short(slug, m) if net == 'threads' else social.caption(slug, m, net)      # a real video, no computer voice
    if net == 'threads':
        t = social.short(slug, m); long = t.rsplit('\n\n', 1); long = f'{long[0]}\n\n{cyr.cyr(NOTE)}\n\n{long[1]}'; return long if len(long) <= 495 else t.rsplit('\n\n', 1)[0].split('\n\n')[0] + f'\n\n{cyr.cyr(NOTE)}\n\n' + t.rsplit('\n\n', 1)[1]
    a, b = social.caption(slug, m, net).rsplit('\n\n', 1); return f'{a}\n\n{cyr.cyr(NOTE)}\n\n{b}'
def go(slug, file, io, tell, text=None):
    m = None if text else film.load(slug)
    for net in ('instagram', 'facebook', 'threads'):
        v, sha = choose.read(); x = v.setdefault(slug, {}); name = NETS[net]
        if cfg.get('reels') is not True or cfg.get(net) is not True or x.get(net): continue
        for turn in (1, 2, 3):      # nothing is public yet, so a refused file may be tried again
            try: made = make(io, net, file, text[net] if text else words(slug, m, net), x, turn); break
            except Exception as e: made = None; bad = e; print(f'{name}, try {turn}: {e if isinstance(e, (No, RuntimeError)) else type(e).__name__}'); time.sleep(20)
        if made is None: e = bad; tell(f'{name}: not posted ({e})' if isinstance(e, (No, RuntimeError)) else f'{name}: not posted ({type(e).__name__})'); continue
        v, sha = choose.read(); r = v.setdefault(slug, {}).setdefault(net, {'state': 'sending'}); choose.save(v, sha, f'{slug}: {net} sending')
        try: i = publish(io, net, made); r.update(state='posted', id=i); tell(f'{name}: posted')
        except No as e: r['state'] = 'refused'; tell(f'{name}: refused ({e})')
        except Exception: r['state'] = 'uncertain'; tell(f'{name}: no clear answer. Please look there. It will not be posted again')
        v, sha = choose.read(); v[slug][net] = r; choose.save(v, sha, f'{slug}: {net} {r["state"]}')
if __name__ == '__main__':
    slug, f = sys.argv[1:]; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-ar', '48000', '-movflags', '+faststart', 'reel.mp4'], check=True); out = open('reels.txt', 'a')
    say = lambda t: (print(t), out.write(t + '\n'), out.flush())
    go(slug, 'reel.mp4', Net(), say)
    try: shelf()
    except Exception as e: print('the shelf was not emptied:', type(e).__name__)
