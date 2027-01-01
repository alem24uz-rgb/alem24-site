"""Advertisements, all from the private chat with the bot (Alimbek, 1 Jan 2027).
He sends a picture with the words, the link and the days under it; the bot shows how it will look; he chooses website, channel or both. On the website the banner stands until its day (b.json, shown by site.js);
in the channel the post is pinned until the same day. Every ad says «Реклама». He can add or take days and stop it. At the end he gets the numbers for the advertiser.
State, in _state/queue.json (public): ads {number: {state, place, at, until, message, from, name}}, ad_n, ad_wait. Before his press nothing of the ad is saved: it stands only in the bot's message to him."""
import datetime as D, html, io as IO, json, os, re
e = lambda t: html.escape(str(t), quote=False)
ADS = '📢 Ads'; HEAD, MORE = '📢 Реклама', '👉 Толығырақ'; PLACE = {'b': 'website and channel', 'w': 'website', 'c': 'channel'}
LINK = re.compile(r'https?://[^\s<>"]+|(?<![\w/.@])(?:www\.|t\.me/|instagram\.com/)[^\s<>"]+|(?<![\w/.@])@[A-Za-z]\w{3,31}\b')
at = D.datetime.fromisoformat
def live(pub): return {n: a for n, a in pub.st.get('ads', {}).items() if a['state'] == 'live'}
def banners(pub):
    try: return json.load(open(pub.root + '/b.json', encoding='utf-8'))
    except (OSError, ValueError): return []
def put(pub, B): json.dump(B, open(pub.root + '/b.json', 'w', encoding='utf-8'), ensure_ascii=False)
def numbers(pub, n, a):
    """(views in Telegram, shown on the website, pressed on the website); None = not known now."""
    V = S = C = None
    if a.get('message'):
        try: t = pub.io.download(f'https://t.me/s/{pub.cfg["channel"][1:]}/{a["message"]}').decode('utf-8', 'replace'); x = re.search(r'data-post="[^"/]+/%d"(.*?)message_views">([\d.]+)([KM]?)<' % a['message'], t, re.S); V = round(float(x[2]) * {'': 1, 'K': 1000, 'M': 1000000}[x[3]]) if x and 'data-post="' not in x[1] else None
        except Exception as x: print('Ad views:', type(x).__name__)
    if a['place'] != 'c':
        try: k = json.loads(pub.io.download('https://alem24-xabar.alem24-uz.workers.dev/b.json')).get(n, {}); S, C = int(k.get('s', 0)), int(k.get('c', 0))
        except Exception as x: print('Ad numbers:', type(x).__name__)
    return V, S, C
def line(pub, n, a):
    V, S, C = numbers(pub, n, a); left = at(a['until']) - pub.io.now(); q = lambda x: 'no number now' if x is None else x
    return f'<b>Ad {n}: {e(a["name"])}</b>\n{PLACE[a["place"]]}, until {at(a["until"]):%d.%m, %H:%M} ({max(left.days, 0)} days and {left.seconds // 3600} hours left)' + (f'\nTelegram views: {q(V)}' if a.get('message') else '') + (f'\nWebsite: shown {q(S)}, pressed {q(C)}' if a['place'] != 'c' else '')
def row(n): return [('➖ 1 day', f'a:{n}:m1'), ('➕ 1 day', f'a:{n}:p1'), ('➕ 7 days', f'a:{n}:p7'), ('⏹ Stop', f'a:{n}:stop')]
def menu(pub, keys):
    L = live(pub); pub.st['ad_wait'] = pub.io.now().isoformat(timespec='minutes'); pub.save('The list of ads')
    for n, a in L.items(): pub.io.menu(line(pub, n, a), rows=[row(n)])
    pub.io.menu(('There are no ads now.' if not L else f'Ads now: {len(L)}') + '\n\n➕ <b>A new ad:</b> send me the picture. Under the picture write the days, the link and the words, for example:\n\n<i>7 https://t.me/dukan\nҚысқы кийимлер 30% арзан</i>\n\nYou will see it first. Nothing goes out before you press a button.', keys=keys)
