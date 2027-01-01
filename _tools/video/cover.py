"""The cover of the evening video, the same look every night (Alimbek, 1 Jan 2027): the photo of the main story, the date, the name of the programme and the logo.
tall: 1080 x 1920 for Telegram. wide: 1280 x 720 for YouTube. Without a good photo: the blue of ÁLEM 24."""
import os
import numpy as np
from PIL import Image
import cyr, fast, film
from film import H, ROOT, W, draw, e, size
def story(S, slug):
    ok = [m for m in S if fast.photo(m) and film.mood(m) != 'serious']; return next((m for m in ok if m['slug'] == slug), ok[0] if ok else None)
def logo(px): return Image.open(ROOT + '/icon-512.png').convert('RGBA').resize((px, px), Image.LANCZOS)
def badge(im, px, x, y):
    from PIL import ImageDraw
    k = Image.new('L', (px * 4, px * 4)); ImageDraw.Draw(k).ellipse((0, 0, px * 4 - 1, px * 4 - 1), fill=255); k = k.resize((px, px), Image.LANCZOS); im.paste((255, 255, 255), (x, y), k); q = logo(px - 14); im.paste(q, (x + 7, y + 7), q)
def shade(im, stops):
    """Blue over the picture. stops: [(place, strength)] from above to below (tall) or from left to right (wide)."""
    w, h = im.size; n = h if h > w else w; a = np.interp(np.arange(n) / n, [s[0] for s in stops], [s[1] for s in stops]); a = a[:, None] if h > w else a[None, :]; A = np.broadcast_to(a, (h, w))[..., None]
    return Image.fromarray((np.asarray(im).astype(float) * (1 - A) + np.array(film.BG) * A).astype('u1'))
def make(S, slug, name, day, many, w):
    m = story(S, slug); kr = lambda x: cyr.cyr(x, cyr.names(m), m.get('cyr')); title = kr(m['title']) if m else ''; out = []; num, mon = day.split('-', 1); blue = Image.new('RGB', (W, H), film.BG); count = f'{many} ' + cyr.cyr('jańalıq')
    credit = lambda y, r, z: f'<div style="position:absolute;right:{r}px;top:{y}px;font-size:{z}px;font-weight:500;color:#ffffffb0">Фото: {e(m["image_author"])}, {e(m["image_license"])}</div>' if m else ''; t = lambda x, y, z, c, s, more='': f'<div style="position:absolute;left:{x}px;top:{y}px;font-size:{z}px;font-weight:800;line-height:1.02;letter-spacing:-.03em;color:{c};white-space:nowrap;{more}">{s}</div>'
    both = lambda x, y, z, q, gap: t(x, y, z, '#ffb27a', f'{num}<span style="font-size:{q}px;color:#fff;margin-left:{gap}px;letter-spacing:-.02em">{e(mon)}</span>')
    tall = shade(fast.crop(m, W, H), [(0, .55), (.16, .1), (.42, .12), (.6, .9), (.72, 1), (1, 1)]) if m else blue.copy()
    draw(t(206, 92, 62, '#fff', 'ÁLEM 24') + credit(40, 48, 22) + both(58, 1010, 300, 104, 26) + t(64, 1318, 130, '#fff', e(name)) + f'<h1 style="position:absolute;left:64px;right:90px;top:1492px;font-size:{size(title, (62, 60), (999, 52))}px;font-weight:600;line-height:1.18;letter-spacing:-.01em;color:#dbe7fb">{e(title)}</h1>' + f'<div style="position:absolute;left:64px;top:1760px;background:#ff9a4d;color:#07193b;font-size:40px;font-weight:800;padding:10px 24px;border-radius:12px">{count}</div>', f'{w}/ct.png')
    k = Image.open(f'{w}/ct.png'); tall.paste(k, (0, 0), k); badge(tall, 124, 56, 62); f = f'{w}/cover.jpg'; tall.save(f, quality=92); out.append(f)
    wide = Image.new('RGB', (1280, 720), film.BG)
    if m: wide.paste(fast.crop(m, 860, 720), (420, 0)); wide = shade(wide, [(0, 1), (.34, 1), (.62, .25), (1, .05)])
    draw(t(176, 50, 50, '#fff', 'ÁLEM 24') + (f'<div style="position:absolute;left:0;top:682px;width:1066px;text-align:right;font-size:20px;font-weight:500;color:#ffffffc0">Фото: {e(m["image_author"])}, {e(m["image_license"])}</div>' if m else '') + both(46, 196, 250, 88, 22) + t(50, 462, 112, '#fff', e(name)) + f'<div style="position:absolute;left:52px;top:606px;background:#ff9a4d;color:#07193b;font-size:38px;font-weight:800;padding:8px 20px;border-radius:10px">{count}</div>', f'{w}/cw.png')
    k = Image.open(f'{w}/cw.png').crop((0, 0, 1080, 720)); wide.paste(k, (0, 0), k); badge(wide, 108, 48, 24); f = f'{w}/cover-wide.jpg'; wide.save(f, quality=90); out.append(f); return out
