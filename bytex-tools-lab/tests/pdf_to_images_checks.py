"""QA only: Playwright, Pillow, PyMuPDF. Serve standalone/integration on 8000/8001."""
from pathlib import Path
import io,json,zipfile,math,shutil
import pymupdf as fitz
from PIL import Image,ImageStat,ImageChops
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'tests/pdf-to-images';FIX=OUT/'fixtures';reports=[]
def verify(path,source,numbers,dpi,fmt='png',alpha=False):
 if path.suffix=='.zip':
  with zipfile.ZipFile(path) as z:
   assert len(z.namelist())==len(numbers)
   assert all(f'-page-{n:03}.{fmt}' in name for n,name in zip(numbers,z.namelist()))
   data=[z.read(name) for name in z.namelist()]
 else:data=[path.read_bytes()]
 with fitz.open(FIX/source) as doc:
  for raw,n in zip(data,numbers):
   image=Image.open(io.BytesIO(raw));image.load();assert image.format==('JPEG' if fmt=='jpg' else 'PNG')
   page=doc[n-1];expected=(math.ceil(page.rect.width*dpi/72-1e-7),math.ceil(page.rect.height*dpi/72-1e-7));assert image.size==expected,(source,n,image.size,expected)
   # Independent renderer compares full visible text/vector/image layout, not download success alone.
   pix=page.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),alpha=False)
   ref=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
   actual=image.convert('RGBA');bg=Image.new('RGBA',image.size,'white');bg.alpha_composite(actual);actual=bg.convert('RGB')
   assert actual.size==ref.size,(actual.size,ref.size)
   diff=ImageStat.Stat(ImageChops.difference(actual,ref)).mean
   assert max(diff)<9,(source,n,diff)
   if source=='transparent.pdf':
    assert image.getpixel((image.width-3,image.height-3))==((0,0,0,0) if alpha else ((255,255,255) if image.mode=='RGB' else (255,255,255,255)))
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'))
 for port in [8000,8001]:
  context=browser.new_context(viewport={'width':1440,'height':1100},accept_downloads=True);page=context.new_page();errors=[];missing=[];remote=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
  page.on('response',lambda r:missing.append(r.url) if r.status>=400 else None)
  page.on('request',lambda r:remote.append(r.url) if not r.url.startswith(('http://127.0.0.1:','blob:','data:')) else None)
  def goto():page.goto(f'http://127.0.0.1:{port}/tools/pdf-to-images/')
  def load(name,count):
   print('LOAD',port,name,flush=True)
   page.locator('#pti-file').set_input_files(str(FIX/name));expect(page.locator('#pti-grid article')).to_have_count(count,timeout=60000);expect(page.locator('#pti-file-info')).to_contain_text(f'{count} pages')
  def select(expr):page.locator('#pti-range').fill(expr);page.locator('#pti-apply').click()
  def setting(key,value):page.locator('#pti-'+key).select_option(value)
  def export(label):
   page.locator('#pti-convert').click();expect(page.locator('#pti-result')).to_be_visible(timeout=60000)
   with page.expect_download() as d:page.locator('#pti-download').click()
   name=d.value.suggested_filename;path=OUT/f'{port}-{label}{Path(name).suffix}';d.value.save_as(path)
   assert str(path.stat().st_size) in page.locator('#pti-output-info').inner_text().replace(',','');return path,name
  goto();expect(page.locator('#pti-convert')).to_be_disabled();load('mixed.pdf',6);expect(page.locator('#pti-convert')).to_be_disabled();expect(page.locator('#pti-range')).to_have_value('')
  # A thumbnail label toggles its checkbox exactly once; keyboard changes sync ranges.
  page.locator('[data-page="1"] .pti-thumb').click();expect(page.locator('#pti-range')).to_have_value('1')
  page.locator('[data-page="1"] .pti-thumb').click();expect(page.locator('#pti-range')).to_have_value('')
  page.get_by_role('checkbox',name='Select page 2',exact=True).focus();page.keyboard.press('Space');expect(page.locator('#pti-range')).to_have_value('2')
  select(' 6, 1–3, 2, 5-6 ');expect(page.locator('#pti-range')).to_have_value('1-3, 5-6')
  for bad in ['','0','-1','1.5','3-1','7','1,,2','1-','one','1 2']:
   select(bad);expect(page.locator('#pti-range-error')).not_to_be_empty();assert page.locator('.pti-card.selected').count()==5
  select('1, 4, 6');path,name=export('nonconsecutive');assert name=='mixed-images.zip';verify(path,'mixed.pdf',[1,4,6],150)
  # Output invalidation, one page and every DPI preset, direct rendering.
  select('5');expect(page.locator('#pti-result')).to_be_hidden()
  for dpi in ['72','150','300']:
   setting('dpi',dpi);path,name=export('crop-'+dpi);assert name=='mixed-page-005.png';verify(path,'mixed.pdf',[5],int(dpi))
  setting('dpi','custom');page.locator('#pti-custom-dpi').fill('123');path,_=export('custom');verify(path,'mixed.pdf',[5],123)
  for bad in ['','0','35','601','100.5']:
   page.locator('#pti-custom-dpi').fill(bad);expect(page.locator('#pti-convert')).to_be_disabled();expect(page.locator('#pti-settings-error')).not_to_be_empty()
  setting('dpi','72');page.locator('#pti-all').click();path,_=export('all');verify(path,'mixed.pdf',[1,2,3,4,5,6],72)
  page.locator('#pti-none').click();expect(page.locator('#pti-range')).to_have_value('');expect(page.locator('#pti-convert')).to_be_disabled()
  # Native dialog Escape restores focus and leaves selection alone.
  trigger=page.get_by_role('button',name='Enlarge preview of page 4',exact=True);trigger.click();expect(page.locator('#pti-dialog')).to_be_visible();expect(page.locator('#pti-large-status')).to_contain_text('Scaled preview',timeout=30000)
  page.keyboard.press('Escape');expect(page.locator('#pti-dialog')).not_to_be_visible();expect(trigger).to_be_focused();assert page.locator('.pti-card.selected').count()==0
  load('transparent.pdf',1);page.locator('#pti-all').click();setting('dpi','150');path,_=export('white');verify(path,'transparent.pdf',[1],150)
  page.locator('#pti-transparent').check();expect(page.locator('#pti-result')).to_be_hidden();path,_=export('transparent');verify(path,'transparent.pdf',[1],150,alpha=True)
  setting('format','jpg');expect(page.locator('#pti-quality-wrap')).to_be_visible();expect(page.locator('#pti-transparent')).to_be_disabled();path,_=export('jpg90');verify(path,'transparent.pdf',[1],150,'jpg')
  first=path.read_bytes();page.locator('#pti-quality').fill('30');expect(page.locator('#pti-result')).to_be_hidden();path,_=export('jpg30');verify(path,'transparent.pdf',[1],150,'jpg');assert first!=path.read_bytes()
  setting('format','png');expect(page.locator('#pti-quality-wrap')).to_be_hidden();page.locator('#pti-transparent').uncheck()
  for name in ['forms.pdf','fonts.pdf']:
   load(name,1);select('1');path,_=export(name[:-4]);verify(path,name,[1],150)
  load('misleading.dat',6);select('1');path,_=export('misleading');verify(path,'mixed.pdf',[1],150)
  for raw,wanted in [('../report.pdf.png','-report-page-001.png'),('','bytex-page-001.png'),('CON','bytex-page-001.png')]:
   page.locator('#pti-base').fill(raw);path,name=export('filename-'+wanted);assert name==wanted,(name,wanted)
  # Invalid document cases must not offer a download.
  for name,text in [('encrypted.pdf','protected'),('encrypted-empty.pdf','Encrypted'),('corrupt.pdf','Invalid PDF'),('unsupported.pdf','not a PDF'),('over-pages.pdf','1,000'),('xfa.pdf','XFA'),('missing-appearance.pdf','saved appearance'),('media.pdf','Screen')]:
   page.locator('#pti-file').set_input_files(str(FIX/name));expect(page.locator('#pti-status')).to_contain_text(text,timeout=60000);expect(page.locator('#pti-convert')).to_be_disabled();expect(page.locator('#pti-result')).to_be_hidden()
  load('large.pdf',60);setting('dpi','72');page.locator('#pti-all').click();path,_=export('large60');verify(path,'large.pdf',list(range(1,61)),72)
  # Repeated conversions, convert-again and full reset.
  page.locator('#pti-convert-again').click();expect(page.locator('#pti-result')).to_be_hidden();expect(page.locator('#pti-selected')).to_contain_text('60 of 60')
  select('2, 60');path,_=export('repeat');verify(path,'large.pdf',[2,60],72)
  page.locator('#pti-start-over').click();expect(page.locator('#pti-format')).to_have_value('png');expect(page.locator('#pti-dpi')).to_have_value('150');expect(page.locator('#pti-transparent')).not_to_be_checked();expect(page.locator('#pti-grid article')).to_have_count(0)
  load('mixed.pdf',6)
  for width in [320,390,1440]:
   page.set_viewport_size({'width':width,'height':1000})
   for theme in ['light','dark']:
    if port==8000:
     if page.locator('body').get_attribute('data-theme')!=theme:page.locator('#theme').click()
    else:
     if page.locator('body').evaluate("e=>e.classList.contains('light')")!=(theme=='light'):page.locator('.theme-icon').click()
    page.wait_for_timeout(500);page.evaluate('window.scrollTo(0,0)');assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(port,width,theme)
    page.screenshot(path=str(OUT/f'{port}-{width}-{theme}.png'),full_page=True)
  # No external traffic: allow only the locally bundled runtime files.
  context.route('**/*',lambda route:route.continue_() if route.request.url.startswith('http://127.0.0.1:') else route.abort())
  select('1, 6');path,_=export('local-only');verify(path,'mixed.pdf',[1,6],150);context.unroute('**/*')
  page.set_viewport_size({'width':1440,'height':1100});page.get_by_role('link',name='← All tools',exact=True).click();expect(page.locator('.tool-card')).to_have_count(5);page.locator('a.tool-card').nth(4).click();expect(page.locator('h1')).to_contain_text('Convert PDF')
  if port==8001:
   page.locator('#menu-top-menu a',has_text='About').first.click();expect(page).to_have_url(f'http://127.0.0.1:{port}/index.html#about');goto();page.set_viewport_size({'width':390,'height':900});page.locator('.navbar-menu-btn').click();page.locator('#menu-top-menu-1 a[aria-label="Tools"]').click();expect(page.locator('.tool-card')).to_have_count(5)
  assert not errors,errors;assert not missing,missing;assert not remote,remote
  reports.append({'port':port,'selection_settings_rendered_images_and_ZIP':'passed','encryption_and_unsupported_features':'rejected as expected','fonts_forms_rotation_crop_user_units_transparency':'passed','large_document_and_repeated_exports':'passed','responsive_themes_navigation_local_only':'passed','console_errors':errors,'missing_assets':missing,'external_requests':remote});context.close()
 browser.close()
(OUT/'RESULTS.json').write_text(json.dumps(reports,indent=2));print(json.dumps(reports))
