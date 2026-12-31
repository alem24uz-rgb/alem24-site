"""Shows a finished video to Alimbek, only in his private chat with the bot: python3 show.py SLUG FILE.mp4"""
import json, os, sys, time, urllib.error, urllib.request, uuid
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import film
T = os.environ['TELEGRAM_BOT_TOKEN']; cfg = json.load(open(film.ROOT + '/_tools/config.json'))
def bot(method, fields, file=None, what='video', again=False):
    """A request that broke off before all of it was sent did nothing, so it may be sent again. One without an answer may have worked: only with again (his own chat, where twice does no harm)."""
    b = uuid.uuid4().hex; body = b''.join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items())
    if file: body += f'--{b}\r\nContent-Disposition: form-data; name="{what}"; filename="{os.path.basename(file)}"\r\nContent-Type: {"image/png" if what == "photo" else "video/mp4"}\r\n\r\n'.encode() + open(file, 'rb').read() + b'\r\n'
    for turn in range(6):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(f'https://api.telegram.org/bot{T}/{method}', body + f'--{b}--\r\n'.encode(), {'Content-Type': f'multipart/form-data; boundary={b}'}), timeout=240).read())['result']
        except Exception as x:
            code = getattr(x, 'code', None); broke = isinstance(x, urllib.error.URLError) and code is None
            if turn == 5 or not (broke or again and (code is None or code >= 500)): raise SystemExit(f'Telegram {method}: {code or "no connection"}') from None      # never show the address: it holds the token
            print(f'Telegram {method}: once more'); time.sleep(3 + 4 * turn)
def owner(): return [x['user']['id'] for x in bot('getChatAdministrators', {'chat_id': cfg['channel']}) if x['status'] == 'creator'][0]
def main(slug, f):
    m = film.load(slug); who = owner()
    link, priv = os.environ.get('YT_LINK'), os.environ.get('YT_PRIVACY')
    note = f'On YouTube: {link}' + ('' if priv == 'public' else '\nOnly people with this link can see it. It is not public.') if link else 'This is only for you. It is not posted anywhere.'
    more = '\n' + open('reels.txt').read().strip() if os.path.exists('reels.txt') else ''
    if os.environ.get('FAILED'): bot('sendMessage', {'chat_id': who, 'text': f'⚠️ The video of this story did not work, and it will not be sent twice: {m["title"]}\nTell Claude, please. The website and the channel are fine.'})
    elif os.environ.get('YT_PRIVACY') == 'public': bot('sendMessage', {'chat_id': who, 'text': f'🎬 New video: {m["title"]}\nYouTube: {link}{more}'}); print('link sent to the approver')
    elif more: bot('sendMessage', {'chat_id': who, 'text': f'🎬 New video: {m["title"]}{more}'}); print('result sent')
    else: bot('sendVideo', {'chat_id': who, 'width': 1080, 'height': 1920, 'supports_streaming': 'true', 'caption': f'🎬 Short video: {m["title"]}\n\n{note}'}, f); print('sent to the approver')
if __name__ == '__main__': main(*sys.argv[1:])
