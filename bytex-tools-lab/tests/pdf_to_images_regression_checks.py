from pathlib import Path
import json
import pymupdf as fitz
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'tests/pdf-to-images';reports=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'))
 for port in [8000,8001]:
  page=b.new_page(accept_downloads=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  base=f'http://127.0.0.1:{port}/tools/'
  def download(id,name):
   with page.expect_download() as d:page.locator(id).click()
   path=OUT/f'{port}-regression-{name}';d.value.save_as(path);return path
  page.goto(base+'image-resizer/');page.locator('#file').set_input_files(str(ROOT/'tests/images-to-pdf/fixtures/portrait.png'));expect(page.locator('#controls')).to_be_enabled();page.locator('#width').fill('90');page.locator('#limit-size').check();page.locator('#target-value').fill('100');page.locator('#generate').click();expect(page.locator('#result')).to_be_visible()
  page.goto(base+'pdf-merger/');page.locator('#file').set_input_files([str(ROOT/'tests/pdf-merger/fixtures'/n) for n in ['a.pdf','b.pdf']]);expect(page.locator('#merge')).to_be_enabled();page.locator('#merge').click();expect(page.locator('#result')).to_be_visible()
  # Existing merger uses the explicit download link; validate its actual page count.
  path=download('#download','merged.pdf');assert len(fitz.open(path))==sum(len(fitz.open(ROOT/'tests/pdf-merger/fixtures'/n)) for n in ['a.pdf','b.pdf'])
  page.goto(base+'pdf-splitter/');page.locator('#split-file').set_input_files(str(ROOT/'tests/pdf-splitter/fixtures/labeled.pdf'));expect(page.locator('#split-editor')).to_be_visible();page.locator('#split-ranges').fill('1,3');page.locator('#split-apply').click();page.locator('#split-export').click();expect(page.locator('#split-result')).to_be_visible();path=download('#split-download','split.pdf');assert len(fitz.open(path))==2
  page.goto(base+'images-to-pdf/');page.locator('#itp-file').set_input_files([str(ROOT/'tests/images-to-pdf/fixtures'/n) for n in ['landscape.jpg','transparent.webp']]);expect(page.locator('#itp-generate')).to_be_enabled();page.locator('#itp-generate').click();expect(page.locator('#itp-result')).to_be_visible();path=download('#itp-download','images.pdf');assert len(fitz.open(path))==2
  assert not errors,errors;reports.append({'port':port,'Image_Resizer_target_size':'passed','PDF_Merger_export':'passed','PDF_Splitter_export':'passed','Images_to_PDF_export':'passed','page_errors':errors});page.close()
 b.close()
(OUT/'REGRESSION-RESULTS.json').write_text(json.dumps(reports,indent=2));print(json.dumps(reports))
