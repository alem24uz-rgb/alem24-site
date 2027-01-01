"""Which story becomes the next video, and what already is one. Nothing goes to YouTube twice.
python3 choose.py pick | sending SLUG | done SLUG LINK | failed SLUG
The list lives in the branch "videos" (videos.json), so it never gets in the way of the publisher."""
import base64, datetime as D, json, os, sys, urllib.error, urllib.request
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import film
TZ = D.timezone(D.timedelta(hours=5)); FIRST = ('Qaraqalpaqstan', 'Ózbekstan')
def api(path, data=None, method=None):
    r = urllib.request.Request(f'https://api.github.com/repos/{os.environ["GITHUB_REPOSITORY"]}/{path}', json.dumps(data).encode() if data else None, {'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'Accept': 'application/vnd.github+json'}, method=method)
    try: return json.loads(urllib.request.urlopen(r, timeout=40).read())
    except urllib.error.HTTPError as x:
        if x.code == 404: return None
        raise SystemExit(f'GitHub: error {x.code}') from None
def read():
    f = api('contents/videos.json?ref=videos'); return (json.loads(base64.b64decode(f['content'])), f['sha']) if f else ({'astana-olimpiada': {'state': 'done', 'day': '2026-12-29'}}, None)      # the first video was put there by hand
def save(v, sha, say):      # GitHub refuses the change if somebody else changed the list meanwhile
    if not sha and not api('git/ref/heads/videos'): api('git/refs', {'ref': 'refs/heads/videos', 'sha': os.environ['GITHUB_SHA']}, 'POST')
    f = {'message': say, 'branch': 'videos', 'content': base64.b64encode(json.dumps(v, ensure_ascii=False, indent=1).encode()).decode()}
    if not api('contents/videos.json', f | ({'sha': sha} if sha else {}), 'PUT'): raise SystemExit('The list of videos could not be saved')
def best(stories, queue, seen, now, daily):
    """Karakalpakstan and Uzbekistan first, then the newest. Only stories of the last 24 hours that are in the channel and have a photo."""
    day = now.strftime('%Y-%m-%d')
    if sum(x.get('day') == day and x['state'] in ('sending', 'done') for k, x in seen.items() if not k.startswith('evening-')) >= daily: return None
    ok = []
    for m in stories:
        x = seen.get(m['slug'], {}); at = D.datetime.strptime(str(m['date'])[:16], '%Y-%m-%d %H:%M').replace(tzinfo=TZ)
        if queue.get(m['slug'], {}).get('state') != 'posted' or not m.get('image_url') or m.get('status') != 'approved': continue
        if x.get('state') in ('sending', 'done', 'failed') or x.get('tries', 0) >= 2 or not D.timedelta(0) <= now - at <= D.timedelta(hours=24): continue
        ok.append((m['section'] in FIRST, at, m['slug']))
    return max(ok)[2] if ok else None
if __name__ == '__main__':
    do = sys.argv[1]; slug = sys.argv[2] if len(sys.argv) > 2 else None; now = D.datetime.now(TZ); v, sha = read(); cfg = json.load(open(film.ROOT + '/_tools/config.json'))
    if do == 'pick':
        if cfg.get('live') is not True or cfg.get('youtube') is not True or json.load(open(film.ROOT + '/_state/queue.json')).get('paused'): print('Videos are switched off'); sys.exit()
        slug = best([film.load(f[:-3]) for f in os.listdir(film.ROOT + '/_stories') if f.endswith('.md')], json.load(open(film.ROOT + '/_state/queue.json'))['stories'], v, now, cfg['youtube_daily'])
        if not slug: print('No new story for a video now'); sys.exit()
        x = v.setdefault(slug, {'state': 'making', 'tries': 0}); x['tries'] += 1; save(v, sha, f'{slug}: making'); print('next video:', slug); open(os.environ['GITHUB_OUTPUT'], 'a').write(f'slug={slug}\n')
    else:
        x = v.setdefault(slug, {})
        if do == 'sending' and x.get('state') in ('sending', 'done', 'failed'): raise SystemExit('This video was already sent. It is never sent twice.')
        x.update(state=do, day=now.strftime('%Y-%m-%d')); x.update({'link': sys.argv[3]} if len(sys.argv) > 3 else {}); save(v, sha, f'{slug}: {do}'); print(slug, do)
