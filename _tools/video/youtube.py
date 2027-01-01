"""Puts a finished short video on the YouTube channel ÁLEM 24: python3 youtube.py SLUG FILE.mp4 unlisted|public
Needs YT_CLIENT_SECRET and YT_REFRESH_TOKEN. The answer of the sign-in page and the keys are never printed."""
import json, os, re, sys, urllib.error, urllib.parse, urllib.request
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import film, cyr
CLIENT = '478804495770-73i79mj4m7tp3qatmbt19388pnne3qhi.apps.googleusercontent.com'      # not a secret
VOICE = 'Voice: OmniVoice. Built with Higgs Materials licensed from Boson AI USA, Inc., Copyright Boson AI USA, Inc., All Rights Reserved and Meta Llama 3 licensed under the Meta Llama 3 Community License, Copyright Meta Platforms, Inc., All Rights Reserved.'
def ask(what, url, data=None, head={}, method=None):
    try: return urllib.request.urlopen(urllib.request.Request(url, data, head, method=method), timeout=600)
    except urllib.error.HTTPError as x:
        try: q = json.loads(x.read())['error']; why = q if isinstance(q, str) else ','.join(str(i.get('reason')) for i in q.get('errors', [])) or q.get('status')
        except Exception: why = ''
        raise SystemExit(f'YouTube, {what}: error {x.code} {re.sub("[^a-zA-Z_,]", "", str(why))[:80]}') from None
    except Exception: raise SystemExit(f'YouTube, {what}: no connection') from None
def body(slug, m):
    from story import districts, SECTIONS
    c = lambda t: cyr.cyr(str(t), cyr.names(m), m.get('cyr')); clean = lambda t: t.replace('<', '').replace('>', ''); title = clean(c(m['title']))
    tags = list(dict.fromkeys(cyr.cyr(x) for x in [SECTIONS[m['section']][2]] + districts(m) + ['qaraqalpaqsha', 'jańalıqlar']))
    photo = f'{c(m["image_caption"])}. {m["image_author"]}, {m["image_license"]}' if m.get('image_url') else ''
    text = '\n\n'.join(x for x in [c(m['summary']), f'{c("Tolıq oqıw")}: https://alem24.uz/kr/{slug}/\nTelegram: https://t.me/alem24_uz', f'{c("Derek")}: ' + ', '.join(x['name'] for x in m['sources']), photo and f'{c("Foto")}: {photo}', '' if film.own(slug) else VOICE, ' '.join('#' + x for x in tags) + ' #alem24 #Shorts'] if x)
    return fields(title, clean(text), tags, not film.own(slug))
def fields(title, text, tags, made=True):
    return {'snippet': {'title': title[:100], 'description': text, 'tags': tags + ['ÁLEM 24', 'alem24'], 'categoryId': '25'},
            'status': { 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': made, 'embeddable': True}}      # the voice is made by a computer: YouTube is told
def token():
    f = {'client_id': CLIENT, 'client_secret': os.environ['YT_CLIENT_SECRET'].strip(), 'refresh_token': os.environ['YT_REFRESH_TOKEN'].strip(), 'grant_type': 'refresh_token'}
    return json.loads(ask('sign-in', 'https://oauth2.googleapis.com/token', urllib.parse.urlencode(f).encode()).read())['access_token']
def upload(slug, file, privacy): return send(body(slug, film.load(slug)), file, privacy)
def send(what, file, privacy):
    assert privacy in ('unlisted', 'public'); what['status']['privacyStatus'] = privacy; T = {'Authorization': 'Bearer ' + token()}; data = open(file, 'rb').read()
    r = ask('start', 'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status&notifySubscribers=false', json.dumps(what).encode(), T | {'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(len(data))})
    v = json.loads(ask('upload', r.headers['Location'], data, T | {'Content-Type': 'video/mp4'}, 'PUT').read()); return v['id'], v['status']['privacyStatus']
def cover(video, file):
    """The cover of a video. YouTube takes it only from a channel with a checked phone number."""
    ask('cover', 'https://www.googleapis.com/upload/youtube/v3/thumbnails/set?uploadType=media&videoId=' + video, open(file, 'rb').read(), {'Authorization': 'Bearer ' + token(), 'Content-Type': 'image/jpeg'}, 'POST').read()
if __name__ == '__main__':
    if sys.argv[1] == 'check':
        import choose
        if choose.read()[0].get(sys.argv[2], {}).get('link'): raise SystemExit('This video is on YouTube already')
        token(); print('YouTube takes our key'); sys.exit()
    slug, f, how = sys.argv[1:]
    try: i, p = upload(slug, f, how)
    except SystemExit as x:
        if how != 'public': raise
        print(x); open('reels.txt', 'a').write(f'⚠️ YouTube: not posted ({str(x).removeprefix("YouTube, ")}). Tell Claude, please.\n'); sys.exit()      # the other places still get the video
    print(f'on YouTube, {p}: https://youtube.com/shorts/{i}')
    if os.environ.get('GITHUB_OUTPUT'): open(os.environ['GITHUB_OUTPUT'], 'a').write(f'link=https://youtube.com/shorts/{i}\nprivacy={p}\n')
