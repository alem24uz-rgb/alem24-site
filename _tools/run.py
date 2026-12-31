"""Runs the publisher inside GitHub Actions."""
import datetime as D, json, os, subprocess, sys, time, urllib.error, urllib.request, uuid
import html, urllib.parse
from publish import NotStarted, Publisher, Refused, TZ
from social import Meta, check      # INSTAGRAM
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); cfg = json.load(open(ROOT + '/_tools/config.json'))
UA = 'ALEM24-publisher/1.0 (https://alem24.uz; alem24.uz@gmail.com)'
def get(u, headers={}, data=None, t=40):
    with urllib.request.urlopen(urllib.request.Request(u, data=data, headers={'User-Agent': UA, **headers}), timeout=t) as r: return r.read()
class Live(Meta):
    ig = cfg.get("instagram_account"); page = cfg.get("facebook_page")
    def state(self): return PUB.st
    def key(self): return check(cfg["facebook_page"]) if os.environ.get("META_PAGE_TOKEN") else None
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
    # ---- the bot, private chat with the approver ----
    who = None
    def owner(self):
        """The approver is the person who created the channel. Telegram itself says who that is."""
        if self.who is None: self.who = [m['user']['id'] for m in bot('getChatAdministrators', chat_id=cfg['channel']) if m['status'] == 'creator'][0]
        return self.who
    def is_owner(self, x): return x['from']['id'] == self.owner() and (x.get('chat') or (x.get('message') or {}).get('chat') or {}).get('type') == 'private'
    def pull(self, n):
        d = self.api(f'pulls/{n}'); ok = d['state'] == 'open' and d['base']['ref'] == 'main' and d['user']['login'] in cfg['writers'] and (d['head']['repo'] or {}).get('full_name') == cfg['drafts']
        return {'number': d['number'], 'head_sha': d['head']['sha'], 'files': self.api(f'pulls/{n}/files?per_page=100')} if ok else None
    def open_pulls(self): return [x for x in (self.pull(p['number']) for p in sorted(self.api('pulls?state=open&per_page=50'), key=lambda p: p['number']) if str(p['number']) not in PUB.st['pulls']) if x]
    def files_at(self, n, sha): p = self.pull(n); return p['files'] if p and p['head_sha'] == sha else None
    def updates(self, offset, wait, confirm=False):
        try: return bot('getUpdates', timeout=wait, allowed_updates='["message","callback_query"]', **({'offset': offset} if offset else {}))
        except RuntimeError as x: print('The buttons could not be read now:', x); time.sleep(min(wait, 5)); return []
    def tell(self, text, **a):
        try: return bot('sendMessage', chat_id=self.owner(), text=text, **a)
        except RuntimeError as x: print('A private message was not sent:', x)
    def try_(self, method, **a):
        try: return bot(method, **a) or True
        except RuntimeError as x: print('Not done:', x)
    def say(self, who, text): return self.try_('sendMessage', chat_id=who, text=text, link_preview_options='{"is_disabled":true}')
    def carry(self, m, who): return self.try_('copyMessage', chat_id=who, from_chat_id=m['chat']['id'], message_id=m['message_id'])
    def letter(self, m, head, mark):
        """One letter from a reader to the approver. The mark is always the last line, so his reply finds the way back."""
        me = self.owner(); t = m.get('text')
        if t: return all([self.try_('sendMessage', chat_id=me, text=f'{head}\n\n{t[i:i+3500]}\n\n{mark}') for i in range(0, len(t), 3500)])
        c = {'from_chat_id': m['chat']['id'], 'message_id': m['message_id'], 'chat_id': me}
        if any(m.get(k) for k in ('photo', 'video', 'voice', 'audio', 'document', 'animation')): return self.try_('copyMessage', caption=f'{head}\n\n{(m.get("caption") or "")[:850]}'.strip() + f'\n\n{mark}', **c)
        return self.try_('copyMessage', **c) and self.try_('sendMessage', chat_id=me, text=f'{head}\n\n{mark}')
    def about(self, long, short): return self.try_('setMyDescription', description=long[:512]) and self.try_('setMyShortDescription', short_description=short[:120])
    def answer(self, c, say):
        for f in (lambda: bot('answerCallbackQuery', callback_query_id=c['id']), lambda: bot('editMessageReplyMarkup', chat_id=c['message']['chat']['id'], message_id=c['message']['message_id'])):
            try: f()
            except RuntimeError: pass        # too old to answer; the message below tells him anyway
        self.tell(say)
    def preview(self, img, post, parts, buttons):
        try: self.send(img, post, chat=self.owner())
        except Refused as x:
            if str(x) in ('error 403', 'error 400'): raise NotStarted() from None
            raise
        texts = ['']
        for p in parts: texts = texts[:-1] + [(texts[-1] + '\n\n' + p).strip()] if len(texts[-1]) + len(p) < 3900 else texts + [p]
        for i, x in enumerate(texts):
            last = {'reply_markup': json.dumps({'inline_keyboard': [[{'text': a, 'callback_data': b} for a, b in buttons]]})} if i == len(texts) - 1 else {}
            bot('sendMessage', chat_id=self.owner(), text=x, parse_mode='HTML', link_preview_options='{"is_disabled":true}', **last)
    def git(self, *a): subprocess.run(['git', *a], cwd=ROOT, check=True, capture_output=True)
    def push(self, msg):
        self.git('add', '-A'); 
        if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=ROOT).returncode == 0: return
        self.git('commit', '-m', msg); self.git('push')
        if msg.startswith('Publish '):  # a push made by an Action does not start a Pages build by itself
            get(f'https://api.github.com/repos/{os.environ["GITHUB_REPOSITORY"]}/pages/builds', {'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'Accept': 'application/vnd.github+json'}, b'')
    def page_text(self, path): return get(f'https://alem24.uz{path}?v={uuid.uuid4().hex[:8]}').decode('utf-8')      # the page as readers get it now
    def page_ok(self, slug, title):
        for _ in range(8):
            try:
                t = get(f'https://alem24.uz/{slug}/').decode()
                if html.escape(title) in t and f'https://alem24.uz/{slug}/' in t and f'https://alem24.uz/kr/{slug}/' in get(f'https://alem24.uz/kr/{slug}/').decode(): return True
            except Exception: pass
            time.sleep(30)
        return False
    def change(self, message, img, text):
        """Change a post of the channel. With img the picture is changed too."""
        time.sleep(3.2)      # Telegram allows about 20 changes a minute
        if not img: return bot('editMessageCaption', chat_id=cfg['channel'], message_id=message, caption=text, parse_mode='HTML')
        b = uuid.uuid4().hex; f = {'chat_id': cfg['channel'], 'message_id': message, 'media': json.dumps({'type': 'photo', 'media': 'attach://p', 'caption': text, 'parse_mode': 'HTML'}, ensure_ascii=False)}
        body = b''.join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in f.items()) + f'--{b}\r\nContent-Disposition: form-data; name="p"; filename="p.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'.encode() + open(img, 'rb').read() + f'\r\n--{b}--\r\n'.encode()
        try: get(f'https://api.telegram.org/bot{os.environ["TELEGRAM_BOT_TOKEN"]}/editMessageMedia', {'Content-Type': f'multipart/form-data; boundary={b}'}, body, 60)
        except Exception as x: raise RuntimeError(f'Telegram editMessageMedia: {getattr(x, "code", "no connection")}') from None      # never show the address: it holds the token
    def send(self, img, text, chat=None):
        b = uuid.uuid4().hex; f = {'chat_id': chat or cfg['channel'], 'caption': text, 'parse_mode': 'HTML'}
        body = b''.join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in f.items())
        body += f'--{b}\r\nContent-Disposition: form-data; name="photo"; filename="p.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'.encode() + open(img, 'rb').read() + f'\r\n--{b}--\r\n'.encode()
        try: r = json.loads(get(f'https://api.telegram.org/bot{os.environ["TELEGRAM_BOT_TOKEN"]}/sendPhoto', {'Content-Type': f'multipart/form-data; boundary={b}'}, body, 60))
        except urllib.error.HTTPError as x:
            if x.code < 500: raise Refused(f'error {x.code}') from None
            raise RuntimeError('server error') from None      # never show the address: it holds the token
        except Exception: raise RuntimeError('connection') from None
        return r['result']['message_id']
    def send_text(self, text):      # ROUNDUP
        try: return bot('sendMessage', chat_id=cfg['channel'], text=text, parse_mode='HTML', link_preview_options='{"is_disabled":true}')['message_id']
        except RuntimeError as x:
            if str(x)[-3:].isdigit() and str(x)[-3] == '4': raise Refused(f'error {str(x)[-3:]}') from None
            raise
