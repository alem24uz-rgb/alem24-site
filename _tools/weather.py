"""The weather page /hawa-rayi/ (Alimbek, 30 Dec 2026): the city Nókis and all 16 districts, for five days. The numbers come from MET Norway once an hour (CC BY 4.0). A list, never a map."""
import datetime as D, html, json, os
TZ = D.timezone(D.timedelta(hours=5)); PATH = '/hawa-rayi/'; FILE = '/_state/weather.json'
MO = 'yanvar fevral mart aprel may iyun iyul avgust sentyabr oktyabr noyabr dekabr'.split()
WD = 'Dúyshembi Siyshembi Sárshembi Piyshembi Juma Shembi Ekshembi'.split()
# the centre of each district (Wikipedia, GeoNames)
PLACES = {'Nókis': (42.453, 59.610), 'Nókis rayonı': (42.599, 59.534), 'Ámiwdárya': (42.116, 60.060), 'Beruniy': (41.691, 60.753), 'Bozataw': (43.017, 59.359), 'Ellikqala': (41.846, 60.947), 'Kegeyli': (42.777, 59.608),
          'Moynaq': (43.768, 59.021), 'Qanlıkól': (42.840, 59.001), 'Qaraózek': (43.022, 60.017), 'Qońırat': (43.069, 58.904), 'Shımbay': (42.930, 59.782), 'Shomanay': (42.634, 58.931), 'Taqıyatas': (42.333, 59.567),
          'Taxtakópir': (43.022, 60.289), 'Tórtkúl': (41.550, 61.017), 'Xojeli': (42.409, 59.445)}
WORDS = {'clear': 'ashıq', 'partly': 'az bultlı', 'cloud': 'bultlı', 'fog': 'duman', 'rain': 'jawın', 'sleet': 'qar aralas jawın', 'snow': 'qar', 'thunder': 'gúldirmama'}
def sign(code):
    c = str(code)
    return 'thunder' if 'thunder' in c else 'sleet' if 'sleet' in c else 'snow' if 'snow' in c else 'rain' if 'rain' in c else 'fog' if c == 'fog' else 'cloud' if c == 'cloudy' else 'partly' if c.startswith(('partly', 'fair')) else 'clear' if c.startswith('clear') else None
def one(series, now, old=None):
    """The weather now and the next five days. The hours of today that are over are taken from the reading before."""
    S = [(D.datetime.fromisoformat(x['time'].replace('Z', '+00:00')).astimezone(TZ), x['data']) for x in series]; cur = [x for x in S if x[0] <= now] or S[:1]; at, d = cur[-1]
    if abs((now - at).total_seconds()) > 3 * 3600: raise ValueError('no weather for now')
    i = d['instant']['details']; code = lambda d: sign(next((d[k]['summary']['symbol_code'] for k in ('next_1_hours', 'next_6_hours') if k in d), None))
    out = {'t': i['air_temperature'], 's': code(d), 'w': i['wind_speed'], 'days': []}; past = {x['d']: x for x in (old or {}).get('days', [])}
    for n in range(5):
        day = (now + D.timedelta(days=n)).date(); T, C, W = [], [], []
        for a, d in S:
            if a.date() != day: continue
            T.append(d['instant']['details']['air_temperature']); W.append(d['instant']['details']['wind_speed']); six = d.get('next_6_hours', {}).get('details', {})
            if a.hour <= 17 and 'air_temperature_max' in six: T += [six['air_temperature_max'], six['air_temperature_min']]
            if 7 <= a.hour <= 20: C.append(code(d))
        p = past.get(day.isoformat()) if n == 0 else None
        if p: T += [p['min'], p['max']]; W.append(p['w'])
        C = [c for c in C if c]; wet = [c for c in C if c in ('rain', 'sleet', 'snow', 'thunder')]
        s = max(set(wet), key=wet.count) if len(wet) * 4 >= len(C) and wet else max(set(C), key=C.count) if C else (p or out)['s']
        if not T: break
        out['days'].append({'d': day.isoformat(), 'min': min(T), 'max': max(T), 's': s, 'w': max(W)})
    if len(out['days']) < 5 or not out['s']: raise ValueError('the forecast is too short')
    return out
