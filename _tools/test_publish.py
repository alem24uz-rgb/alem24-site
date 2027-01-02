"""Tests with a pretend GitHub and a pretend Telegram. Nothing leaves this computer."""
import copy, datetime as D, io, json, os, re, shutil, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import pages, roundup
from publish import Publisher, Refused, TZ
import social, cyr
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FULL = json.load(open(ROOT + '/_tools/config.json')); CFG = {k: v for k, v in FULL.items() if k not in ('seed', 'bot', 'auto_sections', 'auto_daily', 'change_old_posts', 'roundup', 'rank', 'dawn', 'thisday', 'fixes')}; CFG.update(open_hour=8, close_hour=22, first_gap=90, gap=60); OLD = dict(CFG, seed={k: v for k, v in FULL['seed'].items() if k != 'update_first'}); S = os.environ['STORIES']
def jpg(w=1200, h=800): b = io.BytesIO(); Image.new('RGB', (w, h), '#456').save(b, 'JPEG'); return b.getvalue()
class Fake:
    def __init__(s): s.t = D.datetime(2026, 12, 28, 10, 0, tzinfo=TZ); s.pulls = []; s.sent = []; s.pushes = []; s.photo = jpg(); s.page = True; s.tg = 'ok'; s.files = {}; s.push_fails = False
    def now(s): return s.t
    def closed_pulls(s): return copy.deepcopy(s.pulls)
    def read(s, p, sha): return s.files[(p, sha)]
    def download(s, u):
        if s.photo is None: raise OSError('404')
        return s.photo
    def push(s, m):
        if s.push_fails: raise RuntimeError('push')
        s.pushes.append(m)
    def page_ok(s, slug, title): return s.page
    def send(s, img, text, silent=False):
        assert any(x.endswith(': sending') for x in s.pushes[-1:]), 'state must be saved before sending'
        if s.tg == 'refused': raise Refused('error 400')
        s.sent.append((os.path.basename(img), text)); s.quiet = getattr(s, 'quiet', []) + [silent]
        if s.tg == 'lost': raise TimeoutError()
        return len(s.sent)
    def add(s, n, slug, merged=True, by='alem24uz-rgb', extra=(), edit=lambda t: t, photo=...):
        p, i = f'content/stories/{slug}.md', f'images/{slug}.jpg'; text = edit(open(f'{S}/{slug}.md').read()).encode(); names = [p, *extra]
        photo = s.photo if photo is ... else photo
        for sha in (f'm{n}', f'h{n}'):
            s.files[(p, sha)] = text
            if b'image_url: "http' in text and photo is not None: s.files[(i, sha)] = photo
        if (i, f'm{n}') in s.files: names.append(i)
        s.files[(p, 'main')] = text
        s.pulls.append(dict(number=n, merged=merged, merged_by=by if merged else None, merge_sha=f'm{n}', head_sha=f'h{n}', files=[dict(filename=x, status='added') for x in names]))
