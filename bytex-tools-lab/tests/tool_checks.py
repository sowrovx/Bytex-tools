"""Optional QA only: pip install playwright; playwright install chromium.
Run with a local server at port 8001: python3 tests/browser_checks.py
"""
from playwright.sync_api import sync_playwright, expect
from pathlib import Path
import base64
ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    assert page.goto('http://127.0.0.1:8001/tools/image-resizer/').status==200
    page.evaluate("async()=>{await Promise.all(Array.from(document.images).filter(i=>i.getAttribute('src')).map(i=>{i.loading='eager';return i.decode()}))}")
    fixture=page.evaluate('''async()=>{const c=document.createElement('canvas');c.width=400;c.height=200;const x=c.getContext('2d');x.fillStyle='#FD1843';x.fillRect(100,0,200,200);return c.toDataURL('image/png').split(',')[1];}''')
    image={'name':'sample.photo.png','mimeType':'image/png','buffer':base64.b64decode(fixture)}
    page.locator('#file').set_input_files(image)
    expect(page.locator('#width')).to_have_value('400')
    expect(page.locator('#height')).to_have_value('200')
    expect(page.locator('#quality-row')).to_be_hidden()
    page.locator('#width').fill('200');expect(page.locator('#height')).to_have_value('100')
    page.locator('#height').fill('80');expect(page.locator('#width')).to_have_value('160')
    page.locator('#lock').uncheck();page.locator('#height').fill('70');expect(page.locator('#width')).to_have_value('160')
    page.locator('#lock').check();expect(page.locator('#height')).to_have_value('80')
    for percent,w,h in [('25%',100,50),('50%',200,100),('75%',300,150),('100%',400,200)]:
        page.get_by_role('button',name=percent,exact=True).click()
        expect(page.locator('#width')).to_have_value(str(w));expect(page.locator('#height')).to_have_value(str(h))
    def generate():
        page.locator('#generate').click();expect(page.locator('#result')).to_be_visible()
    def pixels():
        return page.evaluate('''async()=>{const i=document.querySelector('#output-preview');await i.decode();const c=document.createElement('canvas');c.width=i.naturalWidth;c.height=i.naturalHeight;const x=c.getContext('2d');x.drawImage(i,0,0);const b=await fetch(i.src).then(r=>r.blob());return {pixel:Array.from(x.getImageData(0,0,1,1).data),width:i.naturalWidth,height:i.naturalHeight,size:b.size,type:b.type};}''')
    for mime,ext in [('image/png','png'),('image/webp','webp'),('image/jpeg','jpg')]:
        page.locator('#format').select_option(mime)
        if mime=='image/jpeg':page.locator('#background').evaluate("e=>{e.value='#00ff00';e.dispatchEvent(new Event('input',{bubbles:true}));}")
        generate();out=pixels();assert out['width']==400 and out['height']==200 and out['size']>0 and out['type']==mime
        if mime!='image/jpeg':assert out['pixel'][3]==0
        else:assert out['pixel'][1]>245 and out['pixel'][3]==255
        assert str(out['size']) in page.locator('#output-info').inner_text().replace(',','')
        with page.expect_download() as d:page.locator('#download').click()
        assert d.value.suggested_filename==f'sample.photo-400x200.{ext}'
        d.value.save_as('/private/tmp/bytex-'+ext);assert Path('/private/tmp/bytex-'+ext).stat().st_size==out['size']
    page.locator('#width').fill('200');expect(page.locator('#result')).to_be_hidden()
    page.locator('#lock').uncheck();page.locator('#width').fill('8192');page.locator('#height').fill('8192');page.locator('#generate').click();expect(page.locator('#status')).to_contain_text('16 megapixels')
    for bad in ['0','8193','1.5','']:
        page.locator('#width').fill(bad);assert not page.locator('#width').evaluate('e=>e.checkValidity()')
    page.locator('#reset').click();expect(page.locator('#width')).to_be_disabled();expect(page.locator('#result')).to_be_hidden();expect(page.locator('#drop')).to_be_visible()
    for name,data,message in [('bad.svg',b'<svg/>','Unsupported'),('bad.png',b'\x89PNG\r\n\x1a\ncorrupt','corrupt'),('empty.jpg',b'','non-empty'),('big.png',bytes(20*1024*1024+1),'20 MiB')]:
        page.locator('#file').set_input_files({'name':name,'mimeType':'image/png','buffer':data});expect(page.locator('#status')).to_contain_text(message)
    # Real source-size rejection, plus multiple-file rejection.
    huge=page.evaluate("()=>{const c=document.createElement('canvas');c.width=6400;c.height=6400;return c.toDataURL().split(',')[1]}")
    page.locator('#file').set_input_files({'name':'huge.png','mimeType':'image/png','buffer':base64.b64decode(huge)});expect(page.locator('#status')).to_contain_text('40 megapixels')
    page.locator('#drop').evaluate("e=>{const d=new DataTransfer();d.items.add(new File(['x'],'a.png'));d.items.add(new File(['y'],'b.png'));e.dispatchEvent(new DragEvent('drop',{bubbles:true,dataTransfer:d}));}");expect(page.locator('#status')).to_contain_text('one image')
    # Exercise actual drop handler with a browser-created File.
    page.locator('#drop').evaluate('''async(e,b64)=>{const b=await fetch('data:image/png;base64,'+b64).then(r=>r.blob());const d=new DataTransfer();d.items.add(new File([b],'dropped.png',{type:'image/png'}));e.dispatchEvent(new DragEvent('drop',{bubbles:true,dataTransfer:d}));}''',fixture)
    expect(page.locator('#filename')).to_have_text('dropped.png')
    page.locator('#format').select_option('image/jpeg');expect(page.locator('#quality-row')).to_be_visible();expect(page.locator('#background-row')).to_be_visible()
    generate();assert pixels()['pixel'][:3]==[255,255,255]
    # Check resized output, themes, layouts, local assets, and keyboard focus.
    page.get_by_role('button',name='50%',exact=True).click();generate();assert pixels()['width']==200 and pixels()['height']==100
    (ROOT/'tests/screenshots').mkdir(exist_ok=True)
    for viewport in [{'width':1440,'height':1000},{'width':390,'height':844},{'width':320,'height':700}]:
        page.set_viewport_size(viewport)
        for theme in ['dark','light']:
            if ('light' if 'light' in page.locator('body').get_attribute('class').split() else 'dark')!=theme:page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(300);page.locator('.theme-icon').click()
            page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(800)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert page.evaluate("Array.from(document.images).filter(i=>i.offsetParent).every(i=>i.complete&&i.naturalWidth>0)")
            page.screenshot(path=str(ROOT/f"tests/screenshots/{viewport['width']}-{theme}.png"),full_page=True)
    assert page.evaluate("document.fonts.check('16px \\\"Mona Sans\\\"')")
    page.locator('#reset').click();expect(page.locator('#drop')).to_be_focused();page.locator('.theme-icon').focus();page.keyboard.press('Enter');assert 'light' not in page.locator('body').get_attribute('class').split()
    for ext,mime in [('jpg','image/jpeg'),('webp','image/webp')]:
        page.locator('#file').set_input_files({'name':'input.'+ext,'mimeType':mime,'buffer':Path('/private/tmp/bytex-'+ext).read_bytes()})
        expect(page.locator('#filename')).to_have_text('input.'+ext)
        expect(page.locator('#width')).to_have_value('400')
        expect(page.locator('#format')).to_have_value(mime)
        page.locator('#quality').focus();page.keyboard.press('Home');page.keyboard.press('ArrowRight');expect(page.locator('#quality-value')).to_have_text('2%');page.locator('#quality').evaluate("e=>{e.value='75';e.dispatchEvent(new Event('input',{bubbles:true}))}");expect(page.locator('#quality-value')).to_have_text('75%')
        generate();assert pixels()['type']==mime
        page.locator('#reset').click()
    assert not errors,errors
    print('PASS: resizing, width/height ratio lock, unlock/relock, all presets, JPG/PNG/WebP conversion, alpha preservation, JPG white/custom background, actual size, download filenames/bytes, stale-output clearing, reset, file picker/drop, unsupported/corrupt/empty/oversized/multiple inputs, dimension limits, desktop/mobile themes, assets, keyboard focus; no JS errors.')
    browser.close()
