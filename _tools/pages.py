"""Builds every page of alem24.uz from _stories/*.md. Colours and layout are in style.css."""
import datetime as D, html, json, os, glob, re, urllib.parse as U
import cyr
import roundup      # ROUNDUP
import weather, tipform, money, prayer, days, phones, jobs, advert, rank, stats
from story import districts, parse, tag_slug, topics, SECTIONS, DISTRICTS, TOPICS, TUBE
SITE = 'https://alem24.uz'; e = html.escape
MO = 'yanvar fevral mart aprel may iyun iyul avgust sentyabr oktyabr noyabr dekabr'.split()
TG = 'https://t.me/alem24_uz'
url = lambda x: f'/{x["slug"]}/'
iso = lambda x: x['date'].replace(' ', 'T') + '+05:00'
def when(x): y, m, d = x['date'][:10].split('-'); return f'{int(d)}-{MO[int(m)-1]} {y}-jıl, {x["date"][11:]}'
# Alimbek, 29 Dec 2026: today = the time, yesterday = keshe + time, older = the date. site.js does it, because pages are made only now and then; without it the full date stays.
def tm(x): y, m, d = x['date'][:10].split('-'); return f'<time class="ago" datetime="{iso(x)}">{int(d)}-{MO[int(m)-1]}, {x["date"][11:]}</time>'
def h(x, t='h3'): return f'<{t}><a href="{url(x)}">{e(x["title"])}</a></{t}>'
def p(x): return f'<p>{e(x["summary"])}</p>'
def ph(x, eager=False, lic=False):
    if not x.get('photo'):      # no story without a picture: the blue ÁLEM 24 picture with the headline (Alimbek, 29 Dec 2026)
        return f'<figure class="ph"><img src="{x["card"]}" alt="" width="960" height="640" {"fetchpriority=high" if eager else "loading=lazy"}></figure>' if x.get('drawn') else ''
    who = f'{e(x["image_author"])} / '
    cap = f'{e(x["image_caption"])}. Foto: {who}<a href="{e(x["image_license_link"])}">{e(x["image_license"])}</a>' if lic and x.get("image_license_link") else f'{e(x["image_caption"])}. Foto: {who}{e(x["image_license"])}' if lic else f'<span class="cp">{e(x["image_caption"])}. </span>Foto: {who}{e(x["image_license"])}'
    return (f'<figure class="ph"><img src="{e(x["photo"])}" alt="{e(x["image_caption"])}" width="960" height="640" style="object-position:{e(x.get("image_position") or "50%")}" '
            f'{"fetchpriority=high" if eager else "loading=lazy"}><figcaption>{cap}</figcaption></figure>')
def clip(root, x):      # a story with its own video (img/SLUG.mp4): the page shows the video instead of the picture
    f = f'/img/{x["slug"]}.mp4'
    return f'<figure class="ph"><video src="{f}#t=1" controls playsinline preload="metadata" width="1080" height="1920" style="display:block;width:min(100%,400px);height:auto;aspect-ratio:9/16;margin:0 auto;background:#0b2f66"></video></figure>' if os.path.exists(root + f) else ''
def tube(root, x):      # a YouTube video of the maker himself on the page of a story (Alimbek, 1 Jan 2027). embeds.json: slug, the video's id, whose channel it is
    k = TUBE.fullmatch(str(x.get('video') or ''))
    try: v = {'id': k[1], 'by': x.get('video_by') or 'YouTube'} if k else json.load(open(root + '/_tools/embeds.json', encoding='utf-8')).get(x['slug'])
    except (OSError, ValueError): return ''
    if not v or not re.fullmatch(r'[\w-]{11}', v['id']): return ''
    return f'<figure class="ph"><iframe src="https://www.youtube-nocookie.com/embed/{v["id"]}" title="Video: {e(v["by"])}" loading="lazy" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" style="display:block;width:100%;aspect-ratio:16/9;border:0;background:#0b2f66"></iframe><figcaption>Video: {"" if v["by"] == "YouTube" else f"<bdi>{e(v['by'])}</bdi> / "}YouTube</figcaption></figure>'
def card(x, summ=False, t='h3'):
    return f'<article class="st{"" if x.get("photo") or x.get("drawn") else " nop"}">{ph(x)}<div>{h(x, t)}{p(x) if summ or not x.get("photo") else ""}{tm(x)}</div></article>'
