"""ÁLEM 24 publisher. A story goes on the website, then in the Telegram queue, only after the approver says yes:
he presses Approve under the story in the bot (only the creator of the channel is heard), or merges it on GitHub. Each story is posted once.
On 29 Dec 2026 he decided ("the middle way"): new stories that the independent checker marked auto: "yes" go out without his yes, also politics.
Only news from home (Uzbekistan and Karakalpakstan) about police, courts, crimes, deaths, accidents or accusations, news from readers,
changes of published stories, and everything that the checker did not mark, still wait for him (see may_go_alone).

Order that makes a double post impossible: the state "sending" is saved and pushed BEFORE Telegram is called.
A story that is found in "sending" later is never sent again; it stops and waits for a person.
This repository is public: never print story text, drafts or secrets.
"""
import hashlib, html, json, os, re, tempfile, datetime as D
from story import card as kr_card, parse, post, problems, TUBE
import cyr
import pages
import pictures
import roundup      # ROUNDUP
import desk, dawn, thisday
import social       # INSTAGRAM
TZ = D.timezone(D.timedelta(hours=5))

class Uncertain(Exception): "Telegram may or may not have the post."
class Refused(Exception): "Telegram said no; nothing was posted."
class NotStarted(Exception): "The approver has not pressed Start in the bot yet."

