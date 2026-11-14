"""Limits, lifecycle, cancellation, cached-conversion and existing-tool regression checks."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import json,zipfile,shutil
import pymupdf as fitz
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'tests/images-to-pdf';FIX=OUT/'fixtures'
reports=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'))
 for port in [8000,8001]:
  context=browser.new_context(viewport={'width':1440,'height':1100},accept_downloads=True);page=context.new_page();errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(f'http://127.0.0.1:{port}/tools/images-to-pdf/')
  def add(names):page.locator('#itp-file').set_input_files([str(FIX/n) for n in names]);expect(page.locator('#itp-drop')).to_be_enabled(timeout=90000)
  def reset():page.locator('#itp-reset').click()
  def generate(label):
   page.locator('#itp-generate').click();expect(page.locator('#itp-result')).to_be_visible(timeout=60000)
   with page.expect_download() as e:page.locator('#itp-download').click()
   path=OUT/f'{port}-{label}.pdf';e.value.save_as(path);return path
  # Count: fifty tiny inputs reserved synchronously; the fifty-first is reported, not read.
  page.evaluate("""async()=>{const b=await fetch('/tests/images-to-pdf/fixtures/tiny.png').then(r=>r.blob()),d=new DataTransfer();for(let i=0;i<51;i++)d.items.add(new File([b],`tiny-${i}.png`));const e=document.querySelector('#itp-file');e.files=d.files;e.dispatchEvent(new Event('change'));}""")
  expect(page.locator('#itp-drop')).to_be_enabled(timeout=90000);expect(page.locator('#itp-images .itp-row')).to_have_count(50);expect(page.locator('#itp-status')).to_contain_text('1 images were not added')
  reset()
  # Single file and combined byte limits before reads/decodes.
  page.evaluate("""()=>{const d=new DataTransfer();d.items.add(new File([new Uint8Array(20*1048576+1)],'too-large.png'));const e=document.querySelector('#itp-file');e.files=d.files;e.dispatchEvent(new Event('change'));}""")
  expect(page.locator('.itp-row.error')).to_have_count(1);expect(page.locator('#itp-images')).to_contain_text('20 MiB');reset()
  page.evaluate("""async()=>{const b=new Uint8Array(await fetch('/tests/images-to-pdf/fixtures/tiny.png').then(r=>r.arrayBuffer())),pad=new Uint8Array(20*1048576-b.length),d=new DataTransfer();for(let i=0;i<6;i++)d.items.add(new File([b,pad],`padded-${i}.png`));const e=document.querySelector('#itp-file');e.files=d.files;e.dispatchEvent(new Event('change'));}""")
  expect(page.locator('#itp-drop')).to_be_enabled(timeout=90000);expect(page.locator('#itp-images')).to_contain_text('Combined input limit: 100 MiB');expect(page.locator('.itp-row.error')).to_have_count(1);reset()
  # Twenty real 6 MP images exactly fill the 120 MP budget. The next is rejected before decode.
  page.evaluate("""async()=>{const b=await fetch('/tests/images-to-pdf/fixtures/large.png').then(r=>r.blob()),d=new DataTransfer();for(let i=0;i<21;i++)d.items.add(new File([b],`large-${i}.png`));const e=document.querySelector('#itp-file');e.files=d.files;e.dispatchEvent(new Event('change'));}""")
  expect(page.locator('#itp-drop')).to_be_enabled(timeout=90000);expect(page.locator('.itp-row.error')).to_have_count(1);expect(page.locator('#itp-images')).to_contain_text('Total workload limit: 120 megapixels');expect(page.locator('#itp-totals')).to_contain_text('120.00 megapixels');reset()
  add(['portrait.png','square.webp']);page.locator('#itp-size').select_option('letter');page.locator('#itp-margin').select_option('20')
  # A recoverable export error retains inputs, order and page settings.
  page.evaluate("""()=>{window.RealWorker=Worker;window.Worker=class{postMessage(data){if(data.type==='generate')setTimeout(()=>this.onmessage({data:{type:'error',message:'Simulated resource failure; try fewer images.'}}),0)}terminate(){}}}""")
  page.locator('#itp-generate').click();expect(page.locator('#itp-status')).to_contain_text('Simulated resource failure');expect(page.locator('.itp-row.valid')).to_have_count(2);expect(page.locator('#itp-size')).to_have_value('letter');expect(page.locator('#itp-margin')).to_have_value('20')
  page.evaluate('()=>{window.Worker=window.RealWorker}')
  # Keep an actual worker pending long enough to click cancel; real terminate must be called.
  page.evaluate("""()=>{const Real=Worker;window.Worker=class extends Real{postMessage(data){if(data.type==='generate')setTimeout(()=>super.postMessage(data),1500);else super.postMessage(data)}terminate(){window.wasTerminated=true;super.terminate()}}}""")
  page.locator('#itp-generate').click();expect(page.locator('#itp-size')).to_be_disabled();page.locator('#itp-cancel').click();expect(page.locator('#itp-status')).to_contain_text('Cancelled');assert page.evaluate('window.wasTerminated')
  page.evaluate('()=>{window.Worker=window.RealWorker}');generate('retry-after-cancel')
  # Actual old output URL is revoked after a layout setting changes.
  page.evaluate("""()=>{window.revoked=[];const original=URL.revokeObjectURL.bind(URL);URL.revokeObjectURL=u=>{window.revoked.push(u);original(u)}}""")
  old=page.locator('#itp-download').get_attribute('href');page.locator('#itp-margin').select_option('10');expect(page.locator('#itp-result')).to_be_hidden();assert page.evaluate('(u)=>window.revoked.includes(u)',old)
  # Reset during pending validation terminates that job; no late row can reappear.
  reset();page.evaluate("""()=>{const Real=Worker;window.Worker=class extends Real{postMessage(data){if(data.type==='inspect')setTimeout(()=>super.postMessage(data),1500);else super.postMessage(data)}terminate(){window.readTerminated=true;super.terminate()}}}""")
  page.locator('#itp-file').set_input_files(str(FIX/'large.png'));expect(page.locator('#itp-drop')).to_be_disabled();page.locator('#itp-reset').click();page.wait_for_timeout(1700)
  expect(page.locator('#itp-images .itp-row')).to_have_count(0);expect(page.locator('#itp-result')).to_be_hidden();assert page.evaluate('window.readTerminated')
  page.evaluate('()=>{window.Worker=window.RealWorker}')
  # Drag-and-drop, misleading MIME and safe filename display.
  page.evaluate("""async()=>{const b=await fetch('/tests/images-to-pdf/fixtures/landscape.jpg').then(r=>r.blob()),d=new DataTransfer();d.items.add(new File([b],'<img onerror=alert(1)>.txt',{type:'text/plain'}));document.querySelector('#itp-drop').dispatchEvent(new DragEvent('drop',{dataTransfer:d,bubbles:true,cancelable:true}));}""")
  expect(page.locator('#itp-drop')).to_be_enabled(timeout=30000);expect(page.locator('.itp-row.valid')).to_have_count(1);assert page.locator('.itp-detail strong').inner_text()=='<img onerror=alert(1)>.txt'
  assert page.locator('.itp-detail img').count()==0
  generate('misleading-mime')
  # Conversion reuse is measurable: no inspect jobs occur on setting changes or repeated generation.
  reset();page.evaluate("""()=>{const Real=Worker;window.inspections=0;window.Worker=class extends Real{postMessage(data){if(data.type==='inspect')window.inspections++;super.postMessage(data)}}}""")
  add(['square.webp']);generate('conversion-cache-1');page.locator('#itp-margin').select_option('20');generate('conversion-cache-2');assert page.evaluate('window.inspections')==1
  page.evaluate('()=>{window.Worker=window.RealWorker}')
  # PDF output guard at a reduced threshold, avoiding a 150 MiB allocation.
  guard=page.evaluate(r"""async()=>{const names=['../pdf-merger/vendor/pdf-lib-1.17.1.min.js','layout.js','image-codec.js','generate.js'];const source=await Promise.all(names.map(async p=>{let s=await fetch(p).then(r=>r.text());if(p==='image-codec.js')s=s.replace('outputBytes:150*1048576','outputBytes:10');return s}));const bytes=new Uint8Array(await fetch('/tests/images-to-pdf/fixtures/tiny.png').then(r=>r.arrayBuffer()));const url=URL.createObjectURL(new Blob([source.join('\n;\n'),"\nself.onmessage=async({data})=>{try{const f=new File([data],'tiny.png');const info=await ByteXImageCodec.inspect(f);await ByteXImagesPDF.generate([{file:f,info}],{size:'a4',orientation:'auto',margin:10,background:'#ffffff'},()=>{});postMessage('guard failed')}catch(e){postMessage(e.message)}}"],{type:'text/javascript'}));return await new Promise((resolve,reject)=>{const w=new Worker(url);w.onmessage=e=>{w.terminate();URL.revokeObjectURL(url);resolve(e.data)};w.onerror=reject;w.postMessage(bytes)})}""")
  assert '150 MiB' in guard,guard
  # Existing Image Resizer target-size controls still produce a valid output.
  page.get_by_role('link',name='Image Resizer & Converter ↗',exact=True).click();page.locator('#file').set_input_files(str(FIX/'portrait.png'));expect(page.locator('#controls')).to_be_enabled()
  page.locator('#width').fill('90');page.locator('#limit-size').check();page.locator('#target-value').fill('100');page.locator('#generate').click();expect(page.locator('#result')).to_be_visible(timeout=30000)
  # Existing PDF Merger smoke.
  page.goto(f'http://127.0.0.1:{port}/tools/pdf-merger/');pdfs=ROOT/'tests/pdf-merger/fixtures';page.locator('#file').set_input_files([str(pdfs/'a.pdf'),str(pdfs/'b.pdf')]);expect(page.locator('#merge')).to_be_enabled(timeout=30000);page.locator('#merge').click();expect(page.locator('#result')).to_be_visible(timeout=30000)
  # Existing PDF Splitter preview/range/export smoke.
  page.get_by_role('link',name='Split & Extract PDF Pages ↗',exact=True).click();page.locator('#split-file').set_input_files(str(ROOT/'tests/pdf-splitter/fixtures/labeled.pdf'));expect(page.locator('#split-editor')).to_be_visible(timeout=30000);page.locator('#split-ranges').fill('1,3');page.locator('#split-apply').click();page.locator('#split-export').click();expect(page.locator('#split-result')).to_be_visible(timeout=30000)
  assert not errors,errors
  reports.append({'port':port,'count_file_and_total_input_limits':'passed','per_image_and_total_pixel_workload':'passed','generation_error_cancel_and_retry':'passed','reset_during_pending_read':'passed','old_output_URL_revoked':'passed','drag_drop_MIME_and_safe_text':'passed','conversion_cache_reuse':'passed','PDF_output_guard':'passed with reduced test threshold','existing_tools_regression':'Image Resizer target size, PDF Merger, PDF Splitter passed','page_errors':errors})
  context.close()
 browser.close()
(OUT/'POLICY-RESULTS.json').write_text(json.dumps(reports,indent=2));print(json.dumps(reports))
