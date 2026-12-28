"""Builds every page of alem24.uz from _stories/*.md. Colours and layout are in style.css."""
import html, os, glob, urllib.parse as U
from story import parse, SECTIONS
SITE = 'https://alem24.uz'; e = html.escape
MO = 'yanvar fevral mart aprel may iyun iyul avgust sentyabr oktyabr noyabr dekabr'.split()
TG = 'https://t.me/alem24_uz'
url = lambda x: f'/{x["slug"]}/'
iso = lambda x: x['date'].replace(' ', 'T') + '+05:00'
def when(x): y, m, d = x['date'][:10].split('-'); return f'{int(d)}-{MO[int(m)-1]} {y}-jıl, {x["date"][11:]}'
def tm(x): return f'<time datetime="{iso(x)}">{x["date"][11:]}</time>'
def h(x, t='h3'): return f'<{t}><a href="{url(x)}">{e(x["title"])}</a></{t}>'
def p(x): return f'<p>{e(x["summary"])}</p>'
def ph(x, eager=False, lic=False):
    if not x.get('photo'): return ''
    who = f'{e(x["image_author"])} / '
    cap = f'{e(x["image_caption"])}. Foto: {who}<a href="{e(x["image_license_link"])}">{e(x["image_license"])}</a>' if lic else f'Foto: {who}{e(x["image_license"])}'
    return (f'<figure class="ph"><img src="{e(x["photo"])}" alt="{e(x["image_caption"])}" width="960" height="640" style="object-position:{e(x.get("image_position") or "50%")}" '
            f'{"fetchpriority=high" if eager else "loading=lazy"}><figcaption>{cap}</figcaption></figure>')
def card(x, summ=False, t='h3'):
    return f'<article class="st{"" if x.get("photo") else " nop"}">{ph(x)}<div>{h(x, t)}{p(x) if summ or not x.get("photo") else ""}{tm(x)}</div></article>'
JOIN = f'<p class="join">Jańalıqlardı Telegramda da oqıń: <a href="{TG}">t.me/alem24_uz</a></p>'
TGBOX = f'<aside class="tgb"><p>Jańalıqlardı Telegramda da oqıń</p><a href="{TG}">Kanalǵa qosılıw</a></aside>'
FOOT = f'''<footer><div class="w"><p class="fl">ÁLEM 24</p><ul><li><a href="/biz-haqqimizda/">Biz haqqımızda</a></li><li><a href="{TG}">Telegram</a></li><li><a href="mailto:alem24.uz@gmail.com">alem24.uz@gmail.com</a></li></ul>
</div></footer>'''
def page(path, title, desc, body, today, cur=None, home=False, img='/img/alem24.jpg', kind='website', extra=''):
    c = SITE + path; d, m, y = int(today[8:10]), MO[int(today[5:7])-1], today[:4]; t = 'h1' if home else 'p'
    nav = ''.join(f'<li><a href="/{s[0]}/"{" aria-current=page" if n == cur else ""}>{n}</a></li>' for n, s in SECTIONS.items())
    im = img if img.startswith('http') else SITE + img
    return f'''<!DOCTYPE html>
<html lang="kaa"><head><meta charset="utf-8"><title>{e(title)}</title><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{e(desc)}"><link rel="canonical" href="{c}">
<meta property="og:site_name" content="ÁLEM 24"><meta property="og:type" content="{kind}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{c}"><meta property="og:image" content="{e(im)}"><meta name="twitter:card" content="summary_large_image">{extra}
<link rel="icon" href="/icon.svg"><link rel="stylesheet" href="/fonts.css" media="print" onload="this.media='all'"><noscript><link rel="stylesheet" href="/fonts.css"></noscript><link rel="stylesheet" href="/style.css"></head><body><a class="skip" href="#main">Tiykarǵı mazmunǵa ótiw</a>
<header><div class="top"><div class="w"><time id="d" datetime="{today}">{d}-{m}<span> {y}-jıl</span></time><a class="tg" href="{TG}">Telegram</a><form role="search" action="/"><label class="vh" for="q">Izlew</label><input id="q" name="q" type="search" placeholder="Izlew" autocomplete="off"><button>Izlew</button><span role="status"></span></form></div></div><div class="mast"><div class="w"><{t} class="logo"><a href="/" aria-label="ÁLEM 24, bas bet">ÁLEM&nbsp;<span>24</span></a></{t}><nav aria-label="Bólimler"><ul>{nav}</ul></nav></div></div></header>
{body}
{FOOT}<script src="/site.js"></script></body></html>'''
def load(root):
    xs = []
    for f in glob.glob(f'{root}/_stories/*.md'):
        x = parse(open(f, encoding='utf-8').read()); x['slug'] = os.path.basename(f)[:-3]
        if x.get('status') != 'approved': continue
        local = f'/img/{x["slug"]}.jpg'
        x['photo'] = local if os.path.exists(root + local) else (x.get('image_url') or '')
        x['card'] = x['photo'] or f'/img/{x["slug"]}-card.jpg'
        xs.append(x)
    return sorted(xs, key=lambda x: (x['date'], -int(x.get('order') or 0), x['slug']), reverse=True)
