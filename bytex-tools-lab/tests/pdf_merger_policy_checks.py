"""Supplemental feature-policy and combined-limit checks. Same setup as pdf_merger_checks.py."""
from pathlib import Path
import json,shutil
import pymupdf as fitz
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'tests/pdf-merger';FIX=OUT/'fixtures'
for filename,feature in [('signature.pdf','signature'),('layers.pdf','layers'),('script.pdf','script'),('associated.pdf','associated')]:
 d=fitz.open(FIX/'b.pdf')
 if feature=='signature':d.xref_set_key(d.pdf_catalog(),'Perms','<< /DocMDP << /Type /Sig /ByteRange [0 1 2 3] >> >>')
 if feature=='layers':d.add_ocg('Meaningful optional layer')
 if feature=='script':d.xref_set_key(d.pdf_catalog(),'OpenAction','<< /S /JavaScript /JS (app.alert) >>')
 if feature=='associated':d.xref_set_key(d[0].xref,'AF','[]')
 d.save(FIX/filename);d.close()
for count in [600,401]:
 d=fitz.open()
 for i in range(count):
  p=d.new_page(width=100,height=100);p.insert_text((10,30),f'P-{i}')
 d.save(FIX/f'pages-{count}.pdf');d.close()
shutil.copytree(FIX,ROOT.parent/'bytex-tools-lab/tests/pdf-merger/fixtures',dirs_exist_ok=True)
results=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'))
 for port in [8000,8001]:
  page=browser.new_page();page.goto(f'http://127.0.0.1:{port}/tools/pdf-merger/')
  def add(names):
   page.locator('#file').set_input_files([str(FIX/n) for n in names]);expect(page.locator('#drop')).to_be_enabled(timeout=30000)
  add(['a.pdf','signature.pdf','layers.pdf','script.pdf','associated.pdf','b.pdf'])
  assert page.locator('.pdf-row.valid').count()==6
  assert page.locator('.pdf-row.error').count()==0
  for message in ['Digital signatures','layers','actions','attachments']:
   assert message in page.locator('#files').inner_text(),message
  page.locator('#clear').click();add(['pages-600.pdf','pages-401.pdf'])
  assert page.locator('.pdf-row.valid').count()==1
  expect(page.locator('.pdf-row.error')).to_contain_text('Total page limit: 1,000')
  expect(page.locator('#totals')).to_contain_text('600 pages')
  page.locator('#clear').click();add(['a.pdf','b.pdf'])
  # Timeout must really terminate its worker and retain valid inputs.
  page.evaluate("""()=>{window.RealWorker=Worker;window.realSetTimeout=setTimeout;window.Worker=class{postMessage(){}terminate(){window.didTerminate=true;}};window.setTimeout=(f,t,...a)=>realSetTimeout(f,t===120000?1:t,...a);}""")
  page.locator('#merge').click();expect(page.locator('#status')).to_contain_text('Processing time limit reached')
  assert page.evaluate('window.didTerminate');assert page.locator('.pdf-row.valid').count()==2
  page.evaluate('()=>{window.Worker=RealWorker;window.setTimeout=realSetTimeout}')
  # Theme preference persists into listing and image tool.
  page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(700)
  if port==8000:page.locator('#theme').click()
  else:page.locator('.theme-icon').click()
  page.get_by_role('link',name='← All tools',exact=True).click()
  assert page.locator('body').evaluate("e=>e.dataset.theme==='light'||e.classList.contains('light')")
  page.locator('.tool-card').first.click()
  assert page.locator('body').evaluate("e=>e.dataset.theme==='light'||e.classList.contains('light')")
  results.append({'port':port,'policy_and_combined_limit':'passed','timeout_and_theme_persistence':'passed'})
  page.close()
 browser.close()
(OUT/'POLICY-RESULTS.json').write_text(json.dumps(results,indent=2));print(json.dumps(results))
