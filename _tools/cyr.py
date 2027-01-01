"""Karakalpak Latin letters to Cyrillic letters. Decided by Alimbek on 29 Dec 2026: the channel is Cyrillic, the website has both.
Letters go one to one. What does not follow the rule stands in three lists: KEEP stays in Latin, WORDS are whole words or beginnings of words
with their right Russian spelling. A story can add its own words in the field `cyr:` (Latin: Cyrillic). Cyrillic = the same text stays Latin if both are equal."""
import re, html, functools
@functools.lru_cache(maxsize=None)
def rx(p, flags=0): return re.compile(p, flags)      # Python itself remembers only 512 patterns. With more names than that, one page took 3 seconds and a story 15 minutes (1 Jan 2027).
ONE = dict(zip('aábvgǵdejziykqlmnńoóprstuúwfxhcıí', 'аәбвгғдежзийкқлмнңоөпрстуүўфхҳцыы'))
VOWEL = set('aáeiıíoóuú')
# never changed: brands, missions, foreign short names (Karakalpak short names such as AQSh and BMSh are changed)
KEEP = {x.casefold() for x in '''NASA ESA SpaceX iPhone iPad Apple Google YouTube Instagram Threads Facebook WhatsApp TikTok Microsoft Windows Android OpenAI ChatGPT Claude Anthropic Gemini
 Nvidia Intel AMD Samsung Huawei Xiaomi Tesla Starlink Starship Falcon Boeing Airbus Amazon Netflix Meta COVID GPS USB 5G 4G AI IT PDF QR SMS FIFA UEFA FIDE ATP WTA UFC NBA NFL NHL MLB F1
 BBC CNN AP AFP Reuters Bloomberg Yahoo ESPN DTM IELTS SAT CC BY SA CC0 Public domain Wikimedia Commons Arianespace Avio Kursiv Geely Geespace CarNewsChina CRTA UKMTO SLS PBS CBS NBC ABC FOX HBO TIME LiveInternet IRIDE'''.split()}
# beginnings of words. Longer ones win. The rest of the word follows the letters.
WORDS = dict(x.split('=') for x in '''
fransuz=француз yanvar=январь fevral=февраль mart=март aprel=апрель iyun=июнь iyul=июль avgust=август sentyabr=сентябрь oktyabr=октябрь noyabr=ноябрь dekabr=декабрь
elektr=электр ekonom=эконом eksport=экспорт ekspert=эксперт ekspedic=экспедиц ekspress=экспресс eksperiment=эксперимент ekstrem=экстрем ekskur=экскур ekspluat=эксплуат
ekran=экран epidem=эпидем epicentr=эпицентр epizod=эпизод efir=эфир efiop=эфиоп energ=энерг ekolog=эколог ekvator=экватор ekvador=эквадор etap=этап eston=эстон ebola=эбола evakuac=эвакуац
evolyuc=эволюц embargo=эмбарго emigr=эмигр element=элемент elita=элита everest=эверест eritre=эритре eskort=эскорт estafet=эстафет ekipaj=экипаж ekvivalent=эквивалент enciklop=энциклоп entuziast=энтузиаст
aeroport=аэропорт aero=аэро poeziya=поэзия poet=поэт poem=поэм duel=дуэль
rayon=район mayor=майор york=йорк yordaniya=иордания batalyon=батальон pavilyon=павильон medalyon=медальон aktyor=актёр rejissyor=режиссёр shofyor=шофёр trenyor=тренер
film=фильм albom=альбом alyans=альянс alp=альп izrail=израиль kontrol=контроль rol=роль stil=стиль model=модель gospital=госпиталь festival=фестиваль avtomobil=автомобиль mebel=мебель emal=эмаль nol=ноль pult=пульт
kult=культ mult=мульт ult=ульт gelsin=хельсин xelsin=хельсин belgiya=бельгия olimp=олимп kabul=кабул vals=вальс palma=пальма dalton=дальтон volt=вольт vulkan=вулкан balzam=бальзам kalciy=кальций
neft=нефть noutbuk=ноутбук oblast=область kren=крен seul=сеул sinoptik=синоптик stal=сталь general=генерал cel=цель finansist=финансист bilet=билет
byudjet=бюджет syujet=сюжет valyuta=валюта revolyuc=революц rezolyuc=резолюц absolyut=абсолют salyut=салют polyus=полюс lyuks=люкс lyuk=люк byuro=бюро byulleten=бюллетень kostyum=костюм parashyut=парашют jyuri=жюри
zaryad=заряд otryad=отряд snaryad=снаряд pyat=пят tyan=тянь
nyu=нью premyer=премьер barer=барьер karyera=карьера kompyuter=компьютер intervyu=интервью obyekt=объект subyekt=субъект
podyezd=подъезд syezd=съезд syomka=съёмка obektiv=объектив obekt=объект subekt=субъект
dúnya=дүнья dárya=дәрья ámiwdárya=әмиўдәрья sırdárya=сырдәрья
yemen=йемен yel=йел yen=йен yevro=евро evro=евро
shveycar=швейцар shvec=швец pyotr=пётр korolev=королев gorbachyov=горбачёв xrushyov=хрущёв
shchedr=щедр borsh=борщ
ekshembi=екшемби ekshem=екшем eks=экс emmanuel=эммануэль emirat=эмират eynshteyn=эйнштейн ermitaj=эрмитаж erdogan=эрдоган elbrus=эльбрус eyfel=эйфель elizabet=элизабет eduard=эдуард
bundibugyo=бундибугио premer=премьер gayana=гайана parrilya=паррилья mobil=мобиль kabel=кабель migel=мигель kanel=канель polsha=польша melburn=мельбурн salvador=сальвадор aviv=авив
kultura=культура multfilm=мультфильм golf=гольф delta=дельта delfin=дельфин ansambl=ансамбль profil=профиль dizel=дизель otel=отель tonnel=тоннель kartel=картель rubl=рубль lager=лагерь
medal=медаль modul=модуль parol=пароль asfalt=асфальт konsult=консульт rezultat=результат fakultet=факультет ultra=ультра buldozer=бульдозер bulvar=бульвар bilyard=бильярд kreml=кремль
sevastopol=севастополь sibir=сибирь chernobil=чернобыль kalendar=календарь sekretar=секретарь spektakl=спектакль alternativ=альтернатив jozef=джозеф olga=ольга igor=игорь tatyana=татьяна
suyul=суйыл kazbek=казбек moricini=моричини sentyabir=сентябрь oktyabir=октябрь
'''.split())
PREFIX = sorted(WORDS, key=len, reverse=True)
SKIP = re.compile(r'''https?://\S+|t\.me/\S+|(?<!\w)@\w+|[\w.+-]+@[\w-]+\.\w+|(?<!\w)(?:[\w-]+\.)+(?:uz|com|org|net|ru|gov)\b(?:/\S*)?''')
WORD = re.compile(r"[A-Za-zÁáǴǵÍíŃńÓóÚúı]+(?:[ʼ'’][A-Za-zıáǵńóúí]+)?")
low = lambda w: w.replace('I', 'i').replace('Í', 'ı').lower()

