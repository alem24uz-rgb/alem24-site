"""Checks a photo, and draws the blue ÁLEM 24 picture for a story without a photo."""
import io, html, os, re, subprocess, tempfile
from PIL import Image, ImageOps
def save_photo(data, path):
    try: im = Image.open(io.BytesIO(data)); im.load()
    except Exception: raise ValueError('the photo file is broken')
    im = ImageOps.exif_transpose(im).convert('RGB')
    if im.width < 800 or im.height < 500: raise ValueError(f'the photo is too small ({im.width}x{im.height})')
    im.thumbnail((1600, 1600)); im.save(path, 'JPEG', quality=84)
def save_card(root, title, section, path):
    page = f'''<!DOCTYPE html><meta charset=utf-8><style>{open(root + "/fonts.css").read().replace("url(/fonts/", "url(file://" + os.path.abspath(root) + "/fonts/")}*{{margin:0;box-sizing:border-box}}body{{width:1200px;height:800px;background:#0b2f66;color:#fff;font-family:"Libre Franklin";padding:76px 80px;position:relative;overflow:hidden}}
p{{font-size:42px;font-weight:700;color:#ffb27a}}h1{{font-size:{92 if len(title) < 52 else 76}px;line-height:1.1;font-weight:800;letter-spacing:-.025em;margin-top:26px;text-wrap:balance}}b{{position:absolute;left:80px;bottom:64px;font-size:62px;font-weight:800;letter-spacing:-.045em}}</style><p>{html.escape(section)}</p><h1>{html.escape(title)}</h1><b>ÁLEM 24</b>'''
    with tempfile.TemporaryDirectory() as d:
        open(d + '/c.html', 'w').write(page)
        subprocess.run([os.environ.get('CHROME', 'google-chrome'), '--headless=new', '--no-sandbox', '--allow-file-access-from-files', '--hide-scrollbars', '--window-size=1200,1000', '--virtual-time-budget=3000', f'--screenshot={d}/c.png', f'file://{d}/c.html'], check=True, capture_output=True, timeout=90)
        Image.open(d + '/c.png').convert('RGB').crop((0, 0, 1200, 800)).save(path, 'JPEG', quality=88)
def save_tall(root, title, section, path, photo=None, pos='50%', credit=''):
    """The picture for Instagram, 1080 x 1350: the photo with its author, and the headline under it. Without a photo the headline fills the blue picture."""
    head = re.sub(r'([^\s-]+-[^\s-]+)', r'<span style="white-space:nowrap">\1</span>', html.escape(title)); n = len(title); size = (86 if n < 45 else 74 if n < 65 else 66) if photo else (118 if n < 45 else 100 if n < 65 else 88)
    top = f'<div class="f"><img src="file://{os.path.abspath(photo)}" style="object-position:{html.escape(pos)}"><i>{html.escape(credit)}</i></div>' if photo else ''
    page = f'''<!DOCTYPE html><meta charset=utf-8><style>{open(root + "/fonts.css").read().replace("url(/fonts/", "url(file://" + os.path.abspath(root) + "/fonts/")}*{{margin:0;box-sizing:border-box}}body{{width:1080px;height:1350px;background:#0b2f66;color:#fff;font-family:"Libre Franklin";position:relative;overflow:hidden}}
.f{{height:760px;position:relative}}img{{width:1080px;height:760px;object-fit:cover;display:block;background:#fff}}i{{position:absolute;right:0;bottom:0;background:#0b2f66;font-style:normal;font-size:22px;font-weight:400;padding:8px 18px;max-width:1080px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.t{{padding:{44 if photo else 110}px 64px 0}}p{{font-size:{36 if photo else 46}px;font-weight:700;color:#ffb27a}}h1{{font-size:{size}px;line-height:1.08;font-weight:800;letter-spacing:-.025em;margin-top:16px;text-wrap:balance}}
.b{{position:absolute;left:64px;right:64px;bottom:44px;display:flex;justify-content:space-between;align-items:baseline}}b{{font-size:52px;font-weight:800;letter-spacing:-.045em}}s{{text-decoration:none;font-size:32px;font-weight:400}}</style>{top}<div class="t"><p>{html.escape(section)}</p><h1>{head}</h1></div><div class="b"><b>ÁLEM 24</b><s>alem24.uz</s></div>'''
    with tempfile.TemporaryDirectory() as d:
        open(d + '/c.html', 'w').write(page)
        subprocess.run([os.environ.get('CHROME', 'google-chrome'), '--headless=new', '--no-sandbox', '--allow-file-access-from-files', '--hide-scrollbars', '--window-size=1080,1550', '--virtual-time-budget=3000', f'--screenshot={d}/c.png', f'file://{d}/c.html'], check=True, capture_output=True, timeout=90)
        Image.open(d + '/c.png').convert('RGB').crop((0, 0, 1080, 1350)).save(path, 'JPEG', quality=88)