BOT = 'https://t.me/alem24_xabar_bot'      # the bot for readers' news
TIP = f'<aside class="tgb tip"><p>Jańalıǵıńız bar ma? Bizge jazıń</p><a href="/janaliq-jiberiw/">Jańalıq jiberiw</a></aside>'
JOIN = TIP + f'<p class="join">Jańalıqlardı Telegramda da oqıń: <a href="{TG}">t.me/alem24_uz</a></p>'
TGBOX = f'<aside class="tgb"><p>Jańalıqlardı Telegramda da oqıń</p><a href="{TG}">Kanalǵa qosılıw</a></aside>'
# The visitor counter of liveinternet.ru (Alimbek registered the site there on 28 Dec 2026). The code is theirs: do not change it.
# topsayt.uz took the site on 29 Dec 2026. Its badge is made smaller here (Alimbek asked for it), but it must stay visible.
COUNTER = '''<style>.cnt{display:flex;align-items:center;gap:12px}.cnt img{display:block}.ts,.ts a{display:block;line-height:0}.ts img,.ts svg{width:56px!important;height:21px!important}</style><div class="cnt"><!--LiveInternet counter--><a href="https://www.liveinternet.ru/click" target="_blank"><img id="licnt9AE4" width="31" height="31" style="border:0" title="LiveInternet" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAEALAAAAAABAAEAAAIBTAA7" alt=""/></a><script>(function(d,s){d.getElementById("licnt9AE4").src="https://counter.yadro.ru/hit?t44.6;r"+escape(d.referrer)+((typeof(s)=="undefined")?"":";s"+s.width+"*"+s.height+"*"+(s.colorDepth?s.colorDepth:s.pixelDepth))+";u"+escape(d.URL)+";h"+escape(d.title.substring(0,150))+";"+Math.random()})(document,screen)</script><!--/LiveInternet--><span class="ts"><!-- TopSayt.uz hisoblagich --><script src="https://topsayt.uz/counter/171.js" async></script></span></div>'''
# Our pages on social media (Alimbek, 30 Dec 2026). The logos are from simple-icons.
SOCIAL = '''<style>footer .soc{display:flex;flex-wrap:wrap;gap:12px;margin:0 0 24px}footer .soc a{display:grid;place-items:center;width:44px;height:44px;border-radius:50%;background:#fff;color:#0b2f6b;transition:background .15s}footer .soc a:hover{background:#ffb067}.soc svg{width:22px;height:22px;fill:currentColor}footer .fjoin{font:700 17px/1.3 "Libre Franklin",Arial,sans-serif;margin:0 0 12px}</style><p class="fjoin">Bizge qosılıń</p><p class="soc"><a href="https://t.me/alem24_uz" aria-label="Telegram" title="Telegram"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z"/></svg></a><a href="https://www.instagram.com/alem24_uz/" aria-label="Instagram" title="Instagram"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7.0301.084c-1.2768.0602-2.1487.264-2.911.5634-.7888.3075-1.4575.72-2.1228 1.3877-.6652.6677-1.075 1.3368-1.3802 2.127-.2954.7638-.4956 1.6365-.552 2.914-.0564 1.2775-.0689 1.6882-.0626 4.947.0062 3.2586.0206 3.6671.0825 4.9473.061 1.2765.264 2.1482.5635 2.9107.308.7889.72 1.4573 1.388 2.1228.6679.6655 1.3365 1.0743 2.1285 1.38.7632.295 1.6361.4961 2.9134.552 1.2773.056 1.6884.069 4.9462.0627 3.2578-.0062 3.668-.0207 4.9478-.0814 1.28-.0607 2.147-.2652 2.9098-.5633.7889-.3086 1.4578-.72 2.1228-1.3881.665-.6682 1.0745-1.3378 1.3795-2.1284.2957-.7632.4966-1.636.552-2.9124.056-1.2809.0692-1.6898.063-4.948-.0063-3.2583-.021-3.6668-.0817-4.9465-.0607-1.2797-.264-2.1487-.5633-2.9117-.3084-.7889-.72-1.4568-1.3876-2.1228C21.2982 1.33 20.628.9208 19.8378.6165 19.074.321 18.2017.1197 16.9244.0645 15.6471.0093 15.236-.005 11.977.0014 8.718.0076 8.31.0215 7.0301.0839m.1402 21.6932c-1.17-.0509-1.8053-.2453-2.2287-.408-.5606-.216-.96-.4771-1.3819-.895-.422-.4178-.6811-.8186-.9-1.378-.1644-.4234-.3624-1.058-.4171-2.228-.0595-1.2645-.072-1.6442-.079-4.848-.007-3.2037.0053-3.583.0607-4.848.05-1.169.2456-1.805.408-2.2282.216-.5613.4762-.96.895-1.3816.4188-.4217.8184-.6814 1.3783-.9003.423-.1651 1.0575-.3614 2.227-.4171 1.2655-.06 1.6447-.072 4.848-.079 3.2033-.007 3.5835.005 4.8495.0608 1.169.0508 1.8053.2445 2.228.408.5608.216.96.4754 1.3816.895.4217.4194.6816.8176.9005 1.3787.1653.4217.3617 1.056.4169 2.2263.0602 1.2655.0739 1.645.0796 4.848.0058 3.203-.0055 3.5834-.061 4.848-.051 1.17-.245 1.8055-.408 2.2294-.216.5604-.4763.96-.8954 1.3814-.419.4215-.8181.6811-1.3783.9-.4224.1649-1.0577.3617-2.2262.4174-1.2656.0595-1.6448.072-4.8493.079-3.2045.007-3.5825-.006-4.848-.0608M16.953 5.5864A1.44 1.44 0 1 0 18.39 4.144a1.44 1.44 0 0 0-1.437 1.4424M5.8385 12.012c.0067 3.4032 2.7706 6.1557 6.173 6.1493 3.4026-.0065 6.157-2.7701 6.1506-6.1733-.0065-3.4032-2.771-6.1565-6.174-6.1498-3.403.0067-6.156 2.771-6.1496 6.1738M8 12.0077a4 4 0 1 1 4.008 3.9921A3.9996 3.9996 0 0 1 8 12.0077"/></svg></a><a href="https://www.facebook.com/profile.php?id=61597950761338" aria-label="Facebook" title="Facebook"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9.101 23.691v-7.98H6.627v-3.667h2.474v-1.58c0-4.085 1.848-5.978 5.858-5.978.401 0 .955.042 1.468.103a8.68 8.68 0 0 1 1.141.195v3.325a8.623 8.623 0 0 0-.653-.036 26.805 26.805 0 0 0-.733-.009c-.707 0-1.259.096-1.675.309a1.686 1.686 0 0 0-.679.622c-.258.42-.374.995-.374 1.752v1.297h3.919l-.386 2.103-.287 1.564h-3.246v8.245C19.396 23.238 24 18.179 24 12.044c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.628 3.874 10.35 9.101 11.647Z"/></svg></a><a href="https://www.threads.com/@alem24_uz" aria-label="Threads" title="Threads"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18.263 11.097c-.03-3.486-1.92-5.586-5.111-5.586-2.13 0-3.922.963-4.863 2.499l2.062 1.438c.535-.843 1.272-1.543 2.628-1.543 1.528 0 2.318.85 2.544 2.431a15 15 0 0 0-2.236-.173c-4.125 0-6.068 1.867-6.068 4.336s1.943 3.99 4.804 3.99c3.139 0 5.013-2.115 5.781-4.735.798.361 1.348 1.204 1.348 2.47 0 3.387-3.907 5.232-7.22 5.232-4.885 0-8.077-3.207-8.077-8.424 0-6.392 4.223-10.487 9.9-10.487 3.808 0 5.69 1.671 6.97 3.914l2.108-1.475C21.44 2.078 18.331 0 13.663 0 6.227 0 1.168 5.277 1.168 12.934c0 7 4.953 11.066 10.856 11.066 4.878 0 9.809-2.846 9.809-7.716 0-2.545-1.46-4.231-3.569-5.187m-6.33 4.855c-1.077 0-2.026-.512-2.026-1.453 0-1.483 1.822-1.934 3.606-1.934.678 0 1.34.045 1.927.173-.422 1.927-1.671 3.215-3.508 3.214Z"/></svg></a><a href="https://www.youtube.com/@alem24_uz" aria-label="YouTube" title="YouTube"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/></svg></a></p>'''
FOOT = f'''<footer><div class="w"><p class="fl">ÁLEM 24</p><ul><li><a href="/tema/">Temalar</a></li><li><a href="/juwmaq/">Kún juwmaǵı</a></li><li><a href="/hawa-rayi/">Hawa rayı</a></li><li><a href="/valyuta/">Valyuta kursı</a></li><li><a href="/namaz-waqitlari/">Namaz waqıtları</a></li><li><a href="/dem-alis-kunleri/">Dem alıs kúnleri</a></li><li><a href="/paydali-nomerler/">Paydalı nómerler</a></li><li><a href="/biz-haqqimizda/">Biz haqqımızda</a></li><li><a href="/statistika/">Statistika</a></li><li><a href="/reklama/">Reklama beriw</a></li><li><a href="/keyin-oqiw/">Keyin oqıw</a></li><li><a href="{TG}">Telegram</a></li><li><a href="/janaliq-jiberiw/">Jańalıq jiberiw</a></li><li><a href="/qupiyaliq/">Qupıyalıq</a></li><li><a href="mailto:info@alem24.uz" style="display:inline-flex;align-items:center;gap:8px"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="#ffb067" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5.2" width="18" height="13.6" rx="2"/><path d="M3.8 7l8.2 6.2L20.2 7"/></svg>info@alem24.uz</a></li></ul>{SOCIAL}<p class="cr">© {(D.datetime.now(D.timezone.utc) + D.timedelta(hours=5)).year} ÁLEM 24. Materiallardan paydalanǵanda alem24.uz siltemesi májbúriy.</p>{COUNTER}
</div></footer>'''
# Two alphabets (Alimbek, 29 Dec 2026). Every page is made in Latin letters; its Cyrillic copy stands under /kr/. A new reader gets Cyrillic, and the panel of site.js asks him.
# The small script sets the dark or light look that the reader chose, before anything is drawn, and sends a reader to the alphabet that he chose. Search robots and people who come from a search result stay where they are.
CHOICE = '''<script>!function(){var k=document.documentElement.lang=="kaa-Cyrl",s,m;try{m=localStorage.tema;if(m=="dark"||m=="light")document.documentElement.dataset.theme=m;s=localStorage.abc;localStorage.abcT=1}catch(e){return}var p=location.pathname;if(s?s!=(k?"kr":"la"):!k&&!/bot|crawl|spider|slurp|externalhit|lighthouse/i.test(navigator.userAgent)&&!/google\\.|yandex\\.|bing\\.|duckduckgo|ya\\.ru|mail\\.ru/.test(document.referrer))location.replace((k?p.replace(/^\\/kr/,"")||"/":"/kr"+p)+location.search+location.hash)}()</script>'''
def both(path): return f'<link rel="alternate" hreflang="kaa-Latn" href="{SITE}{path}"><link rel="alternate" hreflang="kaa-Cyrl" href="{SITE}/kr{path}"><link rel="alternate" hreflang="x-default" href="{SITE}/kr{path}">'
def switch(path, k): return '<p class="abc">' + (f'<a href="/kr{path}" lang="kaa-Cyrl" data-abc="kr"{" aria-current=true" if k else ""}>Кирилл</a><a href="{path}" lang="kaa-Latn" data-abc="la"{"" if k else " aria-current=true"}>Latın</a>') + '</p>'
def shared(X):
    """The word lists of all stories together, for the whole site. A part of a name that is also an everyday word (Al in Al-Gaili, and al = but) may not change that word in other stories (Alimbek saw «Аль екиншиси» on 1 Jan 2027): only the whole name stays in the list."""
    say = lambda x: ' '.join([x['title'], x['summary'], *x['body']]); plain = set(re.findall(r'(?<![\w-])[^\W\dA-ZÁÉÍÓÚÝǴŃ]\w*', ' '.join(map(say, X)))); own = {}
    for x in reversed(X):
        own.update({k: v for k, v in (x.get('cyr') or {}).items() if re.search(r'[^\wı]', str(k)) or k == cyr.low(str(k)) or cyr.low(str(k)) not in plain or k == str(v)})
    return own | {'Al Shamsi': 'Аль Шамси'}
