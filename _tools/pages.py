"""Builds every page of alem24.uz from _stories/*.md. Colours and layout are in style.css."""
import datetime as D, html, json, os, glob, re, urllib.parse as U
import cyr
import roundup      # ROUNDUP
from story import parse, tag_slug, SECTIONS, DISTRICTS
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
def card(x, summ=False, t='h3'):
    return f'<article class="st{"" if x.get("photo") or x.get("drawn") else " nop"}">{ph(x)}<div>{h(x, t)}{p(x) if summ or not x.get("photo") else ""}{tm(x)}</div></article>'
BOT = 'https://t.me/alem24_xabar_bot'      # the bot for readers' news
TIP = f'<aside class="tgb tip"><p>Jańalıǵıńız bar ma? Bizge jazıń</p><a href="{BOT}">Jańalıq jiberiw</a></aside>'
JOIN = TIP + f'<p class="join">Jańalıqlardı Telegramda da oqıń: <a href="{TG}">t.me/alem24_uz</a></p>'
TGBOX = f'<aside class="tgb"><p>Jańalıqlardı Telegramda da oqıń</p><a href="{TG}">Kanalǵa qosılıw</a></aside>'
# The visitor counter of liveinternet.ru (Alimbek registered the site there on 28 Dec 2026). The code is theirs: do not change it.
# topsayt.uz took the site on 29 Dec 2026. Its badge is made smaller here (Alimbek asked for it), but it must stay visible.
COUNTER = '''<style>.cnt{display:flex;align-items:center;gap:12px}.cnt img{display:block}.ts,.ts a{display:block;line-height:0}.ts img,.ts svg{width:56px!important;height:21px!important}</style><div class="cnt"><!--LiveInternet counter--><a href="https://www.liveinternet.ru/click" target="_blank"><img id="licnt9AE4" width="31" height="31" style="border:0" title="LiveInternet" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAEALAAAAAABAAEAAAIBTAA7" alt=""/></a><script>(function(d,s){d.getElementById("licnt9AE4").src="https://counter.yadro.ru/hit?t44.6;r"+escape(d.referrer)+((typeof(s)=="undefined")?"":";s"+s.width+"*"+s.height+"*"+(s.colorDepth?s.colorDepth:s.pixelDepth))+";u"+escape(d.URL)+";h"+escape(d.title.substring(0,150))+";"+Math.random()})(document,screen)</script><!--/LiveInternet--><span class="ts"><!-- TopSayt.uz hisoblagich --><script src="https://topsayt.uz/counter/171.js" async></script></span></div>'''
FOOT = f'''<footer><div class="w"><p class="fl">ÁLEM 24</p><ul><li><a href="/juwmaq/">Kún juwmaǵı</a></li><li><a href="/biz-haqqimizda/">Biz haqqımızda</a></li><li><a href="/keyin-oqiw/">Keyin oqıw</a></li><li><a href="{TG}">Telegram</a></li><li><a href="{BOT}">Jańalıq jiberiw</a></li><li><a href="/qupiyaliq/">Qupıyalıq</a></li><li><a href="mailto:info@alem24.uz">info@alem24.uz</a></li></ul><p class="cr">© {(D.datetime.now(D.timezone.utc) + D.timedelta(hours=5)).year} ÁLEM 24. Materiallardan paydalanǵanda alem24.uz siltemesi májbúriy.</p>{COUNTER}
</div></footer>'''
# Two alphabets (Alimbek, 29 Dec 2026). Every page is made in Latin letters; its Cyrillic copy stands under /kr/. A new reader gets Cyrillic, and the panel of site.js asks him.
# The small script sets the dark or light look that the reader chose, before anything is drawn, and sends a reader to the alphabet that he chose. Search robots and people who come from a search result stay where they are.
CHOICE = '''<script>!function(){var k=document.documentElement.lang=="kaa-Cyrl",s,m;try{m=localStorage.tema;if(m=="dark"||m=="light")document.documentElement.dataset.theme=m;s=localStorage.abc;localStorage.abcT=1}catch(e){return}var p=location.pathname;if(s?s!=(k?"kr":"la"):!k&&!/bot|crawl|spider|slurp|externalhit|lighthouse/i.test(navigator.userAgent)&&!/google\\.|yandex\\.|bing\\.|duckduckgo|ya\\.ru|mail\\.ru/.test(document.referrer))location.replace((k?p.replace(/^\\/kr/,"")||"/":"/kr"+p)+location.search+location.hash)}()</script>'''
def both(path): return f'<link rel="alternate" hreflang="kaa-Latn" href="{SITE}{path}"><link rel="alternate" hreflang="kaa-Cyrl" href="{SITE}/kr{path}"><link rel="alternate" hreflang="x-default" href="{SITE}/kr{path}">'
def switch(path, k): return '<p class="abc">' + (f'<a href="/kr{path}" lang="kaa-Cyrl" data-abc="kr"{" aria-current=true" if k else ""}>Кирилл</a><a href="{path}" lang="kaa-Latn" data-abc="la"{"" if k else " aria-current=true"}>Latın</a>') + '</p>'
def cyrillic(t, path, keep, own):
    """The Cyrillic copy of a finished page: words, inner links and addresses."""
    def share(m):
        q = dict(U.parse_qsl(html.unescape(m[1]))); q['url'] = q['url'].replace(SITE + '/', SITE + '/kr/'); return 'href="' + e('https://t.me/share/url?url=' + U.quote(q['url'], safe='') + '&text=' + U.quote(cyr.cyr(q['text'], keep, own))) + '"'
    def whats(m): return 'href="https://wa.me/?text=' + U.quote(cyr.cyr(U.unquote(m[1]).replace(SITE + '/', SITE + '/kr/'), keep, own), safe='') + '"'
    a, b = t.split('<p class="abc">', 1); b = b.split('</p>', 1)[1]
    a, b = (cyr.page(x, keep, own) for x in (a, b)); t = a + switch(path, True) + b
    t = re.sub(r'href="https://t\.me/share/url\?([^"]*)"', share, t); t = re.sub(r'href="https://wa\.me/\?text=([^"]*)"', whats, t); t = re.sub(r'(href|action)="/(?!img/|fonts|style\.css|icon[-.]|favicon|app\.webmanifest|kr/)', r'\1="/kr/', t)
    t = t.replace(f'<a href="/kr{path}" lang="kaa-Latn"', f'<a href="{path}" lang="kaa-Latn"')
    t = t.replace(f'rel="canonical" href="{SITE}/', f'rel="canonical" href="{SITE}/kr/').replace(f'property="og:url" content="{SITE}/', f'property="og:url" content="{SITE}/kr/').replace('<html lang="kaa-Latn">', '<html lang="kaa-Cyrl">')
    return re.sub(r'(/img/(?:[a-z0-9-]+-card|alem24))\.jpg', r'\1-kr.jpg', t)
