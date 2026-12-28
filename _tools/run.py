"""Runs the publisher inside GitHub Actions."""
import datetime as D, json, os, subprocess, sys, time, urllib.error, urllib.request, uuid
from publish import Publisher, Refused, TZ
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); cfg = json.load(open(ROOT + '/_tools/config.json'))
UA = 'ALEM24-publisher/1.0 (https://alem24.uz; alem24.uz@gmail.com)'
def get(u, headers={}, data=None, t=40):
    with urllib.request.urlopen(urllib.request.Request(u, data=data, headers={'User-Agent': UA, **headers}), timeout=t) as r: return r.read()
class Live:
    def api(self, path): return json.loads(get(f'https://api.github.com/repos/{cfg["drafts"]}/{path}', {'Authorization': 'Bearer ' + os.environ['DRAFTS_READ_TOKEN'], 'Accept': 'application/vnd.github+json'}))
    def now(self): return D.datetime.now(TZ)
    def closed_pulls(self):
        out = []
        for p in sorted(self.api('pulls?state=closed&sort=updated&direction=desc&per_page=50'), key=lambda p: p['closed_at']):
            if str(p['number']) in PUB.st['pulls']: continue
            d = self.api(f'pulls/{p["number"]}')
            if d['base']['ref'] != 'main': continue
            out.append({'number': p['number'], 'merged': bool(d['merged']), 'merged_by': (d.get('merged_by') or {}).get('login'), 'merge_sha': d['merge_commit_sha'], 'head_sha': d['head']['sha'], 'files': self.api(f'pulls/{p["number"]}/files?per_page=100')})
        return out
    def read(self, path, sha): return get(f'https://api.github.com/repos/{cfg["drafts"]}/contents/{path}?ref={sha}', {'Authorization': 'Bearer ' + os.environ['DRAFTS_READ_TOKEN'], 'Accept': 'application/vnd.github.raw+json'})
    def download(self, u): return get(u)
    def git(self, *a): subprocess.run(['git', *a], cwd=ROOT, check=True, capture_output=True)
    def push(self, msg):
        self.git('add', '-A'); 
        if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=ROOT).returncode == 0: return
        self.git('commit', '-m', msg); self.git('push')
        if msg.startswith('Publish '):  # a push made by an Action does not start a Pages build by itself
            get(f'https://api.github.com/repos/{os.environ["GITHUB_REPOSITORY"]}/pages/builds', {'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'Accept': 'application/vnd.github+json'}, b'')
    def page_ok(self, slug, title):
        import html
        for _ in range(8):
            try:
                t = get(f'https://alem24.uz/{slug}/').decode()
                if html.escape(title) in t and f'https://alem24.uz/{slug}/' in t: return True
            except Exception: pass
            time.sleep(30)
        return False
    def send(self, img, text):
        b = uuid.uuid4().hex; f = {'chat_id': cfg['channel'], 'caption': text, 'parse_mode': 'HTML'}
        body = b''.join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in f.items())
        body += f'--{b}\r\nContent-Disposition: form-data; name="photo"; filename="p.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'.encode() + open(img, 'rb').read() + f'\r\n--{b}--\r\n'.encode()
        try: r = json.loads(get(f'https://api.telegram.org/bot{os.environ["TELEGRAM_BOT_TOKEN"]}/sendPhoto', {'Content-Type': f'multipart/form-data; boundary={b}'}, body, 60))
        except urllib.error.HTTPError as x:
            if x.code < 500: raise Refused(f'error {x.code}') from None
            raise RuntimeError('server error') from None      # never show the address: it holds the token
        except Exception: raise RuntimeError('connection') from None
        return r['result']['message_id']
if cfg['live'] is not True: print('Not live. Nothing to do.'); sys.exit(0)
PUB = Publisher(ROOT, cfg, Live()); sys.exit(1 if PUB.run() else 0)