def cyrillic(t, path, keep, own):
    """The Cyrillic copy of a finished page: words, inner links and addresses."""
    def share(m):
        q = dict(U.parse_qsl(html.unescape(m[1]))); q['url'] = q['url'].replace(SITE + '/', SITE + '/kr/'); return 'href="' + e('https://t.me/share/url?url=' + U.quote(q['url'], safe='') + '&text=' + U.quote(cyr.cyr(q['text'], keep, own))) + '"'
    def whats(m): return 'href="https://wa.me/?text=' + U.quote(cyr.cyr(U.unquote(m[1]).replace(SITE + '/', SITE + '/kr/'), keep, own), safe='') + '"'
    a, b = t.split('<p class="abc">', 1); b = b.split('</p>', 1)[1]
    if path.startswith(rank.PATH): keep = {*keep, *(html.unescape(x) for x in re.findall(r'<bdi>(.*?)</bdi>', b) if len(x) > 2)}      # channels keep their own names, in the title of the page too
    a, b = (cyr.page(x, keep, own) for x in (a, b)); t = a + switch(path, True) + b
    t = re.sub(r'href="https://t\.me/share/url\?([^"]*)"', share, t); t = re.sub(r'href="https://wa\.me/\?text=([^"]*)"', whats, t); t = re.sub(r'(href|action)="/(?!img/|fonts|style\.css|icon[-.]|favicon|app\.webmanifest|reyting/rank\.|kr/)', r'\1="/kr/', t)
    t = t.replace(f'<a href="/kr{path}" lang="kaa-Latn"', f'<a href="{path}" lang="kaa-Latn"')
    t = t.replace(f'rel="canonical" href="{SITE}/', f'rel="canonical" href="{SITE}/kr/').replace(f'property="og:url" content="{SITE}/', f'property="og:url" content="{SITE}/kr/').replace('<html lang="kaa-Latn">', '<html lang="kaa-Cyrl">')
    return re.sub(r'(/img/(?:[a-z0-9-]+-card|alem24))\.jpg', r'\1-kr.jpg', t)
