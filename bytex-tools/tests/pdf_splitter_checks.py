"""Optional QA: Playwright + PyMuPDF. Serve project roots on 8000 and 8001."""
from pathlib import Path
import base64,hashlib,io,json,zipfile,shutil
import pymupdf as fitz
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'tests/pdf-splitter';FIX=OUT/'fixtures';FIX.mkdir(parents=True,exist_ok=True)
doc=fitz.open()
for i in range(1,13):
 w,h=(792,612) if i%3==0 else (300,450) if i%4==0 else (420,595)
 p=doc.new_page(width=w,height=h);p.insert_text((28,60),f'SOURCE PAGE {i:02}',fontsize=20)
 p.draw_rect(fitz.Rect(28,90,180,150),color=(1,.09,.26),fill=(1,.09,.26))
 if i==4:p.set_rotation(90);p.set_cropbox(fitz.Rect(10,10,w-10,h-10))
 if i==5:
  pix=fitz.Pixmap(fitz.csRGB,fitz.IRect(0,0,30,20),False);pix.clear_with(0x37);p.insert_image(fitz.Rect(40,200,200,290),pixmap=pix)
doc.set_metadata({'author':'DO NOT COPY','title':'SOURCE METADATA'});doc.embfile_add('private.txt',b'do not copy attachment')
doc.set_toc([[1,'Chapter 1',1],[1,'Chapter 2',6]])
doc.save(FIX/'labeled.pdf');doc.close()
doc=fitz.open(FIX/'labeled.pdf');doc.select([0]);doc.save(FIX/'single.pdf');doc.save(FIX/'encrypted.pdf',encryption=fitz.PDF_ENCRYPT_AES_256,owner_pw='owner',user_pw='secret');doc.close()
(FIX/'invalid.pdf').write_bytes(b'not a PDF');(FIX/'corrupt.pdf').write_bytes(b'%PDF-1.7\n1 0 obj broken endobj\n%%EOF')
doc=fitz.open()
for i in range(160):p=doc.new_page(width=200,height=280);p.insert_text((20,50),f'LARGE PAGE {i+1}')
doc.save(FIX/'large.pdf');doc.close()
# Forms, links, annotations, layers are the same independently created fixtures as Merger QA.
for n in ['compat-features.pdf','compat-layer-1.pdf','compat-layer-2.pdf']:
 shutil.copy2(ROOT/'tests/pdf-merger/fixtures'/n,FIX/n)
shutil.copytree(FIX,ROOT.parent/'bytex-tools-lab/tests/pdf-splitter/fixtures',dirs_exist_ok=True)
def signature(p):return (p.get_text(),tuple(p.mediabox),tuple(p.cropbox),p.rotation,hashlib.sha256(p.get_pixmap().samples).hexdigest(),len(p.get_images()))
def verify(path,source,pages):
 with fitz.open(path) as out,fitz.open(FIX/source) as src:
  assert len(out)==len(pages)
  assert not out.metadata.get('author') and not out.metadata.get('title')
  assert out.embfile_count()==0 and out.get_toc()==[]
  for actual,n in zip(out,pages):assert signature(actual)==signature(src[n-1]),(n,signature(actual),signature(src[n-1]))