def build(root, today):
    X = load(root); out = {}
    if X:
        lead = next((x for x in X[:4] if x['photo']), X[0]); rest = [x for x in X[:12] if x is not lead]
        col = sorted(rest, key=lambda x: bool(x['photo']))[:2]; left = [x for x in rest if x not in col]
        b = f'<section id="r" class="w res" hidden aria-label="Izlew nátiyjeleri"><div><p role="status"></p><button type="button">Jabıw</button></div><ul></ul></section><main id="main" class="few"><div class="front"><article class="lead{"" if lead["photo"] else " nop"}">{ph(lead, True)}{h(lead, "h2")}{p(lead)}</article><section class="latest"><h2>Sońǵı jańalıqlar</h2><ul class="list">' + ''.join(f'<li>{tm(x)}<div>{h(x)}{p(x)}</div></li>' for x in col) + '</ul></section></div><div class="w">'
        for i in range(0, len(left), 3): b += '<div class="row">' + ''.join(card(x) for x in left[i:i+3]) + '</div>'
        out['/'] = page('/', 'ÁLEM 24: qaraqalpaq tilindegi dúnya jańalıqları', 'Dúnya, siyasat, ekonomika, sport hám ilim jańalıqları qaraqalpaq tilinde.', b + JOIN + '</div></main>', today, home=True)
    for n, s in SECTIONS.items():
        xs = [x for x in X if x['section'] == n]
        out[f'/{s[0]}/'] = page(f'/{s[0]}/', f'{n} | ÁLEM 24', f'«{n}» bóliminiń sońǵı jańalıqları qaraqalpaq tilinde.', f'<main id="main" class="w pg"><h1>{n}</h1>' + ''.join(card(x, True, 'h2') for x in xs) + JOIN + '</main>', today, cur=n)
    for x in X:
        more = sorted((y for y in X if y is not x), key=lambda y: y['section'] != x['section'])[:3]; link = SITE + url(x)
        share = 'https://t.me/share/url?url=' + U.quote(link, safe='') + '&text=' + U.quote(x['title'])
        b = f'<main id="main"><article class="story"><p class="s"><a href="/{SECTIONS[x["section"]][0]}/">{x["section"]}</a></p><h1>{e(x["title"])}</h1><p class="sum">{e(x["summary"])}</p><time datetime="{iso(x)}">{when(x)}, Tashkent waqtı</time>{ph(x, True, True)}<div class="txt">' + ''.join(f'<p>{e(q)}</p>' for q in x['body']) + f'</div>{TGBOX}<section class="src"><h2>Derekler</h2><ul>' + ''.join(f'<li><a href="{e(s["link"])}">{e(s["name"])}</a></li>' for s in x['sources']) + f'</ul></section><div class="act"><a href="{e(share)}">Telegramda bólisiw</a><button type="button" id="copy" hidden>Siltemeni kóshiriw</button></div></article><section class="w more"><h2>Basqa jańalıqlar</h2><div class="row">' + ''.join(card(y) for y in more) + '</div></section></main>'
        out[url(x)] = page(url(x), x['title'], x['summary'], b, today, img=x['card'], kind='article', extra=f'<meta property="article:published_time" content="{iso(x)}">')
    for path, text in out.items():
        os.makedirs(root + path, exist_ok=True); open(root + path + 'index.html', 'w', encoding='utf-8').write(text)
    open(root + '/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{SITE}{q}</loc></url>' for q in out) + '</urlset>')
    return X

def refresh(root):
    """404.html and biz-haqqimizda/ are written by hand: give them the current footer. Founder and editor are left out for now (Alimbek, 28 Dec 2026)."""
    import os, re
    for f in ('404.html', 'biz-haqqimizda/index.html'):
        p = f'{root}/{f}'
        if not os.path.exists(p): continue
        t = open(p, encoding='utf-8').read()
        n = re.sub(r'<footer>.*?</footer>', lambda _: FOOT, t, flags=re.S); n = re.sub(r'<p>Tiykarın salıwshı[^<]*</p>', '', n)
        if n != t: open(p, 'w', encoding='utf-8').write(n)