# The icons of the service pages in the menu (Alimbek, 30 Dec 2026: "it should beautifully adjust our website design"). The news sections stay plain words. Drawn here, one line width, the colour of the page's own accent.
_I = lambda d, kind='line': f'<svg class="mi {kind}" viewBox="0 0 24 24" aria-hidden="true">{d}</svg>'
ICONS = {'/tema/': _I('<path d="M12.7 3.8H19a1.2 1.2 0 0 1 1.2 1.2v6.3a2 2 0 0 1-.6 1.4l-7.300 7.300a1.800 1.800 0 0 1-2.500 0l-5.800-5.800a1.800 1.800 0 0 1 0-2.500l7.300-7.300a2 2 0 0 1 1.400-.6zM16 8h.01"/>'),
         '/keyin-oqiw/': _I('<path d="M6.5 4h11v16.5L12 16.3l-5.5 4.2z"/>'),
         '/juwmaq/': _I('<path d="M4 5h13v14.5H6.2A2.2 2.2 0 0 1 4 17.3zM17 9h3v8.3a2.2 2.2 0 0 1-3 2.05M7.5 9h6M7.5 12.5h6M7.5 16h3.5"/>'),
         '/hawa-rayi/': _I('<circle cx="12" cy="12" r="4"/><path d="M12 2.8v2.4M12 18.8v2.4M2.8 12h2.4M18.8 12h2.4M5.5 5.5l1.7 1.7M16.8 16.8l1.7 1.7M18.5 5.5l-1.7 1.7M7.2 16.8l-1.7 1.7"/>'),
         '/valyuta/': _I('<circle cx="12" cy="12" r="8.7"/><path d="M14.9 9.3c-.5-1-1.6-1.6-2.9-1.6-1.700 0-2.900.8-2.900 2.100 0 3 5.900 1.400 5.900 4.400 0 1.300-1.200 2.100-3 2.100-1.400 0-2.500-.6-3-1.700M12 5.900v1.800M12 16.300v1.800"/>'),
         '/namaz-waqitlari/': _I('<path d="M20 14.200A8.300 8.300 0 0 1 9.800 4a8.300 8.300 0 1 0 10.200 10.200z"/>'),
         '/dem-alis-kunleri/': _I('<rect x="3.800" y="5" width="16.400" height="15.200" rx="2"/><path d="M3.800 9.800h16.400M8.300 2.900v4M15.700 2.900v4M8 13.700h.01M12 13.700h.01M16 13.700h.01M8 17h.01M12 17h.01"/>'),
         '/jumis/': _I('<rect x="3.500" y="7.500" width="17" height="12.300" rx="2"/><path d="M8.800 7.500V5.800A1.800 1.800 0 0 1 10.600 4h2.800a1.800 1.800 0 0 1 1.800 1.800v1.700M3.500 12.800h17M12 11.800v2"/>'),
         '/reyting/': _I('<path d="M9 20V5.200h6V20M9 11H3.500v9h17v-6H15"/>'),
         '/paydali-nomerler/': _I('<path d="M8.700 4.200 6.300 3.900A2.200 2.200 0 0 0 3.900 6c0 7.800 6.300 14.100 14.100 14.100a2.200 2.200 0 0 0 2.100-2.400l-.3-2.400a1.500 1.500 0 0 0-1.200-1.300l-2.400-.5a1.500 1.500 0 0 0-1.400.4l-1.200 1.200a12 12 0 0 1-4.700-4.700l1.200-1.200a1.500 1.500 0 0 0 .4-1.400L10 5.400a1.500 1.500 0 0 0-1.300-1.200z"/>'),
         '/biz-haqqimizda/': _I('<circle cx="12" cy="12" r="8.700"/><path d="M12 11.300v5M12 7.700h.01"/>'),
         TG: _I('<path d="M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z"/>', 'full'),
         '/janaliq-jiberiw/': _I('<path d="M4 10.200v3.600a1.200 1.200 0 0 0 1.200 1.200H8l8.500 4V5L8 9H5.200A1.200 1.200 0 0 0 4 10.200zM8 9v6M9 15l1 4.700h2.400l-.8-3.200M19.300 9.700a3.300 3.300 0 0 1 0 4.600"/>')}
def with_icons(ul): return re.sub(r'<li><a href="([^"]+)">', lambda m: f'<li><a class="ic" href="{m[1]}">{ICONS.get(m[1], "")}', ul)
ICON_CSS = '<style>.mn a.ic{display:flex;align-items:center;gap:12px;line-height:1.2;min-height:54px;padding:0;box-sizing:border-box}.mi{width:22px;height:22px;flex:none;color:#ffb067}.mi.line{fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}.mi.full{fill:currentColor;padding:1px;box-sizing:border-box}</style>'
MENU = ''      # the districts for the phone menu; build() fills it. The city Nókis and Nókis rayonı are two places (30 Dec 2026)
NAV = lambda cur=None: ''.join(f'<li><a href="/{s[0]}/"{" aria-current=page" if n == cur else ""}>{n}</a></li>' for n, s in SECTIONS.items())
def strip(X, skip=None):
    """The three newest stories in one line under the header. The front page has its own list."""
    xs = [x for x in X if x is not skip][:3]
    return '<div class="strip"><div class="w"><b>Sońǵı jańalıqlar</b><ul>' + ''.join(f'<li>{tm(x)} <a href="{url(x)}">{e(x["title"])}</a></li>' for x in xs) + '</ul></div></div>' if xs else ''
def size(root, img):
    """Width and height of our own pictures, so that a forwarded link shows the big photo at once."""
    try:
        from PIL import Image
        with Image.open(root + img) as i: return f'<meta property="og:image:width" content="{i.width}"><meta property="og:image:height" content="{i.height}">'
    except Exception: return ''