PHRASES = ('Thales Alenia Space', 'Nimbus SAR', 'ÁLEM 24', 'ÁLEM\xa024', 'Fox News', 'Truth Social', 'Smart Dragon', 'Al Jazeera', 'Associated Press', 'The Weather Channel', 'Weather Channel', 'Sky Sports', 'Sky News', 'Yahoo News', 'CBS News', 'ABC News', 'NBC News', 'PBS News',
           'Arab News', 'East Airlines', 'UNG Overseas', 'Northeast India', 'The Guardian', 'The New York Times', 'Financial Times', 'Vega-C', 'Vega C', 'Ariane 6', 'Google Play', 'App Store', 'Gazeta.uz', 'Kun.uz', 'Daryo.uz')
ENDING = '(?:[nlrdt](?:ıń|iń|ı|i)|[nl][ae]r|[ǵqgk][ae]|[dtnl][ae]n?|s[ıi]|[ıi]|l[ae]r[^ ]*)?'
def letters(w):
    """One word (or the rest of one), small letters."""
    out = ''; i = 0
    while i < len(w):
        two = w[i:i+2]; prev = w[i-1] if i else ''
        if two in ('sh', 'ch'): out += 'ш' if two == 'sh' else 'ч'; i += 2; continue
        if two in ('ya', 'yu', 'yo', 'ye'):
            v = two[1]
            if prev and prev not in VOWEL and prev != 'y':
                soft = 'ь' if v == 'e' or v == 'u' and prev in 'nrmpv' else ''
                out += soft + {'a': 'я', 'u': 'ю', 'o': 'о' if soft else 'ё', 'e': 'е'}[v]
            else: out += {'a': 'я', 'u': 'ю', 'o': 'йо', 'e': 'йе'}[v]
            i += 2; continue
        out += ONE.get(w[i], w[i]); i += 1
    return out

