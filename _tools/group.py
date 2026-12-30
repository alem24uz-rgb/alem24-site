"""Posts one channel story every half hour, day and night (his wish, 30 Dec 2026), in Janibek's group, from Alimbek's own account (his decision, 29 Dec 2026).
python3 group.py post | login | check
It does only this: one copy of a channel post to one group, with the line JOIN at its end. It reads only that one post of our own channel. Keys: TG_API_ID, TG_API_HASH, TG_SESSION (GitHub secrets that he pasted himself; never print them).
"stop Janibek": "group": false in config.json. The list of what was sent lives in the branch "videos" (group.json)."""
import asyncio, base64, datetime as D, io, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [HERE, HERE + '/video']
import choose
GROUP, GROUP_ID, FIRST_NEW, FILE = 'Nukus_kvartira_uy_jay_chat', 3893433195, 42, 'contents/group.json'      # messages 1-41 of the channel were posted or scheduled there by hand
WAITING = ('qirgiz-elektr', 'qitay-bajlari', 'fico-moskva', 'kuba-keneste')      # were scheduled by hand for the evening of 29 Dec and taken back: the program posts them
TOP = ('bajixana-tolemi', 'askeriy-pensiya', 'sirt-el-oqiw', 'taksi-qqs', 'dollar-kursi', 'qazaqstan-qazeta', 'beruniy-suw')      # these go first, in this order (30 Dec 2026)
USEFUL = choose.FIRST + ('Paydalı',)      # local news and news about people's money and papers; anything else only fills an empty hour
JOIN = '👉 Күн сайын районыңыздың жаңалықлары, өз тилиңизде. Қосылың: @alem24_uz'
now = lambda: D.datetime.now(choose.TZ)
def read(): f = choose.api(FILE + '?ref=videos'); return (json.loads(base64.b64decode(f['content'])), f['sha']) if f else ({'sent': {}}, None)
def save(v, sha, say):
    if not choose.api(FILE, {'message': say, 'branch': 'videos', 'content': base64.b64encode(json.dumps(v, ensure_ascii=False, indent=1).encode()).decode()} | ({'sha': sha} if sha else {}), 'PUT'): raise SystemExit('The list could not be saved')
def pick(stories, queue, sent, t, last=0):
    """The next story: TOP, then useful news, the newest first; other news only if nothing went out for an hour. Only of the last 24 hours, never twice."""
    ok = []
    for m in stories:
        q = queue.get(m['slug'], {}); at = D.datetime.strptime(str(m['date'])[:16], '%Y-%m-%d %H:%M').replace(tzinfo=choose.TZ)
        if q.get('state') == 'posted' and m.get('status') == 'approved' and ((q.get('message') or 0) >= FIRST_NEW or m['slug'] in WAITING) and m['slug'] not in sent and D.timedelta(0) <= t - at <= D.timedelta(hours=24): 
            if m['slug'] in TOP: ok.append((2, -TOP.index(m['slug']), m['slug']))
            elif m['section'] in USEFUL: ok.append((1, at, m['slug']))
            elif t.timestamp() - last >= 55 * 60: ok.append((0, at, m['slug']))
    return max(ok)[2] if ok else None
def allowed(cfg, v, t):
    if cfg.get('live') is not True or cfg.get('group') is not True: return 'it is switched off'
    if v.get('stopped'): return 'it stopped itself: ' + v['stopped']
    if t.strftime('%Y-%m-%d') < cfg.get('group_from', ''): return 'it starts later'
    if t.strftime('%Y-%m-%d') > cfg.get('group_until', ''): return 'the paid time is over'
    if time.time() - v.get('last', 0) < 25 * 60: return 'less than half an hour since the last one'
def client(session='', listen=False):
    from telethon import TelegramClient
    from telethon.sessions import StringSession
    return TelegramClient(StringSession(session), int(os.environ['TG_API_ID'].strip()), os.environ['TG_API_HASH'].strip(), device_model='ALEM 24 poster', system_version='GitHub', app_version='1.0', receive_updates=listen, flood_sleep_threshold=0, connection_retries=3)
def ending(text, marks):
    """The post's own last line, @alem24_uz, becomes the line JOIN. Marks (bold, links) that stood on it go too."""
    text = text.rstrip().removesuffix('@alem24_uz').rstrip(); n = len(text.encode('utf-16-le')) // 2
    return text + '\n\n' + JOIN, [m for m in marks or [] if m.offset + m.length <= n]
