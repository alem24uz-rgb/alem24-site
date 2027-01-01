"""The Fix button (Alimbek, 1 Jan 2027): he changes a word in a story that is already published, on the website and in the channel at once.
He picks the story, writes «old = new» in either alphabet, sees what will be changed, and presses Change. Only he is heard.
State, in _state/queue.json (public): fixing {slug, at}. The words themselves are never saved there: they stand in the bot's own message with the button."""
import datetime as D, html, os, re
import cyr
e = lambda t: html.escape(str(t), quote=False)
FIX = '✏️ Fix'; FIELDS = {'title': 'title', 'summary': 'summary', 'telegram_text': 'Telegram text', 'question': 'question to the readers', 'image_caption': 'words under the photo'}
CYR = re.compile('[А-Яа-яЁёӘәҒғҚқҢңӨөҮүЎўҲҳ]'); WORD = re.compile(r"[\w'’ʼ-]+")
BACK = {v: k for k, v in cyr.ONE.items()} | dict(ш='sh', ч='ch', щ='shch', я='ya', ю='yu', ё='yo', э='e', ь='', ъ='')
def latin(t):
    def one(c):
        s = BACK.get(c.lower(), c); return s if c == c.lower() else 'Í' if s == 'ı' else s[:1].upper() + s[1:]
    return ''.join(map(one, t))
def own(m): return cyr.names(m), m.get('cyr')
def split(text):
    """The parts of the file that people read: [(field or 'text', start, end)]. Links, names of sources and dates are never touched."""
    head = text.split('---\n', 2); at = len(head[0]) + 4; out = []
    for line in head[1].splitlines(True):
        k = re.match(r'(\w+): *', line)
        if k and k[1] in FIELDS: out.append((k[1], at + k.end(), at + len(line.rstrip('\n'))))
        at += len(line)
    return out + [('text', at + 4, len(text))]
def find(text, m, old):
    """Every place where the old words stand as whole words: [(field, start, end)]."""
    low, out = cyr.low, []; n = len(WORD.findall(old)); same = (lambda s: cyr.cyr(s, *own(m)).lower() == old.lower()) if CYR.search(old) else (lambda s: low(s) == low(old))
    if not n: return []
    first, last = WORD.search(old), list(WORD.finditer(old))[-1]; a, b = first.start(), len(old) - last.end()      # signs before and after the words, such as « and .
    for f, i, j in split(text):
        W = list(WORD.finditer(text, i, j)); k = 0
        while k + n <= len(W):
            x, y = W[k].start() - a, W[k + n - 1].end() + b
            if x >= i and y <= j and same(text[x:y]): out.append((f, x, y)); k += n
            else: k += 1
    return out
def change(text, places, new):
    for _, x, y in reversed(places):
        was = text[x:y]; w = new[:1].upper() + new[1:] if was[:1].isupper() and not new[:1].isupper() else new
        text = text[:x] + w + text[y:]
    return text

def read(pub, slug): return open(f'{pub.root}/_stories/{slug}.md', encoding='utf-8').read()
def ok(pub, slug): return (pub.st['stories'].get(slug) or {}).get('state') in ('posted', 'site only')
def start(pub, keys):
    from desk import title
    L = sorted(((r['since'], s) for s, r in pub.st['stories'].items() if r.get('state') == 'posted' and len(s) < 58), reverse=True)[:10]
    if not L: pub.io.menu('There is no published story yet.', keys=keys); return
    pub.io.menu('✏️ <b>Which story has the mistake?</b>\n\n' + '\n\n'.join(f'<b>{i}.</b> {e(title(pub, s))}' for i, (_, s) in enumerate(L, 1)) + '\n\nAn older story? Write <b>fix</b> and the link of the post, for example: fix t.me/alem24_uz/189',
                rows=[[(f'✏️ {i}', f'f:s:{s}') for i, (_, s) in enumerate(L, 1)][k:k+5] for k in range(0, len(L), 5)])
def pick(pub, slug):
    from desk import title
    if not ok(pub, slug): return 'This story is not published, so there is nothing to fix.'
    pub.st['fixing'] = {'slug': slug, 'at': pub.io.now().isoformat(timespec='minutes')}; pub.save('A story is being fixed')
    pub.io.menu(f'✏️ {e(title(pub, slug))}\n\nNow write the wrong word, then = and the right word. For example:\n<b>сиздиң = сизиң</b>\n\nYou can write a few words together. Both alphabets are fine.'); return None
