"""Story format rules, and the exact Telegram text. The same file is in both repositories."""
import re, html, yaml
SECTIONS = {'Dúnya': ('dunya', '🌍', 'Dúnya'), 'Siyasat': ('siyasat', '🏛', 'Siyasat'), 'Ekonomika': ('ekonomika', '📈', 'Ekonomika'),
            'Sport': ('sport', '🏆', 'Sport'), 'Ilim hám texnologiya': ('ilim', '🔬', 'IlimTexnologiya')}
FIELDS = ['title', 'summary', 'section', 'date', 'updated', 'image_url', 'image_position', 'image_caption', 'image_author', 'image_license',
          'image_license_link', 'sources', 'telegram_text', 'status']
FREE = re.compile(r'^(CC0( 1\.0)?|CC BY(-SA)? [1-4]\.0|Public domain)$', re.I)
RESERVED = {'dunya', 'siyasat', 'ekonomika', 'sport', 'ilim', 'biz-haqqimizda', 'img', 'fonts'}

def parse(text):
    parts = text.split('---\n', 2)
    if len(parts) != 3 or parts[0].strip(): raise ValueError('the file does not start with a field block')
    m = yaml.safe_load(parts[1])
    if not isinstance(m, dict): raise ValueError('the fields cannot be read')
    m['body'] = [p.strip() for p in parts[2].strip().split('\n\n') if p.strip()]
    return m

def problems(slug, m):
    """Every reason why this story may not be published. Empty list = fine."""
    out = []; s = lambda k: str(m.get(k) or '').strip()
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', slug) or slug in RESERVED: out.append('bad file name')
    for k in ('title', 'summary', 'section', 'date', 'telegram_text'):
        if not s(k): out.append(f'{k} is empty')
    if len(s('title')) > 80: out.append('title is over 80 letters')
    if m.get('section') not in SECTIONS: out.append('unknown section')
    if not re.fullmatch(r'\d{4}-\d\d-\d\d \d\d:\d\d', s('date')): out.append('bad date')
    src = m.get('sources') or []
    if len(src) < 2: out.append('fewer than 2 sources')
    if any(not re.match(r'https://', str(x.get('link'))) or not x.get('name') for x in src): out.append('a source has no name or https link')
    if len({re.sub(r'^https://(www\.)?([^/]+).*', r'\2', str(x.get('link'))) for x in src}) < min(2, len(src)): out.append('the sources are on one website')
    words = len(' '.join(m['body']).split())
    if not 150 <= words <= 300: out.append(f'the text has {words} words')
    if s('image_url'):
        if not s('image_url').startswith('https://'): out.append('photo link is not https')
        for k in ('image_caption', 'image_author', 'image_license_link'):
            if not s(k): out.append(f'{k} is empty')
        if not FREE.match(s('image_license')): out.append('photo licence is not on the free list')
    if re.search(r'[<>]|https?://', s('title') + s('telegram_text')): out.append('link or code in the title or Telegram text')
    if 'ÚLGI' in s('title') + s('summary') + ' '.join(m['body']): out.append('this is a sample')
    if len(telegram(slug, m, plain=True)) > 1000: out.append('Telegram post is too long')
    return out

def telegram(slug, m, plain=False):
    _, emoji, tag = SECTIONS.get(m.get('section'), ('', '', ''))
    e = (lambda x: x) if plain else (lambda x: html.escape(str(x), quote=False))
    names = []
    for x in m.get('sources') or []:
        n = str(x.get('name')).split(' (')[0]
        if n not in names: names.append(n)
    title = m.get('title') if plain else f'<b>{e(m.get("title"))}</b>'
    return f'{emoji} #{tag}\n\n{title}\n\n{e(m.get("telegram_text"))}\n\nDerek: {e(", ".join(names[:2]))}\nTolıq oqıw: https://alem24.uz/{slug}/\n\n@alem24_uz'