PRIVACY = '<main id="main"><article class="story"><h1>Qupıyalıq</h1><div class="txt">' + ''.join(f'<p>{x}</p>' for x in (      # Meta asks for this page; Alimbek said yes to its content on 29 Dec 2026
    'ÁLEM 24 saytın oqıw ushın dizimnen ótiw shárt emes.',
    'Saytqa kiriwler LiveInternet esaplaǵıshı arqalı esaplanadı. Biz hár bir bettiń neshe ret ashılǵanın da sanaymız. Kim ashqanı saqlanbaydı. Oqırman qay jerden kelgeni de (máselen, Telegramnan yamasa Googledan) tek san retinde esaplanadı. Reklamanıń neshe ret kórsetilgeni hám basılǵanı da tek san retinde esaplanadı.',
    'Keyin oqıw ushın saqlanǵan jańalıqlar, tańlanǵan álipbe hám qarańǵı rejim tek óz qurılmańızda saqlanadı.',
    'Sayt yamasa Telegram bot arqalı jańalıq jiberseńiz, atıńızdı hám telefonıńızdı tek redaktor kóredi. Olar ruqsatıńızsız járiyalanbaydı.',
    'Xabarshı bolıp jazılsańız, atıńız, rayonıńız hám ballarıńız botta saqlanadı. Atıńızdı saytta tek ruqsatıńız benen kórsetemiz. Dizimnen shıqsańız, bular óshiriledi.',
    'Instagram hám Facebook ushın islengen baǵdarlamamız tek ÁLEM 24 jańalıqların óz betlerimizge jaylastıradı. Ol oqırmanlar haqqında maǵlıwmat jıynamaydı.',
    'Ayırım jańalıqlarda YouTube videoları bar. Bunday betti ashqanıńızda yamasa videonı qoyǵanıńızda YouTube óz qaǵıydaları boyınsha maǵlıwmat alıwı múmkin.',
    'Sorawıńız bolsa yamasa maǵlıwmatlarıńızdı óshiriwdi qáleseńiz, bizge jazıń: <a href="mailto:info@alem24.uz">info@alem24.uz</a>')) + '</div></article></main>'
