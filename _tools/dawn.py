"""The morning post (Alimbek, 1 Jan 2027): every day at 5:00, without sound: a picture with the weather of all districts, the rates and the prayer times of Nókis (sunrise.py). The numbers are those of our own pages.
If the picture cannot be made, or Telegram refuses it, the same news goes out as text.
Never twice: "sending" is saved and pushed before Telegram is called."""
import datetime as D, html, json, os, tempfile
import cyr, prayer, sunrise
from weather import MO, WD, WORDS, PLACES
FILE = '/_state/dawn.json'; FIRST, LAST = 5, 8
SIGN = {'clear': '☀️', 'partly': '🌤', 'cloud': '☁️', 'fog': '🌫', 'rain': '🌧', 'sleet': '🌨', 'snow': '🌨', 'thunder': '⛈'}
c = lambda t: html.escape(cyr.cyr(t), quote=False)
deg = lambda x: '0°' if round(x) == 0 else f'{round(x):+d}°'.replace('-', '−')
num = lambda x: f'{x:,.2f}'.replace(',', '\u00a0').replace('.', ',')
def text(root, now):
    """Only parts with fresh numbers. Prayer times are always there: we calculate them."""
    day = now.date(); J = lambda f: json.load(open(root + '/_state/' + f, encoding='utf-8')); out = [f'🌅 <b>{c("Qayırlı tań, Qaraqalpaqstan!")}</b>\n{day.day}-{c(MO[day.month-1])}, {c(WD[day.weekday()]).lower()}']
    try:
        W = J('weather.json'); w = next(x for x in W['places']['Nókis']['days'] if x['d'] == day.isoformat())
        if now - D.datetime.fromisoformat(W['at']) < D.timedelta(hours=8): out.append(f'{SIGN[w["s"]]} <b>{c("Nókiste hawa rayı")}</b>\n{c("Kúndiz")} {deg(w["max"])}, {c("túnde")} {deg(w["min"])}, {c(WORDS[w["s"]])}\n{c("Samal")}: {round(w["w"])} {c("m/s qa shekem")}')
    except Exception as x: print('The morning post has no weather:', type(x).__name__)
    try:
        R = J('money.json')['rates']; d = max(k for k in R if k <= day.isoformat()); r = R[d]
        if (day - D.date.fromisoformat(d)).days <= 14: out.append(f'💵 <b>{c("Orayıq bank kursı")}</b>, {int(d[8:])}-{c(MO[int(d[5:7])-1])}\n' + '\n'.join(f'1 {c(n)} = {num(r[k])} {c("sum")}' for k, n in (('USD', 'dollar'), ('EUR', 'evro'), ('RUB', 'rubl'))))
    except Exception as x: print('The morning post has no rates:', type(x).__name__)
    T = prayer.times(day, *PLACES['Nókis']); out.append(f'🕌 <b>{c("Nókiste namaz waqıtları")}</b>\n' + '\n'.join(f'{c(n)}: {prayer.hm(t)}' for n, t in zip(prayer.NAMES, T)) + f'\n<i>{c("Waqıtlar esaplap shıǵarılǵan. Jergilikli meshitińizdiń waqtına qarań.")}</i>')
    out.append(f'{c("Rayonlar")}: <a href="https://alem24.uz/kr/hawa-rayi/">{c("hawa rayı")}</a>, <a href="https://alem24.uz/kr/namaz-waqitlari/">{c("namaz waqtı")}</a>\n\n{c("Jazılıń")}: @alem24_uz'); return '\n\n'.join(out)
def caption(root, now):
    """Under the picture: only what the picture does not say, and Nókis in words."""
    day = now.date(); w = next(x for x in json.load(open(root + '/_state/weather.json', encoding='utf-8'))['places']['Nókis']['days'] if x['d'] == day.isoformat())
    return '\n\n'.join((f'🌅 <b>{c("Qayırlı tań, Qaraqalpaqstan!")}</b>\n{day.day}-{c(MO[day.month-1])}, {c(WD[day.weekday()]).lower()}', f'{SIGN[w["s"]]} {c("Nókiste kúndiz")} {deg(w["max"])}, {c("túnde")} {deg(w["min"])}, {c(WORDS[w["s"]])}',
        f'<i>{c("Namaz waqıtları esaplap shıǵarılǵan. Jergilikli meshitińizdiń waqtına qarań.")}</i>', f'{c("Rayonlar")}: <a href="https://alem24.uz/kr/hawa-rayi/">{c("hawa rayı")}</a>, <a href="https://alem24.uz/kr/namaz-waqitlari/">{c("namaz waqtı")}</a>\n\n{c("Jazılıń")}: @alem24_uz'))
def step(pub):
    if pub.cfg.get('dawn') is not True or pub.cfg.get('live') is not True or pub.st.get('paused'): return
    from publish import Refused
    f = pub.root + FILE; R = json.load(open(f)) if os.path.exists(f) else {}; now = pub.io.now(); day = now.strftime('%Y-%m-%d')
    def save(msg): os.makedirs(pub.root + '/_state', exist_ok=True); json.dump(R, open(f, 'w')); pub.io.push(msg)
    if R.get('state') == 'sending': R['state'] = 'uncertain'; pub.alert(f'the morning post of {R["day"]}: a run ended while posting. Look at the channel. It will not be posted again.'); save('The morning post needs a look')
    if not FIRST <= now.hour < LAST or R.get('day') == day: return
    t = text(pub.root, now); img = tempfile.gettempdir() + '/alem24-morning.jpg'; under = None
    try: sunrise.draw(pub.root, now, img); under = caption(pub.root, now)
    except Exception as x: print('The morning picture was not made, so the post is text:', type(x).__name__, x)
    R.clear(); R.update(day=day, state='sending'); save(f'The morning post of {day}: sending')
    def out():
        if under:
            try: return pub.io.send(img, under, silent=True)
            except Refused as x: print('Telegram refused the morning picture, so the post is text:', x)      # a refusal is a clear no: nothing was posted
        return pub.io.send_text(t, silent=True)
    try: R['message'] = out(); R['state'] = 'posted'
    except Refused as x: R['state'] = 'refused'; pub.alert(f'the morning post: Telegram refused it ({x})')
    except Exception as x: R['state'] = 'uncertain'; pub.alert(f'the morning post: no clear answer from Telegram ({type(x).__name__}). Look at the channel. It will not be posted again.')
    save(f'The morning post of {day}: {R["state"]}')