class T(unittest.TestCase):
    def setUp(s): s.d = tempfile.mkdtemp(); s.f = Fake(); shutil.copy(ROOT + '/fonts.css', s.d); s.f.changed = []; s.f.change = lambda n, img, text: s.f.changed.append((n, img and os.path.basename(img), text))
    def tearDown(s): shutil.rmtree(s.d)
    def run_(s, minutes=0): s.f.t += D.timedelta(minutes=minutes); p = Publisher(s.d, CFG, s.f); a = p.run(); s.st = p.st; return a
    def state(s, k): return s.st['stories'][k]['state']
    def test_yes(s):
        s.f.add(1, 'serbiya-saylaw'); s.assertEqual(s.run_(), []); s.assertEqual(len(s.f.sent), 1); s.assertTrue(os.path.exists(s.d + '/serbiya-saylaw/index.html')); s.assertEqual(s.state('serbiya-saylaw'), 'posted')
    def test_double_run(s):
        s.f.add(1, 'serbiya-saylaw')
        for _ in range(5): s.run_(120)
        s.assertEqual(len(s.f.sent), 1)
    def test_rejected(s):
        s.f.add(1, 'serbiya-saylaw', merged=False); s.assertEqual(s.run_(), []); s.assertEqual(s.f.sent, []); s.assertFalse(os.path.exists(s.d + '/serbiya-saylaw')); s.assertEqual(s.st['pulls']['1'], 'rejected')
    def test_merged_by_someone_else(s):
        s.f.add(1, 'serbiya-saylaw', by='visitaral-uz'); s.assertEqual(len(s.run_()), 1); s.assertEqual(s.f.sent, []); s.assertFalse(os.path.exists(s.d + '/serbiya-saylaw'))
    def test_broken_photo(s):
        for bad in (b'not a photo', jpg()[:900], jpg(300, 200), None):
            s.setUp(); s.f.photo = bad; s.f.add(1, 'serbiya-saylaw'); s.f.add(2, 'kongo-ebola'); a = s.run_()
            s.assertEqual(len(a), 1); s.assertIn('photo', a[0]); s.assertFalse(os.path.exists(s.d + '/serbiya-saylaw')); s.assertEqual(s.state('kongo-ebola'), 'posted')   # the other story goes on
    def test_no_photo_on_the_site(s):      # no story without a picture on the pages either (29 Dec 2026)
        s.f.add(1, 'kongo-ebola'); s.run_(); r = lambda f: open(s.d + f, encoding='utf-8').read()
        s.assertIn('<figure class="ph"><img src="/img/kongo-ebola-card.jpg"', r('/kongo-ebola/index.html')); s.assertIn('src="/img/kongo-ebola-card-kr.jpg"', r('/kr/index.html'))
    def test_no_photo_uses_card(s): s.f.add(1, 'kongo-ebola'); s.run_(); s.assertEqual(s.f.sent[0][0], 'kongo-ebola-card-kr.jpg')
    def test_page_does_not_open(s):
        s.f.page = False; s.f.add(1, 'kongo-ebola'); a = [s.run_(15) for _ in range(5)]; s.assertEqual(sum(map(len, a)), 1); s.assertEqual(s.f.sent, []); s.f.page = True; s.run_(120); s.assertEqual(s.f.sent, [])
    def test_lost_answer_never_resent(s):
        s.f.tg = 'lost'; s.f.add(1, 'kongo-ebola'); s.assertEqual(len(s.run_()), 1); s.f.tg = 'ok'; [s.run_(120) for _ in range(3)]; s.assertEqual(len(s.f.sent), 1); s.assertEqual(s.state('kongo-ebola'), 'uncertain')
    def test_run_dies_while_sending(s):
        s.f.add(1, 'kongo-ebola'); s.f.send = lambda *a, **k: (_ for _ in ()).throw(SystemExit()); s.assertRaises(SystemExit, s.run_); del s.f.send; s.assertEqual(len(s.run_(120)), 1); s.assertEqual(s.f.sent, [])
    def test_state_cannot_be_saved(s): s.f.add(1, 'kongo-ebola'); s.f.push_fails = True; s.assertRaises(RuntimeError, s.run_); s.assertEqual(s.f.sent, [])
    def test_refused(s): s.f.tg = 'refused'; s.f.add(1, 'kongo-ebola'); s.assertEqual(len(s.run_()), 1); s.f.tg = 'ok'; s.run_(120); s.assertEqual(s.f.sent, [])
    def test_times(s):
        for i, k in enumerate(['serbiya-saylaw', 'kongo-ebola', 'tramp-chip-nizami', 'kashmir-qar', 'qitay-joldas', 'shaxmat-abdusattorov'], 1): s.f.add(i, k)
        s.f.t = D.datetime(2026, 12, 28, 6, 0, tzinfo=TZ); at = []
        for _ in range(200):
            n = len(s.f.sent); s.run_(15)
            if len(s.f.sent) > n: at.append(s.f.t)
        s.assertEqual(len(at), 6); gaps = [(b - a).seconds // 60 for a, b in zip(at, at[1:])]; s.assertEqual(gaps, [90] * 4 + [60]); s.assertTrue(all(8 <= x.hour < 22 for x in at))
    def test_night(s): s.f.t = D.datetime(2026, 12, 28, 22, 5, tzinfo=TZ); s.f.add(1, 'kongo-ebola'); s.run_(); s.assertEqual(s.f.sent, []); s.run_(9 * 60 + 56); s.assertEqual(len(s.f.sent), 1)
    def test_edit_not_posted_again(s): s.f.add(1, 'kongo-ebola'); s.run_(); s.f.add(2, 'kongo-ebola', edit=lambda t: t.replace('14 mıńnan astı', '14 mıńnan asıp ketti')); s.run_(120); s.assertEqual(len(s.f.sent), 1); s.assertIn('asıp ketti', open(s.d + '/kongo-ebola/index.html').read())
    def test_changed_later_is_not_published(s):
        s.f.add(1, 'serbiya-saylaw'); s.run_(); page = open(s.d + '/serbiya-saylaw/index.html').read(); pic = open(s.d + '/img/serbiya-saylaw.jpg', 'rb').read()
        s.f.files[('content/stories/serbiya-saylaw.md', 'main')] = b'changed by a push to main'; s.f.photo = jpg(1000, 900); s.run_(120)
        s.assertEqual(open(s.d + '/serbiya-saylaw/index.html').read(), page); s.assertEqual(open(s.d + '/img/serbiya-saylaw.jpg', 'rb').read(), pic)
        s.f.add(2, 'serbiya-saylaw', by='visitaral-uz', edit=lambda t: t.replace('65 jasta', '66 jasta')); s.assertEqual(len(s.run_(120)), 1); s.assertEqual(open(s.d + '/serbiya-saylaw/index.html').read(), page)
        s.f.add(3, 'serbiya-saylaw', edit=lambda t: t.replace('65 jasta', '66 jasta')); s.run_(120); s.assertIn('66 jasta', open(s.d + '/serbiya-saylaw/index.html').read()); s.assertEqual(len(s.f.sent), 1)
    def test_text_or_photo_differs_from_pull_request(s):
        s.f.add(1, 'serbiya-saylaw'); s.f.files[('content/stories/serbiya-saylaw.md', 'm1')] += b' x'
        s.f.add(2, 'kashmir-qar'); s.f.files[('images/kashmir-qar.jpg', 'm2')] = jpg(1300, 900); s.assertEqual(len(s.run_()), 2); s.assertEqual(s.f.sent, [])
    def test_launch(s):
        c = FULL['seed']['commit']
        for k in FULL['seed']['post'] + FULL['seed']['site_only']: s.f.files[(f'content/stories/{k}.md', c)] = open(f'{S}/{k}.md', 'rb').read()
        s.f.add(1, 'serbiya-saylaw'); s.f.t = D.datetime(2026, 12, 28, 12, 0, tzinfo=TZ); at = []
        for _ in range(70):
            n = len(s.f.sent); s.f.t += D.timedelta(minutes=15); s.assertEqual(Publisher(s.d, OLD, s.f).run(), [])
            if len(s.f.sent) > n: at.append(s.f.t)
        s.assertEqual([x[0].replace('-card-kr', '')[:-4] for x in s.f.sent], FULL['seed']['post']); s.assertEqual({(b - a).seconds // 60 for a, b in zip(at, at[1:])}, {90}); s.assertTrue(os.path.exists(s.d + '/shaxmat-abdusattorov/index.html')); s.assertNotIn('upay', open(s.d + '/index.html').read())
    def test_update_before_launch_post(s):
        c = FULL['seed']['commit']
        for k in FULL['seed']['post'] + FULL['seed']['site_only']: s.f.files[(f'content/stories/{k}.md', c)] = open(f'{S}/{k}.md', 'rb').read()
        s.f.add(5, 'kashmir-qar', edit=lambda t: t.replace('keminde toǵız adam qaytıs boldı. Srinagar', 'keminde on adam qaytıs boldı. Srinagar'))
        for _ in range(60): s.f.t += D.timedelta(minutes=15); s.assertEqual(Publisher(s.d, OLD, s.f).run(), [])
        s.assertEqual(len(s.f.sent), 5); s.assertTrue(any('кеминде он адам' in x[1] for x in s.f.sent))
    def test_extra_file_or_bad_format(s): s.f.add(1, 'kongo-ebola', extra=['CLAUDE.md']); s.f.add(2, 'serbiya-saylaw', edit=lambda t: t.replace('CC0', 'All rights reserved')); s.assertEqual(len(s.run_()), 2); s.assertEqual(s.f.sent, [])
    def test_word_al(s):      # Alimbek saw «Аль екиншиси» on 1 Jan 2027: a name in one story changed the word al (but) in all others
        import cyr; s.assertEqual(cyr.cyr('Al-Gaili, al ol Ras-al-Xaymada'), 'Аль-Гаили, ал ол Рас-аль-Хаймада')
        s.f.add(1, 'kongo-ebola', edit=lambda t: t.replace('status:', 'cyr:\n  Al: "Аль"\nstatus:', 1)); s.f.add(2, 'kashmir-qar', edit=lambda t: t + '\n\nBiri keldi, al ekinshisi ketti.\n'); s.run_(); s.assertIn('Бири келди, ал екиншиси кетти.', open(s.d + '/kr/kashmir-qar/index.html').read())
    def test_youtube_on_page(s):      # the field video (1 Jan 2027): the name under it comes from YouTube; a video that may not be shown is left out and the story still goes out
        put = lambda id: (lambda t: t.replace('status:', f'video: "https://www.youtube.com/watch?v={id}"\nvideo_by: "Fake"\nstatus:', 1)); old = s.f.download
        def get(u):
            if 'oembed' not in u: return old(u)
            if 'BBBB' in u: raise OSError('401')
            return json.dumps({'author_name': 'Tesla "x"'}).encode()
        s.f.download = get; s.f.add(1, 'kongo-ebola', edit=put('AAAAAAAAAA1')); s.f.add(2, 'kashmir-qar', edit=put('BBBBBBBBBBB')); s.assertFalse(s.run_()); r = lambda p: open(s.d + p).read()
        for k in ('', '/kr'): t = r(k + '/kongo-ebola/index.html'); s.assertIn('youtube-nocookie.com/embed/AAAAAAAAAA1', t); s.assertIn('<bdi>Tesla x </bdi>'.replace(' <', '<'), t); s.assertNotIn('Fake', t); s.assertNotIn('<iframe', r(k + '/kashmir-qar/index.html'))
        import story; m = story.parse(open(s.d + '/_stories/kongo-ebola.md').read()); m['video'] = 'https://evil.uz/watch?v=AAAAAAAAAA1'; s.assertTrue(any('YouTube' in x for x in story.problems('kongo-ebola', m)))
    def test_own_video(s):      # a video made by hand (1 Jan 2027): the channel and the page get it, the picture posts on the other networks are left out
        os.makedirs(s.d + '/img', exist_ok=True); open(s.d + '/img/kongo-ebola.mp4', 'wb').write(b'x'); s.f.add(1, 'kongo-ebola'); s.f.add(2, 'kashmir-qar'); s.run_(); s.run_(95); s.run_(95)
        sent = [x[0] for x in s.f.sent]; s.assertEqual(sent.count('kongo-ebola.mp4'), 1); s.assertIn('kashmir-qar.jpg', sent); r = lambda p: open(s.d + p).read()
        for k in ('', '/kr'): s.assertIn('<video src="/img/kongo-ebola.mp4#t=1" controls', r(k + '/kongo-ebola/index.html')); s.assertNotIn('<video', r(k + '/kashmir-qar/index.html'))
class Buttons(T):
    """The Approve and Reject buttons. Owner = 1, a stranger = 2."""
    def setUp(s):
        super().setUp(); f = s.f; f.open = {}; f.ups = []; f.said = []; f.shown = []; f.uid = 0; f.started = True
        f.open_pulls = lambda: [dict(p) for n, p in sorted(f.open.items()) if str(n) not in s.p.st['pulls']]
        f.files_at = lambda n, sha: f.open[int(n)]['files'] if f.open[int(n)]['head_sha'] == sha else None
        f.is_owner = lambda x: (x['from']['id'] if isinstance(x['from'], dict) else x['from']) == 1
        def updates(off, wait, confirm=False):
            if off: f.ups = [u for u in f.ups if u['update_id'] >= off]
            f.t += D.timedelta(seconds=wait); return list(f.ups)
        def preview(img, post, parts, buttons):
            from publish import NotStarted
            if not f.started: raise NotStarted()
            assert os.path.getsize(img) > 1000; f.shown.append((post, parts, buttons)); f.seen = img
        f.about = lambda *a: True; f.out = []; f.letters = []; f.carried = []; f.say = lambda w, x: f.out.append((w, x)) or True; f.letter = lambda m, h, k: f.letters.append((h, k)) or True; f.carry = lambda m, w: f.carried.append(w) or True
        f.updates = updates; f.preview = preview; f.tell = f.said.append; f.answer = lambda c, say: f.said.append(say)
    def draft(s, n, slug, v='a', edit=lambda t: t, extra=(), photo=True):
        sha = (f'{n}{v}' * 40)[:40].encode().hex()[:40]; p, i = f'content/stories/{slug}.md', f'images/{slug}.jpg'; text = edit(open(f'{S}/{slug}.md').read()).encode(); names = [p, *extra]
        s.f.files[(p, sha)] = text
        if b'image_url: "http' in text and photo: s.f.files[(i, sha)] = s.f.photo; names.append(i)
        s.f.open[n] = dict(number=n, head_sha=sha, files=[dict(filename=x, status='added') for x in names]); return sha
    def tap(s, data, who=1, text='', **msg): s.f.uid += 1; s.f.ups.append(dict(update_id=s.f.uid, callback_query={'id': 'x', 'from': who, 'data': data, 'message': {'text': text, **msg}}))
    def write(s, who=2, kind='private', **m): s.f.uid += 1; s.f.ups.append(dict(update_id=s.f.uid, message={'message_id': s.f.uid, 'chat': {'id': who, 'type': kind}, 'from': {'id': who, 'first_name': 'Reader', 'is_bot': False}, **m}))
    def test_n_video_preview(s):
        os.makedirs(s.d + '/img', exist_ok=True); open(s.d + '/img/kongo-ebola.mp4', 'wb').write(b'x' * 2000); s.draft(7, 'kongo-ebola'); s.go(); s.assertTrue(s.f.seen.endswith('/img/kongo-ebola.mp4')); s.assertTrue(any(p.startswith('Video: the one above') for p in s.f.shown[-1][1]))
        s.draft(8, 'kashmir-qar'); s.go(); s.assertTrue(s.f.seen.endswith('.jpg')); s.assertFalse(any('Video:' in p for p in s.f.shown[-1][1]))
    def test_m_letter(s):
        s.write(text='/start'); s.write(text='Kegeylide jol ashıldı'); s.write(photo=[1]); s.go(); s.assertEqual([x[0] for x in s.f.out], ['2', '2']); s.assertEqual(s.f.letters, [('✉️ Reader', '#u2')] * 2); s.assertEqual(s.f.sent, [])
        s.go(); s.assertEqual(len(s.f.letters), 2); s.assertNotIn('Reader', open(s.d + '/_state/queue.json').read()); s.assertNotIn('Kegeylide', open(s.d + '/_state/queue.json').read())
    def test_m_answer(s):
        b = {'from': {'is_bot': True}}
        s.write(who=1, text='Raxmet', reply_to_message={**b, 'text': '✉️ A\n\n#u9 x\n\n#u77'}); s.write(who=1, text='hello'); s.write(who=1, text='x', reply_to_message={'from': {'is_bot': False}, 'text': '#u5'}); s.write(who=2, text='x', reply_to_message={**b, 'text': '#u5'}); s.go()
        s.assertEqual(s.f.carried, ['77']); s.assertEqual(len(s.f.letters), 1)
    def test_m_his_voice(s):
        s.write(who=2, voice={'file_id': 'R'}, date=5); s.go(); s.assertNotIn('"recording"', open(s.d + '/_state/queue.json').read())
        s.write(who=1, voice={'file_id': 'V'}, date=7); s.go(); s.assertEqual(json.load(open(s.d + '/_state/queue.json')).get('recording'), {'id': 'V', 'at': 7})
    def test_evening_list(s):
        sys.path[:0] = [ROOT + '/_tools/video']; import choose, evening
        t = D.datetime(2026, 12, 31, 19, 50, tzinfo=choose.TZ); m = lambda k, sec, h, title='Jańalıq', **x: {'slug': k, 'section': sec, 'title': title, 'summary': '', 'status': 'approved', 'date': (t - D.timedelta(hours=h)).strftime('%Y-%m-%d %H:%M'), **x}
        A = [m('w', 'Dúnya', 1), m('u', 'Ózbekstan', 2), m('q', 'Qaraqalpaqstan', 3), m('old', 'Dúnya', 25), m('no', 'Dúnya', 1, status='draft'), m('wait', 'Dúnya', 1)] + [m(f'n{i}', 'Dúnya', 2, 'Uzın atama ' * 7) for i in range(60)]; Q = {x['slug']: {'state': 'posted'} for x in A if x['slug'] != 'wait'}
        S = evening.pick(A, Q, t); s.assertEqual([x['slug'] for x in S[:2]], ['q', 'u']); s.assertEqual(len(S), 63); s.assertEqual(len(evening.pick(A, Q, t, t - D.timedelta(hours=26))), 64); s.assertEqual(len(evening.script(S, t)), 64)
        tg, n, _, about = evening.texts('2026-12-31', S); s.assertLess(len(re.sub('<[^>]+>', '', tg)), 1024); s.assertLessEqual(len(n['instagram']), 2200); s.assertLessEqual(len(n['threads']), 500); s.assertLess(len(about.encode()), 5000); [s.assertNotIn(z, tg) for z in ('href', 'http', '@', 'alem24.uz')]; s.assertIn('ÁLEM 24', tg)
    def test_m_evening_button(s):
        day = lambda: s.f.t.strftime('%Y-%m-%d'); q = lambda: json.load(open(s.d + '/_state/queue.json')); s.f.t = s.f.t.replace(hour=20, minute=0); s.go(1)
        s.tap('e:' + day(), who=2); s.go(1); s.assertNotIn('evening_now', q())      # only he
        s.tap('e:2020-01-01'); s.go(1); s.assertNotIn('evening_now', q())      # an old button
        s.tap('e:' + day()); s.go(1); s.assertEqual(q()['evening_now'], day()); s.tap('e:' + day()); s.go(1); s.assertEqual(s.f.sent, [])
        s.f.t = (s.f.t + D.timedelta(days=1)).replace(hour=21, minute=5); s.tap('e:' + day()); s.go(1); s.assertNotEqual(q()['evening_now'], day())      # after 21:00
    def test_m_post_again(s):
        send = s.f.send; s.f.add(1, 'kongo-ebola') if hasattr(s.f, 'add') else None; q = lambda: json.load(open(s.d + '/_state/queue.json'))['stories']
        s.draft(5, 'kongo-ebola'); h = s.draft(5, 'kongo-ebola')
        def lost(*a, **k): raise RuntimeError('x')
        s.f.send = lost; s.go(); s.tap(f'y:5:{h}'); [s.go() for _ in range(3)]; s.assertEqual(q()['kongo-ebola']['state'], 'uncertain')
        s.f.send = send; s.go(); s.assertEqual(s.f.sent, [])      # never by itself
        s.f.send = lost; [s.go(post_again=['kongo-ebola']) for _ in range(3)]; s.assertEqual((q()['kongo-ebola']['state'], q()['kongo-ebola']['again']), ('uncertain', True))
        s.f.send = send; [s.go(post_again=['kongo-ebola']) for _ in range(3)]; s.assertEqual(s.f.sent, [])      # one more try, never two
    def test_m_flood_and_groups(s): [s.write(text='x') for _ in range(40)]; s.write(who=-5, kind='group', text='x'); s.write(who=3, text='y'); s.go(); s.assertEqual(len(s.f.letters), 11)
    def test_m_live_letter(s):
        import types; src = open(os.path.dirname(os.path.abspath(__file__)) + '/run.py').read(); calls = []; ns = {'__file__': ROOT + '/_tools/run.py', '__name__': 'x'}
        exec(src.split('class Rehearsal')[0], ns); ns['bot'] = lambda method, **a: calls.append((method, a)) or {'message_id': 1}; io_ = ns['Live'](); io_.who = 1
        m = {'chat': {'id': 2, 'type': 'private'}, 'message_id': 8, 'from': {'id': 2}}
        io_.letter({**m, 'text': 'a' * 4096}, 'H', '#u2'); io_.letter({**m, 'photo': [1], 'caption': 'b' * 1024}, 'H', '#u2'); io_.letter({**m, 'sticker': 1}, 'H', '#u2'); io_.carry(m, '2')
        s.assertEqual([c[0] for c in calls], ['sendMessage', 'sendMessage', 'copyMessage', 'copyMessage', 'sendMessage', 'copyMessage'])
        for _, a in calls[:5]: s.assertEqual(a['chat_id'], 1); x = a.get('text') or a.get('caption'); s.assertTrue(x is None or x.endswith('#u2') and len(x) <= (4096 if 'text' in a else 1024))
    def go(s, minutes=15, **c): s.f.t += D.timedelta(minutes=minutes); s.p = Publisher(s.d, {**CFG, 'bot': True, 'listen_seconds': 0, 'open_hour': 0, 'close_hour': 24, **c}, s.f); a = s.p.run(); s.st = s.p.st; return a
    def run_(s, minutes=0): return s.go(minutes)
    test_night = test_times = None      # these are about the old hours, 8 to 22
    def desk(s):
        f = s.f; f.notes = []; f.pins = []; f.menu = lambda text, rows=None, keys=None: f.notes.append((text, rows, keys)); f.pin = lambda m: f.pins.append(m) or True; f.unpin = lambda m: f.pins.remove(m)
        f.text_ = []; f.send_text = lambda t, silent=False: f.text_.append((t, silent)) or 900; f.download = lambda u: (''.join(f'<i data-post="alem24_uz/{i}"></i><span class="tgme_widget_message_views">{i * 10}</span>' for i in range(1, 9)) if 't.me' in u else '').encode() or s.f.photo
    def q(s): return json.load(open(s.d + '/_state/queue.json'))
    def test_k_waiting_and_line(s):
        s.desk(); h = s.draft(5, 'kongo-ebola'); g = s.draft(6, 'qitay-joldas'); s.go(); s.assertEqual([b[1][:2] for r in s.f.shown[0][2] for b in r], ['y:', 'n:', 'l:', 'b:']); s.assertIn('Update script', s.f.notes[0][0])
        s.write(who=1, text='📋 Waiting'); s.go(1); t, rows, _ = s.f.notes[-1]; s.assertIn('Waiting for you: 2', t); s.assertEqual(len(rows), 3); s.assertEqual(s.f.letters, [])
        s.write(who=2, text='📋 Waiting'); n = len(s.f.notes); s.go(1); s.assertEqual(len(s.f.notes), n); s.assertEqual(len(s.f.letters), 1)      # only he
        s.tap(f'y:5:{h}', who=2); s.go(1); s.assertEqual(s.f.sent, []); s.tap(f'y:5:{h}'); s.tap(f'n:6:{g}'); s.go(1); s.assertEqual(len(s.f.sent), 1); s.assertEqual(s.q()['line'], {}); s.assertTrue(any('got it' in x for x in s.f.said))
        s.write(who=1, text='📋 Waiting'); s.go(1); s.assertIn('Nothing is waiting', s.f.notes[-1][0]); s.assertNotIn('Kongo', open(s.d + '/_state/queue.json').read())
    def test_k_approve_all(s):
        s.desk(); h = s.draft(5, 'kongo-ebola'); g = s.draft(6, 'qitay-joldas'); s.go(); s.write(who=1, text='📋 Waiting'); s.go(1); rows = s.f.notes[-1][1]
        kb = {'inline_keyboard': [[{'text': a, 'callback_data': b} for a, b in r] for r in rows]}; press = lambda d, who=1: (s.tap(d, who=who), s.f.ups[-1]['callback_query'].setdefault('message', {}).update(reply_markup=kb))
        self_ = rows[-1][0][1]; s.assertEqual(self_, 'z:ask:0'); press(self_, 2); s.go(1); s.assertNotIn('every', s.q())      # only he
        press(self_); s.go(1); s.assertEqual(s.f.sent, []); t, yn, _ = s.f.notes[-1]; s.assertIn('Publish all 2', t); press(yn[0][1][1]); s.go(1); s.assertEqual(s.f.sent, []); press(yn[0][0][1]); s.go(1); s.assertEqual(s.f.sent, [])      # No, and then an old Yes
        press(self_); s.go(1); yes = s.f.notes[-1][1][0][0][1]; s.draft(6, 'qitay-joldas', 'b'); s.go(1); press(yes); s.go(1); s.assertEqual(len(s.f.sent), 1); s.assertIn('In line now: 1', str(s.f.said)); press(yes); s.go(1); s.assertEqual(len(s.f.sent), 1)      # a changed draft is not taken, and Yes counts once
    def test_k_the_press_is_saved_before_the_work(s):
        s.desk(); h = s.draft(5, 'kongo-ebola'); s.go(); s.tap(f'y:5:{h}'); a = Publisher.accept
        def die(*x): raise SystemExit()
        Publisher.accept = die
        try: s.assertRaises(SystemExit, s.go)
        finally: Publisher.accept = a
        s.assertIn('5', s.q()['line']); s.f.ups = []; s.go(); s.assertEqual(len(s.f.sent), 1)
    def test_k_later(s):
        s.desk(); h = s.draft(5, 'kongo-ebola'); s.go(); s.tap(f'l:5:{h}'); s.go(1); s.assertEqual(s.f.notes[-1][1][0][0][1], f't:5:{h}:08:00'); s.assertLessEqual(len(f't:12345:{h}:08:00'), 64)
        s.f.t = s.f.t.replace(hour=23); s.tap(f't:5:{h}:08:00'); s.go(1); s.assertIn('tomorrow at 08:00', s.f.said[-1]); s.go(8 * 60); s.assertEqual(s.f.sent, []); s.go(70); s.assertEqual(len(s.f.sent), 1); s.go(3000); s.assertEqual(len(s.f.sent), 1)
    def test_k_breaking_at_night_is_silent(s): s.f.t = s.f.t.replace(hour=23); s.desk(); h = s.draft(5, 'kongo-ebola'); s.go(); s.tap(f'b:5:{h}'); s.go(1, first_gap=0, gap=0, open_hour=0, close_hour=24); s.assertEqual(s.f.quiet, [True])
    def test_k_breaking(s):
        s.desk(); h = s.draft(5, 'kongo-ebola'); g = s.draft(6, 'qitay-joldas'); s.go(); s.tap(f'y:6:{g}'); s.tap(f'b:5:{h}'); s.go(1, first_gap=0, gap=0); s.assertEqual(s.f.sent[0][0], 'kongo-ebola-card-kr.jpg'); s.assertIn('ШУҒЫЛ', s.f.sent[0][1]); s.assertNotIn('ШУҒЫЛ', s.f.sent[1][1]); s.assertEqual(s.f.pins, [1]); s.assertEqual(s.f.quiet, [False, True])      # only breaking news makes a sound
        s.go(600); s.assertEqual(s.f.pins, [1]); s.go(900); s.assertEqual(s.f.pins, [])
    def test_k_pause(s):
        s.desk(); s.go(); s.write(who=1, text='⏸ Pause'); s.go(1); s.assertTrue(s.q()['paused']); s.draft(5, 'kongo-ebola', edit=s.mark); h = s.draft(6, 'qitay-joldas'); s.go(**s.AUTO); s.assertEqual((len(s.f.sent), len(s.f.shown)), (0, 2))
        s.tap(f'y:6:{h}'); s.go(1, **s.AUTO); s.assertEqual(len(s.f.sent), 1)      # his own yes still counts
        s.write(who=1, text='▶️ Resume'); s.go(1, **s.AUTO); s.assertNotIn('paused', s.q()); s.go(**s.AUTO); s.assertEqual(len(s.f.sent), 1)      # the story of the pause waits for him
    def test_k_members(s):
        import desk; s.desk(); s.go(); s.f.members = lambda: 104; day = s.f.t.date(); H = {str(day - D.timedelta(days=i)): {'alem24_uz': [92, 22, n]} for i, n in ((0, 100), (1, 97), (5, 80), (9, 3))}; os.makedirs(s.d + '/_state', exist_ok=True); json.dump({'history': H}, open(s.d + '/_state/rank.json', 'w')); s.assertEqual(desk.members(s.p), '👥 <b>Members: 104</b> (+4 since 5:00 today, +24 in 5 days)')
    def test_k_listens(s):
        import desk; s.desk(); s.go(); d = str(s.f.t.date()); w = str(s.f.t.date() - desk.D.timedelta(days=6)); o = str(s.f.t.date() - desk.D.timedelta(days=7)); J = {'stories': [{'slug': 'b-b-b', 'n': 7}, {'slug': 'a-a-a', 'n': 7}, {'slug': 'x<b>', 'n': 99}] + [{'slug': f'old-{i}', 'n': 1} for i in range(6)], 'days': [{'day': d, 'n': 3}, {'day': w, 'n': 4}, {'day': o, 'n': 13}]}
        s.f.download = lambda u: json.dumps(J).encode(); x = desk.listens(s.p); s.assertIn('Today 3, 7 days 7, all time 20', x); s.assertIn('7 – a-a-a\n7 – b-b-b\n1 – old-0', x); s.assertEqual(x.count(' – '), 3); s.assertNotIn('x<b>', x)
        s.f.download = lambda u: b'{"stories":[],"days":[]}'; s.assertIn('Nobody has listened yet', desk.listens(s.p)); s.f.download = lambda u: b'oops'; s.assertEqual(desk.listens(s.p), '🎧 Listening: no numbers now.')
        t = '<b>top</b>\n' + '\n'.join(f'{i} 👁 ' + 'a' * 80 for i in range(90)); y = desk.short(t); s.assertLess(len(y), 4096); s.assertTrue(y.endswith('a\n…') and y.startswith('<b>top</b>')); s.assertEqual(desk.short('<b>x</b>'), '<b>x</b>')
    def test_k_readers(s):
        import desk; s.desk(); s.go(); d = str(s.f.t.date()); s.f.download = lambda u: json.dumps({'days': {d: {'telegram': 5, 'evil<b>': 9}, '2026-12-27': {'telegram': 2, 'google': 4}}, 'site': 77}).encode(); x = desk.readers(s.p); s.assertIn('5 / 7 – Telegram\n0 / 4 – Google', x); s.assertNotIn('evil', x); s.assertIn('77', x)
    def test_k_clicks(s):
        import desk; s.desk(); s.go(); now = D.datetime(2027, 1, 5, 12, tzinfo=s.f.t.tzinfo); L = ['serbiya-saylaw', 'shaxmat-abdusattorov', 'kongo-ebola', 'tramp-chip-nizami', 'kashmir-qar']; os.makedirs(s.d + '/_stories', exist_ok=True); [shutil.copy(f'{S}/{k}.md', s.d + '/_stories/') for k in L]
        W = {k: {'message': i, 'since': '2027-01-04T10:00:00+05:00'} for i, k in enumerate(L, 1)}; W['old'] = {'message': 9, 'since': '2027-01-01T09:00:00+05:00'}; V = {**dict.fromkeys(range(1, 6), 50), 9: 999}
        s.f.download = lambda u: json.dumps({'clicks': {'kongo-ebola': 10}}).encode(); x = desk.clicked(s.p, W, V, now); s.assertIn('All posts: 4.0', x); s.assertIn('20 (10 of 50)', x); s.f.download = lambda u: b'{}'; s.assertIn('Not enough', desk.clicked(s.p, W, V, now)); s.f.download = lambda u: b'<'; s.assertEqual(desk.clicked(s.p, W, V, now), '')
    def test_k_main_and_topics(s):
        s.desk(); L = ['serbiya-saylaw', 'kongo-ebola', 'kashmir-qar', 'qitay-joldas']; H = {k: s.draft(5 + i, k, edit=lambda t: t.replace('title: "', 'title: "Venesuela: ')) for i, k in enumerate(L)}; s.go(); [s.tap(f'y:{5 + i}:{H[k]}') for i, k in enumerate(L)]; [s.go(1, first_gap=0, gap=0) for _ in range(5)]; r = lambda p: open(s.d + p).read(); lead = lambda: re.search(r'<article class="lead.*?<h2><a href="/([^/"]+)/', r('/index.html'), re.S)[1]
        s.write(who=1, text='⭐ Main story'); s.go(1); rows = [b for row in s.f.notes[-1][1] for b in row]; s.assertIn('m:kongo-ebola', [b[1] for b in rows]); s.assertNotIn('m:auto', [b[1] for b in rows]); first = lead(); pick = next(k for k in L if k != first)
        s.tap(f'm:{pick}', who=2); s.go(1); s.assertNotIn('main', s.q()); s.tap(f'm:{pick}'); s.go(1); s.go(1); s.assertEqual(lead(), pick); s.tap('m:auto'); s.go(1); s.go(1); s.assertEqual(lead(), first); s.tap('m:joq-jer'); s.go(1); s.assertNotIn('main', s.q())
        s.write(who=1, text='topic Marsqa'); s.go(1); s.assertIn('I found 0', s.f.notes[-1][0]); s.write(who=1, text='topic <b>'); s.go(1); s.assertIn('⚠️', s.f.notes[-1][0]); s.write(who=2, text='topic Venesuela'); s.go(1); s.assertEqual(s.q().get('topics_own', []), [])
        s.write(who=1, text='topic Venesuela'); s.go(1); s.go(1); s.assertEqual(s.q()['topics_own'], ['Venesuela']); s.assertIn('/kongo-ebola/', r('/tema/venesuela/index.html')); s.assertIn('/tema/venesuela/', r('/tema/index.html')); s.write(who=1, text='🏷 Topics'); s.go(1); s.assertIn('Venesuela: 4 stories', s.f.notes[-1][0])
        s.tap('t:del:venesuela'); s.go(1); s.go(1); s.assertEqual(s.q()['topics_own'], []); s.assertNotIn('/tema/venesuela/', r('/tema/index.html')); s.tap('t:yes:2026-12-28'); s.go(1); s.assertEqual(s.q()['topics_own'], [])
    def test_k_fix(s):
        import fix, story; s.desk(); s.f.done = []; s.f.change = lambda m, i, x: s.f.done.append((m, i, x)); h = s.draft(5, 'kongo-ebola'); s.go(); s.tap(f'y:5:{h}'); [s.go(1, first_gap=0, gap=0) for _ in range(3)]; f = s.d + '/_stories/kongo-ebola.md'; r = lambda: open(f, encoding='utf-8').read()
        say = lambda x, who=1: (s.write(who=who, text=x), s.go(1)); last = lambda: s.f.notes[-1]; plain = lambda: re.sub('<[^>]+>', '', last()[0]); was = r(); m = story.parse(was); w = re.findall(r'(?<!\w)[a-zıáǵńóú]{6,}(?!\w)', m['title'])[0]; c = fix.cyr.cyr(w, *fix.own(m))
        say('✏️ Fix'); s.assertEqual(last()[1][0][0][1], 'f:s:kongo-ebola'); s.tap('f:s:kongo-ebola', who=2); s.go(1); s.assertNotIn('fixing', s.q()); s.tap('f:s:kongo-ebola'); s.go(1); s.assertIn('сизиң', last()[0])
        say(f'{c} = бизиң', who=2); s.assertNotIn('Change this', last()[0]); say('joqsóz = bar'); s.assertIn('did not find', last()[0]); say(f'{c} = <b>'); s.assertIn('only words', last()[0]); say(f'{w} = ' + 'a' * 150); s.assertIn('not possible', last()[0]); s.assertEqual(r(), was)
        say(f'{c} = бизиң'); s.assertIn(f'«{w}» → «biziń»', plain()); s.assertNotIn('biziń', open(s.d + '/_state/queue.json').read()); x = plain(); s.tap('f:y:kongo-ebola', who=2, text=x); s.go(1); s.assertEqual(r(), was); s.tap('f:y:kongo-ebola', text=x); s.go(1)
        s.assertIn('biziń', story.parse(r())['title']); s.assertEqual(len(s.f.done), 1); s.assertIn('бизиң', s.f.done[0][2]); s.assertEqual(s.f.done[0][0], 1); s.assertIn('бизиң', open(s.d + '/kr/kongo-ebola/index.html').read()); s.assertEqual(len(s.f.sent), 1); s.assertNotIn('fixing', s.q()); s.assertEqual(story.parse(r())['sources'], m['sources'])
        s.tap('f:y:kongo-ebola', text=x); s.go(1); s.assertEqual(len(s.f.done), 1); say('fix t.me/alem24_uz/1'); s.assertEqual(s.q()['fixing']['slug'], 'kongo-ebola'); say('fix t.me/alem24_uz/999'); s.assertIn('did not find', last()[0]); s.f.change = lambda *a: 1 / 0; say('бизиң = сизиң'); s.tap('f:y:kongo-ebola', text=plain()); s.go(1); s.assertIn('NOT changed', s.f.said[-1]); s.assertIn('siziń', r())
    def three(s):
        s.desk(); L = ['serbiya-saylaw', 'kongo-ebola', 'kashmir-qar']; H = {k: s.draft(5 + i, k) for i, k in enumerate(L)}; s.go(); [s.tap(f'y:{5 + i}:{H[k]}') for i, k in enumerate(L)]; [s.go(1, first_gap=0, gap=0) for _ in range(4)]
    def test_k_search_hide(s):
        s.three(); last = lambda: s.f.notes[-1]; data = lambda: [b[1] for r in last()[1] or [] for b in r]; say = lambda x, who=1: (s.write(who=who, text=x), s.go(1)); everything = lambda: {p: open(os.path.join(d, p), encoding='utf-8').read() for d, _, F in os.walk(s.d) if '/_' not in d for p in [os.path.join(d, f) for f in F if f.endswith(('.html', '.json', '.xml'))]}
        say('🔎 Search', 2); s.assertNotIn('search', s.q()); say('🔎 Search'); say('Ебола'); s.assertEqual(data(), ['q:kongo-ebola']); say('EBOLA'); s.assertEqual(data(), ['q:kongo-ebola']); say('joqsoz'); s.assertIn('No story', last()[0]); s.tap('q:kongo-ebola'); s.go(1); s.assertEqual(data(), ['f:s:kongo-ebola', 'h:y:kongo-ebola', 'r:kongo-ebola', 'm:kongo-ebola'])
        before = everything(); s.assertTrue(any('kongo-ebola' in t for p, t in before.items())); s.tap('h:y:kongo-ebola', who=2); s.go(1); s.assertEqual(s.q()['stories']['kongo-ebola']['state'], 'posted'); s.tap('m:kongo-ebola'); s.go(1); s.tap('h:y:kongo-ebola'); s.tap('h:y:kongo-ebola'); s.go(1)
        s.assertEqual(s.q()['stories']['kongo-ebola']['state'], 'hidden'); s.assertNotIn('main', s.q()); s.assertFalse(os.path.exists(s.d + '/kongo-ebola') or os.path.exists(s.d + '/kr/kongo-ebola')); s.assertEqual([p for p, t in everything().items() if 'kongo-ebola' in t], []); s.go(5); s.go(40); s.assertEqual(len(s.f.sent), 3)
        say('find ebola'); s.assertIn('hidden', last()[0]); s.tap('q:kongo-ebola'); s.go(1); s.assertEqual(data(), ['h:s:kongo-ebola']); say('🙈 Hide'); s.assertIn('h:s:kongo-ebola', data()); s.assertNotIn('h:y:kongo-ebola', data()); s.tap('h:s:kongo-ebola'); s.go(1); s.assertEqual(s.q()['stories']['kongo-ebola']['state'], 'posted'); s.assertEqual(set(everything()), set(before)); s.go(5); s.assertEqual(len(s.f.sent), 3)
    def test_k_ads(s):
        import ads; s.desk(); f = s.f; f.shownad = []; f.ad = lambda p, t, r: f.shownad.append((p, t, r)); f.file = lambda i: jpg(); f.pins = []; f.pin = lambda m: f.pins.append(m) or True; f.unpin = lambda m: f.pins.remove(m); last = lambda: f.notes[-1]; B = lambda: json.load(open(s.d + '/b.json')); text = 'Қысқы кийимлер <30%> арзан\nНөкис'
        pic = dict(photo=[{'file_id': 'S'}, {'file_id': 'L'}]); s.write(who=2, caption='ad 7 x', **pic); s.write(who=1, caption='hello', **pic); s.go(1); s.assertEqual(f.shownad, []); s.write(who=1, caption='ad', **pic); s.go(1); s.assertIn('words of the ad', last()[0]); s.write(who=1, text='📢 Ads'); s.go(1); s.assertIn('no ads now', last()[0])
        s.write(who=1, caption='3 https://t.me/dukan\n' + text, **pic); s.go(1); p, t, rows = f.shownad[-1]; s.assertEqual(p, 'L'); s.assertIn('&lt;30%&gt;', t); s.assertIn('href="https://t.me/dukan"', t); s.assertEqual([r[0][1] for r in rows], ['a:new:b3', 'a:new:w3', 'a:new:c3', 'a:new:no']); s.assertNotIn('ads', s.q())
        msg = dict(message_id=77, photo=pic['photo'], caption=re.sub('<[^>]+>', '', t).replace('&lt;', '<').replace('&gt;', '>'), caption_entities=[{'type': 'bold'}, {'type': 'text_link', 'url': 'https://t.me/dukan'}]); s.tap('a:new:b3', who=2, **msg); s.go(1); s.assertEqual(f.sent, [])
        s.tap('a:new:b3', **msg); s.tap('a:new:b3', **msg); s.go(1); s.go(1); s.assertEqual(len(f.sent), 1); s.assertEqual(f.sent[0][1], t); s.assertEqual(f.pins, [1]); s.assertEqual([(b['link'], b['text']) for b in B()], [('https://t.me/dukan', text)]); s.assertTrue(os.path.exists(s.d + '/img/b-1.jpg')); u = s.q()['ads']['1']['until']
        s.tap('a:1:p7'); s.go(1); s.assertEqual(D.datetime.fromisoformat(B()[0]['until']) - D.datetime.fromisoformat(u), D.timedelta(days=7)); s.tap('a:1:m7', who=2); s.go(1); s.tap('a:1:m7'); s.go(1); s.assertEqual(B()[0]['until'], u); s.go(60 * 24 * 3 - 30); s.assertEqual(len(B()), 1); s.go(60); s.assertEqual(B(), []); s.assertEqual(f.pins, []); s.assertFalse(os.path.exists(s.d + '/img/b-1.jpg')); s.assertIn('реклама есабы', last()[0]); n = len(f.notes); s.go(5); s.assertEqual(s.q()['ads']['1']['state'], 'done')
        s.tap('a:1:p7'); s.go(1); s.assertEqual(B(), []); msg['message_id'] = 78; f.tg = 'lost'; s.tap('a:new:c5', **msg); s.go(1); s.go(1); s.assertEqual(len(f.sent), 2); s.assertEqual(s.q()['ads']['2']['state'], 'failed'); s.assertEqual(B(), []); f.tg = 'ok'; msg['message_id'] = 79; s.tap('a:new:w5', **msg); s.go(1); s.assertEqual(len(f.sent), 2); s.tap('a:3:stop'); s.go(1); s.assertEqual(B(), [])
        for c, w in (('reklama @dukan_nks Jańa dúkan', ('a:new:b7', 'https://t.me/dukan_nks')), ('ad 30% arzan www.x.uz.', ('a:new:b7', 'https://www.x.uz')), ('ad 10 kún Jańa', ('a:new:b10', None))): s.write(who=1, caption=c, **pic); s.go(1); s.assertEqual(f.shownad[-1][2][0][0][1], w[0]); s.assertTrue(w[1] is None and 'href' not in f.shownad[-1][1] or f'href="{w[1]}"' in f.shownad[-1][1], f.shownad[-1][1])
    def test_k_fix_asked(s):
        s.three(); s.f.done = []; s.f.change = lambda *a: s.f.done.append(a); import story; w = story.parse(open(s.d + '/_stories/kongo-ebola.md').read())['title'].split()[-1]; fx = [['1', 'kongo-ebola', w, 'biziń']]; s.go(1, fixes=fx); s.go(1, fixes=fx); s.assertEqual(len(s.f.done), 1, s.f.said[-2:]); s.assertIn('бизиң', s.f.done[0][2])
    def test_k_logo_on_photos(s):
        import pictures, shutil, story; from PIL import Image; shutil.copy(ROOT + '/icon-512.png', s.d); shutil.copy(ROOT + '/fonts.css', s.d); shutil.copytree(ROOT + '/fonts', s.d + '/fonts', dirs_exist_ok=True); size = []; old = s.f.send; s.f.send = lambda img, *a, **k: size.append(Image.open(img).convert('RGB').getpixel((60, Image.open(img).height - 200))) or size.append(img) or old(img, *a, **k)
        h = s.draft(5, 'kashmir-qar'); s.go(); s.assertNotIn(s.d, s.f.seen); s.tap(f'y:5:{h}'); [s.go(1, first_gap=0, gap=0) for _ in range(3)]; s.assertEqual([x[0] for x in s.f.sent], ['kashmir-qar.jpg']); s.assertNotIn(s.d, size[1]); s.assertFalse(os.path.exists(size[1])); s.assertTrue(os.path.exists(s.d + '/img/kashmir-qar.jpg'))
        m = story.parse(open(f'{S}/kashmir-qar.md').read()); s.assertEqual(pictures.stamp('/no', s.d + '/img/kashmir-qar.jpg', m, s.d), s.d + '/img/kashmir-qar.jpg')
    def test_k_stats_repost_brief(s):
        s.desk(); h = s.draft(5, 'kongo-ebola'); s.go(); s.tap(f'y:5:{h}'); s.go(1); s.write(who=1, text='📊 Stats'); s.go(1); s.assertIn('10 👁', s.f.notes[-1][0]); s.assertIn('All posts: 1', s.f.notes[-1][0]); s.assertIn('Telegram did not say', s.f.notes[-1][0]); s.write(who=1, text='🔁 Repost'); s.go(1); s.assertIn('no older story', s.f.notes[-1][0])
        s.f.t = s.f.t.replace(hour=7, minute=0) + D.timedelta(days=2); s.write(who=1, text='🔁 Repost'); s.go(1); s.assertEqual(s.f.notes[-1][1][0][0][1], 'r:kongo-ebola'); s.tap('r:kongo-ebola', who=2); s.go(1); s.assertEqual(len(s.f.sent), 1)
        s.tap('r:kongo-ebola'); s.tap('r:kongo-ebola'); s.go(1); s.go(1); s.assertEqual(len(s.f.sent), 2); s.f.t = s.f.t.replace(hour=8, minute=5); s.go(1); s.go(1); s.assertEqual(sum('Good morning' in x[0] for x in s.f.notes), 2)      # once on each of the two days
    def morning(s):      # the real numbers of our pages, moved to the day of the test
        import weather, money; day = s.f.t.date(); os.makedirs(s.d + '/_state', exist_ok=True); shutil.copytree(ROOT + '/fonts', s.d + '/fonts', dirs_exist_ok=True); shutil.copy(ROOT + '/icon-512.png', s.d)
        json.dump({'at': s.f.t.isoformat(), 'tried': s.f.t.isoformat(), 'places': {n: {'t': -5, 's': k, 'w': 3, 'days': [{'d': (day + D.timedelta(days=i)).isoformat(), 'min': -12.4, 'max': -.3, 's': k, 'w': 14.6} for i in range(5)]} for n, k in zip(weather.PLACES, list(weather.WORDS) * 3)}}, open(s.d + '/_state/weather.json', 'w')); json.dump({'tried': s.f.t.isoformat(), 'rates': {day.isoformat(): {**dict.fromkeys(money.ALL, 26.3), 'USD': 12304.1, 'EUR': 13049.2, 'RUB': 147.66}}}, open(s.d + '/_state/money.json', 'w'))
    def test_k_dawn_picture(s):
        s.desk(); s.f.t = s.f.t.replace(hour=5, minute=1); s.morning(); s.go(0, dawn=True); s.go(5, dawn=True); s.assertEqual([x[0] for x in s.f.sent], ['alem24-morning.jpg']); s.assertEqual(s.f.text_, []); s.assertLess(len(s.f.sent[0][1]), 1024); s.assertIn('Нөкисте күндиз 0°', s.f.sent[0][1])
    def test_k_dawn_refused_picture(s): s.desk(); s.f.t = s.f.t.replace(hour=5, minute=1); s.morning(); s.f.tg = 'refused'; s.go(0, dawn=True); s.go(5, dawn=True); s.assertEqual(s.f.sent, []); s.assertEqual(len(s.f.text_), 1)
    def test_k_dawn_lost_picture(s): s.desk(); s.f.t = s.f.t.replace(hour=5, minute=1); s.morning(); s.f.tg = 'lost'; s.go(0, dawn=True); s.go(5, dawn=True); s.assertEqual(len(s.f.sent), 1); s.assertEqual(s.f.text_, [])      # perhaps posted: never again
    def test_k_this_day(s):
        import thisday; s.desk(); s.f.t = D.datetime(2027, 1, 4, 6, 50, tzinfo=s.f.t.tzinfo); s.go(0, thisday=True); s.assertEqual(s.f.sent, []); s.go(15, thisday=True); s.go(5, thisday=True); s.go(300, thisday=True); s.assertEqual(len(s.f.sent), 1); s.assertIn('4-январь', s.f.sent[0][1])
        s.f.t = D.datetime(2027, 1, 30, 9, tzinfo=s.f.t.tzinfo) if '01-30' not in json.load(open(ROOT + '/_tools/thisday.json')) else D.datetime(2027, 1, 5, 22, tzinfo=s.f.t.tzinfo); s.go(0, thisday=True); s.assertEqual(len(s.f.sent), 1)
        for k, m in json.load(open(ROOT + '/_tools/thisday.json')).items(): d = D.date(2027, *map(int, k.split('-'))); x = thisday.text(d, m); s.assertLess(len(x), 1000); s.assertNotRegex(x, '[ǵıńáóúǴŃÁÓÚ]'); s.assertTrue(m['local'] or os.path.getsize(f'{ROOT}/_tools/thisday-{m["photo"]}'))
    def test_k_this_day_lost(s): s.desk(); s.f.t = D.datetime(2027, 1, 5, 9, tzinfo=s.f.t.tzinfo); s.f.tg = 'lost'; s.go(0, thisday=True); s.go(5, thisday=True); s.assertEqual(len(s.f.sent), 1)
    def test_k_dawn(s):
        s.desk(); s.f.t = s.f.t.replace(hour=4, minute=40); s.go(1, dawn=True); s.assertEqual(s.f.text_, []); s.go(20, dawn=True); s.go(5, dawn=True); s.go(200, dawn=True); s.assertEqual(len(s.f.text_), 1); s.assertTrue(s.f.text_[0][1]); s.assertIn('Бамдат', s.f.text_[0][0])
        s.f.t += D.timedelta(days=1); s.f.t = s.f.t.replace(hour=5, minute=1); s.f.send_text = lambda *a, **k: (_ for _ in ()).throw(SystemExit()); s.assertRaises(SystemExit, s.go, dawn=True); s.f.send_text = lambda *a, **k: s.f.text_.append(1); s.go(1, dawn=True); s.go(1, dawn=True); s.assertEqual(len(s.f.text_), 1)      # never twice
    def test_b_send_fails(s):
        s.draft(5, 'kongo-ebola'); s.f.preview = lambda *a: (_ for _ in ()).throw(RuntimeError()); s.assertEqual([len(s.go()) for _ in range(5)], [0, 0, 1, 0, 0]); s.assertEqual(s.f.sent, [])
    def test_b_approve(s):
        h = s.draft(5, 'serbiya-saylaw'); s.go(); s.assertEqual(len(s.f.shown), 1); s.assertEqual(s.f.sent, []); s.assertFalse(os.path.exists(s.d + '/serbiya-saylaw')); s.go(); s.assertEqual(len(s.f.shown), 1)
        s.assertEqual(s.f.shown[0][2][0][0][1], f'y:5:{h}'); s.assertLessEqual(len(s.f.shown[0][2][0][0][1]), 64)
        s.tap(f'y:5:{h}'); s.assertEqual(s.go(), []); s.assertEqual(len(s.f.sent), 1); s.assertEqual(s.f.sent[0][1], s.f.shown[0][0]); s.assertTrue(os.path.exists(s.d + '/serbiya-saylaw/index.html'))
        s.tap(f'y:5:{h}'); s.tap(f'n:5:{h}'); s.go(200); s.assertEqual(len(s.f.sent), 1); s.assertIn('already', s.f.said[-1])
    AUTO = dict(first_gap=0, gap=0, auto_sections=['Dúnya', 'Ekonomika', 'Sport', 'Ilim hám texnologiya'], auto_daily=2)
    @staticmethod
    def mark(t): return t.replace('status:', 'auto: "yes"\nstatus:', 1)
    def test_c_alone(s):
        s.draft(5, 'kongo-ebola', edit=s.mark); s.assertEqual(s.go(**s.AUTO), []); s.assertEqual([x[0] for x in s.f.sent], ['kongo-ebola-card-kr.jpg']); s.assertEqual(s.f.shown, []); s.assertIn('without asking', s.f.said[-1]); s.go(**s.AUTO); s.assertEqual(len(s.f.sent), 1)
    def test_c_not_marked(s): s.draft(5, 'kongo-ebola'); s.go(**s.AUTO); s.assertEqual(s.f.sent, []); s.assertEqual(len(s.f.shown), 1)
    def test_c_politics_section_asks(s): s.draft(5, 'serbiya-saylaw', edit=s.mark); s.go(**s.AUTO); s.assertEqual(s.f.sent, []); s.assertEqual(len(s.f.shown), 1)
    def test_c_politics_goes_alone_when_allowed(s): s.draft(5, 'serbiya-saylaw', edit=s.mark); s.go(**dict(s.AUTO, auto_sections=[*s.AUTO['auto_sections'], 'Siyasat'])); s.assertEqual((len(s.f.sent), len(s.f.shown)), (1, 0))
    def test_c_risky_news_from_home_asks_in_every_section(s):
        for more, alone in (('Tashkentte policiya eki adamdı qamaqqa aldı.', 0), ('Tashkentte jańa metro ashıldı.', 1), ('Belgradta policiya eki adamdı qamaqqa aldı.', 1), ('Kievte Tashkent waqtı menen saat 02:01 de eki adam jaraqatlandı.', 1)):
            s.setUp(); s.draft(5, 'arsenal-kristal-pelas', edit=lambda t: s.mark(re.sub(r'(?m)^summary:.*$', f'summary: "{more}"', t))); s.go(**s.AUTO); s.assertEqual((len(s.f.sent), len(s.f.shown)), (alone, 1 - alone), more)
    def test_c_change_of_old_story_asks(s): s.draft(5, 'kongo-ebola', edit=s.mark); s.go(**s.AUTO); s.draft(6, 'kongo-ebola', edit=lambda t: s.mark(t).replace('14 001', '15 001')); s.go(**s.AUTO); s.assertEqual(len(s.f.sent), 1); s.assertEqual(len(s.f.shown), 1); s.assertNotIn('15 001', open(s.d + '/kongo-ebola/index.html').read())
    def test_c_daily_limit(s): [s.draft(n, k, edit=s.mark) for n, k in ((5, 'kongo-ebola'), (6, 'qitay-joldas'), (7, 'arsenal-kristal-pelas'))]; s.go(**s.AUTO); s.assertEqual(len(s.f.sent), 2); s.assertEqual(len(s.f.shown), 1)
    def test_c_bad_photo(s): s.f.photo = jpg(300, 200); s.draft(5, 'qitay-joldas', edit=s.mark); s.assertEqual(len(s.go(**s.AUTO)), 1); s.assertEqual(s.f.sent, [])
    def test_c_off(s): s.draft(5, 'kongo-ebola', edit=s.mark); s.go(first_gap=0, gap=0); s.assertEqual(s.f.sent, []); s.assertEqual(len(s.f.shown), 1)
    def test_c_site_only_goes_to_channel_once(s):
        seed = FULL['seed']; [s.f.files.__setitem__((f'content/stories/{k}.md', seed['commit']), open(f'{S}/{k}.md').read().encode()) for k in seed['post'] + seed['site_only']]
        c = dict(s.AUTO, seed=seed); s.go(**c); n = len(s.f.sent); h = s.draft(9, 'shaxmat-abdusattorov', edit=lambda t: s.mark(t).replace('yarım ball artta', 'bir ball artta')); s.go(**c); s.assertEqual(len(s.f.sent), n); s.tap(f'y:9:{h}'); s.go(**c); s.go(**c); s.assertEqual(len(s.f.sent), n + 1); s.assertIn('бир балл артта', s.f.sent[-1][1])
    def test_d_plain_local_goes_alone(s):
        import story
        A = dict(s.AUTO, auto_sections=[*s.AUTO['auto_sections'], 'Qaraqalpaqstan']); G = 'https://gov.uz/qr/karakalpakstan/news/view/1'
        def f(link, more='', by='Suw xojalıǵı ministrligi'): return lambda t: s.mark(re.sub(r'(?m)^section:.*$', 'section: "Qaraqalpaqstan"', re.sub(r'(?m)^summary:.*$', f'summary: "Nókiste jańa jol ashıldı. {by} xabarladı. {more}"', re.sub(r'https://www\.npr[^"]*', link, t)))).replace('qaytıs', 'x').replace('juqtır', 'x').replace('juqqan', 'x').replace('esellik', 'x').replace('emlew', 'x').replace('epidem', 'x').replace('jaralan', 'x').replace('vakcina', 'x')
        for n, e_, alone in ((5, f(G), 1), (6, f('https://kknews.uz/kk/1'), 1), (7, f('https://t.me/alem24_uz'), 0), (8, f(G, 'Avariya boldı.'), 0), (9, f(G, 'Prezident keldi.'), 1)):
            s.setUp(); s.draft(n, 'kongo-ebola', edit=e_); s.go(**A); s.assertEqual((len(s.f.sent), len(s.f.shown)), (alone, 1 - alone), n)
    def test_w_weather(s):
        import weather, tempfile; now = D.datetime(2026, 12, 30, 21, 10, tzinfo=weather.TZ); L = []
        for h in range(0, 140):
            t = now.replace(hour=0, minute=0) + D.timedelta(hours=h); snow = 24 <= h < 48
            L.append({'time': t.astimezone(D.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'data': {'instant': {'details': {'air_temperature': -10 + h % 24 / 2, 'wind_speed': 3.0}}, 'next_1_hours': {'summary': {'symbol_code': 'snow' if snow else 'clearsky_day'}}}})
        x = weather.one(L[20:], now, {'days': [{'d': '2026-12-30', 'min': -15.0, 'max': 2.0, 's': 'cloud', 'w': 9.0}]})
        s.assertEqual((x['t'], x['s'], len(x['days'])), (0.5, 'clear', 5)); s.assertEqual((x['days'][0]['min'], x['days'][0]['max'], x['days'][1]['s'], x['days'][2]['s']), (-15.0, 2.0, 'snow', 'clear'))
        r = tempfile.mkdtemp(); n = []; get = lambda u: n.append(u) or json.dumps({'properties': {'timeseries': L}}).encode()
        s.assertTrue(weather.update(r, get, now)); s.assertEqual(len(n), 17); s.assertFalse(weather.update(r, get, now + D.timedelta(minutes=20))); s.assertEqual(len(n), 17)
        def bad(u): raise OSError
        s.assertFalse(weather.update(r, bad, now + D.timedelta(hours=2))); b = weather.body(json.load(open(r + weather.FILE))); s.assertIn('21:10', b); s.assertEqual(b.count('<h2>'), 17)
    def test_w_money(s):
        import money, tempfile; now = D.datetime(2026, 12, 30, 9, 10, tzinfo=money.TZ); n = []; A = {'usd': 12000}
        def get(u):
            n.append(u); d = u.rstrip('/').split('/')[-1]; d = D.date.fromisoformat(d) if d[:2] == '20' else A.get('day', now.date())
            return json.dumps([{'Ccy': c, 'Nominal': '10' if c == 'KRW' else '1', 'Rate': str(A['usd'] + d.day if c == 'USD' else 50), 'Date': d.strftime('%d.%m.%Y')} for c in money.ALL])
        r = tempfile.mkdtemp(); rates = lambda: json.load(open(r + money.FILE))['rates']
        def bad(u): raise OSError
        s.assertFalse(money.update(r, bad, now)); s.assertFalse(os.path.exists(r + money.FILE)); s.assertTrue(money.update(r, get, now)); s.assertEqual(len(n), 32); s.assertEqual(rates()['2026-12-30']['KRW'], 5)
        s.assertFalse(money.update(r, get, now + D.timedelta(minutes=20))); s.assertEqual(len(n), 32); s.assertFalse(money.update(r, bad, now + D.timedelta(hours=1))); s.assertFalse(money.update(r, get, now + D.timedelta(hours=3)))
        A['day'] = D.date(2026, 12, 31); s.assertTrue(money.update(r, get, now + D.timedelta(hours=5))); b = money.body(json.load(open(r + money.FILE))); s.assertIn('31-dekabr', b); s.assertIn('12\u00a0031,00', b); s.assertEqual(b.count('</figure>'), 3)
        A['usd'] = -50; s.assertFalse(money.update(r, get, now + D.timedelta(hours=7))); s.assertEqual(rates()['2026-12-31']['USD'], 12031)      # a strange rate is not shown
    def test_w_prayer_and_days(s):
        import prayer, days, tempfile; r = tempfile.mkdtemp(); now = D.datetime(2026, 12, 30, 9, tzinfo=prayer.TZ)
        s.assertEqual([prayer.hm(m) for m in prayer.times(D.date(2027, 1, 1), 42.453, 59.61)], ['07:04', '08:31', '13:05', '15:57', '17:43', '19:06'])
        for m in (prayer, days): s.assertTrue(m.update(r, None, now)); s.assertFalse(m.update(r, None, now)); s.assertTrue(m.update(r, None, now + D.timedelta(days=1)))
        s.assertEqual([sum(v in ('', 'x') for v in days.off(w).values()) for w in (5, 6)], [248, 296])      # 252 and 304 working days without the decree
        for t in (D.date(2026, 12, 30), D.date(2027, 12, 31), D.date(2028, 2, 1)): days.body(t)
    def test_w_rank(s):
        import rank, pages, tempfile, urllib.error; r = tempfile.mkdtemp(); now = D.datetime(2026, 12, 31, 7, tzinfo=rank.TZ); H = D.timedelta(hours=1); keep = rank.LIST; rank.LIST = r + '/list.json'; s.addCleanup(setattr, rank, 'LIST', keep)
        chan = {'a': (60, 1, lambda i: 1000 + i), 'b': (12, 30, lambda i: 90000 if i == 11 else 50), 'few': (3, 30, lambda i: 70)}; gone = set()
        put = lambda *u: open(rank.LIST, 'w').write(json.dumps([{'u': x, 'c': 'news', 'd': {'kr': 'Ҳ', 'lt': 'H'}, **({'nopic': 1} if x == 'b' else {})} for x in u]))
        def get(u):
            if 'x.jpg' in u:
                from PIL import Image; import io; o = io.BytesIO(); Image.new('RGB', (320, 320), (200, 30, 30)).save(o, 'JPEG'); return o.getvalue()
            name = u.split('?')[0].split('/')[-1]; n, gap, v = chan[name]
            if name in gone: raise urllib.error.HTTPError(u, 404, 'x', {}, None)
            if '/s/' not in u: return f'<img class="tgme_page_photo_image" src="https://cdn4.telesco.pe/file/x.jpg"><div class="tgme_page_title" dir="auto"><span>{name} &amp; <b>Қ</b></span></div><div class="tgme_page_extra">1 774 subscribers</div>'.encode()
            top = int(u.split('=')[1]) - 1 if '=' in u else n
            return ''.join(f'<div class="tgme_widget_message_wrap js"><div data-post="{name}/{i}"><time datetime="2020-01-01T00:00:00+00:00">2:05</time>' + (f'<span class="tgme_widget_message_views">{v(i)}</span>' if i != 57 else '') + f'<a><time datetime="{(now - (n - i) * gap * H - H / 2).isoformat()}" class="time">10:00</time></a></div></div>' for i in range(max(1, top - 19), top + 1)).encode()
        put('a', 'b', 'few'); s.assertEqual([rank.num(x) for x in ('31.7K', '1.2M', '100 774', 'x')], [31700, 1200000, 100774, None]); read = lambda: json.load(open(r + rank.FILE))
        s.assertTrue(rank.update(r, get, now, 0)); X = read()['channels']; s.assertEqual([x['u'] for x in X], ['a', 'b']); s.assertEqual(X[0]['posts'], list(range(1027, 1037))); s.assertEqual((X[0]['t'], X[0]['subs'], X[1]['views']), ('a & Қ', 1774, 50))      # a post younger than a day is not counted, one boosted post changes nothing
        s.assertTrue(os.path.exists(r + rank.PIC + 'a.jpg')); s.assertFalse(os.path.exists(r + rank.PIC + 'b.jpg')); s.assertFalse(rank.update(r, get, now + 5 * H, 0)); s.assertFalse(rank.update(r, get, now + 18 * H, 0))
        gone.add('b'); s.assertTrue(rank.update(r, get, now + 24 * H, 0)); X = read()['channels']; s.assertEqual((X[0]['was'], X[1]['u'], X[1]['views']), (1, 'b', 50)); gone.update('a', 'few'); gone.update({'few'}); s.assertFalse(rank.update(r, get, now + 48 * H, 0)); s.assertEqual(len(read()['channels']), 2); s.assertFalse(rank.update(r, get, now + 48.5 * H, 0))
        gone.clear(); put('a', 'b'); s.assertTrue(rank.update(r, get, now + 50 * H, 0)); b = rank.body(r, read()); s.assertIn('"img":"/img/tg/a.jpg"', b); s.assertIn('"img":null', b); s.assertNotIn('/*DATA*/', b); s.assertEqual(b.count('<h1'), 1)
        out = {}; rank.add(r, out, pages.page, '2026-12-31'); k = pages.cyrillic(out['/reyting/'], '/reyting/', {}, {}); s.assertIn('"t":"a & Қ"', k); s.assertIn('Қарақалпақ телеграм каналлары рейтинги', k); s.assertIn('/img/tg/a.jpg', k)
        s.assertEqual(sorted(out), ['/reyting/', '/reyting/a/', '/reyting/b/']); s.assertIn('href="/kr/reyting/a/"', k); p = out['/reyting/a/']; q = pages.cyrillic(p, '/reyting/a/', {}, {}); s.assertEqual(p.count('<h1'), 1); s.assertIn('<bdi>a &amp; Қ</bdi>', q); s.assertIn('<title>a &amp; Қ: телеграм канал рейтинги', q); s.assertIn('href="/reyting/rank.css?', q); s.assertIn('Жаңалық', q); s.assertIn('t=T[L]', open(r + '/reyting/rank.js').read())      # a page for every channel
        os.makedirs(r + '/reyting/gone'); out = {}; rank.add(r, out, pages.page, '2026-12-31'); s.assertIn('noindex', out['/reyting/gone/']); s.assertNotIn('noindex', out['/reyting/a/'])
        S = read(); d = lambda n: str(D.date.fromisoformat(S['updated'][:10]) - D.timedelta(days=n)); S['history'] = {d(3): {'a': [1, 1, 1]}, d(0): {}}; s.assertEqual(rank.growth(S), {}); s.assertNotIn('"up"', rank.body(r, S)); S['history'][d(7)] = {'a': [1, 900, 1700]}; s.assertEqual(rank.growth(S), {'a': 74}); s.assertIn('"up":74', rank.body(r, S))      # "rising fast" waits for a week of numbers
        s.assertEqual(rank.home(r), ''); S['channels'] = [dict(S['channels'][0], u=u, t='Қ & Ziya', views=v) for u, v in zip('abcde', (31350, 23850, 13250, 10000, 96))]; put(*'abcde'); json.dump(S, open(r + rank.FILE, 'w')); b = rank.home(r); s.assertEqual(b.count('<li>'), 5); s.assertIn('31,4\u00a0mıń', b); s.assertIn('13,3', b); s.assertIn('>10\u00a0mıń', b); s.assertNotIn('b.jpg', b)
        chan['quiet'] = (12, 720, lambda i: 90 if i > 8 else 5000); put('a', 'quiet'); os.remove(r + rank.FILE); s.assertTrue(rank.update(r, get, now, 0)); s.assertEqual([(x['u'], x['posts']) for x in read()['channels']][1], ('quiet', [90, 90])); J = read(); del J['fresh']; json.dump(J, open(r + rank.FILE, 'w')); s.assertTrue(rank.update(r, get, now + 2 * H, 0))      # old posts don't count; a new rule is used at once
        rank.stats(r, {'2026-12-31': {'a': [1, 10, 100]}, '2027-01-01': {'a': [1, 20, 110], 'b': [2, 5, 6]}}, {'a', 'b'}); J = json.load(open(r + '/reyting/stats.json')); s.assertEqual(J['ch'], {'a': [[100, 110], [10, 20]], 'b': [[None, 6], [None, 5]]}); s.assertEqual(J['days'], ['2026-12-31', '2027-01-01'])
        import cyr; k = cyr.page(b); s.assertIn('<bdi>Қ &amp; Ziya</bdi>', k); s.assertIn('Ең көп оқылатуғын каналлар', k); s.assertIn('қаралыў', k); s.assertNotIn('Reyting', rank.home(tempfile.mkdtemp())); s.assertIn('aria-current', rank.link('/reyting/')); s.assertNotIn('aria-current', rank.link('/'))
        for c in json.load(open(keep, encoding='utf-8')): s.assertRegex(c['u'], r'^[A-Za-z]\w{3,31}$'); s.assertTrue(c['d']['kr'] and c['d']['lt'] and c['c'])
    def test_w_jobs(s):
        import jobs, pages, tempfile; r = tempfile.mkdtemp(); now = D.datetime(2026, 12, 30, 9, tzinfo=jobs.TZ)
        one = lambda n, day, text: f'<div class="tgme_widget_message_wrap x"><div data-post="qqjumis/{n}"><div class="tgme_widget_message_text js" dir="auto">{text}</div><time datetime="2026-{day}T10:00:00+00:00"></time></div></div>'
        P = '<div class="tgme_channel_info"></div>' + one(4, '12-25', 'Xosh kelipsiz #a') + one(7, '12-28', '<b>Satıwshı</b><br/>Nókis, 3 mln &lt;b&gt; #Nókis') + one(8, '12-29', 'Xızmetker tabıldı #Nókis') + one(9, '11-01', 'Eski #x') + one(10, '12-29', 'Aspaz #Kegeyli')
        s.assertFalse(jobs.have(r)); s.assertTrue(jobs.update(r, lambda u: P.encode(), now)); s.assertEqual([x['n'] for x in json.load(open(r + jobs.FILE))['jobs']], [10, 7]); s.assertTrue(jobs.have(r))
        b = jobs.body(json.load(open(r + jobs.FILE))['jobs']); s.assertIn('<p class="top">Satıwshı</p><p>Nókis, 3 mln &lt;b&gt; #Nókis</p>', b)
        def bad(u): raise OSError
        s.assertFalse(jobs.update(r, bad, now + D.timedelta(hours=2))); s.assertTrue(jobs.have(r)); s.assertTrue(jobs.update(r, lambda u: 'tgme_channel_info', now + D.timedelta(hours=4))); s.assertFalse(jobs.have(r))
    def test_p_live_page_is_read(s):
        AUTO = s.AUTO; live = {}; s.f.page_text = lambda path: live[path]
        def show(): live.update({k + '/kongo-ebola/': open(s.d + k + '/kongo-ebola/index.html', encoding='utf-8').read() for k in ('', '/kr')})
        proof = lambda: 'proof' in s.st['stories']['kongo-ebola']; at = lambda m: setattr(s.f, 't', s.f.t + D.timedelta(minutes=m))
        s.draft(5, 'kongo-ebola', edit=s.mark); s.assertEqual(s.go(**AUTO), []); s.assertTrue(proof()); show(); at(5); s.assertEqual(s.go(**AUTO), []); s.assertFalse(proof())
        n = len(s.f.shown); a = s.draft(6, 'kongo-ebola', edit=lambda t: re.sub(r'(?m)^updated:.*$', 'updated: "2026-12-29 10:00"', t)); r = s.go(**AUTO); s.assertEqual(len(r), 1); s.assertIn('nothing in it is different', r[0]); s.assertEqual(len(s.f.shown), n); s.assertEqual(s.go(**AUTO), [])      # the old text again: he is not asked
        fix = lambda t: t.replace('status:', 'x: ""\nstatus:', 0) + '\nQosımsha gáp & sóz.\n'
        h = s.draft(6, 'kongo-ebola', v='b', edit=fix); s.go(**AUTO); s.assertEqual(len(s.f.shown), n + 1); s.tap(f'y:6:{h}'); s.assertEqual(s.go(**AUTO), []); s.assertTrue(proof())
        at(5); s.assertEqual(s.go(**AUTO), []); s.assertTrue(proof()); at(30); r = s.go(**AUTO); s.assertEqual(len(r), 1); s.assertIn('approved text', r[0]); s.assertEqual(s.go(**AUTO), [])      # the website still shows the old page: he is told, once
        h = s.draft(7, 'kongo-ebola', edit=lambda t: fix(t) + '\nJáne.\n'); s.go(**AUTO); s.tap(f'y:7:{h}'); s.go(**AUTO); show(); at(5); s.assertEqual(s.go(**AUTO), []); s.assertFalse(proof())
    def test_c_script_with_less_than_sign(s):
        import cyr; s.assertEqual(cyr.page('<script>if(a<b)c()</script><p>Kún</p>'), '<script>if(a<b)c()</script><p>Күн</p>')
    def test_c_newspaper_name_not_inside_words(s):
        import cyr; own = {'Bild': 'Bild', 'hynix': 'hynix'}
        s.assertEqual(cyr.cyr('Ol bildirdi. Bildirgen Bild, Bildtiń, Bildi, hynixtiń', (), own), 'Ол билдирди. Билдирген Bild, Bildтиң, Билди, hynixтиң')
    def test_d_nokis_city_and_district_are_two_places(s):
        import story
        m = story.parse(open(f'{S}/kongo-ebola.md').read()); m['section'] = 'Qaraqalpaqstan'
        for d, tag in (('Nókis', '#Нөкис\n'), ('Nókis rayonı', '#НөкисРайоны\n')): m['district'] = d; s.assertNotIn('unknown district', story.problems('x-y', m)); s.assertIn(tag, story.post('x-y', m) + '\n')
        s.assertEqual(len(set(story.DISTRICTS.values())), 17)
    def test_d_two_districts(s):
        f = lambda d: lambda t: re.sub(r'(?m)^section:.*$', f'section: "Qaraqalpaqstan"\ndistrict: {d}', t); s.f.add(1, 'kongo-ebola', edit=f('["Beruniy", "Qaraózek"]')); s.f.add(2, 'tramp-chip-nizami', edit=f('"Beruniy"')); s.run_()
        r = lambda q: open(s.d + q + 'index.html').read(); has = lambda q: [k for k in ('kongo-ebola', 'tramp-chip-nizami') if f'<h2><a href="/{k}/' in r(q)]
        s.assertEqual((has('/qaraqalpaqstan/beruniy/'), has('/qaraqalpaqstan/qaraozek/')), (['kongo-ebola', 'tramp-chip-nizami'], ['kongo-ebola'])); b = r('/kongo-ebola/'); s.assertIn('/qaraqalpaqstan/beruniy/">Beruniy</a> <a href="/qaraqalpaqstan/qaraozek/">Qaraózek</a>', b)
        import story, social; m = story.parse(open(s.d + '/_stories/kongo-ebola.md').read()); s.assertIn('#Қарақалпақстан #Беруний #Қараөзек\n', story.post('kongo-ebola', m) + '\n'); s.assertIn('#Беруний #Қараөзек', social.caption('kongo-ebola', m))
        for bad in (['Beruniy', 'Beruniy'], ['Beruniy', 'X'], ['Beruniy', 'Nókis', 'Xojeli', 'Kegeyli'], 5, [1]): s.assertIn('unknown district', story.problems('x-y', {**m, 'district': bad}))
        for ok in ('Beruniy', ['Beruniy'], '', None): s.assertNotIn('unknown district', story.problems('x-y', {**m, 'district': ok}))
    def test_d_local_story_always_asks_and_gets_district(s):
        import story
        f = lambda t: s.mark(re.sub(r'(?m)^section:.*$', 'section: "Qaraqalpaqstan"\ndistrict: "Shımbay"', t))
        s.go(**s.AUTO); n = len(s.f.sent); h = s.draft(9, 'kongo-ebola', edit=f); s.go(**s.AUTO); s.assertEqual(len(s.f.sent), n); s.tap(f'y:9:{h}'); s.go(**s.AUTO); s.go(**s.AUTO)
        s.assertEqual(len(s.f.sent), n + 1); s.assertIn('#Қарақалпақстан #Шымбай', s.f.sent[-1][1]); s.assertTrue(os.path.exists(s.d + '/kr/qaraqalpaqstan/shimbay/index.html')); s.assertTrue(os.path.exists(s.d + '/qaraqalpaqstan/shimbay/index.html'))
        m = story.parse(f(open(f'{S}/kongo-ebola.md').read())); m['district'] = 'Shymbay'; s.assertIn('unknown district', story.problems('x-y', m)); m['district'] = 'Shımbay'; m['section'] = 'Sport'; s.assertIn('unknown district', story.problems('x-y', m))
        m['section'] = 'Qaraqalpaqstan'; m['sources'] = m['sources'][:1]; m['body'] = ['sóz ' * 70]; s.assertEqual(story.problems('x-y', m), []); m['section'] = 'Orta Aziya'; del m['district']; s.assertEqual(len(story.problems('x-y', m)), 2)
        m['section'] = 'Qaraqalpaqstan'; m['sources'] = [{'name': 'A', 'link': 'https://t.me/kknews_uz/1'}, {'name': 'B', 'link': 'https://t.me/s/qriim/2'}]; s.assertEqual(story.problems('x-y', m), [])
    def test_b_all_at_once(s):
        hs = [(n, s.draft(n, k)) for n, k in ((5, 'serbiya-saylaw'), (6, 'kongo-ebola'), (7, 'qitay-joldas'))]; s.go(first_gap=0, gap=0); [s.tap(f'y:{n}:{h}') for n, h in hs]; s.assertEqual(s.go(1, first_gap=0, gap=0), [])
        s.assertEqual({x[0] for x in s.f.sent}, {'serbiya-saylaw.jpg', 'kongo-ebola-card-kr.jpg', 'qitay-joldas.jpg'}); s.go(1, first_gap=0, gap=0); s.assertEqual(len(s.f.sent), 3)
    def test_b_all_at_once_lost_answer(s):
        s.f.tg = 'lost'; hs = [(n, s.draft(n, k)) for n, k in ((5, 'serbiya-saylaw'), (6, 'kongo-ebola'))]; s.go(first_gap=0, gap=0); [s.tap(f'y:{n}:{h}') for n, h in hs]; s.go(1, first_gap=0, gap=0); s.f.tg = 'ok'; [s.go(1, first_gap=0, gap=0) for _ in range(3)]
        s.assertEqual(sorted(x[0] for x in s.f.sent), ['kongo-ebola-card-kr.jpg', 'serbiya-saylaw.jpg'])
    def test_b_reject(s): h = s.draft(5, 'kongo-ebola'); s.go(); s.tap(f'n:5:{h}'); s.go(); s.tap(f'y:5:{h}'); s.go(200); s.assertEqual(s.f.sent, []); s.assertFalse(os.path.exists(s.d + '/kongo-ebola'))
    def test_b_stranger(s): h = s.draft(5, 'kongo-ebola'); s.go(); s.tap(f'y:5:{h}', who=2); s.go(); s.assertEqual(s.f.sent, []); s.assertEqual(s.f.said, []); s.assertFalse(os.path.exists(s.d + '/kongo-ebola'))
    def test_b_old_version(s):
        a = s.draft(5, 'kongo-ebola'); s.go(); b = s.draft(5, 'kongo-ebola', 'b', edit=lambda t: t.replace('14 mıńnan astı', '15 mıńnan astı')); s.tap(f'y:5:{a}'); s.go(); s.assertEqual(s.f.sent, []); s.assertIn('changed', s.f.said[-1]); s.assertEqual(len(s.f.shown), 2)
        s.tap(f'y:5:{a}'); s.go(); s.assertEqual(s.f.sent, []); s.assertIn('old version', s.f.said[-1]); s.tap(f'y:5:{b}'); s.go(); s.assertIn('15 мыңнан', s.f.sent[0][1])
    def test_b_never_shown(s): h = s.draft(5, 'kongo-ebola'); s.tap(f'y:5:{h}'); s.go(); s.assertEqual(s.f.sent, [])
    def test_b_photo_comes_later(s):
        s.draft(5, 'serbiya-saylaw', photo=False); s.assertEqual(s.go(), []); s.assertEqual(s.f.shown, []); s.assertEqual(s.go(15), []); s.assertEqual(len(s.go(20)), 1); s.assertEqual(s.go(20), []); s.draft(5, 'serbiya-saylaw', 'b'); s.go(); s.assertEqual(len(s.f.shown), 1)
    def test_b_extra_file(s): s.draft(5, 'kongo-ebola', extra=['CLAUDE.md']); s.go(); s.go(40); s.assertEqual(s.f.shown, [])
    def test_b_not_started(s): s.draft(5, 'kongo-ebola'); s.f.started = False; s.assertEqual(s.go(), []); s.f.started = True; s.go(); s.assertEqual(len(s.f.shown), 1)
    def test_b_listens(s):
        h = s.draft(5, 'kongo-ebola'); old = s.f.preview
        def pv(*a): old(*a); s.tap(f'y:5:{h}')
        s.f.preview = pv; s.go(listen_seconds=240); s.assertEqual(len(s.f.sent), 1)
    def test_b_night(s): s.f.t = D.datetime(2026, 12, 29, 2, 0, tzinfo=TZ); h = s.draft(5, 'kongo-ebola'); s.go(); s.tap(f'y:5:{h}'); s.go(); s.assertEqual(len(s.f.sent), 1)
    def test_b_first_stories_wait_for_correction(s):
        seed = FULL['seed']; [s.f.files.__setitem__((f'content/stories/{k}.md', seed['commit']), open(f'{S}/{k}.md').read().encode()) for k in seed['post'] + seed['site_only']]
        h = s.draft(7, 'serbiya-saylaw', edit=lambda t: t.replace('65 jasta', '66 jasta')); s.go(seed=seed); s.assertEqual([x[0] for x in s.f.sent], ['kongo-ebola-card-kr.jpg'])
        s.go(200, seed=seed); s.assertEqual(len(s.f.sent), 2); s.assertNotIn('serbiya', str([x[0] for x in s.f.sent])); s.tap(f'y:7:{h}'); s.go(95, seed=seed); s.assertEqual(s.f.sent[2][0], 'serbiya-saylaw.jpg'); s.assertIn('66 jasta', open(s.d + '/serbiya-saylaw/index.html').read())
        for _ in range(8): s.go(95, seed=seed)
        s.assertEqual(len(s.f.sent), 4); s.assertEqual(s.st['stories']['kashmir-qar']['state'], 'waiting')
class OfficialPhoto(T):
    def test_only_the_sites_that_allow_it(s):
        import story; m = story.parse(open(f'{S}/kongo-ebola.md').read()); m['image_caption'] = 'Nókis, 2026-jıl'; n = story.problems('x-y', m)
        kk = dict(image_url='https://kknews.uz/wp-content/uploads/2026/12/a-1024x615.jpg', image_author='Qaraqalpaqstan xabar agentligi', image_license='kknews.uz', image_license_link='https://kknews.uz/kk/1.html')
        kr = dict(image_url='http://static.kremlin.ru/media/events/photos/big/a.jpg', image_author='Kremlin.ru', image_license='CC BY 4.0', image_license_link='http://en.kremlin.ru/events/president/news/1')
        for ok in (kk, kr): s.assertEqual(story.problems('x-y', {**m, **ok}), n)
        for bad in ({**kk, 'image_url': 'https://kun.uz/a.jpg'}, {**kk, 'image_license_link': 'https://kun.uz/1'}, {**kk, 'image_author': 'X'}, {**kk, 'image_license_link': 'https://kknews.uz.evil.com/1'}, {**kr, 'image_url': 'http://evil.com/a.jpg'}, {**kk, 'image_license': 'Ruqsat'}): s.assertGreater(len(story.problems('x-y', {**m, **bad})), len(n))
class Cyrillic(T):
    for k in [k for k in dir(T) if k.startswith('test')]: locals()[k] = None
    def test_source_names_stay_latin(s):
        c = lambda n: cyr.cyr(n, cyr.names({'sources': [{'name': n}]})); s.assertEqual(c('Associated Press (NPR)'), 'Associated Press (NPR)'); s.assertEqual(c('Reuters (ThePrint)'), 'Reuters (ThePrint)'); s.assertEqual(c('The Tribune (PTI)'), 'The Tribune (PTI)'); s.assertEqual(c('NASA (shıǵıwdıń baslanıwı)'), 'NASA (шығыўдың басланыўы)')
    def test_ebola_in_two_sections(s):
        s.f.add(1, 'kongo-ebola'); s.run_(); r = lambda f: open(s.d + f, encoding='utf-8').read(); [s.assertIn('/kongo-ebola/"', r(f'/{k}/index.html').split('<main')[1]) for k in ('dunya', 'densawliq')]; s.assertIn('<a href="/densawliq/">Densawlıq</a>', r('/kongo-ebola/index.html').split('<h1')[0].split('<main')[1])
    def test_letters(s):
        from cyr import cyr
        for a, b in (('Dúnya jańalıqları qaraqalpaq tilinde', 'Дүнья жаңалықлары қарақалпақ тилинде'), ('NASAnıń aytıwınsha AQShta', 'NASAның айтыўынша АҚШта'), ('28-dekabrde, iyul, 2026-jıl', '28-декабрьде, июль, 2026-жыл'),
                     ('ÁLEM 24: álem', 'ÁLEM 24: әлем'), ('@alem24_uz https://alem24.uz/kr/a-b/ alem24.uz@gmail.com', '@alem24_uz https://alem24.uz/kr/a-b/ alem24.uz@gmail.com'), ('ekonomika, el, Evropa, Efiopiya, ekshembi', 'экономика, ел, Европа, Эфиопия, екшемби'),
                     ('Ámiwdárya, Shımbay, Xojeli, Qońırat', 'Әмиўдәрья, Шымбай, Хожели, Қоңырат'), ('#OrtaAziya Artemis III', '#ОртаАзия Артемис III')): s.assertEqual(cyr(a), b)
        s.assertEqual(cyr('Migel Smitt Vegada', own={'Migel Smitt': 'Мигель Смит', 'Vega': 'Vega'}), 'Мигель Смит Vegaда'); s.assertEqual(cyr('Foto: Noah Donohue', ['Noah Donohue']), 'Фото: Noah Donohue')
    def test_pages(s):
        s.f.add(1, 'serbiya-saylaw'); s.f.add(2, 'kongo-ebola'); s.run_(); a, b = (open(f'{s.d}{x}/serbiya-saylaw/index.html').read() for x in ('', '/kr')); s.assertIn('lang="kaa-Latn"', a); s.assertIn('lang="kaa-Cyrl"', b); s.assertIn('href="/kr/siyasat/"', b); s.assertIn('Сербияда', b); s.assertNotIn('Serbiyada', b)
        s.assertIn('<link rel="canonical" href="https://alem24.uz/kr/serbiya-saylaw/">', b); s.assertIn('data-abc="la">Latın</a>', b); s.assertIn('<a href="/serbiya-saylaw/"', b); s.assertEqual(re.findall('<script>.*?</script>', a), re.findall('<script>.*?</script>', b)); s.assertEqual(re.findall('src="[^"]*"', a), [q.replace('-card-kr.jpg', '-card.jpg') for q in re.findall('src="[^"]*"', b)]); s.assertIn('Сербияда', str(s.f.sent) + s.f.sent[0][1] if len(s.f.sent) > 1 else 'Сербияда'); s.assertIn('alem24.uz/kr/', s.f.sent[0][1])
        import html as H; left = [w for w in re.findall(r"[A-Za-zıǵńáóú]+", H.unescape(re.sub(r'<(script|style).*?</\\1>|<[^>]*>', ' ', b, flags=re.S))) if re.search('[ıǵńáóú]', w)]; s.assertEqual(left, ['Latın'])
        x, y = (json.load(open(f'{s.d}{k}/search.json')) for k in ('', '/kr')); s.assertEqual(len(x), len(y)); s.assertTrue(all(q[1] == '/kr' + p[1] for p, q in zip(x, y)))
    def test_extras(s):
        add = lambda t: t.replace('status:', 'tags: ["Jaqın Shıǵıs"]\nstatus:', 1)
        s.f.add(1, 'serbiya-saylaw', edit=add); s.run_(); r = lambda p: open(s.d + p + 'index.html').read(); s.assertFalse(os.path.exists(s.d + '/tema/jaqin-shigis')); s.assertNotIn('/tema/jaqin', r('/serbiya-saylaw/')); s.assertNotIn('pikir qald', r('/serbiya-saylaw/'))
        s.f.add(2, 'kongo-ebola', edit=add); s.f.add(3, 'tramp-chip-nizami'); s.run_(120); a, b = r('/serbiya-saylaw/'), r('/kr/serbiya-saylaw/'); s.assertIn('href="/tema/jaqin-shigis/">Jaqın Shıǵıs<', a); s.assertIn('href="/kr/tema/jaqin-shigis/">Жақын Шығыс<', b); s.assertIn('kongo-ebola', r('/kr/tema/jaqin-shigis/')); s.assertIn('Baylanıslı jańalıqlar', a)
        s.assertLess(a.index('/kongo-ebola/', a.index('Baylanıslı')), a.index('/tramp-chip-nizami/', a.index('Baylanıslı')))      # the same topic comes first
        import urllib.parse as U; w = U.unquote(re.search(r'wa\.me/\?text=([^"]*)"', b)[1]); s.assertTrue(w.endswith('\nhttps://alem24.uz/kr/serbiya-saylaw/') and w.startswith('Сербия')); s.assertIn('og:image:width" content="', a); s.assertIn('Oqıw waqtı: 1 minut', a); s.assertIn('Оқыў ўақты: 1 минут', b)
        s.assertIn('noindex', r('/kr/keyin-oqiw/')); s.assertNotIn('keyin', open(s.d + '/sitemap.xml').read())
    def test_question(s):
        import story; m = story.parse(open(f'{S}/kongo-ebola.md').read()); q = 'Sizdiń kóshede qalay?'; self_ = lambda **k: story.problems('x-y', {**m, **k})
        n = len(self_()); s.assertGreater(len(self_(question=q)), n)      # world news: no question
        for sec in ('Ózbekstan', 'Paydalı'): s.assertEqual(self_(question=q, section=sec), self_(section=sec))
        for bad in ('Sorawsız gáp.', 'Bir? Eki?', 'a' * 130 + '?', 'Kiriń: https://x.uz ?', '<b>Qalay turıpsız</b>?'): s.assertGreater(len(self_(question=bad, section='Ózbekstan')), len(self_(section='Ózbekstan')))
        p = story.post('x-y', {**m, 'question': q}); s.assertTrue(p.endswith('\n\n💬 Сиздиң көшеде қалай?\n\n📲 <a href="https://t.me/alem24_uz">ÁLEM 24 рәсмий каналы</a>')); s.assertNotIn('💬', story.post('x-y', m)); s.assertNotIn('💬', story.telegram('x-y', {**m, 'question': q}, plain=True))
    def test_comment_button_after_post(s):
        send = s.f.send; s.f.send = lambda *a, **k: send(*a, **k) + 26; s.f.add(1, 'kongo-ebola'); s.run_(); [s.assertIn('href="https://t.me/alem24_uz/27"', open(s.d + p + '/kongo-ebola/index.html').read()) for p in ('', '/kr')]; s.assertEqual(s.f.pushes[-1], 'kongo-ebola: button for comments'); s.assertEqual(len(s.f.sent), 1)
    def test_page_trouble_after_post(s):
        import pages; b = pages.build; send = s.f.send
        def bad(*a, **k): pages.build = lambda *a: 1 / 0; return send(*a, **k)
        s.f.send = bad
        try: s.f.add(1, 'kongo-ebola'); s.assertEqual(s.run_(), [])
        finally: pages.build = b
        s.assertEqual(s.state('kongo-ebola'), 'posted'); s.f.send = send; s.run_(); s.assertEqual(len(s.f.sent), 1)
    def test_topics(s):
        import story; f = lambda v: lambda t: t.replace('status:', f'topic: {v}\nstatus:', 1); s.f.add(1, 'serbiya-saylaw', edit=f('["Saylaw", "Kiberjınayat"]')); s.f.add(2, 'shaxmat-abdusattorov', edit=f('"Shaxmat"')); s.run_(); r = lambda q: open(s.d + q + 'index.html').read()
        for q in ('/tema/saylaw/', '/tema/kiberjinayat/', '/kr/tema/kiberjinayat/'): s.assertIn('/serbiya-saylaw/', r(q)); s.assertNotIn('<h2><a href="/shaxmat', r(q))
        b = r('/serbiya-saylaw/'); s.assertIn('<a href="/tema/saylaw/">Saylaw</a>', b[:b.index('<h1>')]); s.assertIn('Tema: <a href="/tema/saylaw/">Saylaw</a>, <a href="/tema/kiberjinayat/">Kiberjınayat</a>', b); s.assertIn('/tema/shaxmat/', open(s.d + '/sitemap.xml').read())
        t = r('/tema/'); s.assertEqual(t.count('<li><a href="/tema/'), 4); s.assertIn('<b>Shaxmat</b><i>1 jańalıq</i>', t); s.assertIn('<a class="ic" href="/tema/">', b); s.assertIn('<a href="/tema/">Temalar</a>', r('/tema/saylaw/')); s.assertIn('Темалар', r('/kr/tema/'))
        import pages; every = [q for _, g in pages.GROUPS for q in g]; s.assertEqual(sorted(every), sorted(story.TOPICS))      # each topic in one group
        m = story.parse(open(f'{S}/kongo-ebola.md').read()); n = story.problems('kongo-ebola', m)
        for bad in ('X', ['Suw', 'Suw'], ['Suw', 'Din', 'Sawda'], 5, [1]): s.assertGreater(len(story.problems('kongo-ebola', {**m, 'topic': bad})), len(n))
        s.assertEqual(story.problems('kongo-ebola', {**m, 'topic': 'Suw'}), n)
    def test_side(s):
        L = ['serbiya-saylaw', 'shaxmat-abdusattorov', 'kongo-ebola', 'tramp-chip-nizami', 'kashmir-qar']; [s.f.add(i + 1, k) for i, k in enumerate(L)]; s.run_(); t = open(s.d + '/serbiya-saylaw/index.html').read(); a = t[t.index('<aside class="side"'):]; a = a[:a.index('</aside>')]; more = t[t.index('<section class="w more">'):]
        s.assertEqual(a.count('<h3>'), 1); s.assertNotIn('/serbiya-saylaw/', a); s.assertTrue(all((f'"/{k}/"' in a) != (f'"/{k}/"' in more) for k in L[1:])); s.assertIn('id="most" hidden', a); s.assertNotIn('class="side"', open(s.d + '/index.html').read())
    def test_tags_field(s):
        from story import parse, problems; m = parse(open(f'{S}/kongo-ebola.md').read()); s.assertEqual(problems('kongo-ebola', m), []); s.assertEqual(problems('kongo-ebola', dict(m, tags=['Kuba'])), [])
        for t in ('Kuba', ['a', 'b', 'c', 'd'], [1], ['!']): s.assertTrue(problems('kongo-ebola', dict(m, tags=t)))
    def test_old_posts_once(s):
        s.f.add(1, 'serbiya-saylaw'); s.f.add(2, 'kongo-ebola'); [s.run_(120) for _ in range(3)]; f = s.d + '/_state/queue.json'; q = json.load(open(f)); [r.pop('cyr') for r in q['stories'].values()]; json.dump(q, open(f, 'w')); n = len(s.f.sent)
        s.run_(); s.assertEqual(s.f.changed, []); c = {**CFG, 'change_old_posts': True}; [s.assertEqual(Publisher(s.d, c, s.f).run(), []) for _ in range(3)]; s.assertEqual(len(s.f.sent), n); s.assertEqual({x[1] for x in s.f.changed}, {None, 'kongo-ebola-card-kr.jpg'}); s.assertEqual(len(s.f.changed), 2); s.assertIn('Сербияда', s.f.changed[1][2])
    def test_old_post_fails(s):
        s.f.add(1, 'kongo-ebola'); s.run_(); f = s.d + '/_state/queue.json'; q = json.load(open(f)); [r.pop('cyr') for r in q['stories'].values()]; json.dump(q, open(f, 'w')); s.f.change = lambda *a: (_ for _ in ()).throw(RuntimeError('400')); c = {**CFG, 'change_old_posts': True}
        s.assertEqual([len(Publisher(s.d, c, s.f).run()) for _ in range(5)], [0, 0, 1, 0, 0])
class Roundup(T):
    """The morning post. The stories are published on 28 Dec; the post belongs to 29 Dec, 08:00 to 10:00."""
    for _n in [k for k in dir(T) if k.startswith('test_')]: locals()[_n] = None
    C = {**CFG, 'roundup': True, 'live': True, 'first_gap': 0, 'gap': 0, 'open_hour': 0, 'close_hour': 24}; ALL = ('serbiya-saylaw', 'kongo-ebola', 'qitay-joldas', 'shaxmat-abdusattorov')
    def day(s, names=ALL, **c):
        s.r = []; s.lost = None; s.C = {**s.C, **c}
        def st(text):
            assert s.f.pushes[-1].endswith(': sending'); s.assertEqual(json.load(open(s.d + '/_state/roundup.json'))['2026-12-28']['state'], 'sending')
            if s.lost: raise s.lost
            s.r.append(text); return 99
        s.f.send_text = st; [s.f.add(n, k, edit=lambda t: re.sub(r'(?m)^date:.*$', 'date: "2026-12-28 09:00"', t)) for n, k in enumerate(names, 1)]; s.at(28, 12); s.at(28, 12, 30)
    def at(s, d, h, m=0): s.f.t = D.datetime(2026, 12, d, h, m, tzinfo=TZ); return Publisher(s.d, s.C, s.f).run()
    def rs(s): return {k: r['state'] for k, r in json.load(open(s.d + '/_state/roundup.json')).items()} if os.path.exists(s.d + '/_state/roundup.json') else {}
    def test_r_once(s):
        s.day(); s.assertEqual(s.r, []); s.at(29, 7, 55); s.assertEqual(s.r, []); s.assertEqual(s.at(29, 8, 2), []); s.assertEqual(len(s.r), 1); [s.at(29, 8, m) for m in (7, 12)]; s.at(29, 9, 59); s.at(29, 20); s.assertEqual(len(s.r), 1); s.assertEqual(s.rs(), {'2026-12-28': 'posted'})
        t = s.r[0]; s.assertEqual(t.count('<a href="https://alem24.uz/kr/'), 4); s.assertIn('Кешеги ең әҳмийетли жаңалықлар</b>\n28-декабрь', t); s.assertIn('https://alem24.uz/kr/juwmaq/2026-12-28/\n\nЖазылың: @alem24_uz', t); s.assertIn('Publish roundup 2026-12-28', s.f.pushes)
        a, k = open(s.d + '/juwmaq/2026-12-28/index.html').read(), open(s.d + '/kr/juwmaq/2026-12-28/index.html').read(); s.assertIn('Kún juwmaǵı: 28-dekabr 2026-jıl', a); s.assertIn('Күн жуўмағы: 28-декабрь 2026-жыл', k); s.assertIn('/kr/serbiya-saylaw/', k); s.assertIn('/juwmaq/2026-12-28/', open(s.d + '/index.html').read()); s.assertIn('kr/juwmaq/2026-12-28/', open(s.d + '/sitemap.xml').read()); s.assertIn('href="/kr/juwmaq/2026-12-28/"', open(s.d + '/kr/juwmaq/index.html').read())
        s.at(30, 8); s.assertEqual(len(s.r), 1)
    def test_r_crash(s):
        s.day(); s.lost = SystemExit()
        with s.assertRaises(SystemExit): s.at(29, 8)
        s.lost = None; s.assertEqual(len(s.at(29, 8, 5)), 1); s.assertEqual(s.at(29, 8, 10), []); s.assertEqual(s.r, []); s.assertEqual(s.rs(), {'2026-12-28': 'uncertain'})
    def test_r_push_fails_before_sending(s):
        s.day(); old = s.f.push
        def push(m):
            if m.endswith(': sending'): raise RuntimeError('push')
            old(m)
        s.f.push = push; s.assertRaises(RuntimeError, s.at, 29, 8); s.assertEqual(s.r, [])
    def test_r_lost_and_refused(s): s.day(); s.lost = TimeoutError(); s.assertEqual(len(s.at(29, 8)), 1); s.lost = None; s.at(29, 8, 5); s.assertEqual(s.r, []); s.assertEqual(s.rs(), {'2026-12-28': 'uncertain'})
    def test_r_refused(s): s.day(); s.lost = Refused('error 400'); s.assertEqual(len(s.at(29, 8)), 1); s.lost = None; s.at(29, 8, 5); s.assertEqual(s.r, [])
    def test_r_two_stories(s): s.day(s.ALL[:2]); s.assertEqual(s.at(29, 8), []); s.assertEqual((s.r, s.rs()), ([], {}))
    def test_r_late(s): s.day(); s.assertEqual(s.at(29, 10), []); s.assertEqual((s.r, s.rs()), ([], {}))
    def test_r_start_at_nine(s): s.day(); s.at(29, 9, 50); s.assertEqual(len(s.r), 1)
    def test_r_page_not_online(s): s.day(); s.f.page = False; s.at(29, 8); s.at(29, 9); s.assertEqual(s.r, []); s.f.page = True; s.at(29, 9, 5); s.assertEqual(len(s.r), 1)
    def test_r_page_never_online(s): s.day(); s.f.page = False; s.at(29, 8); s.assertEqual(len(s.at(29, 10)), 1); s.f.page = True; s.at(30, 8); s.assertEqual(s.r, [])
    def test_r_off(s): s.day(roundup=False); s.at(29, 8); s.C['roundup'] = True; s.C['live'] = False; s.at(29, 8, 5); s.assertEqual(s.r, [])
    def test_r_deleted_and_edited(s):
        s.day(); s.f.page = False; s.at(29, 8); s.f.page = True; os.remove(s.d + '/_stories/shaxmat-abdusattorov.md'); f = s.d + '/_stories/kongo-ebola.md'; t = open(f).read(); open(f, 'w').write(t.replace('14 mıńnan', '15 mıńnan'))
        s.at(29, 8, 5); s.assertEqual(len(s.r), 1); s.assertNotIn('shaxmat', s.r[0]); s.assertIn('15 мыңнан', s.r[0]); pages.build(s.d, '2026-12-29'); x = open(s.d + '/juwmaq/2026-12-28/index.html').read(); s.assertNotIn('shaxmat', x); s.assertIn('15 mıńnan', x)
    def test_r_choice(s):
        x = lambda slug, sec, title, **k: dict(slug=slug, section=sec, title=title, **k); xs = [x('a', 'Dúnya', 'Kuba AQSh penen qatnaslardı úzdi'), x('b', 'Siyasat', 'AQSh Kubadaǵı obyektlerge soqqı berdi'), x('c', 'Sport', 'Shaxmat jarısı'), x('d', 'Orta Aziya', 'Benzin importı'), x('e', 'Qaraqalpaqstan', 'Jańa jol'), x('f', 'Sport', 'Futbol', tags=['Kubok']), x('g', 'Sport', 'Tennis', tags=['Kubok']), x('h', 'Dúnya', 'Kashmirde qar')]
        n = lambda *a: [y['slug'] for y in roundup.choose(xs, *a)]; s.assertEqual(n(), ['e', 'd', 'a', 'c', 'h']); s.assertEqual(n(['g', 'nope', 'b', 'f'])[:2], ['g', 'b']); s.assertNotIn('f', n(['g'])); s.assertNotIn('a', n(['b']))
        m = roundup.most_read; s.assertEqual(m(b'{"top":["/kr/a/","b"]}'), ['a', 'b']); s.assertEqual(m(b'{"top":[{"slug":"a","n":3},["b",2]]}'), ['a', 'b']); s.assertEqual(m(b'{"top":{"a":1,"b":5}}'), ['b', 'a']); s.assertEqual([m(z) for z in (b'x', b'{}', b'[]', b'{"top":null}')], [[]] * 4)
class Instagram(T):
    ON = {'instagram': True, 'instagram_since': '2000', 'instagram_daily': 2, 'instagram_best': False}
    def setUp(s):
        super().setUp(); s.f.ig, s.f.up, s.f.left, s.f.bad = [], True, None, None; s.old = social.picture; social.picture = lambda root, slug, m, path: open(path, 'w').close()
        s.f.online = lambda img: s.f.up; s.f.key = lambda: s.f.left; s.f.th_renew = lambda: None; s.f.fb, s.f.th = [], []; s.f.make = lambda net, url, text: (url, text)
        def go(net, x):
            assert s.f.pushes[-1].endswith(social.NETS[net] + ' sending'), 'state must be saved before posting'
            if s.f.bad: raise s.f.bad
            {'instagram': s.f.ig, 'facebook': s.f.fb, 'threads': s.f.th}[net].append(x); return 'id1'
        s.f.publish = go
    def tearDown(s): social.picture = s.old; super().tearDown()
    def go(s, **k): p = Publisher(s.d, {**CFG, **s.ON, **k}, s.f); a = p.run(); s.st = p.st; return a
    def test_i_once(s):
        s.f.add(1, 'serbiya-saylaw'); [s.go() for _ in range(4)]; s.assertEqual(len(s.f.ig), 1); url, text = s.f.ig[0]; s.assertEqual(url, 'https://alem24.uz/img/serbiya-saylaw-ig.jpg'); s.assertIn('Сербия', text); s.assertIn('#alem24', text); s.assertNotIn('<', text); s.assertLess(len(text), 2200)
    def test_i_off(s): s.f.add(1, 'serbiya-saylaw'); s.go(instagram=False); s.go(instagram_since='2999'); s.assertEqual(s.f.ig, [])
    def test_i_unclear_never_again(s):
        for bad, state in ((TimeoutError(), 'uncertain'), (social.No('error 9'), 'refused')):
            s.setUp(); s.f.bad = bad; s.f.add(1, 'serbiya-saylaw'); a = s.go(); s.assertEqual(len(a), 1); s.f.bad = None; s.go(); s.assertEqual(s.f.ig, []); s.assertEqual(s.st['instagram']['serbiya-saylaw']['state'], state); s.assertEqual(s.state('serbiya-saylaw'), 'posted')
    def test_i_waits_for_picture(s): s.f.up = False; s.f.add(1, 'serbiya-saylaw'); s.go(); s.assertEqual(s.f.ig, []); s.f.up = True; s.go(); s.assertEqual(len(s.f.ig), 1)
    def test_i_gives_up(s): s.f.up = False; s.f.add(1, 'serbiya-saylaw'); a = [x for _ in range(8) for x in s.go()]; s.assertEqual(len(a), 1); s.assertEqual(s.f.ig, []); s.assertEqual(len(s.f.sent), 1)
    def test_i_facebook(s):
        s.f.add(1, 'serbiya-saylaw'); k = dict(facebook=True, facebook_since='2000'); [s.go(**k) for _ in range(3)]; s.assertEqual((len(s.f.ig), len(s.f.fb)), (1, 1)); s.assertIn('https://alem24.uz/kr/serbiya-saylaw/', s.f.fb[0][1]); s.assertNotIn('https', s.f.ig[0][1])
    def test_i_threads(s):
        s.f.add(1, 'serbiya-saylaw'); [s.go(threads=True, threads_since='2000') for _ in range(3)]; s.assertEqual(len(s.f.th), 1); x = s.f.th[0][1]; s.assertLessEqual(len(x), 500); s.assertTrue(x.endswith('https://alem24.uz/kr/serbiya-saylaw/')); s.assertIn('Сербия', x)
        from story import parse; m = parse(open(f'{S}/serbiya-saylaw.md').read()); m['telegram_text'] = 'Uzın gáp boldı. ' * 60; s.assertLessEqual(len(social.short('serbiya-saylaw', m)), 500)
    def test_i_threads_key(s):
        class K(social.Meta):
            st = {}
            def state(k): return k.st
        k = K(); old, env, calls = social.call, dict(os.environ), []; os.environ['THREADS_TOKEN'] = 'THfirst'
        def fake(path, post=None, token=None, api=''): calls.append((path.split('?')[0], token)); return {'username': 'a', 'access_token': 'THsecond', 'expires_in': 5184000}
        social.call = fake
        try:
            s.assertGreaterEqual(k.th_renew(), 59); s.assertNotIn('THfirst', str(k.st)); s.assertEqual(k.th_key(), 'THfirst'); k.th_renew(); s.assertEqual(len(calls), 2)
            k.st['threads_key']['at'] -= 8 * 86400; k.th_renew(); s.assertEqual(k.th_key(), 'THsecond'); s.assertNotIn('THsecond', str(k.st)); os.environ['THREADS_TOKEN'] = 'THnew'; s.assertEqual(k.th_key(), 'THnew')
        finally: social.call = old; os.environ.clear(); os.environ.update(env)
    def test_i_one_fails_other_goes(s):
        old = s.f.make; s.f.make = lambda net, u, t: old(net, u, t) if net == 'facebook' else (_ for _ in ()).throw(social.No('x')); s.f.add(1, 'serbiya-saylaw'); s.go(facebook=True, facebook_since='2000'); s.assertEqual((len(s.f.ig), len(s.f.fb)), (0, 1))
    def test_i_daily(s): [s.f.add(i, k) for i, k in enumerate(('serbiya-saylaw', 'kongo-ebola', 'qitay-joldas'), 1)]; [s.go(gap=0, first_gap=0) for _ in range(3)]; s.assertEqual(len(s.f.ig), 2)
    def test_i_best(s):
        from story import parse; k = dict(gap=0, first_gap=0, instagram=False); names = ('serbiya-saylaw', 'kongo-ebola', 'qitay-joldas'); [s.f.add(i, n) for i, n in enumerate(names, 1)]; [s.go(**k) for _ in range(4)]
        sec = {'serbiya-saylaw': 'Dúnya', 'kongo-ebola': 'Qaraqalpaqstan', 'qitay-joldas': 'Ózbekstan'}; old = social.parse; day = (s.f.t + D.timedelta(days=0)); on = dict(instagram_best=True, instagram_daily=15, gap=0, first_gap=0)
        social.parse = lambda x: {**old(x), 'section': next((v for n, v in sec.items() if old(x)['title'] == old(open(f'{s.d}/_stories/{n}.md').read())['title']), 'Sport')}
        try:
            n = lambda: len(s.f.ig); s.f.t = day.replace(hour=23, minute=50) if day.hour > 7 else day; m = max(q['since'] for q in s.st['stories'].values()); at = lambda h, mi=0: setattr(s.f, 't', (D.datetime.fromisoformat(m) + D.timedelta(days=1)).replace(hour=h, minute=mi))
            for q in s.st['stories'].values(): pass
            t = json.load(open(s.d + '/_state/queue.json')); at(8); new = (s.f.t - D.timedelta(hours=2)).isoformat(); [x.update(since=new) for x in t['stories'].values() if x['state'] == 'posted']; json.dump(t, open(s.d + '/_state/queue.json', 'w'))
            at(5); s.go(**on); s.assertEqual(n(), 0); at(7, 1); s.go(**on); s.go(**on); s.assertEqual(n(), 1); at(8, 1); s.go(**on); s.go(**on); s.assertEqual(n(), 2); at(9, 1); s.go(**on); s.assertEqual(n(), 3)
            s.assertEqual([x[0].split('/')[-1][:-7] for x in s.f.ig][:3], ['kongo-ebola', 'qitay-joldas', 'serbiya-saylaw'])
        finally: social.parse = old
    def test_i_said_no_but_posted(s):
        class K(social.Meta): ig = 'I'
        k = K(); old, slow, seen = social.call, social.time.sleep, [{'id': '7', 'caption': 'Sálem  dúnya\nek'}]; social.time.sleep = lambda x: None
        def fake(path, post=None, *a):
            if path.endswith('media_publish'): raise social.No('error 4/2207051')
            if 'fields=id,caption' in path: return {'data': seen}
            return {'id': 'n', 'status_code': 'FINISHED'}
        social.call = fake
        try:
            s.assertEqual(k.ig_publish(k.ig_make('u', 'Sálem dúnya ek')), '7')
            with s.assertRaises(social.No): k.ig_publish(k.ig_make('u', 'Basqa'))
        finally: social.call, social.time.sleep = old, slow
    def test_short_names(s):
        import cyr; o = {'Jo': 'Джо', 'Jey': 'Джей', 'kor': 'корь'}
        s.assertEqual(cyr.cyr('Joq, joqarı jol, Jo Taydi jeydi. Jeydiń korpusı', (), o), 'Жоқ, жоқары жол, Джо Тайди жейди. Джейдиң корпусы')
    def test_i_key(s): s.f.left = 60; s.assertEqual(s.go(), []); s.f.t += D.timedelta(days=1); s.f.left = 9; s.assertEqual(len(s.go()), 1); s.assertEqual(s.go(), [])
unittest.main(verbosity=2)
