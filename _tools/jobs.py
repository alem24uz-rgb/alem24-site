"""The page /jumis/ (Alimbek, 30 Dec 2026): the vacancies of his Telegram channel «Qaraqalpaqstan Jumıs» (t.me/qqjumis), asked for once an hour from its public page. The link stands in the menu only while there are vacancies."""
import datetime as D, html, json, os, re
TZ = D.timezone(D.timedelta(hours=5)); PATH = '/jumis/'; FILE = '/_state/jobs.json'; CH = 'https://t.me/qqjumis'; BOT = 'https://t.me/qqjumis_bot'; KEEP = 30      # days
MO = 'yanvar fevral mart aprel may iyun iyul avgust sentyabr oktyabr noyabr dekabr'.split()
def read(t, now):
    out = []
    for m in re.split(r'(?=<div class="tgme_widget_message_wrap)', t)[1:]:
        n = re.search(r'data-post="qqjumis/(\d+)"', m); at = re.findall(r'<time[^>]*datetime="([^"]+)"', m); x = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', m, re.S)
        if not (n and at and x) or 'service_message' in m[:400] or int(n[1]) <= 5: continue
        text = re.sub(r'<br\s*/?>', '\n', x[1]); text = html.unescape(re.sub(r'<[^>]+>', '', text)); text = re.sub(r'\n{3,}', '\n\n', text).strip(); low = text.casefold()
        if '#' not in text or 'xızmetker tabıldı' in low or 'хызметкер табылды' in low: continue      # every vacancy has hashtags; a closed one says so
        if now - D.datetime.fromisoformat(at[-1]) > D.timedelta(days=KEEP): continue
        out.append({'n': int(n[1]), 'at': D.datetime.fromisoformat(at[-1]).astimezone(TZ).isoformat(timespec='minutes'), 'text': text[:1500]})
    return sorted(out, key=lambda x: -x['n'])
def update(root, get, now):
    f = root + FILE; old = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
    if old and now - D.datetime.fromisoformat(old['tried']) < D.timedelta(minutes=55): return False
    try:
        t = get('https://t.me/s/qqjumis'); t = t.decode('utf-8') if isinstance(t, bytes) else t
        if 'tgme_channel_info' not in t: raise ValueError('not the channel')
        jobs = read(t, now)
    except Exception as x:
        print('The vacancies were not renewed:', type(x).__name__); jobs = old.get('jobs', [])
    os.makedirs(os.path.dirname(f), exist_ok=True); json.dump({'tried': now.isoformat(timespec='minutes'), 'jobs': jobs}, open(f, 'w', encoding='utf-8'), ensure_ascii=False); return not old or jobs != old.get('jobs')
def have(root):
    f = root + FILE; return os.path.exists(f) and bool(json.load(open(f, encoding='utf-8'))['jobs'])
CSS = '''<style>.jb{max-width:860px;padding-bottom:56px}.jb h1{margin-bottom:20px}.jb :is(.bx,.jl,.at){font-family:"Libre Franklin",Arial,sans-serif}.jb .at{font-size:18px;line-height:1.5;margin:0 0 24px}.jb .bx{background:var(--mast);color:#fff;border-radius:4px;padding:26px 28px;margin:0 0 34px}.jb .bx h2{color:#fff;font-size:25px;margin:0 0 6px}.jb .bx p{font-size:17px;line-height:1.5;margin:0 0 18px;color:#d5e1f5}.jb .bx a{display:inline-flex;align-items:center;min-height:50px;padding:0 20px;border-radius:4px;font-weight:700;font-size:17px;text-decoration:none;background:#ffb067;color:#0b2146;margin:0 10px 10px 0}.jb .bx a+a{background:none;color:#fff;box-shadow:inset 0 0 0 1px #fff}
.jb .jl{list-style:none;margin:0 0 30px;padding:0}.jb .jl li{display:block;border:0;border-bottom:1px solid var(--line);padding:22px 0}.jb .jl p{white-space:pre-line;overflow-wrap:anywhere;font-size:17px;line-height:1.5;margin:0 0 10px}.jb .jl p.top{font-weight:700;font-size:21px;line-height:1.3}.jb .jl a{color:var(--blue);font-weight:600}.jb .jl time{color:var(--mut);font-size:15px;margin-right:16px}</style>'''
def body(jobs):
    def one(x):
        a = D.datetime.fromisoformat(x['at']); e = html.escape(x['text']).split('\n', 1); e[0] = f'<p class="top">{e[0]}</p>'
        return f'<li>{e[0]}' + (f'<p>{e[1].strip()}</p>' if len(e) > 1 else '') + f'<time datetime="{x["at"]}">{a.day}-{MO[a.month-1]}</time><a href="{CH}/{x["n"]}">Telegramda ashıw</a></li>'
    L = f'<ul class="jl">{"".join(map(one, jobs))}</ul>' if jobs else '<p class="at">Házirshe jańa vakansiya joq. Olar «Qaraqalpaqstan Jumıs» kanalında shıqqanda, usı jerde de payda boladı.</p>'
    return CSS + f'<main id="main" class="w pg jb"><h1>Jumıs orınları</h1><p class="at">Nókis hám rayonlardaǵı bos jumıs orınları.</p>{L}<section class="bx"><h2>Xızmetker kerek pe?</h2><p>Vakansiyańızdı bot arqalı biypul jiberiń. Tekserilgennen keyin kanalda hám usı bette shıǵadı.</p><a href="{BOT}">Vakansiya jiberiw</a><a href="{CH}">Kanaldı ashıw</a></section></main>'
def add(root, out, page, today):
    f = root + FILE
    if os.path.exists(f): J = json.load(open(f, encoding='utf-8'))['jobs']; out[PATH] = page(PATH, 'Jumıs orınları: Nókis hám Qaraqalpaqstan | ÁLEM 24', 'Nókis hám Qaraqalpaqstan rayonlarındaǵı bos jumıs orınları, qaraqalpaq tilinde.', body(J), today, extra='' if J else '<meta name="robots" content="noindex">')
