"""Turns the text of a story into words that the voice can read: numbers, dates, short names."""
import re
ONE = ['', 'bir', 'eki', 'úsh', 'tórt', 'bes', 'altı', 'jeti', 'segiz', 'toǵız']; TEN = ['', 'on', 'jigirma', 'otız', 'qırıq', 'eliw', 'alpıs', 'jetpis', 'seksen', 'toqsan']
ORD = {'bir': 'birinshi', 'eki': 'ekinshi', 'úsh': 'úshinshi', 'tórt': 'tórtinshi', 'bes': 'besinshi', 'altı': 'altınshı', 'jeti': 'jetinshi', 'segiz': 'segizinshi', 'toǵız': 'toǵızınshı', 'on': 'onınshı', 'jigirma': 'jigirmanshı', 'otız': 'otızınshı',
       'qırıq': 'qırıǵınshı', 'eliw': 'eliwinshi', 'alpıs': 'alpısınshı', 'jetpis': 'jetpisinshi', 'seksen': 'sekseninshi', 'toqsan': 'toqsanınshı', 'júz': 'júzinshi', 'mıń': 'mıńınshı', 'million': 'millionınshı', 'milliard': 'milliardınshı', 'nol': 'nolinshi'}
def words(n):
    n = int(n)
    if n == 0: return 'nol'
    out = []
    for size, name in ((10**9, 'milliard'), (10**6, 'million'), (1000, 'mıń')):
        k, n = divmod(n, size)
        if k: out += ([] if k == 1 and name == 'mıń' else [words(k)]) + [name]
    h, n = divmod(n, 100)
    if h: out += ([ONE[h]] if h > 1 else []) + ['júz']
    return ' '.join(x for x in out + [TEN[n // 10], ONE[n % 10]] if x)
def order(n): w = words(n).split(); w[-1] = ORD[w[-1]]; return ' '.join(w)
def part(a, b):      # 9,5 = toǵız pútin onnan bes
    return f"{words(a)} pútin {'onnan' if len(b) == 1 else 'júzden' if len(b) == 2 else 'mıńnan'} {words(b)}"
# Short names that the voice would spell wrongly. The ending after them is made to fit the full name.
FULL = {'AQSh': 'Amerika Qurama Shtatları', 'BMSh': 'Birlesken Milletler Shólkemi', 'NASA': 'Nasa', 'FIDE': 'Fide', 'MOK': 'Mok', 'YUNESKO': 'Yunesko', 'KARIKOM': 'Karikom', 'JSST': 'Jáhán sawlıqtı saqlaw shólkemi'}
END = {'tıń': 'nıń', 'tiń': 'niń', 'tan': 'nan', 'ten': 'nen', 'ta': 'nda', 'te': 'nde', 'qa': 'na', 'ke': 'ne', 'tı': 'n', 'ti': 'n', 'taǵı': 'ndaǵı', 'tegi': 'ndegi'}
def spoken(t):
    t = re.sub(r'(\d)[ \u00a0](?=\d{3}(?!\d))', r'\1', t.replace('«', '').replace('»', ''))
    def full(m):
        a, e = m[1], m[2] or ''; f = FULL[a]
        x = END.get(e, e) if ' ' in f else e; return f + (x.replace('a', 'e').replace('ı', 'i') if f.endswith('kemi') else x)      # Shólkemi + ne, not na
    t = re.sub(r'\b(' + '|'.join(FULL) + r')([a-zıáǵńóú]*)', full, t)
    t = re.sub(r'\b([IVX]{1,4})\b(?= [a-zıáǵńóú])', lambda m: order({'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7, 'VIII': 8, 'IX': 9, 'X': 10}.get(m[1], 0)) if m[1] in ('II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX') else m[0], t)
    t = re.sub(r'\b(\d{1,2}):(\d\d)\b', lambda m: words(m[1]) + ('' if m[2] == '00' else ' ' + words(m[2])), t)
    t = re.sub(r'(?<![\d:])(\d{1,2}):(\d)(?![\d:])', r'\1 \2', t)      # the score of a match
    t = re.sub(r'\b(\d+)[–-](\d+)-(?=[a-zıáǵńóú])', lambda m: f'{order(m[1])} hám {order(m[2])} ', t)
    t = re.sub(r'\b(\d+)[–-](\d+) gradus\b(?!\w)', lambda m: f'{words(m[1])} gradustan {words(m[2])} gradusqa shekem', t)      # 10-15 gradus
    t = re.sub(r'\b(\d+)[–-](\d+)\b', lambda m: f'{words(m[1])} {words(m[2])}', t)
    t = re.sub(r'\b(\d+),(\d+)\b', lambda m: part(m[1], m[2]), t)
    t = re.sub(r'\b(\d+)-(?=[a-zıáǵńóú])', lambda m: order(m[1]) + ' ', t)
    t = re.sub(r'(\d+) (?=(?:[gk]e|[ǵq]a|[dt][ea]n?|[nd]iń|[nd]ıń)\b)', r'\1', t)      # 14 001 ge = on tórt mıń birge
    t = re.sub(r'\d+', lambda m: words(m[0]), t)
    t = t.replace('%', ' procent').replace('–', ' ').replace(' - ', ', ').replace('&', ' hám ')
    t = re.sub(r'(?<=\w)-(?=\w)', ' ', t); t = re.sub(r'\s+', ' ', t).strip()
    return t
def lines(m, most=4):
    """The sentences of a short video: the title, then the Telegram text. Never the same thing twice."""
    title = m['title']; body = re.split(r'(?<=[.!?])\s+(?=[A-ZÁǴÍŃÓÚ«\d])', str(m.get('telegram_text') or m['summary']).strip()); W = lambda x: set(re.findall(r'\w+', x.lower()))
    body = [x for x in body if len(W(x) - W(title)) > 2 or not W(x) & W(title)]
    return [title.rstrip('.') + '.'] + body[:most - 1]