MENU = ''      # the districts for the phone menu; build() fills it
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
    'Saytqa kiriwler LiveInternet esaplaǵıshı arqalı esaplanadı. Biz hár bir jańalıqtıń neshe ret oqılǵanın da sanaymız.',
    'Keyin oqıw ushın saqlanǵan jańalıqlar, tańlanǵan álipbe hám qarańǵı rejim tek óz qurılmańızda saqlanadı.',
    'Telegram bot arqalı jańalıq jiberseńiz, atıńızdı hám telefonıńızdı tek redaktor kóredi. Olar ruqsatıńızsız járiyalanbaydı.',
    'Xabarshı bolıp jazılsańız, atıńız, rayonıńız hám ballarıńız botta saqlanadı. Atıńızdı saytta tek ruqsatıńız benen kórsetemiz. Dizimnen shıqsańız, bular óshiriledi.',
    'Instagram hám Facebook ushın islengen baǵdarlamamız tek ÁLEM 24 jańalıqların óz betlerimizge jaylastıradı. Ol oqırmanlar haqqında maǵlıwmat jıynamaydı.',
    'Sorawıńız bolsa yamasa maǵlıwmatlarıńızdı óshiriwdi qáleseńiz, bizge jazıń: <a href="mailto:info@alem24.uz">info@alem24.uz</a>')) + '</div></article></main>'
