"""Deterministic watchdog checks with shortened test-only deadlines."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];FIX=ROOT/'tests/pdf-to-images/fixtures';OUT=FIX.parent
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'))
 c=b.new_context();page=c.new_page();page.route('**/pdf-to-images/ui.js',lambda route:route.fulfill(response=(r:=route.fetch()),body=r.text().replace('},LIMITS.deadline);','},30);')))
 page.add_init_script('''(()=>{const original=File.prototype.arrayBuffer;File.prototype.arrayBuffer=function(){return new Promise((resolve,reject)=>setTimeout(()=>original.call(this).then(resolve,reject),500));};})();''')
 page.goto('http://127.0.0.1:8001/tools/pdf-to-images/');page.locator('#pti-file').set_input_files(str(FIX/'mixed.pdf'));expect(page.locator('#pti-status')).to_contain_text('two-minute limit');page.wait_for_timeout(650);expect(page.locator('#pti-grid article')).to_have_count(0);c.close()
 c=b.new_context();page=c.new_page();page.route('**/pdf-to-images/export.js',lambda route:route.fulfill(response=(r:=route.fetch()),body=r.text().replace('setTimeout(cancel,LIMITS.deadline)','setTimeout(cancel,30)')))
 page.goto('http://127.0.0.1:8001/tools/pdf-to-images/');page.locator('#pti-file').set_input_files(str(FIX/'mixed.pdf'));expect(page.locator('#pti-grid article')).to_have_count(6);page.locator('#pti-all').click();page.locator('#pti-dpi').select_option('300');page.locator('#pti-convert').click();expect(page.locator('#pti-status')).to_contain_text('two-minute limit');expect(page.locator('#pti-result')).to_be_hidden();expect(page.locator('#pti-range')).to_have_value('1-6');expect(page.locator('#pti-convert')).to_be_enabled();c.close();b.close()
(OUT/'TIMEOUT-RESULTS.json').write_text(json.dumps({'load_watchdog':'passed with test-only 30 ms deadline; late read ignored','export_watchdog':'passed with test-only 30 ms deadline; selection retained; no partial output'},indent=2));print('Both watchdog paths passed at reduced test deadlines.')