JOBS = RANK = False      # these two stand in the menu only while their pages exist
def page(path, title, desc, body, today, cur=None, home=False, img='/img/alem24.jpg', kind='website', extra=''):
    c = SITE + path; d, m, y = int(today[8:10]), MO[int(today[5:7])-1], today[:4]; t = 'h1' if home else 'p'
    nav = NAV(cur); job = '<li><a href="/jumis/">Jumıs orınları</a></li>' if JOBS else ''; job += '<li><a href="/reyting/">Kanallar reytingi</a></li>' if RANK else ''; foot = FOOT.replace('<li><a href="/paydali-nomerler/">', job + '<li><a href="/paydali-nomerler/">', 1)
    service = f'''<ul><li><a href="/tema/">Temalar</a></li><li><a href="/keyin-oqiw/">Keyin oqıw</a></li><li><a href="/juwmaq/">Kún juwmaǵı</a></li><li><a href="/hawa-rayi/">Hawa rayı</a></li><li><a href="/valyuta/">Valyuta kursı</a></li><li><a href="/namaz-waqitlari/">Namaz waqıtları</a></li><li><a href="/dem-alis-kunleri/">Dem alıs kúnleri</a></li>{job}<li><a href="/paydali-nomerler/">Paydalı nómerler</a></li><li><a href="/biz-haqqimizda/">Biz haqqımızda</a></li><li><a href="{TG}">Telegram</a></li><li><a href="/janaliq-jiberiw/">Jańalıq jiberiw</a></li></ul>'''
    im = img if img.startswith('http') else SITE + img
    return f'''<!DOCTYPE html>
<html lang="kaa-Latn"><head><meta charset="utf-8">{CHOICE}<title>{e(title)}</title><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{e(desc)}"><link rel="canonical" href="{c}">{both(path)}
<meta property="og:site_name" content="ÁLEM 24"><meta property="og:type" content="{kind}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{c}"><meta property="og:image" content="{e(im)}"><meta name="twitter:card" content="summary_large_image">{extra}
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" href="/icon-192.png" type="image/png" sizes="192x192"><link rel="apple-touch-icon" href="/icon-180.png"><link rel="manifest" href="/app.webmanifest"><meta name="theme-color" content="#0b2f66"><meta name="apple-mobile-web-app-title" content="ÁLEM 24"><link rel="stylesheet" href="/fonts.css" media="print" onload="this.media='all'"><noscript><link rel="stylesheet" href="/fonts.css"></noscript><link rel="stylesheet" href="/style.css">{rank.NAVCSS if RANK else ""}</head><body><a class="skip" href="#main">Tiykarǵı mazmunǵa ótiw</a>
<header><div class="top"><div class="w"><button type="button" class="mb" aria-expanded="false" aria-controls="menu" aria-label="Menyu" hidden></button><time id="d" datetime="{today}">{d}-{m}<span> {y}-jıl</span></time>{switch(path, False)}<button type="button" class="mode" aria-label="Qarańǵı rejim"></button><a class="tg kp" href="/keyin-oqiw/">Keyin oqıw</a><a class="tg" href="{TG}">Telegram</a><form role="search" action="/"><label class="vh" for="q">Izlew</label><input id="q" name="q" type="search" placeholder="Izlew" autocomplete="off"><button>Izlew</button><span role="status"></span></form></div></div><div class="mast"><div class="w"><{t} class="logo"><a href="/" aria-label="ÁLEM 24, bas bet">ÁLEM&nbsp;<span>24</span></a></{t}><nav aria-label="Bólimler"><ul>{nav}{rank.link(path) if RANK else ""}</ul></nav></div></div><div id="menu" class="mn" hidden><div class="w"><nav aria-label="Menyu"><ul>{nav}</ul></nav>{MENU}{ICON_CSS}{with_icons(service)}</div></div></header>
{body}
{foot}<script src="/site.js"></script></body></html>'''
ALSO = {'kongo-ebola': ['Densawlıq'], 'benzin-importi': ['Ózbekstan']}      # shown in a second section too (Alimbek, 29 Dec 2026); its own section stays the first one
def about(name, x): return bool(re.search(r'(?<!\w)' + re.escape(name), f'{x["title"]} {x["summary"]}'))      # a story is about a name when the name stands in its title or summary, also with an ending
def load(root):
    xs = []; read = lambda p: json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    sent = read(f'{root}/_state/queue.json').get('stories', {}); older = read(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tags.json')); first = read(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'topics.json'))      # tags and topics of the stories that were approved before tags existed
    own = read(f'{root}/_state/queue.json').get('topics_own', [])      # topics that Alimbek added in the bot (1 Jan 2027)
    for f in glob.glob(f'{root}/_stories/*.md'):
        x = parse(open(f, encoding='utf-8').read()); x['slug'] = os.path.basename(f)[:-3]
        if x.get('status') != 'approved': continue
        local = f'/img/{x["slug"]}.jpg'
        x['photo'] = local if os.path.exists(root + local) else (x.get('image_url') or '')
        x['card'] = x['photo'] or f'/img/{x["slug"]}-card.jpg'
        x['drawn'] = not x['photo'] and os.path.exists(root + x['card'])
        x['also'] = [s for s in ALSO.get(x['slug'], []) if s != x['section']]
        x['topics'] = [t for t in topics(x) or first.get(x['slug']) or [] if t in TOPICS][:2]
        x['tags'] = [str(t).strip() for t in x.get('tags') or older.get(x['slug']) or []][:3]; x['tags'] += [t for t in own if t not in x['tags'] + x['topics'] and about(t, x)][:3]
        n = sent.get(x['slug'], {}).get('message'); x['talk'] = n if isinstance(n, int) and n > 26 else None      # comments were switched on after post 26 (29 Dec 2026)
        xs.append(x)
    return sorted(xs, key=lambda x: (x['date'], -int(x.get('order') or 0), x['slug']), reverse=True)
def small(root, x):
    """A light copy of the photo for the list of the newest stories."""
    a, b = f'{root}/img/{x["slug"]}.jpg', f'{root}/img/{x["slug"]}-s.jpg'
    if not os.path.exists(a): return f'<a class="sm" href="{url(x)}" tabindex="-1" aria-hidden="true"><img src="/icon.svg" alt="" width="84" height="84" loading="lazy"></a>'
    if not os.path.exists(b) or os.path.getmtime(b) < os.path.getmtime(a):
        from PIL import Image
        im = Image.open(a).convert('RGB'); im.thumbnail((400, 240)); im.save(b, 'JPEG', quality=78, optimize=True, progressive=True)
    return f'<a class="sm" href="{url(x)}" tabindex="-1" aria-hidden="true"><img src="/img/{x["slug"]}-s.jpg" alt="" width="84" height="84" loading="lazy" style="object-position:{e(x.get("image_position") or "50%")}"></a>'
# All topics on one page (Alimbek, 30 Dec 2026: "add it beautifully"). The groups help to find; a new name of TOPICS that is in no group stands under "Basqa temalar".
GROUPS = [('Siyasat hám qáwipsizlik', ['Urıslar', 'Diplomatiya', 'Siyasiy turmıs', 'Saylaw', 'Qorǵanıw', 'Kiberjınayat', 'Jınayat hám sud']),
          ('Pul hám ekonomika', ['Pul hám bank', 'Salıqlar', 'Bahalar', 'Sawda', 'Kriptovalyuta', 'Energetika', 'Ekonomikalıq ósiw', 'Islep shıǵarıw', 'Awıl xojalıǵı', 'Qurılıs']),
          ('Turmıs', ['Bilimlendiriw', 'Medicina', 'Juqpalı kesellikler', 'Jumıs hám is haqı', 'Pensiya hám napaqa', 'Transport', 'Sayaxat', 'Bayramlar', 'Jámiyet', 'Din', 'Baxıtsız hádiyseler']),
          ('Tábiyat hám hawa rayı', ['Hawa rayı', 'Suw', 'Tábiyat', 'Tábiyiy apatlar']),
          ('Ilim hám texnologiya', ['Kosmos', 'Jasalma intellekt', 'Internet hám telefonlar', 'Izertlewler', 'Tariyx']),
          ('Mádeniyat hám sport', ['Mádeniyat', 'Shaxmat', 'Futbol', 'Sport jarısları'])]
TCSS = '''<style>.tl{padding-bottom:56px}.tl .in{font-size:20px;line-height:1.5;color:var(--mut);margin:18px 0 0;max-width:640px}.tl section{padding-top:44px}.tl h2{font-size:26px;line-height:1.15;letter-spacing:-.02em;color:var(--blue);margin:0;padding:0 0 12px;border:0;border-bottom:1px solid var(--line)}.tl ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));column-gap:36px}.tl li{margin:0;padding:0;border:0;border-bottom:1px solid var(--line)}.tl li a{display:grid;grid-template-columns:76px minmax(0,1fr);gap:0 16px;align-items:center;padding:14px 0;min-height:76px;color:inherit;text-decoration:none;font-family:"Libre Franklin",Arial,sans-serif}.tl img{display:block;width:76px;height:76px;object-fit:cover;background:var(--ph)}.tl b{display:block;font-size:19px;line-height:1.25;font-weight:700;overflow-wrap:break-word}.tl i{display:block;font-style:normal;font-size:15px;line-height:1.4;color:var(--mut);margin-top:3px}.tl a:hover b,.tl a:focus-visible b{text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:3px}@media(max-width:1000px){.tl ul{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:640px){.tl ul{grid-template-columns:minmax(0,1fr)}.tl section{padding-top:36px}.tl .in{font-size:18px}.tl li a{padding:12px 0}}</style>'''
def themes(root, many):
    used = set(); left = [t for t in TOPICS if t not in {n for _, g in GROUPS for n in g}]
    def tile(t):
        xs = many[t]; own = [x for x in xs if x['photo'].startswith('/img/')]; good = [x for x in own if 'kartası' not in str(x.get('image_caption'))] or own; x = next((x for x in good if x['slug'] not in used), good[0] if good else None)      # a photo is better than a map
        if x: used.add(x['slug']); small(root, x); pic = f'<img src="/img/{x["slug"]}-s.jpg" alt="" width="76" height="76" loading="lazy" style="object-position:{e(x.get("image_position") or "50%")}">'
        else: pic = '<img src="/icon.svg" alt="" width="76" height="76" loading="lazy">'
        return f'<li><a href="/tema/{tag_slug(t)}/">{pic}<span><b>{e(t)}</b><i>{len(xs)} jańalıq</i></span></a></li>'
    out = ''
    for name, g in GROUPS + [('Basqa temalar', left), ('Eller hám waqıyalar', [t for t in many if t not in TOPICS])]:
        g = sorted((t for t in g if t in many), key=lambda t: -len(many[t]))
        if g: out += f'<section><h2>{name}</h2><ul>' + ''.join(map(tile, g)) + '</ul></section>'
    return TCSS + '<main id="main" class="w pg tl"><h1>Temalar</h1><p class="in">Ózińizdi qızıqtırǵan temanı tańlań: ol haqqındaǵı barlıq jańalıqlar bir bette.</p>' + out + '</main>'
def side(root, xs):
    """Beside the story, only on a computer (Alimbek, 30 Dec 2026): the most read stories (site.js fills them) and the newest ones. A phone never shows or loads it."""
    if not xs: return ''
    return '<aside class="side" aria-label="Basqa jańalıqlar"><section id="most" hidden><h2>Kóp oqılǵan</h2><ol></ol></section><section><h2>Sońǵı jańalıqlar</h2><ul>' + ''.join(f'<li>{small(root, y)}<div><h3><a href="{url(y)}">{e(y["title"])}</a></h3>{tm(y)}</div></li>' for y in xs) + '</ul></section></aside>'
def build(root, today):
    global MENU, JOBS, RANK; JOBS = jobs.have(root); RANK = os.path.exists(root + rank.FILE)
    X = load(root); q = SECTIONS['Qaraqalpaqstan'][0]; D_ = [d for d in DISTRICTS if any(d in districts(x) for x in X)]
    MENU = f'<b>Rayonlar</b><ul>' + ''.join(f'<li><a href="/{q}/{DISTRICTS[d]}/">{d}</a></li>' for d in D_) + '</ul>' if D_ else ''
    out = {}; names = lambda x: list(dict.fromkeys(x['topics'] + x['tags'])); many = {t: [x for x in X if t in names(x)] for t in dict.fromkeys(t for x in X for t in names(x))}; many = {t: xs for t, xs in many.items() if len(xs) > 1 or t in TOPICS}      # a tag gets its page with its second story, a topic with its first
    if X:
        try: main = json.load(open(root + '/_state/queue.json', encoding='utf-8')).get('main') or {}      # the main story that Alimbek chose in the bot (1 Jan 2027)
        except (OSError, ValueError): main = {}
        lead = next((x for x in X if x['slug'] == main.get('slug')), None) or next((x for x in X[:4] if x['photo']), X[0]); rest = [x for x in X[:20] if x is not lead]
        col = sorted(rest, key=lambda x: bool(x['photo']))[:2] if len(X) < 10 else rest[:4]; left = [x for x in rest if x not in col]
        b = f'<section id="r" class="w res" hidden aria-label="Izlew nátiyjeleri"><div><p role="status"></p><button type="button">Jabıw</button></div><ul></ul></section><section id="box" class="box" hidden aria-label="Hawa rayı, dollar, namaz waqıtları"><div class="w"></div></section><main id="main" class="few"><div class="front"><article class="lead{"" if lead["photo"] or lead["drawn"] else " nop"}">{ph(lead, True)}{h(lead, "h2")}{p(lead)}</article><section class="latest"><h2>Sońǵı jańalıqlar</h2><ul class="list">' + ''.join(f'<li>{tm(x)}<div>{h(x)}{p(x) if len(X) < 10 else ""}</div>{small(root, x)}</li>' for x in col) + '</ul></section></div><div class="w"><section id="pop" class="pop" hidden><h2>Kóp oqılǵan</h2><ol></ol></section><section id="rep" class="pop" hidden><h2>Ay xabarshıları</h2><ol></ol></section>'
        for i in range(0, len(left), 3): b += '<div class="row">' + ''.join(card(x) for x in left[i:i+3]) + '</div>' + (rank.home(root) if i == 0 else '')
        out['/'] = page('/', 'ÁLEM 24: qaraqalpaq tilindegi dúnya jańalıqları', 'Qaraqalpaqstan, Ózbekstan, Orta Aziya hám dúnya jańalıqları qaraqalpaq tilinde: siyasat, ekonomika, sport, densawlıq hám ilim.', b + roundup.home(root, X) + JOIN + '<p id="cred" class="cred" hidden></p></div></main>', today, home=True, extra=size(root, '/img/alem24.jpg'))
    EMPTY = '<p class="none">Bul bólimniń dáslepki jańalıqları jaqında shıǵadı.</p>'
    def listing(path, name, xs, cur, tags='', back='', desc=None):
        out[path] = page(path, f'{name} | ÁLEM 24', desc or f'«{name}» bóliminiń sońǵı jańalıqları qaraqalpaq tilinde.', strip(X) + f'<main id="main" class="w pg">{back}<h1>{name}</h1>{tags}' + (''.join(card(x, True, 'h2') for x in xs[:60]) or EMPTY) + JOIN + '</main>', today, cur=cur)
    for n, s in SECTIONS.items():
        xs = [x for x in X if x['section'] == n or n in x['also']]; tags = ''
        if n == 'Qaraqalpaqstan':      # a district gets its button and its page with its first story
            have = [d for d in DISTRICTS if any(d in districts(x) for x in xs)]
            def bar(cur): return '<nav class="ds" aria-label="Rayonlar"><ul>' + ''.join(f'<li><a href="/{s[0]}/{a}"{" aria-current=page" if d == cur else ""}>{d}</a></li>' for d, a in [('Barlıǵı', '')] + [(d, DISTRICTS[d] + '/') for d in have]) + '</ul></nav>'
            if have: tags = bar('Barlıǵı')
            for d in have: listing(f'/{s[0]}/{DISTRICTS[d]}/', d, [x for x in xs if d in districts(x)], n, bar(d), back=f'<p class="s"><a href="/{s[0]}/">{n}</a></p>')
        listing(f'/{s[0]}/', n, xs, n, tags)
    for t, xs in many.items(): listing(f'/tema/{tag_slug(t)}/', t, xs, None, back='<p class="s"><a href="/tema/">Temalar</a></p>', desc=f'«{t}» temasındaǵı jańalıqlar qaraqalpaq tilinde.')
    if many: out['/tema/'] = page('/tema/', 'Temalar | ÁLEM 24', 'ÁLEM 24 jańalıqları temalar boyınsha: urıslar, bahalar, bilimlendiriw, hawa rayı, kosmos hám basqalar.', strip(X) + themes(root, many), today)
    out['/keyin-oqiw/'] = page('/keyin-oqiw/', 'Keyin oqıw | ÁLEM 24', 'Keyin oqıw ushın saqlanǵan jańalıqlarıńız.', strip(X) + '<main id="main" class="w pg"><h1>Keyin oqıw</h1><p class="none">Házirshe saqlanǵan jańalıq joq. Jańalıqtı ashıp, «Keyin oqıw» túymesin basıń: ol usı jerde turadı.</p><ul id="kept" class="kept"></ul><p class="cred">Bul dizim tek usı qurılmada saqlanadı.</p></main>', today, extra='<meta name="robots" content="noindex">')
    for x in X:
        near = lambda y: (-len(set(y['tags']) & set(x['tags'])), -len(set(names(y)) & set(names(x))), not set(districts(x)) & set(districts(y)), y['section'] != x['section'])      # the same topic, then the same district, then the same section; the newest first
        more = sorted((y for y in X if y is not x), key=near)[:3]; kin = any(near(y)[0] or near(y)[1] or not near(y)[2] for y in more); link = SITE + url(x)
        share = 'https://t.me/share/url?url=' + U.quote(link, safe='') + '&text=' + U.quote(x['title']); whats = 'https://wa.me/?text=' + U.quote(x['title'] + '\n' + link, safe='')
        mins = max(1, round(len(' '.join(x['body']).split()) / 160)); tema = [t for t in names(x) if t in many]
        tema = '<p class="tm">Tema: ' + ', '.join(f'<a href="/tema/{tag_slug(t)}/">{e(t)}</a>' for t in tema) + '</p>' if tema else ''
        talk = f'<p class="act"><a href="{TG}/{x["talk"]}">Telegramda pikir qaldırıw</a></p>' if x['talk'] else ''
        sec = SECTIONS[x['section']][0]; dist = ''.join(f' <a href="/{sec}/{DISTRICTS[d]}/">{d}</a>' for d in districts(x)) + ''.join(f' <a href="/tema/{tag_slug(t)}/">{t}</a>' for t in x['topics'][:1])
        b = strip(X, x) + f'<main id="main"><div class="two"><article class="story" data-slug="{x["slug"]}"><p class="s"><a href="/{sec}/">{x["section"]}</a>{dist}{"".join(f' <a href="/{SECTIONS[s][0]}/">{s}</a>' for s in x["also"])}</p><h1>{e(x["title"])}</h1><p class="sum">{e(x["summary"])}</p><div class="meta"><time datetime="{iso(x)}">{when(x)}, Tashkent waqtı</time><span>Oqıw waqtı: {mins} minut</span><span id="seen" class="seen" hidden></span><button type="button" id="keep" hidden>Keyin oqıw</button></div>{clip(root, x) or ph(x, True, True)}{tube(root, x)}<div class="txt">' + ''.join(f'<p>{e(q)}</p>' for q in x['body']) + f'</div>{tema}{talk}{TGBOX}<section class="src"><h2>Derekler</h2><ul>' + ''.join(f'<li><a href="{e(s["link"])}">{e(s["name"])}</a></li>' for s in x['sources']) + f'</ul></section><div class="act"><b>Bólisiw:</b><a href="{e(share)}">Telegram</a><a href="{e(whats)}">WhatsApp</a><button type="button" id="copy" hidden>Siltemeni kóshiriw</button></div></article>' + side(root, [y for y in X if y is not x and y not in more][:6]) + '</div><section class="w more"><h2>' + ('Baylanıslı jańalıqlar' if kin else 'Basqa jańalıqlar') + '</h2><div class="row">' + ''.join(card(y) for y in more) + '</div></section></main>'
        out[url(x)] = page(url(x), x['title'], x['summary'], b, today, img=x['card'], kind='article', extra=f'<meta property="article:published_time" content="{iso(x)}">' + size(root, x['card']))
    old = f'{root}/biz-haqqimizda/index.html'      # the text of this page is written by hand; the rest is made here
    if os.path.exists(old): out['/biz-haqqimizda/'] = page('/biz-haqqimizda/', 'Biz haqqımızda | ÁLEM 24', 'ÁLEM 24 haqqında hám baylanıs maǵlıwmatları.', re.search(r'<main.*?</main>', open(old, encoding='utf-8').read(), re.S)[0], today)
    out['/qupiyaliq/'] = page('/qupiyaliq/', 'Qupıyalıq | ÁLEM 24', 'ÁLEM 24 oqırmanlardıń jeke maǵlıwmatları menen qalay isleydi.', PRIVACY, today)
    roundup.add(root, X, out, today)      # ROUNDUP
    weather.add(root, out, page, today)
    for m in (money, prayer, days, phones, jobs, advert, rank): m.add(root, out, page, today)
    tipform.add(out, page, today, DISTRICTS); stats.add(root, X, out, page, today)
    keep = {n for x in X for n in cyr.names(x)}; own = shared(X) | {'Norway': 'Norway'}
    for path, text in out.items():
        for to, t in ((path, text), ('/kr' + path, cyrillic(text, path, keep, own))):
            os.makedirs(root + to, exist_ok=True); open(root + to + 'index.html', 'w', encoding='utf-8').write(t)
    c = lambda t: cyr.cyr(t, keep, own)
    for to, xs in (('', [[x['title'], url(x), x['summary']] for x in X]), ('/kr', [[c(x['title']), '/kr' + url(x), c(x['summary'])] for x in X])): json.dump(xs, open(root + to + '/search.json', 'w', encoding='utf-8'), ensure_ascii=False)
    mod = {url(x): f'<lastmod>{iso(dict(x, date=x.get("updated") or x["date"]))}</lastmod>' for x in X}
    open(root + '/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{SITE}{a}{q}</loc>{mod.get(q, "")}</url>' for q in out if q != '/keyin-oqiw/' for a in ('', '/kr')) + '</urlset>')
    return X

