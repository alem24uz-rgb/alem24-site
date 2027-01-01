"""Runs the publisher inside GitHub Actions."""
import datetime as D, json, os, subprocess, sys, time, urllib.error, urllib.request, uuid
import html, re, threading, urllib.parse
import desk
from publish import NotStarted, Publisher, Refused, TZ
from social import Meta, check      # INSTAGRAM
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); cfg = json.load(open(ROOT + '/_tools/config.json'))
UA = 'ALEM24-publisher/1.0 (https://alem24.uz; alem24.uz@gmail.com)'
def get(u, headers={}, data=None, t=40):
    with urllib.request.urlopen(urllib.request.Request(u, data=data, headers={'User-Agent': UA, **headers}), timeout=t) as r: return r.read()
def marked(text): return re.sub(r'(href="https://alem24\.uz/[^"?#]*)"', r'\1?f=tg"', text)      # so the website knows that the reader came from the channel; site.js takes the mark away at once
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
    one_at_a_time = threading.Lock()
    def ear(self):
        """While the program is busy with a page, his press gets its answer within seconds (1 Jan 2027). Nothing is decided here: the press stays at Telegram until the program has written it down."""
        seen = set(); rows = {}; word = {'y': '✅ Approved', 'b': '⚡ Breaking', 'n': '❌ Rejected'}
        while True:
            time.sleep(3)
            if not self.one_at_a_time.acquire(blocking=False): continue      # the program itself is listening now
            try:
                ups = bot('getUpdates', timeout=0, allowed_updates='["message","callback_query"]', **({'offset': PUB.offset} if PUB.offset else {}))
                self.hold(ups, seen, rows, word)      # still locked: the program cannot take these presses before their buttons are changed
            except Exception as x: print('A press was not answered at once:', type(x).__name__)
            finally: self.one_at_a_time.release()
    def hold(self, ups, seen, rows, word):
        """The buttons of a draft give way to one line, "Approved · in line, number 2", as soon as he presses (Alimbek, 1 Jan 2027). The program takes this line away when it has written the press down."""
        wait = [n for n in PUB.st.get('line', {})]
        for u in ups:
            c = u.get('callback_query') or {}; k = re.fullmatch(desk.PRESS, c.get('data') or '')
            if not c or u['update_id'] <= self.taken or not self.is_owner(c): continue      # the program has this one already
            what, n = k.groups()[:2] if k else ('', '')
            if what in ('y', 'b') and n not in wait: wait.append(n)
            z = re.fullmatch(r'z:(ask|yes|no):\d+', c.get('data') or '')
            if u['update_id'] in seen or not (k or z or re.fullmatch(r'r:[a-z0-9-]+|w:\d+:', c.get('data') or '')): continue
            seen.add(u['update_id']); where = (c['message']['chat']['id'], c['message']['message_id'])
            say = word.get(what, '✅ Got it') + (f' · in line, number {wait.index(n) + 1}' if what in ('y', 'b') else '')
            self.try_('answerCallbackQuery', callback_query_id=c['id'], text=say)
            if z and z[1] == 'yes': self.try_('editMessageReplyMarkup', chat_id=where[0], message_id=where[1], reply_markup=json.dumps({'inline_keyboard': [[{'text': '✅ Approved · all in line', 'callback_data': 'w:0:'}]]}))
            if what not in word: continue
            old = rows.get(where) or (c['message'].get('reply_markup') or {}).get('inline_keyboard', []); new = []
            for r in old:
                if not any(f':{n}:' in b.get('callback_data', '') for b in r): new.append(r)
                elif not any(r2[0].get('callback_data') == f'w:{n}:' for r2 in new): new.append([{'text': say, 'callback_data': f'w:{n}:'}])
            rows[where] = new; self.try_('editMessageReplyMarkup', chat_id=where[0], message_id=where[1], reply_markup=json.dumps({'inline_keyboard': new}))
    taken = 0      # the last press that the program itself has taken
    def menu(self, text, rows=None, keys=None):
        """A private message with buttons: under it (rows) or at the bottom of the chat (keys)."""
        k = {'inline_keyboard': [[{'text': a, 'callback_data': b} for a, b in r] for r in rows]} if rows else {'keyboard': [[{'text': a} for a in r] for r in keys], 'resize_keyboard': True, 'is_persistent': True} if keys else None
        return self.tell(text, parse_mode='HTML', link_preview_options='{"is_disabled":true}', **({'reply_markup': json.dumps(k)} if k else {}))
    def pin(self, message): return self.try_('pinChatMessage', chat_id=cfg['channel'], message_id=message)
    def file(self, i):
        try: return get(f'https://api.telegram.org/file/bot{os.environ["TELEGRAM_BOT_TOKEN"]}/{bot("getFile", file_id=i)["file_path"]}')
        except Exception as x: raise RuntimeError(f'Telegram file: {getattr(x, "code", "no connection")}') from None      # never show the address: it holds the token
    def ad(self, photo, text, rows): return self.try_('sendPhoto', chat_id=self.owner(), photo=photo, caption=text, parse_mode='HTML', reply_markup=json.dumps({'inline_keyboard': [[{'text': a, 'callback_data': b} for a, b in r] for r in rows]}))
    def members(self): return bot('getChatMemberCount', chat_id=cfg['channel'])
    def unpin(self, message): return self.try_('unpinChatMessage', chat_id=cfg['channel'], message_id=message)
    def updates(self, offset, wait, confirm=False):
        try:
            with self.one_at_a_time:
                ups = bot('getUpdates', timeout=wait, allowed_updates='["message","callback_query"]', **({'offset': offset} if offset else {}))
                self.taken = max([self.taken] + [u['update_id'] for u in ups]); return ups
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
        what, n = (c['data'].split(':') + [''])[:2]; old = (c['message'].get('reply_markup') or {}).get('inline_keyboard', [])      # in the list only the row of this draft goes away
        rest = [[b for b in row if b.get('callback_data') != c['data']] for row in old] if what == 'r' else [row for row in old if not any(f':{n}:' in b.get('callback_data', '') or b.get('callback_data', '').startswith('w:') for b in row)]
        for f in (lambda: bot('answerCallbackQuery', callback_query_id=c['id']), lambda: what == 'l' or bot('editMessageReplyMarkup', chat_id=c['message']['chat']['id'], message_id=c['message']['message_id'], reply_markup=json.dumps({'inline_keyboard': [r for r in rest if r]}))):
            try: f()
            except RuntimeError: pass        # too old to answer; the message below tells him anyway
        if say: self.tell(say)
    def preview(self, img, post, parts, buttons):
        try: self.send(img, post, chat=self.owner())
        except Refused as x:
            if str(x) in ('error 403', 'error 400'): raise NotStarted() from None
            raise
        texts = ['']
        for p in parts: texts = texts[:-1] + [(texts[-1] + '\n\n' + p).strip()] if len(texts[-1]) + len(p) < 3900 else texts + [p]
        for i, x in enumerate(texts):
            last = {'reply_markup': json.dumps({'inline_keyboard': [[{'text': a, 'callback_data': b} for a, b in row] for row in buttons]})} if i == len(texts) - 1 else {}
            bot('sendMessage', chat_id=self.owner(), text=x, parse_mode='HTML', link_preview_options='{"is_disabled":true}', **last)
    def git(self, *a): subprocess.run(['git', *a], cwd=ROOT, check=True, capture_output=True)
    def push(self, msg):
        self.git('add', '-A'); 
        if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=ROOT).returncode == 0: return
        self.git('commit', '-m', msg)
        for i in range(4):
            try: self.git('push'); break
            except subprocess.CalledProcessError:      # somebody else saved a file in the same minute: take it and try again
                if i == 3: raise
                time.sleep(2); self.git('pull', '--rebase')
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
        text = marked(text)
        time.sleep(3.2)      # Telegram allows about 20 changes a minute
        if not img: return bot('editMessageCaption', chat_id=cfg['channel'], message_id=message, caption=text, parse_mode='HTML')
        b = uuid.uuid4().hex; f = {'chat_id': cfg['channel'], 'message_id': message, 'media': json.dumps({'type': 'photo', 'media': 'attach://p', 'caption': text, 'parse_mode': 'HTML'}, ensure_ascii=False)}
        body = b''.join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in f.items()) + f'--{b}\r\nContent-Disposition: form-data; name="p"; filename="p.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'.encode() + open(img, 'rb').read() + f'\r\n--{b}--\r\n'.encode()
        try: get(f'https://api.telegram.org/bot{os.environ["TELEGRAM_BOT_TOKEN"]}/editMessageMedia', {'Content-Type': f'multipart/form-data; boundary={b}'}, body, 60)
        except Exception as x: raise RuntimeError(f'Telegram editMessageMedia: {getattr(x, "code", "no connection")}') from None      # never show the address: it holds the token
    def send(self, img, text, chat=None, silent=False):
        if not chat: text = marked(text)
        kind, mime = ('video', 'video/mp4') if img.endswith('.mp4') else ('photo', 'image/jpeg')      # a story with its own video (img/SLUG.mp4) goes to the channel with the video
        b = uuid.uuid4().hex; f = ({'width': 1080, 'height': 1920, 'supports_streaming': 'true'} if kind == 'video' else {}) | {'chat_id': chat or cfg['channel'], 'caption': text, 'parse_mode': 'HTML', 'disable_notification': 'true' if silent else 'false'}
        body = b''.join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in f.items())
        body += f'--{b}\r\nContent-Disposition: form-data; name="{kind}"; filename="{'p.mp4' if kind == 'video' else 'p.jpg'}"\r\nContent-Type: {mime}\r\n\r\n'.encode() + open(img, 'rb').read() + f'\r\n--{b}--\r\n'.encode()
        try: r = json.loads(get(f'https://api.telegram.org/bot{os.environ["TELEGRAM_BOT_TOKEN"]}/send{kind.title()}', {'Content-Type': f'multipart/form-data; boundary={b}'}, body, 180 if kind == 'video' else 60))
        except urllib.error.HTTPError as x:
            if x.code < 500: raise Refused(f'error {x.code}') from None
            raise RuntimeError('server error') from None      # never show the address: it holds the token
        except Exception: raise RuntimeError('connection') from None
        return r['result']['message_id']
    def send_text(self, text, silent=False):      # ROUNDUP
        try: return bot('sendMessage', chat_id=cfg['channel'], text=marked(text), parse_mode='HTML', disable_notification='true' if silent else 'false', link_preview_options='{"is_disabled":true}')['message_id']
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
    def send(self, img, text, chat=None, silent=False): self.sent += 1; print('  would post:', os.path.basename(img), os.path.getsize(img), 'bytes,', len(text), 'letters'); return 0
    def updates(self, *a, **k): return []
    def send_text(self, text, silent=False): print('  would post the roundup'); return 0      # ROUNDUP
    def change(self, *a): print('  would change post', a[0])
    def about(self, *a): return False
    def key(self): return None
    def th_renew(self): return None
    def menu(self, text, rows=None, keys=None): print('  would write to the approver:', len(text), 'letters')
    def pin(self, m): return True
    def unpin(self, m): return True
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
PUB = Publisher(ROOT, cfg, Live()); threading.Thread(target=PUB.io.ear, daemon=True).start(); alerts = PUB.run()
for a in alerts: PUB.io.tell('⚠️ ' + a)
sys.exit(1 if alerts else 0)
