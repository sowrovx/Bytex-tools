"""Additional splitter policy, thumbnail failure and resource-limit regressions."""
from pathlib import Path
import json,zipfile,hashlib,shutil
import pymupdf as fitz
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'tests/pdf-splitter';FIX=OUT/'fixtures'
# Create 1,001 pages; retain 1,000 for the source-number padding boundary.
d=fitz.open()
for i in range(1001):p=d.new_page(width=100,height=150);p.insert_text((10,30),f'SOURCE {i+1}')
d.save(FIX/'over-page-limit.pdf');d.select(range(1000));d.save(FIX/'thousand.pdf');d.close()
shutil.copytree(FIX,ROOT.parent/'bytex-tools-lab/tests/pdf-splitter/fixtures',dirs_exist_ok=True)
reports=[]
def check_form(path,source_pages):
 with fitz.open(path) as out,fitz.open(FIX/'compat-features.pdf') as src:
  assert len(out)==len(source_pages)
  for actual,n in zip(out,source_pages):
   original=src[n-1]
   assert tuple(actual.mediabox)==tuple(original.mediabox) and actual.rotation==original.rotation
   a=actual.get_pixmap();b=original.get_pixmap();sa=a.samples;sb=b.samples
   if n==1:
    changed=[i//3 for i in range(0,len(sa),3) if sa[i:i+3]!=sb[i:i+3]]
    assert len(changed)<a.width*a.height*.01
    assert all(40<=i%a.width<=290 and 100<=i//a.width<=135 for i in changed)
    assert 'VISIBLE FORM VALUE' in actual.get_text() and not list(actual.widgets() or [])
    assert any(a.info.get('content')=='PRESERVED COMMENT' for a in actual.annots())
   else:assert hashlib.sha256(sa).digest()==hashlib.sha256(sb).digest()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'))
 for port in [8000,8001]:
  page=b.new_page(accept_downloads=True,viewport={'width':1440,'height':1000});errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(f'http://127.0.0.1:{port}/tools/pdf-splitter/')
  def upload(name):
   page.locator('#split-file').set_input_files(str(FIX/name));expect(page.locator('#split-editor')).to_be_visible(timeout=30000)
  def select(value):page.locator('#split-ranges').fill(value);page.locator('#split-apply').click()
  def download(label,mode):
   page.locator('#split-mode').select_option(mode);page.locator('#split-export').click();expect(page.locator('#split-result')).to_be_visible(timeout=30000)
   with page.expect_download() as e:page.locator('#split-download').click()
   path=OUT/f'{port}-{label}.{mode}';e.value.save_as(path);return path
  upload('compat-features.pdf');select('1-2');path=download('forms-links','pdf');check_form(path,[1,2])
  with fitz.open(path) as out:
   links=out[0].get_links();assert len(links)==3
   assert sum(l.get('page')==1 for l in links)==2
  select('1');path=download('excluded-links','pdf');check_form(path,[1])
  expect(page.locator('#split-result-notices')).to_contain_text('Links to pages outside')
  with fitz.open(path) as out:
   links=out[0].get_links();assert len(links)==1 and links[0]['uri']=='https://example.com/lecture'
   assert len(out)==1
  select('1-2');path=download('forms-pages','zip')
  with zipfile.ZipFile(path) as z:
   assert z.testzip() is None
   for n,entry in enumerate(z.namelist(),1):
    p=OUT/f'{port}-form-page-{n}.pdf';p.write_bytes(z.read(entry));check_form(p,[n])
    with fitz.open(p) as out:assert all(l.get('page',-1)<0 for l in out[0].get_links())
  for filename in ['compat-layer-1.pdf','compat-layer-2.pdf']:
   upload(filename);select('1');path=download(filename.removesuffix('.pdf'),'pdf')
   with fitz.open(path) as out,fitz.open(FIX/filename) as src:
    assert len(out.get_ocgs())==1
    assert hashlib.sha256(out[0].get_pixmap().samples).digest()==hashlib.sha256(src[0].get_pixmap().samples).digest()
  page.locator('#split-file').set_input_files(str(FIX/'over-page-limit.pdf'));expect(page.locator('#split-status')).to_contain_text('1,000',timeout=30000)
  upload('thousand.pdf');select('1000');path=download('padding','zip')
  with zipfile.ZipFile(path) as z:
   assert z.namelist()==['thousand-page-1000.pdf']
   with fitz.open(stream=z.read(z.namelist()[0]),filetype='pdf') as out:assert 'SOURCE 1000' in out[0].get_text()
  # Force a genuine per-thumbnail renderer exception without affecting the PDF exporter.
  page.evaluate("""()=>{window.realContext=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(){throw new Error('simulated canvas allocation failure')}}""")
  upload('single.pdf');page.locator('#split-grid').scroll_into_view_if_needed()
  expect(page.locator('.split-thumb')).to_contain_text('Preview unavailable',timeout=30000)
  page.evaluate('()=>{HTMLCanvasElement.prototype.getContext=window.realContext}')
  select('1');download('preview-failure-recovery','pdf')
  # Pure filename edge cases and the ZIP byte guard, without allocating a huge archive.
  safe=page.evaluate("""async()=>{const{safeName}=await import('./files.js');return [safeName('', 'pdf','bytex-extracted'),safeName('CON.zip.pdf','zip','bytex-split-pages'),safeName('a/b\\\\c.pdf.pdf','pdf','fallback')]}""")
  assert safe==['bytex-extracted.pdf','bytex-split-pages.zip','a-b-c.pdf'],safe
  guard=page.evaluate(r"""async()=>{const code=await Promise.all(['vendor/fflate-0.8.3.js','zip-writer.js'].map(p=>fetch(p).then(r=>r.text())));const url=URL.createObjectURL(new Blob([code.join('\n;\n'),"\ntry{const zip=ByteXZip.create(10);zip.add('page.pdf',new Uint8Array(20));zip.finish();postMessage('failed')}catch(e){postMessage(e.message)}"],{type:'text/javascript'}));return await new Promise((resolve,reject)=>{const w=new Worker(url);w.onmessage=e=>{w.terminate();URL.revokeObjectURL(url);resolve(e.data)};w.onerror=reject})}""")
  assert 'exceeds 150 MiB' in guard
  # Current PDF and ZIP export remain available offline after assets are loaded.
  page.context.set_offline(True);path=download('offline-separate','zip')
  with zipfile.ZipFile(path) as z:assert len(z.namelist())==1 and z.testzip() is None
  page.context.set_offline(False)
  assert not errors,errors
  reports.append({'port':port,'form_annotations_and_internal_external_links':'passed','excluded_page_links_removed':'passed','ZIP_form_page_fidelity':'passed','layer_states':'passed','page_limit_and_four_digit_padding':'passed','thumbnail_failure_recovery':'passed','ZIP_byte_guard':'passed','filename_edges':'passed','offline_ZIP':'passed','page_errors':errors})
  page.close()
 b.close()
(OUT/'POLICY-RESULTS.json').write_text(json.dumps(reports,indent=2));print(json.dumps(reports))
