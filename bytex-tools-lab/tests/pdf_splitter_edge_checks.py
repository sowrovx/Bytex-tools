"""Focused upload, cleanup, keyboard/modal and nested-mobile-navigation checks."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'tests/pdf-splitter';FIX=OUT/'fixtures'
reports=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'))
 for port in [8000,8001]:
  page=b.new_page(viewport={'width':390,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(f'http://127.0.0.1:{port}/tools/pdf-splitter/')
  page.evaluate("""async()=>{const blob=await fetch('/tests/pdf-splitter/fixtures/single.pdf').then(r=>r.blob());const d=new DataTransfer();d.items.add(new File([blob],'drop-test.pdf'));document.querySelector('#split-drop').dispatchEvent(new DragEvent('drop',{dataTransfer:d,bubbles:true,cancelable:true}));window.revoked=[];window.realRevoke=URL.revokeObjectURL.bind(URL);URL.revokeObjectURL=u=>{window.revoked.push(u);window.realRevoke(u)}}""")
  expect(page.locator('#split-file-info')).to_contain_text('drop-test.pdf',timeout=30000)
  page.locator('#split-all').click();page.locator('#split-export').click();expect(page.locator('#split-result')).to_be_visible(timeout=30000)
  url=page.locator('#split-download').get_attribute('href');page.locator('#split-none').click();assert page.evaluate('(u)=>window.revoked.includes(u)',url)
  page.locator('#split-grid').scroll_into_view_if_needed();expect(page.locator('#split-grid canvas')).to_be_visible(timeout=30000)
  button=page.get_by_role('button',name='Enlarge preview of page 1',exact=True);button.focus();page.keyboard.press('Enter')
  expect(page.locator('#split-large-canvas')).to_be_visible(timeout=30000)
  expect(page.locator('#split-dialog-status')).to_have_text('Page 1 of 1',timeout=30000)
  pixel=page.locator('#split-large-canvas').evaluate('c=>Array.from(c.getContext("2d").getImageData(Math.floor(50*c.width/420),Math.floor(110*c.height/595),1,1).data)')
  assert pixel[0]>240 and pixel[1]<70 and pixel[2]<100 and pixel[3]==255,pixel
  assert page.locator('#split-large-canvas').evaluate('c=>c.width*c.height')<=2000000
  page.screenshot(path=str(OUT/f'{port}-mobile-enlarged.png'))
  page.keyboard.press('Escape');expect(page.locator('#split-dialog')).not_to_be_visible();expect(button).to_be_focused()
  assert page.locator('#split-large-canvas').evaluate('c=>c.width*c.height')==0
  # Multiple files do not silently replace the currently loaded PDF.
  page.evaluate("""async()=>{const blob=await fetch('/tests/pdf-splitter/fixtures/single.pdf').then(r=>r.blob());const d=new DataTransfer();d.items.add(new File([blob],'one.pdf'));d.items.add(new File([blob],'two.pdf'));document.querySelector('#split-drop').dispatchEvent(new DragEvent('drop',{dataTransfer:d,bubbles:true,cancelable:true}));}""")
  expect(page.locator('#split-status')).to_contain_text('exactly one PDF');expect(page.locator('#split-file-info')).to_contain_text('drop-test.pdf')
  page.locator('#split-reset').click();expect(page.locator('#split-grid .split-page')).to_have_count(0);expect(page.locator('#split-result')).to_be_hidden()
  if port==8001:
   page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(500);page.locator('.navbar-menu-btn').click()
   page.locator('#menu-top-menu-1 a[aria-label="Tools"]').click();expect(page).to_have_url(f'http://127.0.0.1:{port}/tools/')
   page.locator('.tool-card[href="pdf-splitter/"]').click();expect(page).to_have_url(f'http://127.0.0.1:{port}/tools/pdf-splitter/')
  assert not errors,errors
  reports.append({'port':port,'drag_drop_and_multiple_file_rejection':'passed','old_download_URL_revoked':'passed','modal_keyboard_focus_and_canvas_cleanup':'passed','reset_cleanup':'passed','nested_mobile_tools_navigation':'passed' if port==8001 else 'standalone directory checked in main suite','page_errors':errors})
  page.close()
 b.close()
(OUT/'EDGE-RESULTS.json').write_text(json.dumps(reports,indent=2));print(json.dumps(reports))