def page(path, title, desc, body, today, cur=None, home=False, img='/img/alem24.jpg', kind='website', extra=''):
    c = SITE + path; d, m, y = int(today[8:10]), MO[int(today[5:7])-1], today[:4]; t = 'h1' if home else 'p'
    nav = NAV(cur)
    im = img if img.startswith('http') else SITE + img
    return f'''<!DOCTYPE html>
<html lang="kaa-Latn"><head><meta charset="utf-8">{CHOICE}<title>{e(title)}</title><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{e(desc)}"><link rel="canonical" href="{c}">{both(path)}
<meta property="og:site_name" content="ÁLEM 24"><meta property="og:type" content="{kind}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{c}"><meta property="og:image" content="{e(im)}"><meta name="twitter:card" content="summary_large_image">{extra}
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" href="/icon-192.png" type="image/png" sizes="192x192"><link rel="apple-touch-icon" href="/icon-180.png"><link rel="manifest" href="/app.webmanifest"><meta name="theme-color" content="#0b2f66"><meta name="apple-mobile-web-app-title" content="ÁLEM 24"><link rel="stylesheet" href="/fonts.css" media="print" onload="this.media='all'"><noscript><link rel="stylesheet" href="/fonts.css"></noscript><link rel="stylesheet" href="/style.css"></head><body><a class="skip" href="#main">Tiykarǵı mazmunǵa ótiw</a>
<header><div class="top"><div class="w"><button type="button" class="mb" aria-expanded="false" aria-controls="menu" aria-label="Menyu" hidden></button><time id="d" datetime="{today}">{d}-{m}<span> {y}-jıl</span></time>{switch(path, False)}<button type="button" class="mode" aria-label="Qarańǵı rejim"></button><a class="tg kp" href="/keyin-oqiw/">Keyin oqıw</a><a class="tg" href="{TG}">Telegram</a><form role="search" action="/"><label class="vh" for="q">Izlew</label><input id="q" name="q" type="search" placeholder="Izlew" autocomplete="off"><button>Izlew</button><span role="status"></span></form></div></div><div class="mast"><div class="w"><{t} class="logo"><a href="/" aria-label="ÁLEM 24, bas bet">ÁLEM&nbsp;<span>24</span></a></{t}><nav aria-label="Bólimler"><ul>{nav}</ul></nav></div></div><div id="menu" class="mn" hidden><div class="w"><nav aria-label="Menyu"><ul>{nav}</ul></nav>{MENU}<ul><li><a href="/keyin-oqiw/">Keyin oqıw</a></li><li><a href="/juwmaq/">Kún juwmaǵı</a></li><li><a href="/biz-haqqimizda/">Biz haqqımızda</a></li><li><a href="{TG}">Telegram</a></li><li><a href="{BOT}">Jańalıq jiberiw</a></li></ul></div></div></header>
{body}
{FOOT}<script src="/site.js"></script></body></html>'''
ALSO = {'kongo-ebola': ['Densawlıq'], 'benzin-importi': ['Ózbekstan']}      # shown in a second section too (Alimbek, 29 Dec 2026); its own section stays the first one
def load(root):
    xs = []; read = lambda p: json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    sent = read(f'{root}/_state/queue.json').get('stories', {}); older = read(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tags.json'))      # tags of the stories that were approved before tags existed
    for f in glob.glob(f'{root}/_stories/*.md'):
        x = parse(open(f, encoding='utf-8').read()); x['slug'] = os.path.basename(f)[:-3]
        if x.get('status') != 'approved': continue
        local = f'/img/{x["slug"]}.jpg'
        x['photo'] = local if os.path.exists(root + local) else (x.get('image_url') or '')
        x['card'] = x['photo'] or f'/img/{x["slug"]}-card.jpg'
        x['drawn'] = not x['photo'] and os.path.exists(root + x['card'])
        x['also'] = [s for s in ALSO.get(x['slug'], []) if s != x['section']]
        x['tags'] = [str(t).strip() for t in x.get('tags') or older.get(x['slug']) or []][:3]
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
def build(root, today):
    global MENU
    X = load(root); q = SECTIONS['Qaraqalpaqstan'][0]; D_ = [d for d in DISTRICTS if any(x.get('district') == d for x in X)]
    MENU = f'<b>Rayonlar</b><ul>' + ''.join(f'<li><a href="/{q}/{DISTRICTS[d]}/">{d}</a></li>' for d in D_) + '</ul>' if D_ else ''
    out = {}; many = {t: [x for x in X if t in x['tags']] for t in dict.fromkeys(t for x in X for t in x['tags'])}; many = {t: xs for t, xs in many.items() if len(xs) > 1}      # a tag gets its page with its second story
    if X:
        lead = next((x for x in X[:4] if x['photo']), X[0]); rest = [x for x in X[:20] if x is not lead]
        col = sorted(rest, key=lambda x: bool(x['photo']))[:2] if len(X) < 10 else rest[:4]; left = [x for x in rest if x not in col]
        b = f'<section id="r" class="w res" hidden aria-label="Izlew nátiyjeleri"><div><p role="status"></p><button type="button">Jabıw</button></div><ul></ul></section><section id="box" class="box" hidden aria-label="Hawa rayı, dollar, namaz waqıtları"><div class="w"></div></section><main id="main" class="few"><div class="front"><article class="lead{"" if lead["photo"] or lead["drawn"] else " nop"}">{ph(lead, True)}{h(lead, "h2")}{p(lead)}</article><section class="latest"><h2>Sońǵı jańalıqlar</h2><ul class="list">' + ''.join(f'<li>{tm(x)}<div>{h(x)}{p(x) if len(X) < 10 else ""}</div>{small(root, x)}</li>' for x in col) + '</ul></section></div><div class="w"><section id="pop" class="pop" hidden><h2>Kóp oqılǵan</h2><ol></ol></section><section id="rep" class="pop" hidden><h2>Ay xabarshıları</h2><ol></ol></section>'
        for i in range(0, len(left), 3): b += '<div class="row">' + ''.join(card(x) for x in left[i:i+3]) + '</div>'
        out['/'] = page('/', 'ÁLEM 24: qaraqalpaq tilindegi dúnya jańalıqları', 'Qaraqalpaqstan, Ózbekstan, Orta Aziya hám dúnya jańalıqları qaraqalpaq tilinde: siyasat, ekonomika, sport, densawlıq hám ilim.', b + roundup.home(root, X) + JOIN + '<p id="cred" class="cred" hidden></p></div></main>', today, home=True, extra=size(root, '/img/alem24.jpg'))
    EMPTY = '<p class="none">Bul bólimniń dáslepki jańalıqları jaqında shıǵadı.</p>'
    def listing(path, name, xs, cur, tags='', back='', desc=None):
        out[path] = page(path, f'{name} | ÁLEM 24', desc or f'«{name}» bóliminiń sońǵı jańalıqları qaraqalpaq tilinde.', strip(X) + f'<main id="main" class="w pg">{back}<h1>{name}</h1>{tags}' + (''.join(card(x, True, 'h2') for x in xs[:60]) or EMPTY) + JOIN + '</main>', today, cur=cur)
    for n, s in SECTIONS.items():
        xs = [x for x in X if x['section'] == n or n in x['also']]; tags = ''
        if n == 'Qaraqalpaqstan':      # a district gets its button and its page with its first story
            have = [d for d in DISTRICTS if any(x.get('district') == d for x in xs)]
            def bar(cur): return '<nav class="ds" aria-label="Rayonlar"><ul>' + ''.join(f'<li><a href="/{s[0]}/{a}"{" aria-current=page" if d == cur else ""}>{d}</a></li>' for d, a in [('Barlıǵı', '')] + [(d, DISTRICTS[d] + '/') for d in have]) + '</ul></nav>'
            if have: tags = bar('Barlıǵı')
            for d in have: listing(f'/{s[0]}/{DISTRICTS[d]}/', d, [x for x in xs if x.get('district') == d], n, bar(d), back=f'<p class="s"><a href="/{s[0]}/">{n}</a></p>')
        listing(f'/{s[0]}/', n, xs, n, tags)
    for t, xs in many.items(): listing(f'/tema/{tag_slug(t)}/', t, xs, None, back='<p class="s">Tema</p>', desc=f'«{t}» temasındaǵı jańalıqlar qaraqalpaq tilinde.')
    out['/keyin-oqiw/'] = page('/keyin-oqiw/', 'Keyin oqıw | ÁLEM 24', 'Keyin oqıw ushın saqlanǵan jańalıqlarıńız.', strip(X) + '<main id="main" class="w pg"><h1>Keyin oqıw</h1><p class="none">Házirshe saqlanǵan jańalıq joq. Jańalıqtı ashıp, «Keyin oqıw» túymesin basıń: ol usı jerde turadı.</p><ul id="kept" class="kept"></ul><p class="cred">Bul dizim tek usı qurılmada saqlanadı.</p></main>', today, extra='<meta name="robots" content="noindex">')
    for x in X:
        near = lambda y: (-len(set(y['tags']) & set(x['tags'])), not (x.get('district') and y.get('district') == x['district']), y['section'] != x['section'])      # the same topic, then the same district, then the same section; the newest first
        more = sorted((y for y in X if y is not x), key=near)[:3]; kin = any(near(y)[0] or not near(y)[1] for y in more); link = SITE + url(x)
        share = 'https://t.me/share/url?url=' + U.quote(link, safe='') + '&text=' + U.quote(x['title']); whats = 'https://wa.me/?text=' + U.quote(x['title'] + '\n' + link, safe='')
        mins = max(1, round(len(' '.join(x['body']).split()) / 160)); tema = [t for t in x['tags'] if t in many]
        tema = '<p class="tm">Tema: ' + ', '.join(f'<a href="/tema/{tag_slug(t)}/">{e(t)}</a>' for t in tema) + '</p>' if tema else ''
        talk = f'<p class="act"><a href="{TG}/{x["talk"]}">Telegramda pikir qaldırıw</a></p>' if x['talk'] else ''
        sec = SECTIONS[x['section']][0]; dist = f' <a href="/{sec}/{DISTRICTS[x["district"]]}/">{x["district"]}</a>' if x.get('district') else ''
        b = strip(X, x) + f'<main id="main"><article class="story" data-slug="{x["slug"]}"><p class="s"><a href="/{sec}/">{x["section"]}</a>{dist}{"".join(f' <a href="/{SECTIONS[s][0]}/">{s}</a>' for s in x["also"])}</p><h1>{e(x["title"])}</h1><p class="sum">{e(x["summary"])}</p><div class="meta"><time datetime="{iso(x)}">{when(x)}, Tashkent waqtı</time><span>Oqıw waqtı: {mins} minut</span><span id="seen" class="seen" hidden></span><button type="button" id="keep" hidden>Keyin oqıw</button></div>{ph(x, True, True)}<div class="txt">' + ''.join(f'<p>{e(q)}</p>' for q in x['body']) + f'</div>{tema}{talk}{TGBOX}<section class="src"><h2>Derekler</h2><ul>' + ''.join(f'<li><a href="{e(s["link"])}">{e(s["name"])}</a></li>' for s in x['sources']) + f'</ul></section><div class="act"><b>Bólisiw:</b><a href="{e(share)}">Telegram</a><a href="{e(whats)}">WhatsApp</a><button type="button" id="copy" hidden>Siltemeni kóshiriw</button></div></article><section class="w more"><h2>' + ('Baylanıslı jańalıqlar' if kin else 'Basqa jańalıqlar') + '</h2><div class="row">' + ''.join(card(y) for y in more) + '</div></section></main>'
        out[url(x)] = page(url(x), x['title'], x['summary'], b, today, img=x['card'], kind='article', extra=f'<meta property="article:published_time" content="{iso(x)}">' + size(root, x['card']))
    old = f'{root}/biz-haqqimizda/index.html'      # the text of this page is written by hand; the rest is made here
    if os.path.exists(old): out['/biz-haqqimizda/'] = page('/biz-haqqimizda/', 'Biz haqqımızda | ÁLEM 24', 'ÁLEM 24 haqqında hám baylanıs maǵlıwmatları.', re.search(r'<main.*?</main>', open(old, encoding='utf-8').read(), re.S)[0], today)
    out['/qupiyaliq/'] = page('/qupiyaliq/', 'Qupıyalıq | ÁLEM 24', 'ÁLEM 24 oqırmanlardıń jeke maǵlıwmatları menen qalay isleydi.', PRIVACY, today)
    roundup.add(root, X, out, today)      # ROUNDUP
    keep = {n for x in X for n in cyr.names(x)}; own = {k: v for x in reversed(X) for k, v in (x.get('cyr') or {}).items()}
    for path, text in out.items():
        for to, t in ((path, text), ('/kr' + path, cyrillic(text, path, keep, own))):
            os.makedirs(root + to, exist_ok=True); open(root + to + 'index.html', 'w', encoding='utf-8').write(t)
    c = lambda t: cyr.cyr(t, keep, own)
    for to, xs in (('', [[x['title'], url(x), x['summary']] for x in X]), ('/kr', [[c(x['title']), '/kr' + url(x), c(x['summary'])] for x in X])): json.dump(xs, open(root + to + '/search.json', 'w', encoding='utf-8'), ensure_ascii=False)
    mod = {url(x): f'<lastmod>{iso(dict(x, date=x.get("updated") or x["date"]))}</lastmod>' for x in X}
    open(root + '/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{SITE}{a}{q}</loc>{mod.get(q, "")}</url>' for q in out if q != '/keyin-oqiw/' for a in ('', '/kr')) + '</urlset>')
    return X

def refresh(root):
    """404.html is written by hand: give it the current footer. It has no alphabet script: that would run in circles on a page that does not exist. Founder and editor are left out for now (Alimbek, 28 Dec 2026)."""
    import os, re
    for f in ('404.html',):
        p = f'{root}/{f}'
        if not os.path.exists(p): continue
        t = open(p, encoding='utf-8').read()
        n = re.sub(r'<footer>.*?</footer>', lambda _: FOOT, t, flags=re.S); n = re.sub(r'(<nav aria-label="Bólimler"><ul>).*?(</ul></nav>)', lambda k: k[1] + NAV() + k[2], n, flags=re.S); n = re.sub(r'<p>Tiykarın salıwshı[^<]*</p>', '', n)
        if n != t: open(p, 'w', encoding='utf-8').write(n)
