"""Every story that was posted in the channel also goes to Instagram, the Facebook page and Threads, once each (Alimbek, 29 Dec 2026).
Switched on and off with "instagram", "facebook" and "threads" in config.json. A problem here never touches the website or Telegram.
Like in publish.py, "sending" is saved BEFORE the network is called, so a story can never go out twice."""
import datetime as D, json, os, subprocess, time, urllib.error, urllib.parse, urllib.request
import re
import cyr, pictures
from story import card, districts, opening, parse, telegram, SECTIONS
API, TH = 'https://graph.facebook.com/v27.0/', 'https://graph.threads.net/v1.0/'
class No(Exception): "The network said no; nothing was posted."
def call(path, post=None, token=None, api=API):
    """The key goes in a header and never into an address or an error text."""
    data = urllib.parse.urlencode(post).encode() if post is not None else None
    try:
        with urllib.request.urlopen(urllib.request.Request(api + path, data=data, headers={'Authorization': 'Bearer ' + (token or os.environ['META_PAGE_TOKEN'])}), timeout=60) as r: return json.loads(r.read())
    except urllib.error.HTTPError as x:
        try: q = json.loads(x.read())['error']; why = f'error {q.get("code")}/{q.get("error_subcode", 0)}'
        except Exception: why = f'error {x.code}'
        if x.code < 500: raise No(why) from None
        raise RuntimeError(why) from None
    except Exception: raise RuntimeError('no connection') from None
def caption(slug, m, net='instagram'):
    """On Facebook a link can be pressed, on Instagram it cannot."""
    t = telegram(slug, m, plain=True).split('\n\n', 1)[1].replace(f'https://alem24.uz/{slug}/', f'https://alem24.uz/kr/{slug}/' if net == 'facebook' else 'alem24.uz').replace('\n\n@alem24_uz', '')
    tag = SECTIONS[m['section']][2]; tags = [tag] + [d.replace(' r', 'R') for d in districts(m)] + ['qaraqalpaqsha', 'jańalıqlar']
    return cyr.cyr(t, cyr.names(m), m.get('cyr')) + '\n\n' + ' '.join('#' + x for x in dict.fromkeys(cyr.cyr(x) for x in tags)) + ' #alem24'
def short(slug, m):
    """Threads allows 500 letters. The photographer stands on the picture."""
    c = lambda t: cyr.cyr(t, cyr.names(m), m.get('cyr')); link = f'https://alem24.uz/kr/{slug}/'; title = c(m['title']); room = 490 - len(title) - len(link)
    out = ''
    for x in re.split(r'(?<=[.!?])\s+', c(opening(m))):
        if len(out) + len(x) + 1 > room: break
        out = (out + ' ' + x).strip()
    return '\n\n'.join(x for x in (title, out, link) if x)
def picture(root, slug, m, path):
    title, section = card(m); photo = f'{root}/img/{slug}.jpg'; photo = photo if os.path.exists(photo) else None
    credit = f'{cyr.cyr("Foto")}: {m.get("image_author")} / {m.get("image_license")}' if photo else ''
    if photo and 'Arxiv' in str(m.get('image_caption')): credit = cyr.cyr('Arxiv foto') + credit[4:]
    pictures.save_tall(root, title, section, path, photo, m.get('image_position') or '50%', credit)
def daily(P):
    """Once a day: does the key still work? He hears about it two weeks before it ends."""
    today = P.io.now().strftime('%Y-%m-%d')
    if P.st.get('threads_day') != today:
        try: left = P.io.th_renew()
        except No as x: left = -1; print('Threads: the key does not work:', x)
        if left is not None:
            P.st['threads_day'] = today
            if left <= 14: P.alert('Threads: the key does not work or ends soon. Ask Claude for a new one. The website and Telegram are fine.')
            P.save('Key for Threads checked')
    if P.st.get('key_day') == today: return
    try: left = P.io.key()
    except No as x: left = -1; print('The key does not work:', x)
    if left is None: return
    P.st['key_day'] = today
    if left < 0: P.alert('Instagram: the key does not work any more. Ask Claude for a new one. The website and Telegram are fine.')
    elif left <= 14: P.alert(f'Instagram: the key ends in {left} days. Ask Claude to help you make a new one.')
    P.save('Key for Instagram checked')
NETS = {'instagram': 'Instagram', 'facebook': 'Facebook', 'threads': 'Threads'}      # the name in config.json and queue.json, and the name for people
def step(P):
    for net in NETS:
        try: one(P, net)
        except Exception as x: print(f'{NETS[net]}:', type(x).__name__, x)      # a problem on one never stops the other