def one(w, own):
    if w.casefold() in KEEP and w != 'time' or re.fullmatch(r'[IVXLC]+|[A-Z]', w) or w == 'ÁLEM': return w
    k = re.match(r'(?:[A-Z]\w*?[A-Z]\w*?|[A-Z]{2,}|i[A-Z]\w+?|[A-Z]\w{3,}?)(?=' + ENDING + '$)', w)      # NASAnıń: the name stays, the ending is changed
    if k and k[0] != w and k[0].casefold() in KEEP: return k[0] + letters(low(w[len(k[0]):]))
    s = low(w)
    if s in own: c = own[s]
    else:
        name = lambda k: k in own and low(own[k]) == k      # a name that stays Latin (the newspaper Bild): only with its capitals and a real ending, never inside a word such as bildirdi (Alimbek saw it on 30 Dec 2026)
        # A short name of one story (Jo = Джо) must not change other words: joq, joqarı, jol (Alimbek saw «Джоқ» on 1 Jan 2027). One or two letters: only the whole word. Three: only with a real ending, and a name only with its capital.
        short = lambda k: len(k) > 3 or s == k and (own[k] == own[k].lower() or w[0].isupper()) or len(k) == 3 and (own[k] == own[k].lower() or w[0].isupper()) and re.fullmatch(ENDING, s[3:])
        k = next((k for k in list(own) + PREFIX if s.startswith(k) and (len(k) > 3 or s == k or k in own and short(k)) and (not name(k) or w.startswith(own[k]) and s[len(k):] not in ('i', 'ı') and re.fullmatch(ENDING, s[len(k):]))), '')
        head, rest = own.get(k) or WORDS.get(k, ''), s[len(k):]
        if head.endswith('ь') and rest[:1] in VOWEL: head = head[:-1]
        c = head + joined(k, rest, own)
    if c == s: return w                                                     # the list says: stays Latin
    if own.get(s) and own[s] != own[s].lower(): return own[s]               # the story gave its own capitals
    if w.isupper() and len(w) > 1: return c.upper()
    if re.fullmatch(r'[A-ZÁǴÍŃÓÚ]{2,}[a-zıáǵńóú]*', w):                     # AQSh, BMShnıń: capitals stay capitals, the ending stays small
        head = re.match(r'(?:Sh|Ch|[A-ZÁǴÍŃÓÚ])+', w)[0]; return letters(low(head)).upper() + letters(low(w[len(head):]))
    if re.search(r'[a-zıáǵńóú][A-ZÁǴÍŃÓÚ]', w): return ''.join(one(x, own) for x in re.findall(r'[A-ZÁǴÍŃÓÚ]?[a-zıáǵńóú]+|[A-ZÁǴÍŃÓÚ]+', w))      # #OrtaAziya
    return c[0].upper() + c[1:] if w[0].isupper() else c
def joined(k, rest, own):
    """The ending after a known beginning. A soft sign falls out before a vowel."""
    if not k: return letters(rest)
    # give the last letter back, so that y after a vowel or consonant is read rightly
    return letters(k[-1] + rest)[len(letters(k[-1])):] if rest else ''

def names(m):
    """What stays Latin in this story: photographers and foreign newsrooms. What stands in brackets too, for example (NPR); Karakalpak words there are changed like other words (Alimbek, 29 Dec 2026)."""
    k = [y.strip() for x in m.get('sources') or [] for n in [str(x.get('name', ''))] for y in (n, n.split(' (')[0], *re.findall(r'\(([^)]*)\)', n))] + [str(m.get('image_author') or '').strip()]
    return [x for x in k if x and not re.search(r'[áǵıńóúÁǴÍŃÓÚ]|[Qq]araqalpaq|^\d+-[a-z]', x)]      # a date in brackets is not a name

def cyr(text, keep=(), own=None):
    """keep: names that stay exactly as they are (photographers, English newsrooms). own: the words of this story."""
    own = {low(str(k)): str(v) for k, v in (own or {}).items()}; text = str(text); hold = []
    def put(m): hold.append(m[0]); return f'\x00{len(hold)-1}\x00'
    for n in sorted({str(k) for k in (*keep, *PHRASES) if k}, key=len, reverse=True): text = rx(r'(?<!\w)' + re.escape(n) + r'(?!\w)').sub(put, text) if n in text else text
    for n in sorted((k for k in own if re.search(r'[^\wı]', k)), key=len, reverse=True):       # names of more than one word
        def full(m, v=own[n]): hold.append(v); return f'\x00{len(hold)-1}\x00'
        text = rx(r'(?<!\w)' + re.escape(n), re.I).sub(full, text)
    def arab(m): hold.append('Аль' if m[0] == 'Al' else 'аль'); return f'\x00{len(hold)-1}\x00'      # Al-Qaida, Ras-al-Xayma: the Arabic article; the word al (= but) stays ал
    text = rx(r'(?<!\w)[Aa]l(?=-[A-ZÁÓÚÍ])').sub(arab, text)
    text = SKIP.sub(put, text); text = WORD.sub(lambda m: one(m[0], own), text)
    for _ in range(3): text = re.sub(r'\x00(\d+)\x00', lambda m: hold[int(m[1])], text)
    return text

ATTR = re.compile(r'((?:alt|placeholder|aria-label)="|<meta (?:name="description"|property="og:(?:title|description)") content=")([^"]*)"')
def page(t, keep=(), own=None):
    """A whole page: only what people read is changed, never addresses or code."""
    c = lambda s: html.escape(cyr(html.unescape(s), keep, own)) if s.strip() else s
    out = []
    for x in re.split(r'(<!--.*?-->|<script\b.*?</script>|<style\b.*?</style>|<bdi\b.*?</bdi>|<[^>]*>)', t, flags=re.S):      # a "<" inside a script must not hide its end
        if x.startswith(('<script', '<style', '<bdi')): out.append(x)
        elif x.startswith('<'): out.append(ATTR.sub(lambda m: m[1] + c(m[2]) + '"', x))
        else: out.append(c(x).replace('&#x27;', "'"))
    return ''.join(out)