def word(pub, t, keys):
    """A message of his. True if it was about fixing."""
    t = (t or '').strip(); say = lambda x: pub.io.menu(x, keys=keys)
    k = re.match(r'(?i)fix\b[: ]*(.*)$', t)
    if k and '=' not in t:
        x = re.search(r'alem24_uz/(\d+)', k[1]) or re.fullmatch(r'(\d+)', k[1].strip()); y = re.search(r'alem24\.uz/(?:kr/)?([a-z0-9-]+)', k[1])
        slug = next((s for s, r in pub.st['stories'].items() if x and r.get('message') == int(x[1])), y and y[1])
        if not k[1]: start(pub, keys)
        elif not slug or not ok(pub, slug): say('⚠️ I did not find this story. Please send the link of the post or of the page after the word fix.')
        else: pick(pub, slug)
        return True
    f = pub.st.get('fixing')
    if not f or pub.io.now() - D.datetime.fromisoformat(f['at']) > D.timedelta(hours=1): return False
    p = [x.strip() for x in re.split(r'\s*(?:=|→|->)\s*', re.sub(r'(?i)^fix\b[: ]*', '', t))]
    if len(p) != 2: return False
    slug, (old, new) = f['slug'], p
    if not all(p) or max(map(len, p)) > 200 or re.search(r'[«»"<>\\#\n@{}]|https?:|www\.', old + new): say('⚠️ Please write only words: the wrong one, then = and the right one. No links, and none of these signs: « » " # @'); return True
    text = read(pub, slug); from story import parse; m = parse(text); P = find(text, m, old)
    if not P: say(f'⚠️ I did not find «{e(old)}» in this story. Please copy it exactly as it stands there, whole words.'); return True
    lo = text[P[0][1]:P[0][2]]; ln = latin(new) if CYR.search(new) else new
    if CYR.search(new) and cyr.cyr(ln, *own(m)).lower() != new.lower(): say(f'⚠️ I cannot turn «{e(new)}» into Latin letters for sure. Please write the right word in Latin letters, for example: {e(old)} = siziń'); return True
    bad = trouble(slug, text, change(text, P, ln))
    if bad: say(f'⚠️ This change is not possible: {e(bad)}'); return True
    if change(text, P, ln) == text: say('These two are the same. Nothing to change.'); return True
    where = ', '.join(dict.fromkeys(FIELDS.get(f, 'text of the page') for f, *_ in P)); c = lambda x: e(cyr.cyr(x, *own(m)))
    pub.io.menu(f'✏️ <b>Change this?</b>\n«{e(lo)}» → «{e(ln)}»\n{c(lo)} → {c(ln)}\n\nPlaces: {len(P)} ({where})', rows=[[('✅ Change', f'f:y:{slug}'), ('❌ No', f'f:n:{slug}')]]); return True
def trouble(slug, text, new):
    from story import parse, problems
    try: m = parse(new)
    except Exception: return 'the story cannot be read after it'
    return '; '.join(x for x in problems(slug, m) if x not in problems(slug, parse(text)))

def press(pub, what, slug, shown):
    """shown: the words of the message with the button. The change is exactly what he read there."""
    if what == 's': return pick(pub, slug)
    if what == 'n': pub.st.pop('fixing', None); pub.save('Nothing was fixed'); return 'OK, nothing is changed.'
    k = re.search(r'«([^»]+)» → «([^»]+)»', shown or '')
    if what != 'y' or not k or not ok(pub, slug): return 'This button is old. Please press Fix again.'
    from story import card, parse, post; import desk, pages, pictures
    text = read(pub, slug); m = parse(text); P = find(text, m, k[1])
    if not P: return 'This word is not in the story any more.'
    new = change(text, P, k[2]); bad = trouble(slug, text, new)
    if bad: return f'⚠️ This change is not possible: {bad}'
    n = parse(new); r = pub.st['stories'][slug]; img = None; photo, blue = f'{pub.root}/img/{slug}.jpg', f'{pub.root}/img/{slug}-card.jpg'
    if n['title'] != m['title'] and not os.path.exists(photo):      # the title stands on the blue picture too
        pictures.save_card(pub.root, n['title'], n['section'], blue); pictures.save_card(pub.root, *card(n), blue[:-4] + '-kr.jpg')
        if not os.path.exists(f'{pub.root}/img/{slug}.mp4'): img = blue[:-4] + '-kr.jpg'
    with open(f'{pub.root}/_stories/{slug}.md', 'w', encoding='utf-8') as f: f.write(new)
    page = any(f not in ('telegram_text', 'question') for f, *_ in P)
    if page: pages.build(pub.root, pub.io.now().strftime('%Y-%m-%d')); r['proof'] = pub.io.now().isoformat(timespec='seconds')
    r['edited'] = True; pub.st.pop('fixing', None); pub.save(f'Publish {slug}')
    site = f'The website shows it in about two minutes: https://alem24.uz/kr/{slug}/' if page else 'These words do not stand on the website, so nothing changed there.'
    if not r.get('message') or post(slug, n) == post(slug, m) and not img: return f'✅ Fixed. {site}\nThe post in the channel did not need a change.'
    try: pub.io.change(r['message'], img, (desk.URGENT if r.get('urgent') else '') + post(slug, n))
    except Exception as x: print('Fix:', x); return f'⚠️ The post in the channel was NOT changed. Please change the word there by hand: https://t.me/{pub.cfg["channel"][1:]}/{r["message"]}\n{site}'
    return f'✅ Fixed in the channel: https://t.me/{pub.cfg["channel"][1:]}/{r["message"]}\n{site}' + ('\nThis story was posted twice. The second post still has the old word.' if pub.st.get('again', {}).get(slug) == 'posted' else '')
def asked(pub):
    """Words that he asked Claude to correct (config.json: fixes [[number, story, old, new]]). Each one is done once."""
    done = pub.st.setdefault('fixed', []) if pub.cfg.get('fixes') else []
    for k, slug, old, new in pub.cfg.get('fixes') or []:
        if k in done: continue
        done.append(k); pub.save(f'Correction {k}')
        say = press(pub, 'y', slug, f'«{old}» → «{new}»'); pub.io.tell(f'«{old}» → «{new}»\n{say}')