def fresh_weather(root, today):
    global JOBS, RANK; JOBS = jobs.have(root); RANK = os.path.exists(root + rank.FILE)
    """Every hour only the weather page is written again, not the whole site."""
    out = {}
    for m in (weather, money, prayer, days, jobs, rank): m.add(root, out, page, today)
    out = {p: t for p, t in out.items() if not re.match('/reyting/.', p)}      # the channels' own pages change once a day, with the whole site
    for path, text in out.items():
        for to, t in ((path, text), ('/kr' + path, cyrillic(text, path, {}, {'Norway': 'Norway'}))): os.makedirs(root + to, exist_ok=True); open(root + to + 'index.html', 'w', encoding='utf-8').write(t)

def refresh(root):
    """404.html is written by hand: give it the current footer. It has no alphabet script: that would run in circles on a page that does not exist. Founder and editor are left out for now (Alimbek, 28 Dec 2026)."""
    import os, re
    for f in ('404.html',):
        p = f'{root}/{f}'
        if not os.path.exists(p): continue
        t = open(p, encoding='utf-8').read()
        n = re.sub(r'<footer>.*?</footer>', lambda _: FOOT, t, flags=re.S); n = re.sub(r'(<nav aria-label="Bólimler"><ul>).*?(</ul></nav>)', lambda k: k[1] + NAV() + k[2], n, flags=re.S); n = re.sub(r'<p>Tiykarın salıwshı[^<]*</p>', '', n)
        if n != t: open(p, 'w', encoding='utf-8').write(n)