def update(root, get, now):
    """Asks MET Norway once an hour. True if there is something new. If they do not answer, the last page stays, with its time."""
    f = root + FILE; old = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
    if old and now - D.datetime.fromisoformat(old['tried']) < D.timedelta(minutes=55): return False
    new = {'at': now.isoformat(timespec='minutes'), 'tried': now.isoformat(timespec='minutes'), 'places': {}}
    try:
        for n, (a, b) in PLACES.items(): new['places'][n] = one(json.loads(get(f'https://api.met.no/weatherapi/locationforecast/2.0/complete?lat={a}&lon={b}'))['properties']['timeseries'], now, old.get('places', {}).get(n))
    except Exception as x:
        print('The weather was not renewed:', type(x).__name__)
        if not old: return False
        new = dict(old, tried=new['tried'])
    os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(new, open(f, 'w', encoding='utf-8'), ensure_ascii=False); return new['at'] != old.get('at')
deg = lambda x: ('−' if round(x) < 0 else '') + str(abs(round(x))) + '°'
CLOUD = '<path class="c" transform="translate(-4.4 0)" d="M17.5 38a8.5 8.5 0 0 1-.9-16.95A12 12 0 0 1 39.6 18.6 9.8 9.8 0 0 1 38.5 38z"/>'
SUN = '<g class="n"><circle cx="24" cy="24" r="9"/>' + ''.join(f'<rect x="22.6" y="3" width="2.8" height="7" rx="1.4" transform="rotate({a} 24 24)"/>' for a in range(0, 360, 45)) + '</g>'
UP = '<g transform="translate(0 -7)">' + CLOUD + '</g>'; drop = lambda x, y=35: f'<path class="r" d="M{x} {y}l-2.4 7.4"/>'; flake = lambda x, y=38: f'<path class="f" d="M{x} {y-3.4}v6.8M{x-3} {y-1.7}l6 3.4M{x+3} {y-1.7}l-6 3.4"/>'
ART = {'clear': SUN, 'partly': '<g transform="translate(13 -5) scale(.72)">' + SUN + '</g><g transform="translate(-3 5) scale(.95)">' + CLOUD + '</g>', 'cloud': CLOUD, 'fog': UP + '<path class="g" d="M9 36h30M14 42h20"/>', 'rain': UP + drop(17) + drop(25) + drop(33),
       'snow': UP + flake(16) + flake(25, 42) + flake(34), 'sleet': UP + drop(18) + flake(26, 41) + drop(35), 'thunder': UP + '<path class="n" d="M26 29l-7 10h5l-2 8 8-11h-5l3-7z"/>'}