def photo(pub, m):
    """A picture from him. True if it was an ad."""
    c = (m.get('caption') or '').strip(); k = re.match(r'(?i)(?:ads?|reklama|реклама)(?!\w)[: ]*', c); on = pub.st.get('ad_wait')
    if not m.get('photo') or not k and not (on and pub.io.now() - at(on) < D.timedelta(hours=1)): return False
    c = c[k.end():] if k else c; d = re.match(r'(\d{1,3})(?!\w|%|[.,]\d)(?:\s*(?:days?|kún|күн)(?!\w))?\s*', c); days = int(d[1]) if d else 7; c = c[d.end():] if d else c
    u = LINK.search(c); link = u[0].rstrip('.,;!)') if u else ''; text = re.sub(r'[ \t]{2,}', ' ', c[:u.start()] + c[u.start() + len(link):] if u else c).strip(); link = 'https://t.me/' + link[1:] if link.startswith('@') else 'https://' + link if link and not link.startswith('http') else link
    if not 1 <= days <= 90: pub.io.menu('⚠️ The days must be from 1 to 90. Please send the picture again.'); return True
    if not text or len(text) > 700: pub.io.menu('⚠️ Please send the picture again with the words of the ad under it (up to 700 letters).' if not text else f'⚠️ The words are too long: {len(text)} letters. Up to 700, please.'); return True
    w = f'{days} day' + 's' * (days > 1)
    pub.io.ad(m['photo'][-1]['file_id'], post(text, link), [[(f'🌐📣 Website and channel, {w}', f'a:new:b{days}')], [(f'🌐 Website only, {w}', f'a:new:w{days}')], [(f'📣 Channel only, {w}', f'a:new:c{days}')], [('❌ Cancel', 'a:new:no')]])
    if not link: pub.io.menu('ℹ️ This ad has no link, so nobody can press it. If you want one, send the picture again with a link.')
    return True
def post(text, link): return f'<b>{HEAD}</b>\n\n{e(text)}' + (f'\n\n<b><a href="{html.escape(link)}">{MORE}</a></b>' if link else '')
def read(msg):
    """The ad as it stands in the bot's message that he approved: (picture, words, link)."""
    c = msg.get('caption') or ''; link = next((x['url'] for x in msg.get('caption_entities') or [] if x.get('type') == 'text_link'), '')
    if not c.startswith(HEAD) or not msg.get('photo'): return None
    return msg['photo'][-1]['file_id'], c[len(HEAD):].removesuffix(MORE if link else '').strip(), link
