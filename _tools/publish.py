"""ÁLEM 24 publisher. A merge by the approver puts a story on the website, then in the Telegram queue. Each story is posted once.

Order that makes a double post impossible: the state "sending" is saved and pushed BEFORE Telegram is called.
A story that is found in "sending" later is never sent again; it stops and waits for a person.
This repository is public: never print story text, drafts or secrets.
"""
import json, os, re, datetime as D
from story import parse, problems, telegram
import pages
import pictures
TZ = D.timezone(D.timedelta(hours=5))

class Uncertain(Exception): "Telegram may or may not have the post."
class Refused(Exception): "Telegram said no; nothing was posted."

class Publisher:
    def __init__(self, root, cfg, io):
        self.root, self.cfg, self.io = root, cfg, io; self.path = root + '/_state/queue.json'; self.alerts = []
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
            self.st['stories'][slug] = {'state': 'page' if slug in s['post'] else 'site only', 'tries': 0, 'since': (now + D.timedelta(seconds=i)).isoformat(timespec='seconds')}
        for n in range(1, s['pulls_before'] + 1): self.st['pulls'][str(n)] = 'before launch'
        self.st['seeded'] = s['commit']; pages.build(self.root, now.strftime('%Y-%m-%d')); self.save('Publish first stories')

    def run(self):
        self.seed()
        for s, r in self.st['stories'].items():
            if r['state'] == 'sending':
                r['state'] = 'uncertain'; self.alert(f'{s}: a run ended while posting. Look at the channel. It will not be posted again.'); self.save(f'{s}: needs a look')
        for pr in self.io.closed_pulls():
            n = str(pr['number'])
            if n in self.st['pulls']: continue
            self.take(n, pr)
        self.missing_pictures(); self.check_pages(); self.post_next()
        return self.alerts

    def stop(self, n, why): self.st['pulls'][n] = 'stopped: ' + why; self.alert(f'pull request {n}: {why}'); self.save(f'Pull request {n} stopped')

    def take(self, n, pr):
        if not pr['merged']: self.st['pulls'][n] = 'rejected'; self.save(f'Pull request {n} rejected'); return
        files = [f for f in pr['files'] if f['status'] != 'removed']; stories = [f['filename'] for f in files if re.fullmatch(r'content/stories/[^/]+\.md', f['filename'])]
        if not stories: self.st['pulls'][n] = 'no story'; self.save(f'Pull request {n} has no story'); return
        if pr['merged_by'] != self.cfg['approver']: return self.stop(n, 'it was not merged by the approver')
        slug = os.path.basename(stories[0])[:-3]; old = self.st['stories'].get(slug); shot = f'images/{slug}.jpg'
        if any(f['filename'] not in (stories[0], shot) for f in pr['files']): return self.stop(n, 'a story pull request may hold only the story and its photo')
        # Only what was in the pull request at the moment of the merge. The main branch and the photo's web address are never read:
        # a later change is published only when the approver merges it in a new pull request.
        try:
            raw = self.io.read(stories[0], pr['merge_sha'])
            if raw != self.io.read(stories[0], pr['head_sha']): return self.stop(n, 'the merged text is not the text of the pull request')
            text = raw.decode('utf-8'); m = parse(text)
        except Exception as x: return self.stop(n, f'the story file cannot be read ({type(x).__name__})')
        bad = problems(slug, m)
        if bad: return self.stop(n, '; '.join(bad))
        os.makedirs(self.root + '/img', exist_ok=True); os.makedirs(self.root + '/_stories', exist_ok=True)
        photo, card = f'{self.root}/img/{slug}.jpg', f'{self.root}/img/{slug}-card.jpg'
        try:
            if m.get('image_url'):
                try: data = self.io.read(shot, pr['merge_sha']); same = data == self.io.read(shot, pr['head_sha'])
                except Exception: return self.stop(n, 'the photo file is missing from the pull request')
                if not same: return self.stop(n, 'the merged photo is not the photo of the pull request')
                pictures.save_photo(data, photo)
            else:
                if os.path.exists(photo): os.remove(photo)
                pictures.save_card(self.root, m['title'], m['section'], card)
        except ValueError as x: return self.stop(n, str(x))
        except Exception as x: return self.stop(n, f'the photo could not be loaded ({type(x).__name__})')
        text = re.sub(r'(?m)^status:.*$', 'status: "approved"', text, count=1)
        open(f'{self.root}/_stories/{slug}.md', 'w', encoding='utf-8').write(text)
        pages.build(self.root, self.io.now().strftime('%Y-%m-%d'))
        self.st['pulls'][n] = slug
        # An edited story that is already known goes on the website again, but never to Telegram again.
        self.st['stories'][slug] = {'state': 'page', 'tries': 0, 'since': self.io.now().isoformat(timespec='seconds')} if not old else dict(old, edited=True)
        self.save(f'Publish {slug}')

    def missing_pictures(self):
        """Stories that were on the site before this program existed get their own copy of the photo."""
        new = False; os.makedirs(self.root + '/img', exist_ok=True)
        if not os.path.exists(self.root + '/img/alem24.jpg'): pictures.save_card(self.root, 'Dúnya jańalıqları qaraqalpaq tilinde', 't.me/alem24_uz', self.root + '/img/alem24.jpg'); new = True
        for f in sorted(os.listdir(self.root + '/_stories')) if os.path.isdir(self.root + '/_stories') else []:
            slug = f[:-3]; photo, card = f'{self.root}/img/{slug}.jpg', f'{self.root}/img/{slug}-card.jpg'
            if os.path.exists(photo) or os.path.exists(card): continue
            m = parse(open(f'{self.root}/_stories/{f}', encoding='utf-8').read()); os.makedirs(self.root + '/img', exist_ok=True)
            try:
                if m.get('image_url'): pictures.save_photo(self.io.download(m['image_url']), photo)
                else: pictures.save_card(self.root, m['title'], m['section'], card)
                new = True
            except Exception as x:
                if slug in self.st['stories'] and self.st['stories'][slug]['state'] in ('page', 'queued'): self.st['stories'][slug]['state'] = 'photo failed'; self.alert(f'{slug}: the photo could not be loaded'); self.save(f'{slug}: photo failed')
        if new: pages.build(self.root, self.io.now().strftime('%Y-%m-%d')); self.save('Publish pictures')

    def check_pages(self):
        for slug, r in self.st['stories'].items():
            if r['state'] != 'page': continue
            m = parse(open(f'{self.root}/_stories/{slug}.md', encoding='utf-8').read())
            if self.io.page_ok(slug, m['title']): r['state'] = 'queued'; self.save(f'{slug} is online')
            else:
                r['tries'] += 1
                if r['tries'] >= self.cfg['page_tries']: r['state'] = 'page failed'; self.alert(f'{slug}: the page does not open. It will not be posted.')
                self.save(f'{slug}: page not ready')

    def post_next(self):
        q = sorted((r['since'], s) for s, r in self.st['stories'].items() if r['state'] == 'queued')
        if not q: return
        now = self.io.now(); done = sum(r['state'] == 'posted' for r in self.st['stories'].values())
        gap = self.cfg['first_gap'] if done < self.cfg['first_count'] else self.cfg['gap']
        if not self.cfg['open_hour'] <= now.hour < self.cfg['close_hour']: return
        if self.st['last_post'] and now - D.datetime.fromisoformat(self.st['last_post']) < D.timedelta(minutes=gap): return
        slug = q[0][1]; r = self.st['stories'][slug]; m = parse(open(f'{self.root}/_stories/{slug}.md', encoding='utf-8').read())
        img = f'{self.root}/img/{slug}.jpg'; img = img if os.path.exists(img) else f'{self.root}/img/{slug}-card.jpg'
        r['state'] = 'sending'; self.st['last_post'] = now.isoformat(timespec='minutes'); self.save(f'{slug}: sending')
        try: r['message'] = self.io.send(img, telegram(slug, m)); r['state'] = 'posted'
        except Refused as x: r['state'] = 'refused'; self.alert(f'{slug}: Telegram refused the post ({x})')
        except Exception as x: r['state'] = 'uncertain'; self.alert(f'{slug}: no clear answer from Telegram ({type(x).__name__}). Look at the channel. It will not be posted again.')
        self.save(f'{slug}: {r["state"]}')
