"""Story format rules, and the exact Telegram text. The same file is in both repositories."""
import re, html, yaml
import cyr
SECTIONS = {'Qaraqalpaqstan': ('qaraqalpaqstan', '📍', 'Qaraqalpaqstan'), 'Ózbekstan': ('ozbekstan', '🏙', 'Ózbekstan'), 'Orta Aziya': ('orta-aziya', '🗺', 'OrtaAziya'),
            'Dúnya': ('dunya', '🌍', 'Dúnya'), 'Siyasat': ('siyasat', '🏛', 'Siyasat'), 'Ekonomika': ('ekonomika', '📈', 'Ekonomika'),
            'Sport': ('sport', '🏆', 'Sport'), 'Densawlıq': ('densawliq', '🩺', 'Densawlıq'), 'Paydalı': ('paydali', '💡', 'Paydalı'),
            'Ilim hám texnologiya': ('ilim', '🔬', 'IlimTexnologiya')}
# Only for the section Qaraqalpaqstan: the district where it happened. Nókis is the city; Nókis rayonı is the district around it (centre Aqmańǵıt), decided by Alimbek on 30 Dec 2026. The second word is the web address.
DISTRICTS = {'Nókis': 'nokis', 'Nókis rayonı': 'nokis-rayoni', 'Ámiwdárya': 'amiwdarya', 'Beruniy': 'beruniy', 'Bozataw': 'bozataw', 'Ellikqala': 'ellikqala', 'Kegeyli': 'kegeyli', 'Moynaq': 'moynaq',
             'Qanlıkól': 'qanlikol', 'Qaraózek': 'qaraozek', 'Qońırat': 'qonirat', 'Shımbay': 'shimbay', 'Shomanay': 'shomanay', 'Taqıyatas': 'taqiyatas',
             'Taxtakópir': 'taxtakopir', 'Tórtkúl': 'tortkul', 'Xojeli': 'xojeli'}
FIELDS = ['title', 'summary', 'section', 'date', 'updated', 'image_url', 'image_position', 'image_caption', 'image_author', 'image_license',
          'image_license_link', 'sources', 'telegram_text', 'question', 'topic', 'tags', 'video', 'status']
TUBE = re.compile(r'https://(?:www\.youtube\.com/(?:watch\?v=|shorts/)|youtu\.be/)([\w-]{11})')      # the field video: a YouTube video on the page of the story (Alimbek, 1 Jan 2027)
ASKS = ('Qaraqalpaqstan', 'Ózbekstan', 'Paydalı')      # only these stories may end with a question to the readers (Alimbek, 30 Dec 2026)
FREE = re.compile(r'^(CC0( 1\.0)?|CC BY(-SA)? [1-4]\.0|Public domain)$', re.I)
# Official sites whose own rules let us use their photos when we name them (Alimbek, 30 Dec 2026; the rules were read that day): the article, the picture, the name, the licence. Nobody else may be added without reading the site's rules.
OFFICIAL_PHOTOS = [(r'https://kknews\.uz/', r'https://kknews\.uz/wp-content/uploads/', 'Qaraqalpaqstan xabar agentligi', 'kknews.uz'),      # "the address of the site must be shown"
                   (r'https?://(?:en\.|www\.)?kremlin\.ru/events/', r'https?://static\.kremlin\.ru/media/events/photos/', 'Kremlin.ru', 'CC BY 4.0'),      # not the ones marked TASS or RIA Novosti
                   (r'https://www\.whitehouse\.gov/', r'https://www\.whitehouse\.gov/wp-content/uploads/', 'White House', 'Public domain'),
                   (r'https://(?:www|science)\.nasa\.gov/', r'https://(?:www|science|assets\.science)\.nasa\.gov/', 'NASA', 'Public domain')]
def official_photo(m):
    """The line of OFFICIAL_PHOTOS for this story's photo, or None."""
    s = lambda k: str(m.get(k) or ''); return next((o for o in OFFICIAL_PHOTOS if re.match(o[0], s('image_license_link')) and re.match(o[1], s('image_url')) and (s('image_author'), s('image_license')) == o[2:]), None)
