from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import pymupdf as fitz,io,json
from playwright.sync_api import sync_playwright,expect
root=Path(__file__).resolve().parents[1];out=root/'tests/pdf-to-images';fix=out/'fixtures'
# Tight checks of meaningful form text and CJK/embedded-font regions.
regions={'forms':[(20,55,250,90)],'fonts':[(15,15,280,60),(15,65,280,115)]}
for port in [8000,8001]:
 for name,rects in regions.items():
  im=Image.open(out/f'{port}-{name}.png').convert('RGB');d=fitz.open(fix/f'{name}.pdf');p=d[0];pix=p.get_pixmap(matrix=fitz.Matrix(150/72,150/72));ref=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
  for box in rects:
   r=tuple(round(v*150/72) for v in box);a=im.crop(r);b=ref.crop(r);diff=ImageStat.Stat(ImageChops.difference(a,b)).mean;assert max(diff)<12,(name,diff)
   dark=lambda im:sum(im.convert('L').histogram()[:100])
   assert dark(a)>.75*dark(b),(name,dark(a),dark(b))
  d.close()
# Exactly 1000 pages is loadable; 1001 rejection was checked in the main suite.
d=fitz.open()
for _ in range(1000):d.new_page(width=100,height=100)
d.save(fix/'page-limit.pdf');d.close()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'))
 page=b.new_page();page.goto('http://127.0.0.1:8001/tools/pdf-to-images/');page.locator('#pti-file').set_input_files(str(fix/'page-limit.pdf'));expect(page.locator('#pti-grid article')).to_have_count(1000,timeout=60000);expect(page.locator('#pti-file-info')).to_contain_text('1000 pages');page.locator('#pti-reset').click();b.close()
print('Form field / embedded and CJK text regions verified; exact 1000-page input accepted.')
