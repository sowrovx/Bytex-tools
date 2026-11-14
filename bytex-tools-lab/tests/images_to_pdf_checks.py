"""QA only: Playwright, Pillow and PyMuPDF. Serve the two roots on ports 8000/8001."""
from pathlib import Path
from PIL import Image,ImageOps,ImageChops,ImageStat
import pymupdf as fitz
from playwright.sync_api import sync_playwright,expect
import json,hashlib,io,shutil,subprocess,sys,re
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'tests/images-to-pdf';FIX=OUT/'fixtures'
subprocess.run([sys.executable,str(ROOT/'tests/images_to_pdf_fixtures.py')],check=True)
shutil.copytree(FIX,ROOT.parent/'bytex-tools-lab/tests/images-to-pdf/fixtures',dirs_exist_ok=True)
MM=72/25.4

def expected_layout(name,size,orientation,margin):
 with Image.open(FIX/name) as raw:im=ImageOps.exif_transpose(raw);w,h=im.size
 m=margin*MM
 if size=='image':
  s=min(1,(2880-2*m)/(max(w,h)*.75));pw=w*.75*s+2*m;ph=h*.75*s+2*m
 else:
  pw,ph=(210*MM,297*MM) if size=='a4' else (612,792)
  if orientation=='auto':orientation='landscape' if min((ph-2*m)/w,(pw-2*m)/h)>min((pw-2*m)/w,(ph-2*m)/h)+1e-10 else 'portrait'
  if orientation=='landscape':pw,ph=ph,pw
 fit=min((pw-2*m)/w,(ph-2*m)/h);dw,dh=w*fit,h*fit
 return pw,ph,(pw-dw)/2,(ph-dh)/2,dw,dh

def verify_layout(path,names,page_size='image',orientation='auto',margin=0,background='#ffffff',exact_image=False):
 with fitz.open(path) as doc:
  assert len(doc)==len(names)
  assert not doc.metadata.get('author') and not doc.metadata.get('title')
  assert doc.embfile_count()==0
  for i,name in enumerate(names):
   page=doc[i];pw,ph,x,y,dw,dh=expected_layout(name,page_size,orientation,margin)
   media=[float(v) for v in re.findall(r"[-+]?(?:[0-9]*\.)?[0-9]+",doc.xref_get_key(page.xref,"MediaBox")[1])]
   assert abs(media[2]-pw)<.02 and abs(media[3]-ph)<.02,(name,media,pw,ph)
   images=page.get_image_info(xrefs=True);assert len(images)==1,(name,images)
   bbox=images[0]['bbox'];wanted=(x,ph-y-dh,x+dw,ph-y)
   if min(pw,ph)>=1:assert max(abs(a-b) for a,b in zip(bbox,wanted))<.03,(name,bbox,wanted)
   assert not page.get_text() # No headers/page numbers/watermarks added.
   source=Image.open(FIX/name);oriented=ImageOps.exif_transpose(source).convert('RGBA')
   if page_size=='image' and margin==0 and 1<=min(pw,ph) and max(oriented.size)*.75<=2880:
    pix=page.get_pixmap(matrix=fitz.Matrix(96/72,96/72));actual=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
    base=Image.new('RGBA',oriented.size,background);expected=Image.alpha_composite(base,oriented).convert('RGB')
    assert actual.size==expected.size,(name,actual.size,expected.size)
    diff=ImageStat.Stat(ImageChops.difference(expected,actual)).mean
    assert max(diff)<2.5,(name,diff)
    if exact_image and name.startswith('exif-'):assert max(diff)==0,(name,diff)
   if name.endswith('.jpg') and name not in ['cmyk.jpg','profiled.jpg']:
    assert doc.xref_stream_raw(images[0]['xref'])==(FIX/name).read_bytes(),f'JPEG re-encoded: {name}'
   if max(oriented.size)*.75>2880:
    assert max(page.rect.width,page.rect.height)<=2880.01
    assert images[0]['width']==source.width and images[0]['height']==source.height