TIP = re.compile(r'tip:(\d{4}-\d\d-\d\d-[0-9a-f]{8})/([1-3])')      # a photo that a reader sent to the news bot and allowed us to publish
OFFICIAL = re.compile(r'https://(?:[\w-]+\.)*(?:gov\.uz|president\.uz|lex\.uz|cbu\.uz|stat\.uz|qrstat\.uz|meteo\.uz|fvv\.uz|minenergy\.uz)(?:/|$)|https://t\.me/(?:s/)?QResMinistrlerKenesi(?:/|$)', re.I)      # the state's own sites. Not here: the police channel and news sites
def official(m): return bool(m.get('sources')) and any(OFFICIAL.match(str(x.get('link'))) for x in m['sources'])
NOMAP = re.compile(r'karta(?:sı|da|$|\b)|(?<![a-z])maps?(?![a-z])|(?<![a-z])karte', re.I)      # Alimbek, 29 Dec 2026: a map of the whole of Karakalpakstan is politically sensitive; maps of a district are fine
READER = ('ÁLEM 24 oqırmanı', 'Ruqsat penen')
RESERVED = {'ozbekstan', 'qupiyaliq', 'dunya', 'siyasat', 'ekonomika', 'sport', 'ilim', 'qaraqalpaqstan', 'orta-aziya', 'densawliq', 'paydali', 'biz-haqqimizda', 'juwmaq', 'img', 'fonts', 'tema', 'keyin-oqiw', 'kr'}
def districts(m):
    """The districts of a story: one name, or a list of two or three when it is about all of them (Alimbek, 30 Dec 2026)."""
    d = m.get('district') or []; return [d] if isinstance(d, str) else list(d) if isinstance(d, list) else ['?']
# Every story has a topic (Alimbek, 30 Dec 2026): one, at most two of these names. A topic gets its page /tema/... with its first story.
TOPICS = ['Kiberjınayat', 'Urıslar', 'Diplomatiya', 'Qorǵanıw', 'Saylaw', 'Siyasiy turmıs', 'Din', 'Jınayat hám sud', 'Pul hám bank', 'Kriptovalyuta', 'Sawda', 'Bahalar', 'Salıqlar', 'Ekonomikalıq ósiw', 'Islep shıǵarıw', 'Awıl xojalıǵı', 'Energetika', 'Suw', 'Hawa rayı', 'Tábiyiy apatlar', 'Tábiyat', 'Bilimlendiriw', 'Medicina', 'Juqpalı kesellikler', 'Pensiya hám napaqa', 'Jumıs hám is haqı', 'Transport', 'Qurılıs', 'Baxıtsız hádiyseler', 'Sayaxat', 'Bayramlar', 'Jámiyet', 'Mádeniyat', 'Kosmos', 'Jasalma intellekt', 'Internet hám telefonlar', 'Tariyx', 'Izertlewler', 'Shaxmat', 'Futbol', 'Sport jarısları']
def topics(m):
    t = m.get('topic') or []; return [t] if isinstance(t, str) else list(t) if isinstance(t, list) else ['?']
