from pathlib import Path
from playwright.sync_api import sync_playwright
import json
root=Path(__file__).resolve().parent/'images-to-pdf'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'))
 page=b.new_page(viewport={'width':390,'height':900});page.goto('http://127.0.0.1:8001/tools/images-to-pdf/')
 if not page.locator('body').evaluate("e=>e.classList.contains('light')"):page.locator('.theme-icon').click()
 page.wait_for_timeout(700)
 assert page.locator('.fo-box-left').evaluate("e=>getComputedStyle(e).backgroundColor")=='rgb(255, 255, 255)'
 page.locator('#itp-file').set_input_files([str(root/'fixtures'/n) for n in ['landscape.jpg','portrait.png','square.webp']]);page.wait_for_function("!document.querySelector('#itp-drop').disabled")
 page.screenshot(path=str(root/'8001-390-light.png'),full_page=True)
 page.get_by_role('button',name='Move Up: square.webp',exact=True).click()
 assert page.locator('.itp-detail strong').all_text_contents()==['landscape.jpg','square.webp','portrait.png']
 page.get_by_role('button',name='Move Up: square.webp',exact=True).focus()
 page.keyboard.press('Tab');page.keyboard.press('Shift+Tab')
 assert page.get_by_role('button',name='Move Up: square.webp',exact=True).evaluate("e=>getComputedStyle(e).outlineStyle")=='solid'
 b.close()
print('Scoped light-footer, mobile ordering and visible keyboard focus passed.')
