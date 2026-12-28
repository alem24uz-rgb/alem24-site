"""Checks a photo, and draws the blue ÁLEM 24 picture for a story without a photo."""
import io, html, os, subprocess, tempfile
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