def tag_slug(t):
    """The web address of a tag: Jaqın Shıǵıs = jaqin-shigis."""
    return re.sub(r'[^a-z0-9]+', '-', t.replace('I', 'i').lower().translate(str.maketrans('áǵıíńóú', 'agiinou'))).strip('-')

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
    ds = districts(m)
    if ds and (m.get('section') != 'Qaraqalpaqstan' or len(ds) > 3 or any(not isinstance(d, str) or d not in DISTRICTS or ds.count(d) > 1 for d in ds)): out.append('unknown district')
    if not re.fullmatch(r'\d{4}-\d\d-\d\d \d\d:\d\d', s('date')): out.append('bad date')
    src = m.get('sources') or []
    local = m.get('section') == 'Qaraqalpaqstan'      # local news may stand on one source and be short: Alımbek reads every one himself (28 Dec 2026)
    if len(src) < (1 if local else 2): out.append('too few sources')
    if any(not re.match(r'https://', str(x.get('link'))) or not x.get('name') for x in src): out.append('a source has no name or https link')
    if len({re.sub(r'^https://(www\.)?(t\.me/(?:s/)?[^/?]+|[^/]+).*', r'\2', str(x.get('link'))) for x in src}) < min(2, len(src)): out.append('the sources are on one website')
    words = len(' '.join(m['body']).split())
    if not (60 if local else 150) <= words <= 600: out.append(f'the text has {words} words')
    if s('image_url').startswith('tip:'):
        if not TIP.fullmatch(s('image_url')) or not local: out.append('a reader photo is only for Qaraqalpaqstan, written as tip:number/1')
        if (s('image_author'), s('image_license')) != READER or s('image_license_link'): out.append('a reader photo needs exactly: ' + ', '.join(READER) + ', and no licence link')
        if not s('image_caption'): out.append('image_caption is empty')
    elif s('image_url'):
        if not s('image_url').startswith('https://') and not official_photo(m): out.append('photo link is not https')
        for k in ('image_caption', 'image_author', 'image_license_link'):
            if not s(k): out.append(f'{k} is empty')
        if NOMAP.search(s('image_caption') + ' ' + s('image_url')) and re.search(r'karakalpakstan|qaraqalpaqstan|qoraqalpo|каракалпак', s('image_caption') + s('image_url') + s('image_license_link'), re.I) and not any(re.search(r'(?<!\w)' + d, s('image_caption')) for d in DISTRICTS): out.append('no map of the whole of Karakalpakstan: use a photo that fits the topic, or no picture')
        if not FREE.match(s('image_license')) and not official_photo(m): out.append('photo licence is not on the free list')
    if re.search(r'[<>]|https?://', s('title') + s('telegram_text')): out.append('link or code in the title or Telegram text')
    if m.get('question') is not None and s('question'):
        if m.get('section') not in ASKS: out.append('a question is only for local stories: ' + ', '.join(ASKS))
        if not re.fullmatch(r'[^<>\n@#?]{8,118}\?', s('question')) or re.search(r'https?:|\w\.uz', s('question')): out.append('the question must be one short sentence (up to 120 letters) with one question mark at the end, no link')
    if s('video') and not TUBE.fullmatch(s('video')): out.append('video must be one plain YouTube address: https://www.youtube.com/watch?v=...')
    if 'ÚLGI' in s('title') + s('summary') + ' '.join(m['body']): out.append('this is a sample')
    if m.get('cyr') is not None and not (isinstance(m['cyr'], dict) and all(isinstance(v, str) for v in m['cyr'].values())): out.append('the field cyr must be a list of word: word')
    ts = topics(m)
    if len(ts) > 2 or any(not isinstance(t, str) or t not in TOPICS or ts.count(t) > 1 for t in ts): out.append('topic must be one or two names from the list TOPICS')
    if m.get('tags') is not None and not (isinstance(m['tags'], list) and len(m['tags']) <= 3 and all(isinstance(t, str) and tag_slug(t) and len(t) <= 30 for t in m['tags'])): out.append('the field tags must be a list of at most 3 short names')
    if max(len(telegram(slug, m, plain=True)), len(html.unescape(re.sub(r'<[^>]+>', '', telegram(slug, m))))) > 1000: out.append('Telegram post is too long')
    return out

def opening(m):
    """The text under the title. When it only begins by saying the title again, the summary (also approved) is used instead."""
    t, title, words = str(m.get('telegram_text') or ''), str(m.get('title') or ''), lambda x: set(re.findall(r'\w+', x.lower()))
    same = lambda x: (lambda f: words(title) <= f and len(f) <= len(words(title)) + 3)(words(re.split(r'(?<=[.!?])\s', x)[0]))
    return str(m['summary']) if title and m.get('summary') and same(t) and not same(str(m['summary'])) else t