def press(pub, n, what, msg):
    from publish import Refused
    now = pub.io.now(); A = pub.st.setdefault('ads', {})
    if n == 'new':
        if what == 'no': return 'OK, this ad is not published.'
        k = re.fullmatch(r'([bwc])(\d{1,2})', what); x = read(msg or {})
        if not k or not x or not 1 <= int(k[2]) <= 90: return 'This button is old. Please send the picture again.'
        if any(a.get('from') == msg.get('message_id') for a in A.values()): return 'This ad is published already.'
        from PIL import Image
        try: im = Image.open(IO.BytesIO(pub.io.file(x[0]))).convert('RGB')
        except Exception as y: print('Ad picture:', type(y).__name__); return '⚠️ The picture could not be loaded. Nothing was published. Please send it again.'
        n = str(pub.st.get('ad_n', 0) + 1); pub.st['ad_n'] = int(n); img = f'{pub.root}/img/b-{n}.jpg'; os.makedirs(pub.root + '/img', exist_ok=True); im.thumbnail((1200, 1200)); im.save(img, quality=84, optimize=True)
        a = A[n] = {'state': 'live', 'place': k[1], 'at': now.isoformat(timespec='minutes'), 'until': (now + D.timedelta(days=int(k[2]))).isoformat(timespec='minutes'), 'from': msg.get('message_id'), 'name': x[1].split('\n')[0][:60]}; pub.st.pop('ad_wait', None); bad = ''
        if k[1] != 'c': put(pub, banners(pub) + [{'id': int(n), 'img': f'/img/b-{n}.jpg', 'w': im.width, 'h': im.height, 'link': x[2], 'text': x[1][:160] + ('…' if len(x[1]) > 160 else ''), 'until': a['until']}])
        if k[1] != 'w':
            a['sending'] = True; pub.save(f'Ad {n}: sending')
            try: a['message'] = pub.io.send(img, post(*x[1:]), silent=True); a.pop('sending')
            except Refused as y: a.pop('sending'); bad = f'\n⚠️ Telegram refused the post ({y}), so it is not in the channel.'
            except Exception as y: a.pop('sending'); bad = f'\n⚠️ Telegram gave no clear answer ({type(y).__name__}). Please look at the channel. I will not post it again.'
            if a.get('message') and not pub.io.pin(a['message']): bad = '\n⚠️ It is in the channel, but I could not pin it. Please pin it yourself.'
            if bad and not a.get('message') and k[1] == 'c': a['state'] = 'failed'
        pub.save(f'Publish ad {n}')
        if a['state'] == 'failed': return f'Ad {n} did not go out.{bad}'
        return f'✅ Ad {n} is out until {at(a["until"]):%d.%m, %H:%M}.' + (f'\n📣 https://t.me/{pub.cfg["channel"][1:]}/{a["message"]}' if a.get('message') else '') + ('\n🌐 The website shows it in about two minutes.' if k[1] != 'c' else '') + bad + f'\nTo change the days or stop it, press «{ADS}».'
    a = A.get(n)
    if not a or a['state'] != 'live': return 'This ad is over already.'
    if what == 'stop': finish(pub, n, a); return f'⏹ Ad {n} is stopped. The website needs about two minutes.'
    k = re.fullmatch(r'([mp])([17])', what)
    if not k: return 'This button is old.'
    new = at(a['until']) + D.timedelta(days=int(k[2]) * (1 if k[1] == 'p' else -1))
    if new <= now: pub.io.menu(f'Less than one day is left for ad {n}. To end it now, press Stop.', rows=[row(n)]); return None
    if new > now + D.timedelta(days=180): return 'An ad can stay up to 180 days.'
    a['until'] = new.isoformat(timespec='minutes'); B = banners(pub)
    for b in B: b['until'] = a['until'] if b['id'] == int(n) else b['until']
    if B: put(pub, B)
    pub.save(f'Publish ad {n} with new days'); pub.io.menu(line(pub, n, a), rows=[row(n)]); return None
def finish(pub, n, a):
    V, S, C = numbers(pub, n, a); a['state'] = 'done'; a['end'] = pub.io.now().isoformat(timespec='minutes'); B = banners(pub)
    if any(b['id'] == int(n) for b in B): put(pub, [b for b in B if b['id'] != int(n)])
    if os.path.exists(f'{pub.root}/img/b-{n}.jpg'): os.remove(f'{pub.root}/img/b-{n}.jpg')
    pub.save(f'Publish without ad {n}')
    if a.get('message'): pub.io.unpin(a['message'])
    pub.io.menu(f'📢 <b>Ad {n} is over.</b>' + (' It left the website.' if a['place'] != 'c' else '') + (' The post in the channel is not pinned any more, but it stays there.' if a.get('message') else '') + '\nYou can send the next message to the advertiser:')
    num = lambda x: f'{x:,}'.replace(',', ' ')
    pub.io.menu(f'📊 <b>ÁLEM 24: реклама есабы</b>\n\n{e(a["name"])}\nМүддети: {at(a["at"]):%d.%m.%Y} – {at(a["end"]):%d.%m.%Y}' + (f'\nТелеграмда көрилген: {num(V)}' if V is not None else '') + (f'\nСайтта көрсетилген: {num(S)}\nСайтта басылған: {num(C)}' if S is not None else ''))
def step(pub):
    for n, a in list(live(pub).items()):
        if a.pop('sending', None): pub.alert(f'ad {n}: a run ended while posting it. Look at the channel. It will not be posted again.'); pub.save(f'Ad {n} needs a look')
        if pub.io.now() >= at(a['until']): finish(pub, n, a)