results=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'))
 for port in [8000,8001]:
  context=browser.new_context(viewport={'width':1440,'height':1000},accept_downloads=True);page=context.new_page()
  errors=[];missing=[];remote=[];failed=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
  page.on('response',lambda r:missing.append(r.url) if r.status>=400 else None)
  page.on('request',lambda r:remote.append(r.url) if not r.url.startswith(('http://127.0.0.1:','blob:','data:')) else None)
  page.on('requestfailed',lambda r:failed.append({'url':r.url,'failure':r.failure}) if r.failure!='net::ERR_ABORTED' else None)
  assert page.goto(f'http://127.0.0.1:{port}/tools/pdf-splitter/').status==200
  # Pure parser tests include atomic rejection and original-order deduplication.
  parsed=page.evaluate("""async()=>{const {parseSelection,formatSelection}=await import('./selection.js');const valid={'1':[1],'2-4':[2,3,4],'8, 1-3, 3, 5–6':[1,2,3,5,6,8],' 1 – 3 , 2, 5 ':[1,2,3,5]};for(const [s,v]of Object.entries(valid))if(JSON.stringify(parseSelection(s,12))!==JSON.stringify(v))throw Error(s);let rejected=0;for(const s of ['','0','-1','1.5','4-2','13','1,15','1,,3','1-2-3','abc','1,','1 2','1e2']){try{parseSelection(s,12)}catch{rejected++}}return{rejected,formatted:formatSelection([8,2,1,3,6,5])}}""")
  assert parsed=={'rejected':13,'formatted':'1-3, 5-6, 8'},parsed
  def upload(name):
   page.locator('#split-file').set_input_files(str(FIX/name));expect(page.locator('#split-editor')).to_be_visible(timeout=30000);expect(page.locator('#split-export')).to_be_disabled()
  def ranges(value):
   page.locator('#split-ranges').fill(value);page.locator('#split-apply').click()
  def export(label,mode='pdf',name=None):
   page.locator('#split-mode').select_option(mode)
   if name is not None:page.locator('#split-output-name').fill(name)
   page.locator('#split-export').click();expect(page.locator('#split-result')).to_be_visible(timeout=30000)
   with page.expect_download() as event:page.locator('#split-download').click()
   path=OUT/f'{port}-{label}.{mode}';event.value.save_as(path)
   assert str(path.stat().st_size) in page.locator('#split-result-info').inner_text().replace(',','')
   return path,event.value.suggested_filename
  upload('labeled.pdf');expect(page.locator('#split-selected')).to_have_text('0 of 12 pages selected')
  ranges('8, 1-3, 3, 5–6');expect(page.locator('#split-ranges')).to_have_value('1-3, 5-6, 8')
  ranges('1, 15');expect(page.locator('#split-range-error')).to_have_text('This document has 12 pages. Page 15 does not exist.')
  expect(page.locator('#split-selected')).to_have_text('6 of 12 pages selected')
  ranges('8,1-3,3,5–6')
  path,name=export('extracted',name='../lecture.pdf.pdf');assert name=='-lecture.pdf',name;verify(path,'labeled.pdf',[1,2,3,5,6,8])
  # Any selection change must revoke the output and update the normalized range.
  page.get_by_role('checkbox',name='Select page 2',exact=True).uncheck();expect(page.locator('#split-result')).to_be_hidden();assert page.locator('#split-download').get_attribute('href') is None
  expect(page.locator('#split-ranges')).to_have_value('1, 3, 5-6, 8')
  ranges('9,4,5');path,name=export('separate','zip',name='bytex\u002fsplit.zip.zip');assert name=='bytex-split.zip'
  with zipfile.ZipFile(path) as z:
   assert z.namelist()==['labeled-page-004.pdf','labeled-page-005.pdf','labeled-page-009.pdf'];assert z.testzip() is None
   for entry,n in zip(z.namelist(),[4,5,9]):
    target=OUT/f'{port}-{entry}';target.write_bytes(z.read(entry));verify(target,'labeled.pdf',[n])
  page.locator('#split-mode').select_option('pdf');expect(page.locator('#split-result')).to_be_hidden()
  page.locator('#split-none').click();expect(page.locator('#split-export')).to_be_disabled()
  page.locator('#split-all').click();expect(page.locator('#split-selected')).to_have_text('12 of 12 pages selected')
  page.locator('#split-all-zip').click();expect(page.locator('#split-mode')).to_have_value('zip')
  # Lazy preview and modal keyboard behavior.
  page.locator('#split-grid').scroll_into_view_if_needed();expect(page.locator('#split-grid canvas').first).to_be_visible(timeout=30000)
  page.get_by_role('button',name='Enlarge preview of page 1',exact=True).click();expect(page.locator('#split-large-canvas')).to_be_visible(timeout=30000)
  page.keyboard.press('Escape');expect(page.locator('#split-dialog')).not_to_be_visible()
  page.get_by_role('checkbox',name='Select page 1',exact=True).focus();page.keyboard.press('Space');expect(page.locator('#split-ranges')).to_have_value('2-12')
  # Replacement clears selection and results; one-page export works.
  upload('single.pdf');expect(page.locator('#split-selected')).to_have_text('0 of 1 pages selected');ranges('1')
  path,name=export('single');verify(path,'single.pdf',[1])
  page.locator('#split-reset').click();expect(page.locator('#split-editor')).to_be_hidden();expect(page.locator('#split-result')).to_be_hidden()
  for filename,message in [('invalid.pdf','Invalid or truncated'),('corrupt.pdf','Corrupt or unsupported'),('encrypted.pdf','encrypted or password-protected')]:
   page.locator('#split-file').set_input_files(str(FIX/filename));expect(page.locator('#split-status')).to_contain_text(message,timeout=30000)
  page.evaluate("""()=>{const d=new DataTransfer();d.items.add(new File([new Uint8Array(100*1048576+1)],'oversize.pdf'));const f=document.querySelector('#split-file');f.files=d.files;f.dispatchEvent(new Event('change'));}""")
  expect(page.locator('#split-status')).to_contain_text('no larger than 100 MiB')
  upload('labeled.pdf');ranges('1,4,5')
  # Simulated recoverable worker failure must retain selection and permit retry.
  page.evaluate("""()=>{window.realWorker=Worker;window.Worker=class{postMessage(){setTimeout(()=>this.onmessage({data:{type:'error',message:'Simulated export failure'}}),0)}terminate(){}}}""")
  page.locator('#split-export').click();expect(page.locator('#split-status')).to_contain_text('Simulated export failure');expect(page.locator('#split-ranges')).to_have_value('1, 4-5')
  page.evaluate('()=>{window.Worker=window.realWorker}')
  # Real export worker termination, even if result races, must not publish stale output.
  page.evaluate("""()=>{const Real=Worker;window.Worker=class extends Real{postMessage(data){if(data.type==='export')setTimeout(()=>super.postMessage(data),1500);else super.postMessage(data)}terminate(){window.didTerminate=true;super.terminate()}}}""")
  page.locator('#split-export').click();page.locator('#split-cancel').click();expect(page.locator('#split-status')).to_contain_text('Cancelled');assert page.evaluate('window.didTerminate')
  page.evaluate('()=>{window.Worker=window.realWorker}')
  path,_=export('retry');verify(path,'labeled.pdf',[1,4,5])
  # Larger document: initial preview count must remain lazy, and scrolling must bound canvases.
  upload('large.pdf');page.locator('#split-grid').scroll_into_view_if_needed();expect(page.locator('#split-grid canvas').first).to_be_visible(timeout=30000)
  initial=page.locator('#split-grid canvas').count();assert initial<=24 and initial<160
  for n in [30,60,100,160]:
   page.locator(f'.split-page[data-page="{n}"]').scroll_into_view_if_needed();page.wait_for_timeout(250)
  page.wait_for_timeout(500);assert page.locator('#split-grid canvas').count()<=24
  # Replacement during a pending validation: late old messages are ignored.
  page.evaluate("""()=>{const Real=Worker;window.Worker=class extends Real{postMessage(data){if(data.file?.name==='large.pdf')setTimeout(()=>super.postMessage(data),250);else super.postMessage(data)}}}""")
  page.locator('#split-file').set_input_files(str(FIX/'large.pdf'));page.locator('#split-file').set_input_files(str(FIX/'single.pdf'))
  expect(page.locator('#split-file-info')).to_contain_text('single.pdf',timeout=30000);page.wait_for_timeout(400);expect(page.locator('#split-selected')).to_have_text('0 of 1 pages selected')
  page.evaluate('()=>{window.Worker=window.realWorker}')
  upload('labeled.pdf');ranges('2-4')
  for width in [320,390,1440]:
   page.set_viewport_size({'width':width,'height':1000})
   for theme in ['light','dark']:
    page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(500)
    if port==8000:
     if page.locator('body').get_attribute('data-theme')!=theme:page.locator('#theme').click()
    else:
     if page.locator('body').evaluate("e=>e.classList.contains('light')")!=(theme=='light'):page.locator('.theme-icon').click()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(port,width,theme)
    page.screenshot(path=str(OUT/f'{port}-{width}-{theme}.png'),full_page=True)
  page.set_viewport_size({'width':1440,'height':1000})
  # Export with network disabled after preview/export assets have loaded.
  context.set_offline(True)
  path,_=export('offline');verify(path,'labeled.pdf',[2,3,4]);context.set_offline(False)
  # Related-tool links, directory navigation and home-section URLs.
  page.get_by_role('link',name='Combine files with PDF Merger ↗',exact=True).click();expect(page).to_have_url(f'http://127.0.0.1:{port}/tools/pdf-merger/')
  page.get_by_role('link',name='Split & Extract PDF Pages ↗',exact=True).click()
  page.get_by_role('link',name='← All tools',exact=True).click();expect(page.locator('.tool-card')).to_have_count(3)
  page.locator('.tool-card[href="image-resizer/"]').click()
  image={'name':'sample.png','mimeType':'image/png','buffer':pix.tobytes('png')}
  page.locator('#file').set_input_files(image);expect(page.locator('#controls')).to_be_enabled();page.locator('#generate').click();expect(page.locator('#result')).to_be_visible(timeout=30000)
  if port==8001:
   page.goto(f'http://127.0.0.1:{port}/tools/pdf-splitter/');page.locator('#menu-top-menu a',has_text='About').first.click();expect(page).to_have_url(f'http://127.0.0.1:{port}/index.html#about')
   page.set_viewport_size({'width':390,'height':900});page.locator('.navbar-menu-btn').click();page.locator('#menu-top-menu-1 a[aria-label="Tools"]').click();expect(page.locator('.tool-card')).to_have_count(3)
  assert not errors,errors;assert not missing,missing;assert not remote,remote
  results.append({'port':port,'selection_and_ranges':'passed','PDF_and_ZIP_fidelity':'passed','failure_reset_and_replacement':'passed','lazy_preview_initial_canvases':initial,'cached_thumbnail_max':24,'mobile_theme_keyboard_and_navigation':'passed','offline_export':'passed','page_console_errors':errors,'missing_assets':missing,'remote_requests':remote,'failed_requests':failed})
  context.close()
 browser.close()
(OUT/'RESULTS.json').write_text(json.dumps(results,indent=2));print(json.dumps(results))