# The flag in front of the headline of a world story in Telegram (Alimbek, 1 Jan 2027): the one or two countries that the title names, in that order. More than two, or a disputed place: no flag, the section's sign stays. Local news has no flag.
FLAGS = {k: v for v, ks in {'US': 'AQSh|Tramp|Kaliforniya|Vashington', 'RU': 'Rossiya|Putin|Moskva|Kursk', 'UA': 'Ukraina|Kiev|Zelenskiy', 'CN': 'Qıtay|Pekin', 'KZ': 'Qazaqstan|Astana|Almatı', 'KG': 'Qırǵızstan|Bishkek',
         'TJ': 'Tájikstan|Dushanbe', 'TM': 'Túrkmenstan|Ashxabad', 'UZ': 'Ózbekstan', 'AF': 'Awǵanstan|Afganistan', 'TR': 'Túrkiya|Ankara|Stambul', 'IR': 'Iran|Tegeran', 'IL': 'Izrail', 'LB': 'Livan|Beyrut', 'SY': 'Siriya', 'IQ': 'Irak',
         'YE': 'Yemen', 'SA': 'Saudiya Arabiyası', 'AE': 'BAÁ', 'QA': 'Qatar', 'EG': 'Mısır', 'IN': 'Hindstan|hindstan', 'PK': 'Pakistan', 'BD': 'Bangladesh', 'JP': 'Yaponiya|Tokio', 'KR': 'Qubla Koreya|Seul', 'KP': 'Arqa Koreya|Kim Chen In',
         'MN': 'Mongoliya', 'VN': 'Vyetnam', 'TH': 'Tailand', 'ID': 'Indoneziya', 'MY': 'Malayziya', 'PH': 'Filippin', 'AU': 'Avstraliya', 'NZ': 'Jańa Zelandiya', 'KI': 'Kiribati', 'GB': 'Ullı Britaniya|Britaniya', 'FR': 'Franciya|Parij', 'DE': 'Germaniya|Berlin',
         'IT': 'Italiya', 'ES': 'Ispaniya', 'PT': 'Portugaliya', 'PL': 'Polsha', 'GR': 'Greciya', 'RS': 'Serbiya', 'SK': 'Slovakiya', 'HU': 'Vengriya', 'RO': 'Ruminiya', 'BG': 'Bolgariya', 'FI': 'Finlyandiya', 'SE': 'Shveciya', 'NO': 'Norvegiya', 'DK': 'Daniya',
         'NL': 'Niderland', 'BE': 'Belgiya', 'CH': 'Shveycariya', 'AT': 'Avstriya', 'BY': 'Belarus', 'MD': 'Moldova', 'GE': 'Gruziya', 'AZ': 'Ázerbayjan', 'AM': 'Armeniya', 'EU': 'Evropa Awqamı', 'CA': 'Kanada', 'MX': 'Meksika', 'BR': 'Braziliya', 'AR': 'Argentina',
         'VE': 'Venesuela', 'CO': 'Kolumbiya', 'CU': 'Kuba|Gavana', 'SD': 'Sudan', 'ET': 'Efiopiya', 'SO': 'Somali', 'KE': 'Keniya', 'NG': 'Nigeriya', 'ZA': 'Qubla Afrika', 'MA': 'Marokko', 'DZ': 'Aljir', 'LY': 'Liviya'}.items() for k in ks.split('|')}
# A title that names no country but a well-known company or product: the flag of its country (his yes, 1 Jan 2027).
MAKERS = {k: v for v, ks in {'US': 'Tesla|SpaceX|Starlink|NASA|Google|Gemini|Claude|Anthropic|OpenAI|ChatGPT|Grok|Microsoft|Windows|Apple|iPhone|Facebook|Instagram|WhatsApp|Nvidia|NVIDIA|Intel|Boeing|Netflix',
          'KR': 'Samsung|SK hynix|Hyundai', 'JP': 'Toyota|Sony|Nintendo', 'CN': 'Huawei|Xiaomi|BYD|TikTok|DeepSeek'}.items() for k in ks.split('|')}