def bot(method, **a):
    try: return json.loads(get(f'https://api.telegram.org/bot{os.environ["TELEGRAM_BOT_TOKEN"]}/{method}', data=urllib.parse.urlencode(a).encode()))['result']
    except Exception as x: raise RuntimeError(f'Telegram {method}: {getattr(x, "code", "no connection")}') from None
class Rehearsal(Live):
    """Everything real except the results: nothing is saved, published or posted."""
    sent = 0
    def now(self): return super().now().replace(hour=12)
    def push(self, msg): print('  would save:', msg)
    def page_ok(self, slug, title): return os.path.exists(f'{PUB.root}/{slug}/index.html')
    def send(self, img, text, chat=None): self.sent += 1; print('  would post:', os.path.basename(img), os.path.getsize(img), 'bytes,', len(text), 'letters'); return 0
    def updates(self, *a, **k): return []
    def send_text(self, text): print('  would post the roundup'); return 0      # ROUNDUP
    def change(self, *a): print('  would change post', a[0])
    def about(self, *a): return False
    def key(self): return None
    def th_renew(self): return None
    def preview(self, img, post, parts, buttons): print('  would show the approver:', os.path.getsize(img), 'bytes,', len(post), 'letters,', len(parts), 'parts,', len(buttons), 'buttons')
if cfg['live'] is not True:
    if os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch' or cfg.get('rehearsal') is not True: print('Switched off. Nothing to do.'); sys.exit(0)
    import shutil, tempfile
    tmp = tempfile.mkdtemp() + '/site'; shutil.copytree(ROOT, tmp, ignore=shutil.ignore_patterns('.git')); io = Rehearsal()
    PUB = Publisher(tmp, cfg, io); alerts = PUB.run()
    print('REHEARSAL: stories', {k: v['state'] for k, v in PUB.st['stories'].items()}); print('photos', sorted(os.listdir(tmp + '/img'))); print('posts', io.sent, 'problems', alerts)
    me = bot('getMe'); m = bot('getChatMember', chat_id=cfg['channel'], user_id=me['id']); print('bot', me['username'], m['status'], 'may post:', m.get('can_post_messages'))
    ok = io.tell('Test. If you can read this, the bot can send you stories. Nothing is published yet.'); print('private message to the approver:', 'sent' if ok else 'NOT SENT, he must press Start in the bot')
    sys.exit(1 if alerts or io.sent < 1 or not m.get('can_post_messages') else 0)
PUB = Publisher(ROOT, cfg, Live()); alerts = PUB.run()
for a in alerts: PUB.io.tell('⚠️ ' + a)
sys.exit(1 if alerts else 0)
