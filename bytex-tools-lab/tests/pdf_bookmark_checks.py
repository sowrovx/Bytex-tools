"""Regression: bookmarked PDFs merge with explicit omission notices. Serve ports 8000/8001."""
from pathlib import Path
import hashlib,json,shutil
import pymupdf as fitz
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'tests/pdf-merger';FIX=OUT/'fixtures'
# Independent fixture: mixed sizes, rotation, image, nested bookmarks.
doc=fitz.open(FIX/'a.pdf');other=fitz.open(FIX/'c.pdf');doc.insert_pdf(other);other.close()
doc.set_toc([[1,'Chapter A',1],[2,'Subsection A',2],[1,'Rotated page',3]])
doc.save(FIX/'nested-bookmarks.pdf');doc.close()
results=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'))
 for port in [8000,8001]:
  page=browser.new_page(accept_downloads=True);errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
  page.goto(f'http://127.0.0.1:{port}/tools/pdf-merger/')
  def add(names):
   page.locator('#file').set_input_files([str(FIX/n) for n in names]);expect(page.locator('#drop')).to_be_enabled(timeout=30000)
  add(['nested-bookmarks.pdf','bookmarks.pdf','image.pdf'])
  expect(page.locator('.pdf-row.valid')).to_have_count(3)
  expect(page.locator('.pdf-row.error')).to_have_count(0)
  expect(page.locator('.pdf-row').nth(0)).to_contain_text('Bookmarks will not be included')
  expect(page.locator('.pdf-row').nth(1)).to_contain_text('Bookmarks will not be included')
  page.get_by_role('button',name='Move Up: image.pdf',exact=True).click()
  page.locator('#merge').click();expect(page.locator('#result')).to_be_visible(timeout=30000)
  expect(page.locator('#output-notices')).to_contain_text('Bookmarks will not be included')
  with page.expect_download() as event:page.locator('#download').click()
  path=OUT/f'{port}-bookmarks-merged.pdf';event.value.save_as(path)
  refs=[]
  for n in ['nested-bookmarks.pdf','image.pdf','bookmarks.pdf']:
   with fitz.open(FIX/n) as src:
    for p in src:refs.append((p.get_text(),tuple(p.mediabox),tuple(p.cropbox),p.rotation,hashlib.sha256(p.get_pixmap().samples).hexdigest()))
  with fitz.open(path) as merged:
   assert len(merged)==len(refs)==5
   assert merged.get_toc()==[]
   for p,ref in zip(merged,refs):
    assert (p.get_text(),tuple(p.mediabox),tuple(p.cropbox),p.rotation,hashlib.sha256(p.get_pixmap().samples).hexdigest())==ref
  # A kept duplicate must retain its notice.
  add(['bookmarks.pdf']);expect(page.locator('#result')).to_be_hidden()
  page.get_by_role('button',name='Keep duplicate: bookmarks.pdf',exact=True).click()
  expect(page.locator('.pdf-row').last).to_contain_text('Bookmarks will not be included')
  page.locator('#clear').click();add(['a.pdf','b.pdf'])
  page.locator('#merge').click();expect(page.locator('#result')).to_be_visible(timeout=30000)
  expect(page.locator('#output-notices')).to_have_text('')
  page.locator('#clear').click();add(['encrypted.pdf','form.pdf','annotated.pdf','signature.pdf','script.pdf'])
  expect(page.locator('.pdf-row.error')).to_have_count(1)
  expect(page.locator('.pdf-row.valid')).to_have_count(4)
  assert not errors,errors
  results.append({'port':port,'verified_pages':5,'order_geometry_text_and_rendered_pixels':'passed','output_bookmarks':'omitted with notices','duplicate_warning_and_reset':'passed','revised_feature_policy':'passed','console_errors':errors})
  page.close()
 browser.close()
(OUT/'BOOKMARK-RESULTS.json').write_text(json.dumps(results,indent=2));print(json.dumps(results))
