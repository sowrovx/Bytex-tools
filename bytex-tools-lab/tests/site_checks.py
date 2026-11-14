"""Full-site integration QA. Start website at localhost:8001 first."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
BASE='http://127.0.0.1:8001'
ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
 b=p.chromium.launch()
 errors=[];missing=[];console=[];failed=[]
 page=b.new_page(viewport={'width':1440,'height':1000})
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('console',lambda m:console.append(m.text) if m.type=='error' else None)
 page.on('response',lambda r:missing.append((r.status,r.url)) if r.status>=400 else None)
 page.on('requestfailed',lambda r:failed.append((r.url,r.failure)))
 page.set_default_timeout(15000)
 def load(path):
  print('Loading '+path,flush=True)
  assert page.goto(BASE+path).status==200
  page.wait_for_load_state('networkidle')
  if path=='/' or path.startswith('/index.html'):expect(page.locator('.loader-wrap')).to_be_hidden(timeout=10000)
 def top():
  page.evaluate('()=>{if(window.ScrollSmoother?.get())ScrollSmoother.get().scrollTo(0,false);else window.scrollTo(0,0)}');page.wait_for_timeout(800)
 def toggle():
  top();page.locator('.theme-icon').click()
 def mobile_menu():
  print('Opening mobile menu',flush=True)
  top();page.locator('.navbar-menu-btn').click();expect(page.locator('.hamenu')).to_have_attribute('aria-hidden','false')
 load('/')
 expect(page.locator('#menu-top-menu').get_by_role('link',name='Tools',exact=True)).to_be_visible()
 page.locator('#menu-top-menu').get_by_role('link',name='About',exact=True).hover()
 expect(page.locator('#menu-top-menu').get_by_role('link',name='About ByteX',exact=True)).to_be_visible()
 # Full-motion homepage animations and both sliders are initialized.
 assert page.evaluate("ScrollSmoother.get()!==undefined")
 assert page.evaluate("ScrollTrigger.getAll().length>0")
 for section,container in [('.testim-style1','.main-slider'),('.blog-style2','.swiper-container')]:
  slider=page.locator(section+' '+container)
  page.evaluate('(s)=>ScrollSmoother.get().scrollTo(s,false,"center center")',section);page.wait_for_timeout(1200)
  before=slider.evaluate('e=>e.swiper.activeIndex')
  page.locator(section+' .swiper-button-next').click()
  page.wait_for_timeout(2200)
  after=slider.evaluate('e=>e.swiper.activeIndex');assert after!=before,(section,before,after)
  page.locator(section+' .swiper-button-prev').focus();page.keyboard.press('Enter');page.wait_for_timeout(2200)
 # Existing newsletter offers a draft only.
 page.locator('#newsletter-email').fill('tester@example.com');page.locator('#newsletter-form button').click()
 expect(page.locator('#newsletter-status')).to_be_visible();assert page.locator('#newsletter-status a').get_attribute('href').startswith('mailto:')
 top();toggle();assert 'light' in page.locator('body').get_attribute('class').split()
 page.locator('#menu-top-menu').get_by_role('link',name='Tools',exact=True).click();expect(page).to_have_url(BASE+'/tools/image-resizer/')
 assert 'light' in page.locator('body').get_attribute('class').split()
 assert page.evaluate("localStorage.getItem('bytex-theme')")=='light'
 assert not page.evaluate("!!window.gsap || !!window.Swiper")
 # Every tool-page homepage section link resolves to the homepage and a real ID.
 links=page.locator('a[href*="index.html#"]').evaluate_all('es=>es.map(e=>e.getAttribute("href"))')
 home_ids=page.evaluate("async()=>{const h=await fetch('../../index.html').then(r=>r.text());return Array.from(new DOMParser().parseFromString(h,'text/html').querySelectorAll('[id]')).map(e=>e.id)}")
 assert all(link.split('#')[1] in home_ids for link in links)
 toggle();assert 'light' not in page.locator('body').get_attribute('class').split()
 page.locator('#menu-top-menu').get_by_role('link',name='About',exact=True).hover()
 page.locator('#menu-top-menu').get_by_role('link',name='About ByteX',exact=True).click();expect(page).to_have_url(BASE+'/index.html#about');expect(page.locator('.loader-wrap')).to_be_hidden(timeout=10000)
 page.wait_for_timeout(2400);assert page.locator('#about').bounding_box()['y']<200
 assert 'light' not in page.locator('body').get_attribute('class').split()
 # Mobile: submenu, focus trapping, Escape, Tools navigation and homepage return.
 page.set_viewport_size({'width':390,'height':844});load('/')
 mobile_menu();page.locator('#menu-top-menu-1').get_by_role('link',name='About',exact=True).click()
 expect(page.locator('#menu-top-menu-1').get_by_role('link',name='About ByteX',exact=True)).to_be_visible()
 page.locator('.close-menu').focus();page.keyboard.press('Shift+Tab');assert page.evaluate("document.querySelector('.hamenu').contains(document.activeElement)")
 page.keyboard.press('Escape');expect(page.locator('.hamenu')).to_have_attribute('aria-hidden','true');expect(page.locator('.navbar-menu-btn')).to_be_focused()
 mobile_menu();page.locator('#menu-top-menu-1').get_by_role('link',name='Tools',exact=True).click();expect(page).to_have_url(BASE+'/tools/image-resizer/')
 mobile_menu();page.keyboard.press('Escape');expect(page.locator('.hamenu')).to_have_attribute('aria-hidden','true')
 toggle();mobile_menu();page.locator('#menu-top-menu-1').get_by_role('link',name='Home',exact=True).click();page.locator('#menu-top-menu-1').get_by_role('link',name='Back to top',exact=True).click();expect(page).to_have_url(BASE+'/index.html#top');expect(page.locator('.loader-wrap')).to_be_hidden(timeout=10000)
 assert 'light' in page.locator('body').get_attribute('class').split()
 print('Mobile navigation passed',flush=True)
 # Screenshot and asset checks in both layouts and themes.
 (ROOT/'tests/screenshots').mkdir(exist_ok=True)
 for width in [1440,390,320]:
  page.set_viewport_size({'width':width,'height':900})
  for path,name in [('/','home'),('/tools/image-resizer/','tool')]:
   load(path)
   for light in [False,True]:
    if ('light' in page.locator('body').get_attribute('class').split())!=light:toggle()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,name)
    # Scroll the entire homepage to trigger lazy asset requests and reveal scripts.
    if name=='home':
     for y in range(0,int(page.evaluate('document.documentElement.scrollHeight')),700):page.evaluate('(y)=>window.scrollTo(0,y)',y);page.wait_for_timeout(40)
    page.wait_for_load_state('networkidle');top();page.wait_for_timeout(700);page.screenshot(path=str(ROOT/f'tests/screenshots/{name}-{width}-{"light" if light else "dark"}.png'),full_page=True)
    assert page.evaluate("Array.from(document.images).filter(i=>i.getAttribute('src')&&i.complete).every(i=>i.naturalWidth>0)")
 # Reduced motion remains operational.
 page.emulate_media(reduced_motion='reduce');load('/');assert page.evaluate("ScrollSmoother.get()===undefined")
 assert not errors,errors
 assert not missing,missing
 assert not console,(console,failed)
 assert not failed,failed
 print('PASS: full-motion/reduced-motion homepage; desktop/mobile menus and dropdowns; focus trap/Escape; navigation both directions and homepage section targets; shared persistent themes; sliders next/previous with keyboard; newsletter draft; desktop/mobile layout and lazy assets; no console errors, failed requests, or missing assets.')
 b.close()