reports=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'))
 for port in [8000,8001]:
  context=browser.new_context(viewport={'width':1440,'height':1100},accept_downloads=True);page=context.new_page();errors=[];missing=[];remote=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
  page.on('response',lambda r:missing.append(r.url) if r.status>=400 else None)
  page.on('request',lambda r:remote.append(r.url) if not r.url.startswith(('http://127.0.0.1:','blob:','data:')) else None)
  page.goto(f'http://127.0.0.1:{port}/tools/images-to-pdf/')
  def add(names):
   page.locator('#itp-file').set_input_files([str(FIX/n) for n in names]);expect(page.locator('#itp-drop')).to_be_enabled(timeout=60000)
  def reset():page.locator('#itp-reset').click();expect(page.locator('#itp-result')).to_be_hidden()
  def setting(id,value):page.locator('#itp-'+id).select_option(value)
  def color(value):page.locator('#itp-background').evaluate('(e,v)=>{e.value=v;e.dispatchEvent(new Event("input",{bubbles:true}))}',value)
  def generate(label,name=None):
   if name is not None:page.locator('#itp-output-name').fill(name)
   page.locator('#itp-generate').click();expect(page.locator('#itp-result')).to_be_visible(timeout=60000)
   with page.expect_download() as event:page.locator('#itp-download').click()
   path=OUT/f'{port}-{label}.pdf';event.value.save_as(path)
   assert str(path.stat().st_size) in page.locator('#itp-output-info').inner_text().replace(',','')
   return path,event.value.suggested_filename
  expect(page.locator('#itp-generate')).to_be_disabled()
  add(['landscape.jpg']);expect(page.locator('#itp-generate')).to_be_enabled()
  path,name=generate('single');assert name=='bytex-images.pdf';verify_layout(path,['landscape.jpg'],'a4','auto',10)
  add(['portrait.png','square.webp']);expect(page.locator('#itp-result')).to_be_hidden()
  assert page.locator('.itp-detail strong').all_text_contents()==['landscape.jpg','portrait.png','square.webp']
  # Keyboard and native dragging change PDF page order.
  page.get_by_role('button',name='Move Up: square.webp',exact=True).focus();page.keyboard.press('Enter');page.keyboard.press('Enter')
  assert page.locator('.itp-detail strong').all_text_contents()==['square.webp','landscape.jpg','portrait.png']
  page.set_viewport_size({'width':1440,'height':2000})
  page.locator('#itp-images').scroll_into_view_if_needed()
  page.locator('.itp-row').nth(2).drag_to(page.locator('.itp-row').nth(0),source_position={'x':20,'y':35},target_position={'x':20,'y':35})
  assert page.locator('.itp-detail strong').all_text_contents()==['portrait.png','square.webp','landscape.jpg']
  page.set_viewport_size({'width':1440,'height':1100})
  names=['portrait.png','square.webp','landscape.jpg']
  configurations=[('a4','auto','10'),('a4','portrait','0'),('a4','landscape','20'),('letter','auto','10'),('letter','portrait','20'),('letter','landscape','0'),('image','auto','0')]
  for size,orientation,margin in configurations:
   setting('size',size)
   if size!='image':setting('orientation',orientation)
   setting('margin',margin)
   path,_=generate(f'{size}-{orientation}-{margin}');verify_layout(path,names,size,orientation,float(margin))
  expect(page.locator('#itp-orientation')).to_be_disabled()
  setting('size','a4');setting('orientation','auto');setting('margin','custom');page.locator('#itp-custom-margin').fill('7.5')
  path,_=generate('custom-margin');verify_layout(path,names,'a4','auto',7.5)
  for margin,message in [('-1','0 to 500'),('','0 to 500'),('abc','0 to 500')]:
   if margin!='abc':page.locator('#itp-custom-margin').fill(margin)
   else:continue # number inputs reject nonnumeric text natively; empty case verifies invalid state.
   expect(page.locator('#itp-generate')).to_be_disabled();expect(page.locator('#itp-layout-error')).to_contain_text(message)
  page.locator('#itp-custom-margin').fill('105');expect(page.locator('#itp-layout-error')).to_contain_text('no usable image area');expect(page.locator('#itp-generate')).to_be_disabled()
  page.locator('#itp-custom-margin').fill('7.5');path,_=generate('restored-custom-margin')
  # Preview layout dimensions/placement match the same independently checked PDF geometry.
  page.get_by_role('button',name='Inspect page: portrait.png',exact=True).click();expect(page.locator('#itp-preview-info')).to_contain_text('210.0 × 297.0')
  preview=page.locator('#itp-preview').evaluate('c=>({w:c.width,h:c.height,url:c.toDataURL()})')
  assert preview['w']*preview['h']<=600*640
  with fitz.open(path) as doc:
   pix=doc[0].get_pixmap(matrix=fitz.Matrix(640/doc[0].rect.height,640/doc[0].rect.height));actual=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
   import base64
   shown=Image.open(io.BytesIO(base64.b64decode(preview['url'].split(',')[1]))).convert('RGB')
   actual=actual.resize(shown.size)
   # Margin guide and independent image interpolation may differ; average error stays small.
   assert max(ImageStat.Stat(ImageChops.difference(actual,shown)).mean)<5
  # Navigation does not invalidate a correct export; settings/order do.
  page.locator('#itp-next').click();expect(page.locator('#itp-page-label')).to_contain_text('Page 2 of 3');expect(page.locator('#itp-result')).to_be_visible()
  page.get_by_role('button',name='Move Down: portrait.png',exact=True).click();expect(page.locator('#itp-result')).to_be_hidden();assert page.locator('#itp-download').get_attribute('href') is None
  add(['square.webp']);expect(page.locator('#itp-generate')).to_be_disabled();page.get_by_role('button',name='Keep duplicate: square.webp',exact=True).click();expect(page.locator('#itp-generate')).to_be_enabled()
  page.get_by_role('button',name='Remove: square.webp',exact=True).last.click()
  # EXIF, transparency and full-resolution image preservation.
  reset();names=[f'exif-{n}.jpg' for n in range(1,9)]+['exif.png','exif.webp','transparent.png','transparent.webp','tiny.png','dpi-300.jpg']
  add(names);setting('size','image');setting('margin','0')
  path,_=generate('orientations-transparency');verify_layout(path,names,exact_image=True)
  reset();add(['transparent.png','transparent.webp']);setting('size','image');setting('margin','0');color('#12ab34')
  path,_=generate('transparent-background');verify_layout(path,['transparent.png','transparent.webp'],background='#12ab34')
  # Normalizations are explicit and preserve dimensions; repeated generation uses cached conversions.
  reset();add(['cmyk.jpg','profiled.jpg','profiled.png','square.webp']);setting('size','image');setting('margin','0')
  expect(page.locator('#itp-images')).to_contain_text('converted once')
  path,_=generate('color-conversions');verify_layout(path,['cmyk.jpg','profiled.jpg','profiled.png','square.webp'])
  path,_=generate('color-conversions-repeat');verify_layout(path,['cmyk.jpg','profiled.jpg','profiled.png','square.webp'])
  reset();add(['wide.png']);setting('size','image');setting('margin','10')
  expect(page.locator('#itp-preview-info')).to_contain_text('40-inch');path,_=generate('maximum-page');verify_layout(path,['wide.png'],'image','auto',10)
  expect(page.locator('#itp-output-notices')).to_contain_text('Image pixels are unchanged')
  reset();add(['large.png']);path,_=generate('large-input');verify_layout(path,['large.png'],'a4','auto',10)
  # Mixture of valid and invalid content: individual failures leave a valid image usable.
  reset();add(['tiny.png','invalid.jpg','corrupt.png','unsupported.bmp','unsupported.gif','animated.png','animated.webp','over-edge.png','over-pixels.png'])
  expect(page.locator('.itp-row.valid')).to_have_count(1);expect(page.locator('.itp-row.error')).to_have_count(8)
  expect(page.locator('#itp-images')).to_contain_text('Animated or multi-picture');expect(page.locator('#itp-images')).to_contain_text('24 megapixels')
  path,_=generate('validation-recovery');verify_layout(path,['tiny.png'],'a4','auto',10)
  reset();add(['misleading.dat']);expect(page.locator('.itp-row.valid')).to_have_count(1)
  # Output filename handling and settings-reset semantics.
  for raw,wanted in [('../report.pdf.pdf','-report.pdf'),('','bytex-images.pdf'),('CON','bytex-images.pdf')]:
   path,name=generate('filename-'+wanted.replace('.pdf',''),raw);assert name==wanted,(raw,name)
  setting('size','letter');setting('margin','20');color('#123456');page.locator('#itp-clear').click();expect(page.locator('#itp-size')).to_have_value('letter');expect(page.locator('#itp-margin')).to_have_value('20')
  reset();expect(page.locator('#itp-size')).to_have_value('a4');expect(page.locator('#itp-orientation')).to_have_value('auto');expect(page.locator('#itp-margin')).to_have_value('10');expect(page.locator('#itp-background')).to_have_value('#ffffff');expect(page.locator('#itp-output-name')).to_have_value('bytex-images.pdf')
  add(['landscape.jpg','portrait.png','square.webp'])
  for width in [320,390,1440]:
   page.set_viewport_size({'width':width,'height':1000})
   for theme in ['light','dark']:
    page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(500)
    if port==8000:
     if page.locator('body').get_attribute('data-theme')!=theme:page.locator('#theme').click()
    else:
     if page.locator('body').evaluate("e=>e.classList.contains('light')")!=(theme=='light'):page.locator('.theme-icon').click()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(port,width,theme)
    assert page.locator('.itp-actions button:not(:disabled)').first.evaluate('e=>e.getBoundingClientRect().height')>=44
    page.screenshot(path=str(OUT/f'{port}-{width}-{theme}.png'),full_page=True)
  # Block external traffic but keep local assets available, then verify generation.
  context.route('**/*',lambda route:route.continue_() if route.request.url.startswith('http://127.0.0.1:') else route.abort())
  path,_=generate('local-only');verify_layout(path,['landscape.jpg','portrait.png','square.webp'],'a4','auto',10)
  context.unroute('**/*')
  page.set_viewport_size({'width':1440,'height':1100})
  page.get_by_role('link',name='← All tools',exact=True).click();expect(page.locator('.tool-card')).to_have_count(4)
  page.locator('.tool-card[href="images-to-pdf/"]').click();page.get_by_role('link',name='PDF Merger ↗',exact=True).click();expect(page).to_have_url(f'http://127.0.0.1:{port}/tools/pdf-merger/')
  if port==8001:
   page.goto(f'http://127.0.0.1:{port}/tools/images-to-pdf/');page.locator('#menu-top-menu a',has_text='About').first.click();expect(page).to_have_url(f'http://127.0.0.1:{port}/index.html#about')
   page.goto(f'http://127.0.0.1:{port}/tools/images-to-pdf/');page.set_viewport_size({'width':390,'height':900});page.locator('.navbar-menu-btn').click();page.locator('#menu-top-menu-1 a[aria-label="Tools"]').click();expect(page.locator('.tool-card')).to_have_count(4)
  assert not errors,errors;assert not missing,missing;assert not remote,remote
  reports.append({'port':port,'uploads_order_duplicates_and_validation':'passed','all_EXIF_orientations_and_mirrors':'passed','original_JPEG_bytes':'preserved and verified','transparency_and_color_conversions':'passed','all_page_sizes_orientations_margins_and_bounds':'passed','preview_export_agreement':'passed','mobile_theme_keyboard_navigation':'passed','local_only_processing':'passed','console_errors':errors,'missing_assets':missing,'remote_requests':remote})
  context.close()
 browser.close()
(OUT/'RESULTS.json').write_text(json.dumps(reports,indent=2));print(json.dumps(reports))