NOFLAG = re.compile(r'(?<!\w)(?:Tayvan|Taypey|Kashmir|Gaza|Falastin|Qırım|Kosovo|Donbass|Doneck|Lugansk|Qaraqalpaqstan|Qubla Sudan)')
FLAGGED, MADE = (re.compile(r'(?<!\w)(' + '|'.join(sorted(D, key=len, reverse=True)) + r')(?:l[ıi])?(?:[ndt][ıi](?:ń)?|[ǵqgk][ae]|[dtn][ae]n?|[dt][ae]ǵı|[dt]egi|l[ıi][qk])?(?!\w)') for D in (FLAGS, MAKERS))
def flags(m):
    t = str(m.get('title') or '')
    if m.get('section') in ASKS or NOFLAG.search(t): return ''
    cs = list(dict.fromkeys(FLAGS[x] for x in FLAGGED.findall(t))) or list(dict.fromkeys(MAKERS[x] for x in MADE.findall(t)))
    return '' if len(cs) > 2 or cs == ['UZ'] else ''.join(chr(127397 + ord(c)) for x in cs for c in x)
def place(m):
    """The district in front of a local headline in Telegram (his yes, 1 Jan 2027): only for one district, and only when the title does not name it already."""
    d = [str(x) for x in districts(m)]; n = d[0].replace(' rayonı', ' rayon') if len(d) == 1 else ''
    return '' if not n or re.search(r'(?<!\w)' + re.escape(re.sub('[qkp]$', '', n)), str(m.get('title') or '')) else d[0] + ': '
def telegram(slug, m, plain=False):
    _, emoji, tag = SECTIONS.get(m.get('section'), ('', '', ''))
    e = (lambda x: x) if plain else (lambda x: html.escape(str(x), quote=False))
    names = []
    for x in m.get('sources') or []:
        n = str(x.get('name')).split(' (')[0]
        if n not in names: names.append(n)
    title = m.get('title') if plain else f'<b>{e(place(m))}{e(m.get("title"))}</b>'
    for d in districts(m): tag += ' #' + str(d).replace(' r', 'R')      # a hashtag has no spaces: #NókisRayonı
    photo = f'Foto: {e(str(m["image_caption"]).rstrip(". "))} ({e(m.get("image_author"))}, {e(m.get("image_license"))})\n' if m.get('image_url') else ''
    derek = f'Derek: {e(", ".join(names[:2]))}'
    if plain: return f'{emoji} #{tag}\n\n{title}\n\n{e(opening(m))}\n\n{photo}{derek}\nTolıq oqıw: https://alem24.uz/{slug}/\n\n@alem24_uz'      # Instagram, Facebook and Threads build on this one
    ask = f'\n\n💬 {e(str(m["question"]).strip())}' if m.get('question') else ''      # right above the comments
    return f'{flags(m) or emoji} {title}\n\n{e(opening(m))}\n\n👉 <b>Tolıq oqıw: <a href="https://alem24.uz/{slug}/">alem24.uz</a></b>\n\n<i>{derek}</i>\n#{tag}{ask}\n\n📲 <a href="https://t.me/alem24_uz">ÁLEM 24 rásmiy kanalı</a>'      # the name of the channel is the link, as Kun.uz does it (his wish, 1 Jan 2027), and the source is in italics (his yes, 1 Jan 2027); the link to the story stands right under the news, bold (Alimbek, 30 Dec 2026); no photo line: it stands under the picture on the website (Alimbek, 1 Jan 2027); the headline comes first, because notifications show the first line, and the hashtags stand under the source (Alimbek, 1 Jan 2027)

def post(slug, m):
    """The post as the channel gets it: Cyrillic letters, with a link to the Cyrillic page (Alimbek, 29 Dec 2026)."""
    return cyr.page(telegram(slug, m).replace(f'https://alem24.uz/{slug}/', f'https://alem24.uz/kr/{slug}/'), cyr.names(m), m.get('cyr')).replace('&quot;', '"')
def card(m):
    """The words on the blue picture, in Cyrillic: title and section."""
    return tuple(cyr.cyr(m[k], cyr.names(m), m.get('cyr')) for k in ('title', 'section'))