LOCAL = {'Qaraqalpaqstan': 0, 'Ózbekstan': 1}
def best(P, net, names, box, today):
    """Instagram takes our posts for spam when there are too many: 15 a day, spread from 07:00 to 22:00 (Alimbek, 31 Dec 2026). Two of three are home news, Karakalpakstan first; every third is from the rest. The others are never posted there."""
    c, now = P.cfg, P.io.now(); most = c.get(net + '_daily', 15); done = sum(r.get('day') == today for r in box.values()); h = now.hour + now.minute / 60
    if h < 7 or done >= min(most, int((h - 7) * most / 15) + 1): return []
    old = (now - D.timedelta(hours=12)).isoformat(); L = []
    for s in names:
        since = P.st['stories'][s]['since']
        if since < old: continue
        try: L.append((parse(open(f'{P.root}/_stories/{s}.md', encoding='utf-8').read())['section'], since, s))
        except Exception: continue
    L.sort(key=lambda x: x[1], reverse=True); L.sort(key=lambda x: (LOCAL.get(x[0], 2) < 2) if done % 3 == 2 else LOCAL.get(x[0], 2)); return [x[2] for x in L[:1]]
def one(P, net):
    c, name = P.cfg, NETS[net]
    if c.get(net) is not True: return
    box = P.st.setdefault(net, {}); now = P.io.now(); today = now.strftime('%Y-%m-%d')
    for s, r in box.items():
        if r.get('state') == 'sending': r['state'] = 'uncertain'; P.alert(f'{s}: a run ended while posting on {name}. Look there. It will not be posted again.'); P.save(f'{s}: {name} needs a look')
    todo = sorted((s for s, r in P.st['stories'].items() if r['state'] == 'posted' and r['since'] >= c[net + '_since'] and box.get(s, {}).get('state', 'new') in ('new', 'ready') and not os.path.exists(f'{P.root}/img/{s}.mp4')), key=lambda s: P.st['stories'][s]['since'])
    for s in best(P, net, todo, box, today) if c.get(net + '_best') is True else todo:
        if P.hear(): P.finish()      # his presses do not wait for the other networks
        if P.st.get('paused'): return
        if sum(r.get('day') == today for r in box.values()) >= c.get(net + '_daily', 50): return
        r = box.setdefault(s, {'state': 'new', 'tries': 0}); img = f'/img/{s}-ig.jpg'
        try:
            m = parse(open(f'{P.root}/_stories/{s}.md', encoding='utf-8').read())
            if not os.path.exists(P.root + img): picture(P.root, s, m, P.root + img); P.save(f'Publish {s}: picture for {name}')
            if not P.io.online(img): raise RuntimeError('the picture is not online yet')
            made = P.io.make(net, 'https://alem24.uz' + img, short(s, m) if net == 'threads' else caption(s, m, net))
        except Exception as x:      # nothing was posted yet: safe to try again in the next run
            r['tries'] += 1; print(f'{s}: not on {name} yet ({x})')
            if r['tries'] >= 4: r['state'] = 'failed'; P.alert(f'{s}: it could not be posted on {name} ({x}). The website and Telegram are fine.')
            P.save(f'{s}: {name} later'); continue
        r['state'] = 'sending'; r['day'] = today; P.save(f'{s}: {name} sending')
        try: r['id'] = P.io.publish(net, made); r['state'] = 'posted'
        except No as x: r['state'] = 'refused'; P.alert(f'{s}: {name} refused the post ({x})')
        except Exception as x: r['state'] = 'uncertain'; P.alert(f'{s}: no clear answer from {name} ({x}). Look there. It will not be posted again.')
        P.save(f'{s}: {name} {r["state"]}')
