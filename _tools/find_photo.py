"""Finds free photos on Wikimedia Commons for a story. For the writers:
    python3 _tools/find_photo.py "Astana Kazakhstan skyline" "Astana"
Give 1 to 4 searches in English, the best one first: the event, then the person, place or thing, then "map of COUNTRY".
It shows only pictures that the photo robot accepts: free licence, at least 800 x 500, wider than tall, no drawings in SVG.
Under each one stand the lines for the story. Small copies are saved in /tmp/photos: LOOK at the picture before you use it. Maps: never an old map, never one with disputed or invented borders (for example "Greater ...")."""
import html, json, os, re, sys, time, urllib.error, urllib.parse as U, urllib.request
UA = {'User-Agent': 'ALEM24-photo/1.0 (https://alem24.uz; alem24.uz@gmail.com)'}
FREE = re.compile(r'^(CC0( 1\.0)?|CC BY(-SA)? [1-4]\.0|Public domain)$', re.I)
clean = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', str(s or '')))).strip()
def get(u, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30) as r: return r.read()
        except urllib.error.HTTPError as x:
            if x.code not in (429, 503) or i == tries - 1: raise
            time.sleep(min(20, int(x.headers.get('Retry-After') or 5)))
def usable(p):
    """The page of one file -> what the story needs, or None."""
    i = (p.get('imageinfo') or [{}])[0]; x = lambda k: clean(i.get('extmetadata', {}).get(k, {}).get('value'))
    lic, who = x('LicenseShortName'), x('Artist')
    if not FREE.match(lic) or not who or re.match(r'(n/?a|unknown.*|anonymous.*|see .*)$', who, re.I) or len(who) > 80 or i.get('width', 0) < 800 or i.get('height', 0) < 500 or i['width'] <= i['height']: return None
    if not re.fullmatch(r'image/(jpeg|png|tiff|webp)', i.get('mime', '')) or re.search(r'AI-generated|midjourney|stable diffusion|dall-e', x('Categories') + x('ImageDescription') + p['title'], re.I): return None
    name = p['title'].split(':', 1)[1].replace(' ', '_'); q = U.quote(name, safe="()',!*-._~")
    return {'title': p['title'], 'shows': x('ImageDescription')[:220], 'date': x('DateTimeOriginal')[:40] or 'date unknown', 'size': f'{i["width"]}x{i["height"]}', 'thumb': i.get('thumburl') or i['url'],
            'image_url': f'https://commons.wikimedia.org/wiki/Special:FilePath/{q}?width=960', 'image_author': who, 'image_license': lic, 'image_license_link': f'https://commons.wikimedia.org/wiki/File:{q}'}
OUR = 'https://alem24-xabar.alem24-uz.workers.dev/photos?q='      # our own server asks Commons and remembers the answers; Commons limits shared addresses
def ask(q, get=get):
    for i in range(3):
        try: j = json.loads(get(OUR + U.quote(q), 1)); return j['query']['pages']
        except Exception as x: why = x; time.sleep(4 * (i + 1))
    a = {'action': 'query', 'format': 'json', 'formatversion': 2, 'generator': 'search', 'gsrnamespace': 6, 'gsrlimit': 40, 'gsrsearch': q + ' filetype:bitmap filew:>799 fileh:>499', 'prop': 'imageinfo', 'iiprop': 'url|size|mime|extmetadata', 'iiurlwidth': 500}
    j = json.loads(get('https://commons.wikimedia.org/w/api.php?' + U.urlencode(a)))
    if 'error' in j: raise RuntimeError(j['error'].get('code'))
    return j.get('query', {}).get('pages', [])
def find(q, get=get, n=6):
    pages = ask(q, get)
    return [u for u in map(usable, sorted(pages, key=lambda p: p.get('index', 99))) if u][:n]
if __name__ == '__main__':
    seen, k = set(), 0; os.makedirs('/tmp/photos', exist_ok=True)
    for q in sys.argv[1:5]:
        try: found = [u for u in find(q) if u['title'] not in seen]
        except Exception as x: print(f'"{q}": the search did not work ({type(x).__name__} {getattr(x, "code", "")})'); continue
        print(f'"{q}": {len(found)} pictures')
        for u in found:
            seen.add(u['title']); k += 1; f = f'/tmp/photos/{k}.jpg'
            try: open(f, 'wb').write(get(u['thumb'], 1))
            except Exception: f = 'no small copy'
            print(f'\n[{k}] {u["shows"] or u["title"]}\n    {u["date"]}, {u["size"]}, {f}'); [print(f'{a}: {json.dumps(u[a], ensure_ascii=False)}') for a in ('image_url', 'image_author', 'image_license', 'image_license_link')]
        print()
    if not k: print('Nothing found. Try simpler words, or "map of COUNTRY".')