async def send(message=None):
    """One post. Without a message it only looks if the login works and if he may write there."""
    c = client(os.environ['TG_SESSION'].strip()); await c.connect()
    try:
        if not await c.is_user_authorized(): raise PermissionError('the login is over')
        g = await c.get_entity(GROUP)
        if g.id != GROUP_ID: raise PermissionError('the name of the group belongs to another group now')
        if message is None: p = await c.get_permissions(g, 'me'); return 'the login works, he is ' + ('banned there' if p.is_banned else 'in the group') + (', and members may write' if not (g.default_banned_rights and g.default_banned_rights.send_messages) else ', but members may not write')
        from telethon.tl.types import MessageMediaPhoto, MessageMediaDocument
        m = await c.get_messages('@alem24_uz', ids=message)
        if not m or not m.message: raise LookupError('the post is not in the channel')
        text, marks = ending(m.message, m.entities)
        if isinstance(m.media, (MessageMediaPhoto, MessageMediaDocument)): r = await c.send_file(g, m.media, caption=text, formatting_entities=marks)
        else: r = await c.send_message(g, text, formatting_entities=marks, link_preview=False)
        return r.id
    finally: await c.disconnect()
def post():
    import film; from show import bot, owner
    cfg = json.load(open(HERE + '/config.json')); v, sha = read(); t = now(); no = allowed(cfg, v, t)
    if no: print('Nothing is posted:', no); return
    q = json.load(open(ROOT + '/_state/queue.json'))['stories']; s = pick([film.load(f[:-3]) for f in os.listdir(ROOT + '/_stories') if f.endswith('.md')], q, v['sent'], t, v.get('last', 0))
    if not s: print('No new story'); return
    v['sent'][s] = {'state': 'sending', 'at': t.strftime('%Y-%m-%d %H:%M')}; v['last'] = int(time.time()); save(v, sha, f'{s}: sending')      # saved BEFORE it is sent
    try: i = asyncio.run(send(q[s]['message'])); bad = None
    except Exception as x: bad = f'{type(x).__name__}'; print('not sent:', bad)      # one trouble and it stops by itself: it never pushes against Telegram's limits
    v, sha = read(); v['sent'][s].update(state='uncertain' if bad else 'done', **({} if bad else {'message': i}))
    if bad: v['stopped'] = bad
    save(v, sha, f'{s}: ' + ('stopped' if bad else 'done')); print(s, 'done' if not bad else 'stopped')
    if bad: bot('sendMessage', {'chat_id': owner(), 'text': f"⚠️ Posting in Janibek's group stopped itself ({bad}). Nothing more is sent there. Tell Claude, please."})
async def login():
    """He scans a code with his phone. The key goes only to him, in the bot, and the message is deleted after ten minutes."""
    import segno; from show import bot, owner
    from telethon.errors import SessionPasswordNeededError
    me = owner(); c = client(listen=True); await c.connect(); q = await c.qr_login(); m = None; ok = False; png = '/tmp/code.png'
    say = '📱 On your phone open Telegram: Settings, Devices, Link Desktop Device. Then scan this code from the screen of your Mac.\\nA new code comes every 25 seconds, for 8 minutes. Never show it to anybody.'.replace('\\n', '\n')
    try:
        for _ in range(19):
            segno.make(q.url, error='m').save(png, scale=12, border=4)
            if m: bot('deleteMessage', {'chat_id': me, 'message_id': m})
            m = bot('sendPhoto', {'chat_id': me, 'caption': say, 'disable_notification': 'true'}, png, 'photo')['message_id']
            try: await q.wait(25); ok = True; break
            except asyncio.TimeoutError: await q.recreate()
            except SessionPasswordNeededError:
                if not os.environ.get('TG_PASSWORD'): bot('sendMessage', {'chat_id': me, 'text': '🔒 Your account has a second password. Tell Claude: "second password".'}); return
                try: await c.sign_in(password=os.environ['TG_PASSWORD'].strip('\r\n'))
                except Exception as x: bot('sendMessage', {'chat_id': me, 'text': '⚠️ Telegram did not take the second password (' + type(x).__name__ + '). Tell Claude, please.'}); return
                ok = True; break
        if m: bot('deleteMessage', {'chat_id': me, 'message_id': m}); m = None
        if not ok: bot('sendMessage', {'chat_id': me, 'text': '⌛ The time is over, nobody scanned the code. Tell Claude to start it again.'}); return
        if (await c.get_me()).id != me: await c.log_out(); bot('sendMessage', {'chat_id': me, 'text': '⚠️ That was another account, so I logged out again.'}); return
        k = bot('sendMessage', {'chat_id': me, 'parse_mode': 'HTML', 'text': '✅ You are in. Tap the key below to copy it, and paste it in the GitHub box TG_SESSION. Give it to nobody: it opens your whole account. This message is deleted in 10 minutes.\n\n<code>' + c.session.save() + '</code>'})['message_id']; print('logged in')
    finally: await c.disconnect()
    time.sleep(600); bot('deleteMessage', {'chat_id': me, 'message_id': k}); print('the key message was deleted')
if __name__ == '__main__': {'post': post, 'check': lambda: print('Check:', asyncio.run(send())), 'login': lambda: asyncio.run(login())}[sys.argv[1]]()