class Publisher:
    def __init__(self, root, cfg, io):
        self.root, self.cfg, self.io = root, cfg, io; self.path = root + '/_state/queue.json'; self.alerts = []; self.offset = None; self.mine = None
        self.st = json.load(open(self.path)) if os.path.exists(self.path) else {'pulls': {}, 'stories': {}, 'last_post': None}
    def save(self, msg):
        os.makedirs(self.root + '/_state', exist_ok=True)
        json.dump(self.st, open(self.path, 'w'), ensure_ascii=False, indent=1, sort_keys=True); self.io.push(msg)
    def alert(self, what): self.alerts.append(what); print('STOPPED:', what)

    def seed(self):
        """Launch: the first stories, read from the commit that the approver merged. Runs once."""
        s = self.cfg.get('seed')
        if not s or self.st.get('seeded'): return
        os.makedirs(self.root + '/_stories', exist_ok=True); now = self.io.now()
        for i, slug in enumerate(s['post'] + s['site_only']):
            text = self.io.read(f'content/stories/{slug}.md', s['commit']).decode('utf-8'); bad = problems(slug, parse(text))
            if bad: raise ValueError(f'{slug}: {bad}')
            open(f'{self.root}/_stories/{slug}.md', 'w', encoding='utf-8').write(text)
            self.st['stories'][slug] = {'state': 'waiting' if slug in s.get('update_first', []) else 'page' if slug in s['post'] else 'site only', 'tries': 0, 'since': (now + D.timedelta(seconds=i)).isoformat(timespec='seconds')}
        for n in range(1, s['pulls_before'] + 1): self.st['pulls'][str(n)] = 'before launch'
        self.st['seeded'] = s['commit']; pages.build(self.root, now.strftime('%Y-%m-%d')); self.save('Publish first stories')

    def refresh(self):
        """When the page builder itself was changed, build all pages again."""
        v = hashlib.sha256(open(pages.__file__, 'rb').read() + open(cyr.__file__, 'rb').read() + open(roundup.__file__, 'rb').read() + b''.join(open(m.__file__, 'rb').read() for m in (pages.weather, pages.money, pages.prayer, pages.days, pages.phones, pages.jobs, pages.advert, pages.tipform, pages.rank)) + open(pages.rank.HTML, 'rb').read() + open(pages.rank.LIST, 'rb').read()).hexdigest()[:12]
        if self.st['stories'] and self.st.get('design') != v: pages.build(self.root, self.io.now().strftime('%Y-%m-%d')); pages.refresh(self.root); self.st['design'] = v; self.save('Publish all pages again')

    def hear(self):
        """His presses come before everything else, also in the middle of other work."""
        if self.cfg.get('bot') and hasattr(self.io, 'menu'): self.taps()
        return desk.work(self)
    def run(self):
        self.seed()
        if self.hear(): self.finish()
        self.refresh()
        for name, m, say in (('weather', pages.weather, 'Weather'), ('money', pages.money, 'Currency'), ('prayer', pages.prayer, 'Prayer times'), ('days', pages.days, 'Days off'), ('jobs', pages.jobs, 'Vacancies'), ('rank', pages.rank, 'Telegram ranking')):      # the weather page and the currency page (Alimbek, 30 Dec 2026)
            if not self.cfg.get(name) or not self.st['stories']: continue
            first = not os.path.exists(self.root + m.PATH + 'index.html')
            try: new = m.update(self.root, self.io.download, self.io.now())
            except Exception as x: print(f'{say}: the page has a problem:', type(x).__name__); new = False
            if new: (pages.build if first or m in (pages.jobs, pages.rank) else pages.fresh_weather)(self.root, self.io.now().strftime('%Y-%m-%d')); self.save(say)
        for s, r in self.st['stories'].items():
            if r['state'] == 'sending':
                r['state'] = 'uncertain'; self.alert(f'{s}: a run ended while posting. Look at the channel. It will not be posted again.'); self.save(f'{s}: needs a look')
        for pr in self.io.closed_pulls():
            n = str(pr['number'])
            if n in self.st['pulls']: continue
            self.take(n, pr)
        if self.cfg.get('bot'): self.introduce(); self.taps(); desk.work(self)
        self.finish(); dawn.step(self); thisday.step(self)
        if not self.st.get('paused'): roundup.step(self)      # ROUNDUP
        if self.cfg.get('bot'): self.offer(); desk.hello(self); desk.unpin(self); desk.ads.step(self); desk.fix.asked(self)
        if self.cfg.get('bot') and hasattr(self.io, 'menu'): desk.brief(self); desk.topic_idea(self)
        self.instagram()
        if self.cfg.get('bot'): self.listen()
        return self.alerts
    def instagram(self):
        """A problem here never stops the website or Telegram."""
        if self.st.get('paused'): return
        try: social.daily(self); social.step(self)
        except Exception as x: print('Instagram:', type(x).__name__, x)
    def finish(self): 
        self.missing_pictures(); self.check_pages(); self.proof(); self.old_posts()
        while self.post_next() and not self.cfg['gap']: self.hear()      # gap 0: everything that is approved goes out now, one after another
        desk.post_again(self)

    # ---- Approve and Reject buttons in the bot ----
    def offer(self):
        """Send every new or changed draft to the approver, privately. Nothing is published here."""
        asked = self.st.setdefault('asked', {}); went = False
        for pr in self.io.open_pulls():
            n, sha = str(pr['number']), pr['head_sha']; a = asked.get(n, {})
            if n in self.st['pulls'] or a.get('sha') == sha: continue
            if not any(re.fullmatch(r'content/stories/[^/]+\.md', f['filename']) and f['status'] != 'removed' for f in pr['files']): continue
            try: slug, text, m, data = self.load(pr['files'], sha)
            except ValueError as x:
                now = self.io.now()      # the photo robot needs a few minutes; tell him only if it stays wrong
                if a.get('bad') != sha: asked[n] = {'bad': sha, 'since': now.isoformat(timespec='seconds')}; self.save(f'Draft {n} is not ready')
                elif not a.get('told') and now - D.datetime.fromisoformat(a['since']) > D.timedelta(minutes=30): a['told'] = True; self.alert(f'draft {n}: {x}'); self.save(f'Draft {n} has a problem')
                continue
            live = f'{self.root}/_stories/{slug}.md'      # 30 Dec 2026: a "correction" came with the old text in it, and he approved it. Such a draft is stopped before he sees it.
            if slug in self.st['stories'] and os.path.exists(live) and self.core(text) == self.core(open(live, encoding='utf-8').read()): asked[n] = {'sha': sha}; self.alert(f'draft {n} is a correction of {slug}, but nothing in it is different from the website. I did not send it to you. Tell Claude that the correction is missing.'); self.save(f'Draft {n} changes nothing'); continue
            if not self.st.get('paused') and self.may_go_alone(slug, m):
                before = len(self.alerts); self.accept(n, pr['files'], sha)
                if len(self.alerts) == before:
                    went = True; self.st.setdefault('alone', {})[n] = self.io.now().strftime('%Y-%m-%d'); self.save(f'Draft {n} went out without asking')
                    self.io.tell(f'🟢 Published without asking you: {m["title"]}\nhttps://alem24.uz/{slug}/')
                continue
            with tempfile.TemporaryDirectory() as d:
                img = d + '/p.jpg'
                try: pictures.save_photo(data, img) if data else pictures.save_card(self.root, *kr_card(m), img)
                except Exception as x: self.alert(f'draft {n}: the photo cannot be used ({type(x).__name__})'); asked[n] = {'sha': sha}; self.save(f'Draft {n} has a problem'); continue
                own = f'{self.root}/img/{slug}.mp4'      # the approver sees the video too, exactly as the channel will (Alimbek, 1 Jan 2027)
                try: self.io.preview(own if os.path.exists(own) else pictures.stamp(self.root, img, m, tempfile.mkdtemp(dir=d)) if data else img, post(slug, m), self.full(n, slug, m), desk.under(n, sha))
                except NotStarted: print('The approver has not pressed Start in the bot yet.'); break
                except Exception as x:       # try again in the next run, three times at most
                    k = a.get('tries', 0) + 1; print(f'Draft {n} could not be sent ({type(x).__name__}), try {k}')
                    asked[n] = {'tries': k}
                    if k >= 3: asked[n] = {'sha': sha}; self.alert(f'draft {n} could not be sent to you in the bot. Please open it on GitHub.')
                    self.save(f'Draft {n} was not sent'); continue
            asked[n] = {'sha': sha}; self.save(f'Draft {n} was sent to the approver')
        if went: self.finish()

    HOME = re.compile(r'(?<!\w)(?:Ózbekstan|Qaraqalpaqstan|Nókis|Tashkent(?! waq)|Kegeyli|Moynaq|Qońırat|Xojeli|Shımbay|Beruniy|Tórtkúl|Ellikqala|Ámiwdárya|Taxtakópir|Qaraózek|Qanlıkól|Shomanay|Taqıyatas|Bozataw|Samarqand|Buxara|Xorezm|Úrgench|Andijan|Fergana|Namangan)', re.I)
    RISKY = re.compile(r'jınayat|qamaq|(?<!\w)sud(?!ań|an)|prokur|policiya|militsiya|milisiya|ishki isler|avariya|(?<!\w)apat|qaytıs|(?<!\w)óldi|óltir|jaralan|jaraqat|marhum|qurban|zorlıq|(?<!\w)urlı|para (?:al|ber)|korrupc|ayıpl|gúdik|jumıstan bosat|narazılıq|miting|suicid', re.I)
    def may_go_alone(self, slug, m):
        """Only a NEW story, in an allowed section, marked by the checker, and within the daily limit. News from home that can hurt somebody waits for him."""
        c = self.cfg; today = self.io.now().strftime('%Y-%m-%d'); text = ' '.join([str(m.get(k, '')) for k in ('title', 'summary', 'telegram_text')] + m['body']); lead = ' '.join(str(m.get(k, '')) for k in ('title', 'summary', 'telegram_text'))
        home = m.get('section') in ('Qaraqalpaqstan', 'Ózbekstan') or self.HOME.search(lead)
        reader = str(m.get('image_url')).startswith('tip:') or any('t.me/alem24_uz' in str(x.get('link')) for x in m['sources'])      # a reader's word, or the editor's own
        return (m.get('section') in c.get('auto_sections', []) and str(m.get('auto', '')).strip().lower() == 'yes' and slug not in self.st['stories'] and not reader and not (home and self.RISKY.search(text))
                and sum(d == today for d in self.st.get('alone', {}).values()) < c.get('auto_daily', 0))

    def full(self, n, slug, m):
        e = lambda x: html.escape(str(x), quote=False)
        head = f'📝 <b>Draft {n}' + (' (new version of a story that is already on the website)' if slug in self.st['stories'] else '') + '</b>\nThe post above goes to the channel. This text goes on the website:'
        photo = f'Photo: {e(m["image_caption"])}. {e(m["image_author"])}, {e(m["image_license"])}' if m.get('image_url') else 'Photo: none, the blue ÁLEM 24 picture'
        if os.path.exists(f'{self.root}/img/{slug}.mp4'): photo = 'Video: the one above. On the website it stands on the page of the story. ' + photo
        if m.get('video'): photo += f'\nVideo on the website: <a href="{html.escape(m["video"])}">YouTube</a>'
        return [head, f'<b>{e(m["title"])}</b>', f'<i>{e(m["summary"])}</i>', *map(e, m['body']), photo, 'Sources:\n' + '\n'.join(f'<a href="{html.escape(x["link"])}">{e(x["name"])}</a>' for x in m['sources'])]

    def listen(self):
        end = self.io.now() + D.timedelta(seconds=self.cfg.get('listen_seconds', 0))
        while self.io.now() < end and (hasattr(self.io, 'menu') or any(a.get('sha') and n not in self.st['pulls'] for n, a in self.st.get('asked', {}).items())):
            if self.taps(wait=25): desk.work(self); self.finish()

    # ---- letters from readers: they go only to the approver, privately. Nothing about them is saved, printed or published. ----
    HELLO = ('Assalawma áleykum! Bul – ÁLEM 24 redakciyasınıń botı.\n\nUsı jerge jańalıq, foto, video yamasa sorawıńızdı jazıp jiberiń. Jańalıq bolsa, qay jerde hám qashan bolǵanın da jazıń.\n\n'
             'Xabarıńız redakciyaǵa bir neshe minutta jetedi. Atıńızdı ruqsatıńızsız járiyalamaymız.\n\nKanalımız: @alem24_uz')
    THANKS = 'Raxmet! Xabarıńız redakciyaǵa jetti. Kerek bolsa, usı jerde juwap beremiz.'
    def mail(self, m):
        """A reader writes to the bot: the approver gets it with a mark (#u and a number) in the last line. He replies to it: the reader gets the answer."""
        if (m.get('chat') or {}).get('type') != 'private' or (m.get('from') or {}).get('is_bot'): return
        if self.io.is_owner(m):
            r = m.get('reply_to_message') or {}; k = re.search(r'#u(\d+)$', r.get('text') or r.get('caption') or '')
            if k and (r.get('from') or {}).get('is_bot'): self.io.tell('✅ Your answer was sent.' if self.io.carry(m, k[1]) else '⚠️ Your answer was not sent. Maybe this person has blocked the bot.')
            v = m.get('voice') or m.get('audio')
            if v and not k: self.st['recording'] = {'id': v['file_id'], 'at': m['date']}; self.save('A voice message for the evening video'); self.io.tell('🎙 I got your voice message.')      # evening.py takes it from here
            return
        who = str(m['chat']['id']); self.letters = getattr(self, 'letters', {}); seen = self.letters[who] = self.letters.get(who, 0) + 1
        if m.get('text', '').startswith('/start'):
            if seen <= 3: self.io.say(who, self.HELLO)
            return
        if seen > 10 or sum(self.letters.values()) > 100: return      # one person cannot flood him
        f = m['from']; name = ' '.join(x for x in (f.get('first_name'), f.get('last_name')) if x)[:60] + (f' (@{f["username"]})' if f.get('username') else '')
        if self.io.letter(m, f'✉️ {name}', f'#u{who}') and not any(a == who for a in getattr(self, 'thanked', [])): self.thanked = getattr(self, 'thanked', []) + [who]; self.io.say(who, self.THANKS)
    def introduce(self):
        """The text that people see in the bot before they press Start. Sent to Telegram only when it changed."""
        v = hashlib.sha256(self.HELLO.encode()).hexdigest()[:12]
        if self.st.get('hello') != v and self.io.about(self.HELLO, 'ÁLEM 24 redakciyası. Jańalıq hám sorawlarıńızdı usı jerge jiberiń.'): self.st['hello'] = v; self.save('The bot has a new greeting')

    def taps(self, wait=0):
        """Read the button presses. A press counts only from the approver, for exactly the version that he was shown, and only once."""
        ups = self.io.updates(self.offset, wait); yes = False
        for u in ups:
            c = u.get('callback_query') or {}; k = re.fullmatch(desk.PRESS, c.get('data') or '')
            if (u.get('message') or {}).get('text') == '/start' and self.io.is_owner(u['message']): self.io.tell('Ready. New stories will come here with two buttons: Approve and Reject.')
            if u.get('message') and self.io.is_owner(u['message']) and not u['message'].get('reply_to_message') and hasattr(self.io, 'menu') and desk.word(self, u['message'].get('text')): yes = True; self.offset = u['update_id'] + 1; continue
            if u.get('message') and hasattr(self.io, 'ad') and self.io.is_owner(u['message']) and not u['message'].get('reply_to_message') and desk.ads.photo(self, u['message']): yes = True; self.offset = u['update_id'] + 1; continue
            if u.get('message'): self.mail(u['message'])
            g = re.fullmatch(r'r:([a-z0-9-]+)', c.get('data') or '')
            if g and self.io.is_owner(c): self.io.answer(c, desk.again(self, g[1])); yes = True
            g = re.fullmatch(r'([mt]):([a-z0-9-]+)(?::([a-z0-9-]+))?', c.get('data') or '')      # the main story, and the topics
            if g and self.io.is_owner(c): self.io.answer(c, desk.main(self, g[2]) if g[1] == 'm' else desk.topic(self, g[2], g[3])); yes = True
            g = re.fullmatch(r'z:(ask|yes|no):(\d+)', c.get('data') or '')      # Approve all
            if g and self.io.is_owner(c): self.io.answer(c, desk.every(self, g[1], g[2], c)); yes = True
            g = re.fullmatch(r'f:([syn]):([a-z0-9-]+)', c.get('data') or '')      # a wrong word in a published story
            if g and self.io.is_owner(c): self.io.answer(c, desk.fix.press(self, g[1], g[2], (c.get('message') or {}).get('text'))); yes = True
            g = re.fullmatch(r'h:([ys]):([a-z0-9-]+)', c.get('data') or '')
            if g and self.io.is_owner(c): self.io.answer(c, desk.find.press(self, g[1], g[2])); yes = True
            g = re.fullmatch(r'q:([a-z0-9-]+)', c.get('data') or '')
            if g and self.io.is_owner(c): self.io.answer(c, desk.find.open_(self, g[1])); yes = True
            g = re.fullmatch(r'a:(new|\d+):([a-z0-9]+)', c.get('data') or '')
            if g and self.io.is_owner(c): self.io.answer(c, desk.ads.press(self, g[1], g[2], c.get('message'))); yes = True
            if re.fullmatch(r'e:\d{4}-\d\d-\d\d', c.get('data') or '') and self.io.is_owner(c):      # the evening video: "Post now". evening.py waits for this
                day = c['data'][2:]; t = self.io.now()
                if day != t.strftime('%Y-%m-%d') or t.hour >= 21: say = 'This button is old. The evening video goes out by itself at 21:00.'
                elif self.st.get('evening_now') == day: say = 'You already pressed it. The video is going out.'
                else: self.st['evening_now'] = day; self.save('The evening video goes out now'); say = '✅ The evening video is going out now. You will get the links in a few minutes.'
                self.io.answer(c, say)
            if k and self.io.is_owner(c):
                say = desk.press(self, *k.groups()); yes = True
                self.io.answer(c, say)
            self.offset = u['update_id'] + 1
        if ups: self.io.updates(self.offset, 0, confirm=True)
        return yes

    def load(self, files, sha):
        """The story and its photo, exactly as they are in this version. ValueError says what is wrong."""
        story = [f['filename'] for f in files if f['status'] != 'removed' and re.fullmatch(r'content/stories/[^/]+\.md', f['filename'])][0]; slug = os.path.basename(story)[:-3]; shot = f'images/{slug}.jpg'
        if any(f['filename'] not in (story, shot) for f in files): raise ValueError('a story pull request may hold only the story and its photo')
        try: text = self.io.read(story, sha).decode('utf-8'); m = parse(text)
        except Exception as x: raise ValueError(f'the story file cannot be read ({type(x).__name__})') from None
        bad = problems(slug, m)
        if bad: raise ValueError('; '.join(bad))
        data = None
        if m.get('image_url'):
            try: data = self.io.read(shot, sha)
            except Exception: raise ValueError('the photo file is missing from the pull request') from None
        return slug, text, m, data

    def stop(self, n, why): self.st['pulls'][n] = 'stopped: ' + why; self.alert(f'pull request {n}: {why}'); self.save(f'Pull request {n} stopped')

    def take(self, n, pr):
        if not pr['merged']: self.st['pulls'][n] = 'rejected'; self.save(f'Pull request {n} rejected'); return
        files = [f for f in pr['files'] if f['status'] != 'removed']; stories = [f['filename'] for f in files if re.fullmatch(r'content/stories/[^/]+\.md', f['filename'])]
        if not stories: self.st['pulls'][n] = 'no story'; self.save(f'Pull request {n} has no story'); return
        if pr['merged_by'] != self.cfg['approver']: return self.stop(n, 'it was not merged by the approver')
        # Only what was in the pull request at the moment of the merge. The main branch and the photo's web address are never read:
        # a later change is published only when the approver says yes to it too.
        self.accept(n, pr['files'], pr['merge_sha'], pr['head_sha'])

    def accept(self, n, files, sha, same_as=None):
        try:
            slug, text, m, data = self.load(files, sha)
            if same_as:
                _, text2, _, data2 = self.load(files, same_as)
                if text2 != text: raise ValueError('the merged text is not the text of the pull request')
                if data2 != data: raise ValueError('the merged photo is not the photo of the pull request')
        except ValueError as x: return self.stop(n, str(x))
        old = self.st['stories'].get(slug)
        if old and old.get('state') == 'hidden': old = {k: v for k, v in dict(old, state=old.get('was', 'posted')).items() if k != 'was'}      # a better version of a hidden story brings it back
        os.makedirs(self.root + '/img', exist_ok=True); os.makedirs(self.root + '/_stories', exist_ok=True)
        photo, card = f'{self.root}/img/{slug}.jpg', f'{self.root}/img/{slug}-card.jpg'
        try:
            if data: pictures.save_photo(data, photo)
            else:
                if os.path.exists(photo): os.remove(photo)
                pictures.save_card(self.root, m['title'], m['section'], card); pictures.save_card(self.root, *kr_card(m), card[:-4] + '-kr.jpg')
        except ValueError as x: return self.stop(n, str(x))
        except Exception as x: return self.stop(n, f'the photo could not be loaded ({type(x).__name__})')
        text = re.sub(r'(?m)^status:.*$', 'status: "approved"', text, count=1)
        if m.get('video'): text = self.video(text, m['video'])
        open(f'{self.root}/_stories/{slug}.md', 'w', encoding='utf-8').write(text)
        pages.build(self.root, self.io.now().strftime('%Y-%m-%d'))
        self.st['pulls'][n] = slug
        # An edited story that is already known goes on the website again, but never to Telegram again.
        if not old: self.st['stories'][slug] = {'state': 'page', 'tries': 0, 'since': self.io.now().isoformat(timespec='seconds')}
        else: self.st['stories'][slug] = dict(old, edited=True, state='page' if old['state'] in ('waiting', 'site only') else old['state'])   # these two were never in the channel: a new version that he approves goes there, once
        if self.mine: self.st['stories'][slug]['first'] = True; self.st['stories'][slug].update({'urgent': True} if self.mine == 'b' and not old else {})      # his own yes: before all others, also during a pause
        self.st['stories'][slug]['proof'] = self.io.now().isoformat(timespec='seconds')      # see proof()
        self.save(f'Publish {slug}')

    def video(self, text, link):
        """Asks YouTube whose video it is, and whether other sites may show it. The name on the page comes from YouTube, never from the draft. No good answer: the story goes out without the video."""
        text = re.sub(r'(?m)^video_by:.*\n', '', text)
        try: by = re.sub(r'[\s"\\\\<>]+', ' ', json.loads(self.io.download('https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v=' + TUBE.fullmatch(link)[1]))['author_name']).strip()[:60]
        except Exception as x: print('the video is left out:', type(x).__name__); return re.sub(r'(?m)^video:.*\n', '', text)
        return re.sub(r'(?m)^(video:.*)$', lambda k: f'{k[1]}\nvideo_by: "{by}"', text, count=1)

    def missing_pictures(self):
        """Stories that were on the site before this program existed get their own copy of the photo."""
        new = False; os.makedirs(self.root + '/img', exist_ok=True)
        if not os.path.exists(self.root + '/img/alem24.jpg'): pictures.save_card(self.root, 'Dúnya jańalıqları qaraqalpaq tilinde', 't.me/alem24_uz', self.root + '/img/alem24.jpg'); new = True
        if not os.path.exists(self.root + '/img/alem24-kr.jpg'): pictures.save_card(self.root, cyr.cyr('Dúnya jańalıqları qaraqalpaq tilinde'), 't.me/alem24_uz', self.root + '/img/alem24-kr.jpg'); new = True
        for f in sorted(os.listdir(self.root + '/_stories')) if os.path.isdir(self.root + '/_stories') else []:
            slug = f[:-3]; photo, card = f'{self.root}/img/{slug}.jpg', f'{self.root}/img/{slug}-card.jpg'
            if os.path.exists(photo) or os.path.exists(card) and os.path.exists(card[:-4] + '-kr.jpg'): continue
            m = parse(open(f'{self.root}/_stories/{f}', encoding='utf-8').read()); os.makedirs(self.root + '/img', exist_ok=True)
            try:
                if m.get('image_url'): pictures.save_photo(self.io.download(m['image_url']), photo)
                else: pictures.save_card(self.root, m['title'], m['section'], card); pictures.save_card(self.root, *kr_card(m), card[:-4] + '-kr.jpg')
                new = True
            except Exception as x:
                if slug in self.st['stories'] and self.st['stories'][slug]['state'] in ('page', 'queued'): self.st['stories'][slug]['state'] = 'photo failed'; self.alert(f'{slug}: the photo could not be loaded'); self.save(f'{slug}: photo failed')
        if new: pages.build(self.root, self.io.now().strftime('%Y-%m-%d')); self.save('Publish pictures')

    def old_posts(self):
        """Alimbek asked on 29 Dec 2026 to change the posts that were already in the channel to Cyrillic letters too. Each one is changed once; nothing is posted anew."""
        if not self.cfg.get('change_old_posts'): return
        changed = 0
        for slug, r in sorted(self.st['stories'].items()):
            if r['state'] != 'posted' or r.get('cyr') or not r.get('message') or r.get('cyr_tries', 0) >= 3: continue
            m = parse(open(f'{self.root}/_stories/{slug}.md', encoding='utf-8').read()); img = None if os.path.exists(f'{self.root}/img/{slug}.jpg') else f'{self.root}/img/{slug}-card-kr.jpg'
            try: self.io.change(r['message'], img, post(slug, m)); r['cyr'] = True; changed += 1
            except Exception as x:
                r['cyr_tries'] = r.get('cyr_tries', 0) + 1; print(f'{slug}: the old post was not changed ({x})')
                if r['cyr_tries'] == 3: self.alert(f'{slug}: the old post in the channel could not be changed to Cyrillic')
        if changed or any('cyr_tries' in r for r in self.st['stories'].values() if not r.get('cyr')): self.save(f'{changed} old posts have Cyrillic letters now')

    @staticmethod
    def core(text): return re.sub(r'(?m)^(?:status|updated|date|auto|video_by):.*\n', '', text).strip()

    def proof(self):
        """Alimbek, 30 Dec 2026: after every story and every correction the real page is read, in both alphabets. The text that he approved must stand there. He hears only of a problem."""
        if not hasattr(self.io, 'page_text'): return
        words = lambda t: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t))).strip(); part = lambda t: words(re.search(r'<h1>.*?<div class="txt">.*?</div>', t, re.S)[0])
        for slug, r in sorted(self.st['stories'].items()):
            if 'proof' not in r: continue
            age = self.io.now() - D.datetime.fromisoformat(r['proof'])
            if age < D.timedelta(minutes=2): continue
            m = parse(open(f'{self.root}/_stories/{slug}.md', encoding='utf-8').read())
            try:
                la, kr = (self.io.page_text(f'{k}/{slug}/') for k in ('', '/kr')); here = words(la)
                ok = all(words(html.escape(str(x))) in here for x in [m['title'], m['summary'], *m['body']]) and part(kr) == part(open(f'{self.root}/kr/{slug}/index.html', encoding='utf-8').read())
            except Exception as x: print(f'{slug}: the live page could not be read ({type(x).__name__})'); ok = False
            if ok: del r['proof']; self.save(f'{slug}: the live page has the right text')
            elif age > D.timedelta(minutes=30): del r['proof']; self.alert(f'{slug}: half an hour after publishing, the page on the website still does not show the approved text. Tell Claude.'); self.save(f'{slug}: the live page is not right')

    def check_pages(self):
        for slug, r in sorted(self.st['stories'].items(), key=lambda x: not x[1].get('first')):
            if r['state'] != 'page': continue
            m = parse(open(f'{self.root}/_stories/{slug}.md', encoding='utf-8').read())
            if self.io.page_ok(slug, m['title']): r['state'] = 'queued'; self.save(f'{slug} is online')
            else:
                r['tries'] += 1
                if r['tries'] >= self.cfg['page_tries']: r['state'] = 'page failed'; self.alert(f'{slug}: the page does not open. It will not be posted.')
                self.save(f'{slug}: page not ready')

    def post_next(self):
        for s in self.cfg.get('post_again') or []:      # Alimbek looked: the post is not in the channel, and he wants it. Each story here gets one more try, never two
            r = self.st['stories'].get(s) or {}
            if r.get('state') == 'uncertain' and not r.get('message') and not r.get('again'): r.update(state='queued', again=True, since=self.io.now().isoformat(timespec='seconds')); self.save(f'{s}: one more try')
        q = sorted((not r.get('urgent'), not r.get('first'), r['since'], s) for s, r in self.st['stories'].items() if r['state'] == 'queued' and (r.get('first') or not self.st.get('paused')))
        if not q: return
        now = self.io.now(); done = sum(r['state'] == 'posted' for r in self.st['stories'].values())
        gap = self.cfg['first_gap'] if done < self.cfg['first_count'] else self.cfg['gap']
        if not self.cfg['open_hour'] <= now.hour < self.cfg['close_hour']: return
        if self.st['last_post'] and now - D.datetime.fromisoformat(self.st['last_post']) < D.timedelta(minutes=gap): return
        slug = q[0][-1]; r = self.st['stories'][slug]; m = parse(open(f'{self.root}/_stories/{slug}.md', encoding='utf-8').read())
        img = f'{self.root}/img/{slug}.jpg'; img = img if os.path.exists(img) else f'{self.root}/img/{slug}-card-kr.jpg'
        if os.path.exists(f'{self.root}/img/{slug}.mp4'): img = f'{self.root}/img/{slug}.mp4'      # a video made by hand for this story (Alimbek, 1 Jan 2027)
        box = tempfile.TemporaryDirectory()
        if img.endswith(f'/{slug}.jpg'): img = pictures.stamp(self.root, img, m, box.name)
        r['state'] = 'sending'; self.st['last_post'] = now.isoformat(timespec='minutes'); self.save(f'{slug}: sending')
        try: r['message'] = self.io.send(img, (desk.URGENT if r.get('urgent') else '') + post(slug, m), silent=not (r.get('urgent') and 7 <= now.hour < 22)); r['state'] = 'posted'; r['cyr'] = True      # only breaking news makes a sound, and never at night (his yes, 1 Jan 2027)
        except Refused as x: r['state'] = 'refused'; self.alert(f'{slug}: Telegram refused the post ({x})')
        except Exception as x: r['state'] = 'uncertain'; self.alert(f'{slug}: no clear answer from Telegram ({type(x).__name__}). Look at the channel. It will not be posted again.')
        self.save(f'{slug}: {r["state"]}')
        if r['state'] == 'posted' and r.get('urgent'): desk.pin(self, r['message'])
        if r['state'] == 'posted':      # only now the number of the post is known: the page gets its button for comments. A problem here never touches the post.
            try: pages.build(self.root, now.strftime('%Y-%m-%d')); self.save(f'{slug}: button for comments')
            except Exception as x: print(f'{slug}: no button for comments yet ({type(x).__name__})')
        return r['state'] == 'posted'
