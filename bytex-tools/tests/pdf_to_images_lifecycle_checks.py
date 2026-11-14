"""Worker/preview bounds, ZIP cancellation, DPI endpoints and inert PDF actions."""
from pathlib import Path
import json
import pymupdf as fitz
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'tests/pdf-to-images';FIX=OUT/'fixtures';reports=[]
d=fitz.open(FIX/'transparent.pdf');x=d.get_new_xref();d.update_object(x,r'<< /S /JavaScript /JS (app.launchURL\(\"https://example.com/should-not-run\"\);) >>');d.xref_set_key(d.pdf_catalog(),'OpenAction',f'{x} 0 R');d.save(FIX/'actions.pdf');d.close()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'))
 for port in [8000,8001]:
  c=b.new_context(accept_downloads=True);c.add_init_script('''(()=>{const Original=Worker;window.liveWorkers=new Set();window.terminated=0;window.zipAdd=false;window.delayZip=false;window.Worker=class extends Original{constructor(...a){super(...a);window.liveWorkers.add(this);const post=this.postMessage.bind(this);this.postMessage=(data,...rest)=>{if(window.delayZip&&data.type==='add'){window.zipAdd=true;setTimeout(()=>{if(!this.closed)post(data,...rest)},900);}else post(data,...rest);};}terminate(){if(!this.closed){this.closed=true;window.terminated++;window.liveWorkers.delete(this);}return super.terminate();}};})();''')
  page=c.new_page();page.goto(f'http://127.0.0.1:{port}/tools/pdf-to-images/');remote=[];page.on('request',lambda r:remote.append(r.url) if 'should-not-run' in r.url else None)
  def load(name,count):page.locator('#pti-file').set_input_files(str(FIX/name));expect(page.locator('#pti-grid article')).to_have_count(count,timeout=60000);expect(page.locator('#pti-file-info')).to_contain_text(f'{count} pages')
  def convert():page.locator('#pti-convert').click();expect(page.locator('#pti-result')).to_be_visible(timeout=60000)
  load('actions.pdf',1);page.locator('#pti-all').click()
  for dpi in ['36','600']:
   page.locator('#pti-dpi').select_option('custom');page.locator('#pti-custom-dpi').fill(dpi);convert();expect(page.locator('#pti-output-info')).to_contain_text('120 × 90' if dpi=='36' else '2,000 × 1,500')
  assert not remote
  load('mixed.pdf',6);page.locator('#pti-dpi').select_option('72');page.locator('#pti-all').click();page.evaluate('window.delayZip=true');before=page.evaluate('window.terminated');page.locator('#pti-convert').click();page.wait_for_function('window.zipAdd');page.locator('#pti-cancel').click();expect(page.locator('#pti-status')).to_contain_text('cancelled');page.wait_for_timeout(1100);expect(page.locator('#pti-result')).to_be_hidden();assert page.evaluate('window.terminated')>before
  page.evaluate('window.delayZip=false');convert()
  assert page.evaluate('window.liveWorkers.size')==1
  for _ in range(4):page.locator('#pti-convert-again').click();convert();assert page.evaluate('window.liveWorkers.size')==1
  # Failure after two already encoded ZIP entries must not expose a partial archive.
  page.evaluate('''async()=>{const {DocumentSession}=await import('./document.js');const original=DocumentSession.prototype.render;window.failThird=true;DocumentSession.prototype.render=function(n,c,s,o){if(window.failThird&&n===3&&!o.maxPixels){window.failThird=false;return Promise.reject(new Error('Simulated third-page failure'));}return original.call(this,n,c,s,o);};}''')
  page.locator('#pti-convert-again').click();page.locator('#pti-convert').click();expect(page.locator('#pti-status')).to_contain_text('Page 3: Simulated third-page failure');expect(page.locator('#pti-result')).to_be_hidden();assert page.evaluate('window.liveWorkers.size')==1;convert()
  # ZIP byte cap separately, without allocating a huge archive.
  assert page.evaluate('''async()=>{const {Archive}=await import('./archive.js');const z=new Archive(10);try{await z.start();await z.add('a.png',new Blob(['data']));return false;}catch(e){return e.message.includes('150 MiB');}finally{z.destroy();}}''')
  load('large.pdf',60)
  for n in [1,12,24,36,48,60]:page.locator(f'[data-page="{n}"]').scroll_into_view_if_needed();page.wait_for_timeout(300)
  assert page.locator('#pti-grid canvas').count()<=24
  # A visible thumbnail actually renders, bounded to the configured pixel count.
  expect(page.locator('[data-page="60"] canvas')).to_have_count(1,timeout=10000)
  assert page.locator('[data-page="60"] canvas').evaluate('e=>e.width*e.height<=40000')
  page.locator('#pti-reset').click();page.wait_for_function('window.liveWorkers.size===0');assert page.locator('#pti-grid canvas').count()==0
  reports.append({'port':port,'36_and_600_DPI_actual_dimensions':'passed','PDF_JavaScript_inert':'passed','ZIP_worker_cancel_and_retry':'passed; third-page failure discards partial ZIP','repeated_exports_worker_count':'one document worker; zero after reset','ZIP_byte_guard':'passed at reduced threshold','lazy_thumbnails':'visible rendering and <=24 cache / 40000 pixels verified'});c.close()
 b.close()
(OUT/'LIFECYCLE-RESULTS.json').write_text(json.dumps(reports,indent=2));print(json.dumps(reports))