CSS = ('<style>.wx{max-width:1040px}.wx h1{margin-bottom:12px}.wx .at{color:var(--mut);font:15px/1.4 "Libre Franklin",Arial,sans-serif;margin-bottom:26px}.wi{width:48px;height:48px;flex:none}.wi .c{fill:light-dark(#8fa3bf,#9fb1cb)}.wi .n{fill:light-dark(#e07b00,#ffb04d)}.wi path.r,.wi path.f,.wi path.g{fill:none;stroke:light-dark(#1f66c1,#7fb4ff);stroke-width:2.6;stroke-linecap:round}.wi path.f{stroke-width:2}.wi path.g{stroke:light-dark(#8fa3bf,#9fb1cb)}'
       '.hero{background:var(--mast);color:#fff;padding:26px 28px 24px;display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:20px 36px;align-items:center}.hero h2{font-size:30px;line-height:1.1}.hero .now{display:flex;align-items:center;gap:14px;margin:6px 0 4px}.hero .now b{font-size:76px;line-height:1;letter-spacing:-.04em;font-weight:800}.hero .now .wi{width:84px;height:84px}.hero .wi .c{fill:#c3d2ea}.hero .wi .n{fill:#ffb04d}.hero .wi path.r,.hero .wi path.f{stroke:#a9cdff}.hero .wi path.g{stroke:#c3d2ea}.hero p{font:17px/1.5 "Libre Franklin",Arial,sans-serif}'
       '.dy{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;text-align:center}.dy li{display:flex;flex-direction:column;align-items:center;font-variant-numeric:tabular-nums;line-height:1.3}.dy span{font-size:13px;color:var(--mut)}.hero .dy span{color:#c3d2ea;font-size:14px}.dy b{font-weight:700}.dy i{font-style:normal;color:var(--mut)}.hero .dy i{color:#c3d2ea}.dy .wi{width:34px;height:34px}.hero .dy{grid-template-columns:repeat(4,minmax(0,1fr));border-left:1px solid #4a689a;padding-left:24px;font-size:18px}.hero .dy .wi{width:46px;height:46px;margin:4px 0}'
       '.wl{margin-top:30px;border-top:4px solid var(--blue)}.wl>li{display:grid;grid-template-columns:minmax(0,4fr) minmax(0,3fr) minmax(0,6fr);gap:8px 24px;align-items:center;padding:14px 0;border-bottom:1px solid var(--line)}.wl h2{font-size:21px;line-height:1.2}.wl .ws{color:var(--mut);font:15px/1.4 "Libre Franklin",Arial,sans-serif}.wx .nb{white-space:nowrap}.wl .now{display:flex;align-items:center;gap:10px}.wl .now b{font-size:32px;line-height:1;font-weight:800;letter-spacing:-.02em;min-width:2.1em}.wx .cred{margin-top:18px;color:var(--mut);font:14px/1.5 "Libre Franklin",Arial,sans-serif}.wx .cred a{text-decoration:underline}'
       '@media(max-width:760px){.hero{grid-template-columns:minmax(0,1fr);margin-inline:calc(-1*max(16px,2.5vw));padding:22px max(16px,2.5vw)}.hero .dy{border-left:0;border-top:1px solid #4a689a;padding:16px 0 0}.wl>li{grid-template-columns:minmax(0,1fr) auto}.wl .dy{grid-column:1/-1}.wl .now b{min-width:0}}</style>')
def body(data):
    """The page. Every number stands in the page itself, so it works without scripts and Google can read it."""
    art = lambda s: f'<svg class="wi" viewBox="0 0 48 48" role="img" aria-label="{WORDS[s]}">{ART[s]}</svg>'; at = D.datetime.fromisoformat(data['at'])
    def days(x): return '<ul class="dy">' + ''.join(f'<li><span>{WD[D.date.fromisoformat(d["d"]).weekday()]}</span>{art(d["s"])}<b>{deg(d["max"])}</b><i>{deg(d["min"])}</i></li>' for d in x['days'][1:5]) + '</ul>'
    def text(x): t = x['days'][0]; return f'búgin {deg(t["min"])} … {deg(t["max"])}, <span class="nb">samal {round(x["w"])} m/s</span>'
    P = data['places']; h = P['Nókis']
    hero = f'<section class="hero"><div><h2>Nókis</h2><div class="now">{art(h["s"])}<b>{deg(h["t"])}</b></div><p>{WORDS[h["s"]].capitalize()}, {text(h)}</p></div>{days(h)}</section>'
    rows = ''.join(f'<li><div><h2>{html.escape(n)}</h2><p class="ws">{WORDS[x["s"]].capitalize()}, {text(x)}</p></div><div class="now">{art(x["s"])}<b>{deg(x["t"])}</b></div>{days(x)}</li>' for n, x in P.items() if n != 'Nókis')
    return CSS + f'<main id="main" class="w pg wx"><h1>Hawa rayı</h1><p class="at">Qaraqalpaqstan rayonları boyınsha. Jańalanǵan waqtı: {at.day}-{MO[at.month-1]}, {at:%H:%M}</p>{hero}<ul class="wl">{rows}</ul><p class="cred">Maǵlıwmat rayon orayları ushın berilgen. Derek: <a href="https://www.met.no/en">MET Norway</a>, CC BY 4.0.</p></main>'
def add(root, out, page, today):
    """Puts the page into the site when there is a reading."""
    f = root + FILE
    if os.path.exists(f): out[PATH] = page(PATH, 'Hawa rayı: Nókis hám Qaraqalpaqstan rayonları | ÁLEM 24', 'Nókis qalası hám Qaraqalpaqstannıń barlıq rayonlarında búgingi hám keyingi kúnlerdegi hawa rayı.', body(json.load(open(f, encoding='utf-8'))), today)
