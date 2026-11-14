"""Focused limits, lifecycle, cancellation and retry checks; QA dependencies only."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'tests/pdf-to-images';FIX=OUT/'fixtures';reports=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'))
 for port in [8000,8001]:
  context=b.new_context(accept_downloads=True);page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(f'http://127.0.0.1:{port}/tools/pdf-to-images/')
  def load(name,count):page.locator('#pti-file').set_input_files(str(FIX/name));expect(page.locator('#pti-grid article')).to_have_count(count,timeout=60000);expect(page.locator('#pti-file-info')).to_contain_text(f'{count} pages')
  def select(expr):page.locator('#pti-range').fill(expr);page.locator('#pti-apply').click()
  def convert():page.locator('#pti-convert').click();expect(page.locator('#pti-result')).to_be_visible(timeout=60000)
  # Exact workload boundaries without allocating hundreds of megapixels.
  result=page.evaluate('''async()=>{const m=await import('./settings.js'),s={format:'png',dpi:72,quality:.9};const fails=f=>{try{f();return false}catch{return true}};const views=Array.from({length:6},()=>({width:6000,height:4000}));return {edge:m.workload([{width:10000,height:1}],[1],s)===10000,overEdge:fails(()=>m.workload([{width:10001,height:1}],[1],s)),page:m.workload(views,[1],s)===24000000,overPage:fails(()=>m.workload([{width:6000,height:4001}],[1],s)),total:m.workload(views,[1,2,3,4,5],s)===120000000,overTotal:fails(()=>m.workload(views,[1,2,3,4,5,6],s))};}''');assert all(result.values()),result
  page.evaluate('''()=>{const d=new DataTransfer();d.items.add(new File([new Uint8Array(100*1048576+1)],'oversize.pdf'));const e=document.querySelector('#pti-file');e.files=d.files;e.dispatchEvent(new Event('change'));}''');expect(page.locator('#pti-status')).to_contain_text('100 MiB')
  load('edge.pdf',1);page.locator('#pti-dpi').select_option('72');select('1');convert();assert '10,000 × 1' in page.locator('#pti-output-info').inner_text()
  load('over-edge.pdf',1);select('1');expect(page.locator('#pti-convert')).to_be_disabled();expect(page.locator('#pti-settings-error')).to_contain_text('10,000')
  load('pixels.pdf',1);select('1');convert();expect(page.locator('#pti-output-info')).to_contain_text('6,000 × 4,000')
  load('over-pixels.pdf',1);select('1');expect(page.locator('#pti-convert')).to_be_disabled()
  # Recoverable failure must identify its page and preserve a usable selection/settings.
  load('mixed.pdf',6);select('1, 3');page.locator('#pti-dpi').select_option('150')
  page.evaluate('''async()=>{const {DocumentSession}=await import('./document.js');const original=DocumentSession.prototype.render;window.failNext=true;DocumentSession.prototype.render=function(n,c,s,o){if(window.failNext&&!o.maxPixels){window.failNext=false;return Promise.reject(new Error('Simulated render failure'));}return original.call(this,n,c,s,o);};}''')
  page.locator('#pti-convert').click();expect(page.locator('#pti-status')).to_contain_text('Page 1: Simulated render failure');expect(page.locator('#pti-range')).to_have_value('1, 3');expect(page.locator('#pti-dpi')).to_have_value('150');expect(page.locator('#pti-result')).to_be_hidden();convert()
  # Actual object URL revocation on setting change.
  page.evaluate('''()=>{window.revoked=[];const orig=URL.revokeObjectURL.bind(URL);URL.revokeObjectURL=u=>{window.revoked.push(u);orig(u);};}''');url=page.locator('#pti-download').get_attribute('href');page.locator('#pti-dpi').select_option('72');assert url in page.evaluate('window.revoked');expect(page.locator('#pti-download')).not_to_have_attribute('href',url)
  # Cancel while native encoding is in flight: callback is deliberately delayed; its late result is discarded.
  page.evaluate('''()=>{const original=HTMLCanvasElement.prototype.toBlob;window.encoding=false;window.delayEncode=true;HTMLCanvasElement.prototype.toBlob=function(cb,...args){window.encoding=true;return original.call(this,blob=>window.delayEncode?setTimeout(()=>cb(blob),1500):cb(blob),...args);};}''')
  page.locator('#pti-convert').click();page.wait_for_function('window.encoding');page.locator('#pti-cancel').click();expect(page.locator('#pti-status')).to_contain_text('cancelled',timeout=10000);expect(page.locator('#pti-result')).to_be_hidden();expect(page.locator('#pti-range')).to_have_value('1, 3');page.evaluate('window.delayEncode=false');convert()
  # Reset while PDF loading is pending, then replacement while the old load is pending.
  page.evaluate('''()=>{const original=File.prototype.arrayBuffer;File.prototype.arrayBuffer=function(){return new Promise((resolve,reject)=>setTimeout(()=>original.call(this).then(resolve,reject),800));};}''')
  page.locator('#pti-file').set_input_files(str(FIX/'large.pdf'));page.locator('#pti-reset').click();page.wait_for_timeout(1000);expect(page.locator('#pti-grid article')).to_have_count(0);expect(page.locator('#pti-result')).to_be_hidden()
  page.locator('#pti-file').set_input_files(str(FIX/'large.pdf'));load('transparent.pdf',1);page.wait_for_timeout(1000);expect(page.locator('#pti-grid article')).to_have_count(1);expect(page.locator('#pti-file-info')).to_contain_text('transparent.pdf')
  # Drag-and-drop accepts actual PDF contents despite MIME/filename and renders the name safely.
  page.evaluate('''async()=>{const bytes=await fetch('/tests/pdf-to-images/fixtures/transparent.pdf').then(r=>r.arrayBuffer()),d=new DataTransfer();d.items.add(new File([bytes],'<img onerror=alert(1)>.txt',{type:'text/plain'}));document.querySelector('#pti-drop').dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:d}));}''');expect(page.locator('#pti-file-info')).to_contain_text('<img onerror=alert(1)>.txt');assert page.locator('#pti-file-info img').count()==0
  select('1');convert();assert page.locator('#pti-download').get_attribute('download').endswith('-page-001.png')
  assert not errors,errors
  reports.append({'port':port,'exact_workload_boundaries':result,'actual_edge_and_24MP_exports':'passed','oversize_input_and_excess_workload_rejection':'passed','render_failure_and_retry':'passed','cancel_discards_late_encoding':'passed','reset_replace_pending_load':'passed','URL_cleanup_and_safe_drop_filename':'passed','page_errors':errors});context.close()
 # Exercise byte/output failure with a reduced threshold; no expensive artificial 150 MiB allocation.
 context=b.new_context();page=context.new_page()
 page.route('**/pdf-to-images/settings.js',lambda route:route.fulfill(response=(r:=route.fetch()),body=r.text().replace('outputBytes:150*1048576','outputBytes:10')))
 page.goto('http://127.0.0.1:8001/tools/pdf-to-images/');page.locator('#pti-file').set_input_files(str(FIX/'mixed.pdf'));expect(page.locator('#pti-grid article')).to_have_count(6);page.locator('#pti-all').click();page.locator('#pti-convert').click();expect(page.locator('#pti-status')).to_contain_text('No partial download');expect(page.locator('#pti-result')).to_be_hidden();context.close();b.close()
(OUT/'POLICY-RESULTS.json').write_text(json.dumps(reports,indent=2));print(json.dumps(reports))