class Meta:
    """The real networks; run.py adds this to its Live class."""
    def online(self, img):
        for _ in range(10):
            try:
                with urllib.request.urlopen('https://alem24.uz' + img, timeout=30) as r:
                    if r.status == 200: return True
            except Exception: pass
            time.sleep(20)
        return False
    def make(self, net, url, text):
        if net == 'instagram': return self.ig_make(url, text)
        if net == 'threads':
            t = self.th_key(); n = call('me/threads', {'media_type': 'IMAGE', 'image_url': url, 'text': text, 'access_token': t}, t, TH)['id']
            for _ in range(12):
                s = call(f'{n}?fields=status', None, t, TH)['status']
                if s == 'FINISHED': return n
                if s in ('ERROR', 'EXPIRED'): raise RuntimeError('Threads could not read the picture')
                time.sleep(5)
            raise RuntimeError('Threads is slow')
        return {'url': url, 'caption': text}, call(f'{self.page}?fields=access_token')['access_token']      # the page's own key, only in memory
    def publish(self, net, made):
        if net == 'instagram': return self.ig_publish(made)
        if net == 'threads': t = self.th_key(); return call('me/threads_publish', {'creation_id': made, 'access_token': t}, t, TH)['id']
        q = call(f'{self.page}/photos', made[0], made[1]); return q.get('post_id') or q['id']
    def lock(self, text, open_=False):
        """The renewed key for Threads is kept in _state, locked with the first key, which only GitHub's secret box knows."""
        r = subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-iter', '200000', '-a', '-A', '-pass', 'env:THREADS_TOKEN'] + (['-d'] if open_ else ['-salt']), input=text.encode(), capture_output=True)
        if r.returncode: raise RuntimeError('the lock did not work')
        return r.stdout.decode()
    def th_key(self):
        k = self.state().get('threads_key'); first = os.environ['THREADS_TOKEN']
        try: return self.lock(k['data'], True) if k else first
        except RuntimeError: return first      # he put a new key into the box: the old lock does not fit any more
    def th_renew(self):
        """Every week the key gets 60 new days. Returns the days that are left, or None when there is nothing to say."""
        if not os.environ.get('THREADS_TOKEN'): return None
        st, now, k = self.state(), time.time(), self.state().get('threads_key')
        t = self.th_key(); who = call('me?fields=username', None, t, TH)['username']
        if not k: st['threads_key'] = {'data': self.lock(t), 'at': int(now), 'ends': int(now) + 60 * 86400}; print('Threads:', who)      # a key can be renewed only after a day
        elif now - k['at'] > 7 * 86400:
            try: q = call('refresh_access_token?' + urllib.parse.urlencode({'grant_type': 'th_refresh_token', 'access_token': t}), None, t, 'https://graph.threads.net/'); st['threads_key'] = {'data': self.lock(q['access_token']), 'at': int(now), 'ends': int(now) + int(q['expires_in'])}; print('Threads: key renewed')
            except (No, RuntimeError) as x: print('Threads: not renewed now', x)
        return int((st['threads_key']['ends'] - now) // 86400)
    def ig_make(self, url, text):
        self.ig_text = text
        n = call(f'{self.ig}/media', {'image_url': url, 'caption': text})['id']
        for _ in range(12):
            s = call(f'{n}?fields=status_code')['status_code']
            if s == 'FINISHED': return n
            if s in ('ERROR', 'EXPIRED'): raise RuntimeError('Instagram could not read the picture')
            time.sleep(5)
        raise RuntimeError('Instagram is slow')
    def ig_publish(self, n):
        try: return call(f'{self.ig}/media_publish', {'creation_id': n})['id']
        except No as x:      # Instagram often says this (it looks like spam) and posts it all the same (31 Dec 2026): so look at the page
            if '4/2207051' not in str(x): raise
            time.sleep(10); key = lambda t: re.sub(r'\s+', ' ', t or '').strip()[:80]
            for q in call(f'{self.ig}/media?fields=id,caption&limit=6').get('data', []):
                if key(q.get('caption')) == key(self.ig_text): return q['id']
            raise
def check(page):
    """Looks at the key without showing it: does it work, which page and account, and until when."""
    t = os.environ['META_PAGE_TOKEN']; q = call(f'{page}?fields=name,instagram_business_account{{username}}'); d = call('debug_token?input_token=' + urllib.parse.quote(t))['data']
    day = lambda k: D.datetime.fromtimestamp(d[k]).strftime('%Y-%m-%d') if d.get(k) else 'never'
    print('page:', q.get('name'), '| Instagram:', q.get('instagram_business_account', {}).get('username'), '| valid:', d.get('is_valid'), '| type:', d.get('type'), '| ends:', day('expires_at'), '| data access ends:', day('data_access_expires_at'), '| scopes:', ' '.join(d.get('scopes', [])))
    ends = [d[k] for k in ('expires_at', 'data_access_expires_at') if d.get(k)]
    return -1 if not d.get('is_valid') else int((min(ends) - time.time()) // 86400) if ends else 999
if __name__ == '__main__': check(json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/config.json'))['facebook_page'])
