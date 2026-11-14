"""QA only: pip install playwright pymupdf. Serve both projects on 8000/8001.
Uses installed Chromium (or PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH).
Creates labeled fixtures and independently reopens and renders merged downloads.
"""
from pathlib import Path
import os, json, base64, hashlib, shutil
import pymupdf as fitz
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'tests/pdf-merger'; FIX=OUT/'fixtures'
FIX.mkdir(parents=True,exist_ok=True)

def make(name, specs):
    doc=fitz.open()
    for label,w,h,rotation in specs:
        p=doc.new_page(width=w,height=h)
        p.insert_text((36,70),label,fontsize=22)
        p.draw_rect(fitz.Rect(36,100,150,180),color=(1,.094,.263),fill=(1,.094,.263))
        p.set_rotation(rotation)
        if rotation:p.set_cropbox(fitz.Rect(10,10,w-10,h-10))
    doc.save(FIX/name);doc.close()
make('a.pdf',[('A-1 PORTRAIT',420,595,0),('A-2 PORTRAIT',420,595,0)])
make('b.pdf',[('B-1 LANDSCAPE',792,612,0)])
make('c.pdf',[('C-1 ROTATED',300,450,90)])
doc=fitz.open(FIX/'b.pdf');p=doc[0]
pix=fitz.Pixmap(fitz.csRGB,fitz.IRect(0,0,30,20),False);pix.clear_with(0x37)
p.insert_image(fitz.Rect(200,100,320,180),pixmap=pix)
doc.set_metadata({'author':'SOURCE AUTHOR SHOULD NOT COPY','title':'SOURCE TITLE'})
doc.embfile_add('private.txt',b'embedded attachment must not copy')
doc.save(FIX/'image.pdf');doc.close()
for name,kind in [('form.pdf','form'),('annotated.pdf','annotation'),('bookmarks.pdf','bookmark'),('encrypted.pdf','encryption')]:
    doc=fitz.open(FIX/'b.pdf')
    if kind=='form':
        w=fitz.Widget();w.field_name='Meaningful form value';w.field_type=fitz.PDF_WIDGET_TYPE_TEXT;w.rect=fitz.Rect(40,200,250,230);w.field_value='KEEP ME';doc[0].add_widget(w)
    elif kind=='annotation':doc[0].add_text_annot((100,200),'Important comment')
    elif kind=='bookmark':doc.set_toc([[1,'Important bookmark',1]])
    if kind=='encryption':doc.save(FIX/name,encryption=fitz.PDF_ENCRYPT_AES_256,owner_pw='owner-secret',user_pw='password')
    else:doc.save(FIX/name)
    doc.close()
(FIX/'invalid.pdf').write_bytes(b'not a pdf')
(FIX/'corrupt.pdf').write_bytes(b'%PDF-1.7\n1 0 obj << broken >> endobj\n%%EOF')
make('too-many-pages.pdf',[(f'LIMIT-{i}',50,50,0) for i in range(1001)])
# Non-PDF extension and MIME must still parse as PDF.
(FIX/'actual-pdf.bin').write_bytes((FIX/'b.pdf').read_bytes())

integration=ROOT.parent/'bytex-tools-lab'/'tests/pdf-merger/fixtures'
if integration.parent.parent.parent.exists():
    shutil.copytree(FIX,integration,dirs_exist_ok=True)

def expected_pages(names):
    result=[]
    for name in names:
        with fitz.open(FIX/name) as doc:
            for p in doc:
                result.append((p.get_text(),tuple(p.mediabox),tuple(p.cropbox),p.rotation,hashlib.sha256(p.get_pixmap().samples).hexdigest(),len(p.get_images())))
    return result

def verify(path,names):
    wanted=expected_pages(names)
    with fitz.open(path) as doc:
        assert len(doc)==len(wanted)
        assert not doc.metadata.get('author') and not doc.metadata.get('title')
        assert doc.embfile_count()==0
        for p,ref in zip(doc,wanted):
            assert (p.get_text(),tuple(p.mediabox),tuple(p.cropbox),p.rotation,hashlib.sha256(p.get_pixmap().samples).hexdigest(),len(p.get_images()))==ref
    return len(wanted)

reports=[];errors=[];console_errors=[];missing=[];remote=[];failed=[]
with sync_playwright() as pw:
    executable=os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH')
    default=Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'
    if not executable and default.exists():executable=str(default)
    browser=pw.chromium.launch(**({'executable_path':executable} if executable else {}))
    for port in [8000,8001]:
        page=browser.new_page(viewport={'width':1440,'height':1100},accept_downloads=True)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('requestfailed',lambda r:failed.append({'url':r.url,'failure':r.failure}))
        page.on('console',lambda m:console_errors.append(m.text) if m.type=='error' else None)
        page.on('response',lambda r:missing.append(r.url) if r.status>=400 else None)
        page.on('request',lambda r:remote.append(r.url) if not r.url.startswith(('http://127.0.0.1:','blob:','data:')) else None)
        assert page.goto(f'http://127.0.0.1:{port}/tools/pdf-merger/').status==200
        expect(page.get_by_role('heading',name='Merge PDF Files')).to_be_visible()
        def add(names):
            page.locator('#file').set_input_files([str(FIX/n) for n in names])
            expect(page.locator('#drop')).to_be_enabled(timeout=30000)
        def reset():page.locator('#reset').click();expect(page.locator('#result')).to_be_hidden()
        def merge(name,names):
            page.locator('#merge').click();expect(page.locator('#result')).to_be_visible(timeout=30000)
            with page.expect_download() as event:page.locator('#download').click()
            path=OUT/f'{port}-{name}.pdf';event.value.save_as(path)
            assert event.value.suggested_filename.endswith('.pdf')
            count=verify(path,names)
            assert str(path.stat().st_size) in page.locator('#output-info').inner_text().replace(',','')
            return count
        add(['a.pdf','b.pdf']);assert merge('simple',['a.pdf','b.pdf'])==3
        # Adding invalidates the old download immediately.
        add(['c.pdf','image.pdf']);expect(page.locator('#result')).to_be_hidden()
        assert page.locator('#download').get_attribute('href') is None
        # Keyboard reordering retains focus on a usable control.
        page.get_by_role('button',name='Move Up: c.pdf',exact=True).focus();page.keyboard.press('Enter')
        page.get_by_role('button',name='Move Up: c.pdf',exact=True).click()
        assert page.locator('.pdf-detail strong').all_text_contents()==['c.pdf','a.pdf','b.pdf','image.pdf']
        assert merge('reordered',['c.pdf','a.pdf','b.pdf','image.pdf'])==5
        page.get_by_role('button',name='Remove: b.pdf',exact=True).click();expect(page.locator('#result')).to_be_hidden()
        add(['a.pdf']);expect(page.get_by_role('button',name='Keep duplicate: a.pdf',exact=True)).to_be_visible();expect(page.locator('#merge')).to_be_disabled()
        page.get_by_role('button',name='Keep duplicate: a.pdf',exact=True).click()
        merge('duplicate',['c.pdf','a.pdf','image.pdf','a.pdf'])
        reset();add(['a.pdf','a.pdf']);page.get_by_role('button',name='Remove: a.pdf',exact=True).last.click();expect(page.locator('#merge')).to_be_disabled()
        reset();add(['a.pdf','invalid.pdf','corrupt.pdf','encrypted.pdf','form.pdf','annotated.pdf','bookmarks.pdf','b.pdf'])
        assert page.locator('.pdf-row.valid').count()==5
        assert page.locator('.pdf-row.error').count()==3
        for text in ['Invalid or truncated','Corrupt or unsupported','encrypted or password-protected']:
            assert text in page.locator('#files').inner_text(),text
        expect(page.locator('.pdf-row.valid').filter(has_text='bookmarks.pdf')).to_contain_text('Bookmarks will not be included')
        page.get_by_role('button',name='Remove: form.pdf',exact=True).click()
        merge('recovery',['a.pdf','annotated.pdf','bookmarks.pdf','b.pdf'])
        expect(page.locator('#output-notices')).to_contain_text('Bookmarks will not be included')
        # Actual content wins over MIME / filename.
        reset();add(['a.pdf','actual-pdf.bin']);expect(page.locator('#merge')).to_be_enabled()
        # Page limit failure keeps valid selection.
        add(['too-many-pages.pdf']);assert page.locator('.pdf-row.error').count()==1
        merge('page-limit-recovery',['a.pdf','actual-pdf.bin'])
        # Filename normalization, no forced download.
        for raw,wanted in [('report.pdf.pdf','report.pdf'),('../bad:name.PDF','..-bad-name.pdf'),('','bytex-merged.pdf'),('CON','bytex-merged.pdf')]:
            page.locator('#output-name').fill(raw);page.locator('#output-name').blur()
            assert page.locator('#download').get_attribute('download')==wanted,(raw,page.locator('#download').get_attribute('download'))
        reset()
        # Worker failure and cancellation retain input order for retry.
        add(['a.pdf','b.pdf'])
        page.evaluate("""()=>{window.RealWorker=window.Worker;window.Worker=class{constructor(){throw new Error('simulated unavailable worker')}}}""")
        page.locator('#merge').click();expect(page.locator('#status')).to_contain_text('Web Workers are unavailable')
        assert page.locator('.pdf-row.valid').count()==2
        page.evaluate('()=>{window.Worker=window.RealWorker}')
        page.evaluate("""()=>{window.Worker=class{postMessage(){} terminate(){window.cancelTerminated=true;}}}""")
        page.locator('#merge').click();expect(page.locator('#drop')).to_be_disabled();page.locator('#cancel').click()
        expect(page.locator('#status')).to_contain_text('Cancelled');assert page.evaluate('window.cancelTerminated')
        page.evaluate('()=>{window.Worker=window.RealWorker}')
        merge('retry',['a.pdf','b.pdf'])
        # Count and byte limits before parse, using real browser File objects.
        reset()
        page.evaluate("""async()=>{const b=await fetch('/tests/pdf-merger/fixtures/b.pdf').then(r=>r.blob());const d=new DataTransfer();for(let i=0;i<21;i++)d.items.add(new File([b],`copy-${i}.pdf`));const f=document.querySelector('#file');f.files=d.files;f.dispatchEvent(new Event('change'));}""")
        expect(page.locator('#drop')).to_be_enabled(timeout=30000)
        assert page.locator('.pdf-row').count()==20
        expect(page.locator('#status')).to_contain_text('1 files were not added')
        reset()
        page.evaluate("""()=>{const d=new DataTransfer();d.items.add(new File([new Uint8Array(100*1048576+1)],'oversize.pdf'));const f=document.querySelector('#file');f.files=d.files;f.dispatchEvent(new Event('change'));}""")
        expect(page.locator('.pdf-row.error')).to_have_count(1)
        expect(page.locator('#files')).to_contain_text('100 MiB')
        reset()
        # Five 51 MiB inputs: total check reserves bytes synchronously before parsing.
        page.evaluate("""()=>{const d=new DataTransfer();for(let i=0;i<5;i++)d.items.add(new File([new Uint8Array(51*1048576)],`large-${i}.pdf`));const f=document.querySelector('#file');f.files=d.files;f.dispatchEvent(new Event('change'));}""")
        expect(page.locator('#drop')).to_be_enabled(timeout=30000)
        expect(page.locator('#files')).to_contain_text('Total input limit: 250 MiB')
        reset();add(['a.pdf','b.pdf','c.pdf'])
        # Native row drag ordering.
        page.locator('.pdf-row').nth(2).drag_to(page.locator('.pdf-row').nth(0))
        assert page.locator('.pdf-detail strong').all_text_contents()==['c.pdf','a.pdf','b.pdf']
        # Upload drop path.
        reset()
        page.evaluate("""async()=>{const d=new DataTransfer();for(const name of ['a.pdf','b.pdf']){const b=await fetch('/tests/pdf-merger/fixtures/'+name).then(r=>r.blob());d.items.add(new File([b],name));}document.querySelector('#drop').dispatchEvent(new DragEvent('drop',{dataTransfer:d,bubbles:true,cancelable:true}));}""")
        expect(page.locator('#drop')).to_be_enabled(timeout=30000);expect(page.locator('#merge')).to_be_enabled()
        for width in [320,390,1440]:
            page.set_viewport_size({'width':width,'height':1000})
            for theme in ['light','dark']:
                if port==8001:
                    current=page.locator('body').evaluate("e=>e.classList.contains('light')")
                    if current!=(theme=='light'):page.locator('.theme-icon').click()
                else:
                    if page.locator('body').get_attribute('data-theme')!=theme:page.locator('#theme').click()
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(port,width,theme)
                page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(800)
                assert page.locator('.pdf-actions button:not(:disabled)').first.evaluate('e=>e.getBoundingClientRect().height')>=44
                page.screenshot(path=str(OUT/f'{port}-{width}-{theme}.png'),full_page=True)
        # Shared-theme persistence and link navigation.
        page.set_viewport_size({'width':1440,'height':1100})
        page.get_by_role('link',name='← All tools',exact=True).click();expect(page).to_have_url(f'http://127.0.0.1:{port}/tools/')
        page.locator('.tool-card').first.click();expect(page.locator('#limit-size')).to_be_visible()
        image={'name':'regression.png','mimeType':'image/png','buffer':pix.tobytes('png')}
        page.locator('#file').set_input_files(image);expect(page.locator('#controls')).to_be_enabled()
        page.locator('#width').fill('15');expect(page.locator('#height')).to_have_value('10')
        page.locator('#limit-size').check();page.locator('#target-value').fill('100');page.locator('#generate').click()
        expect(page.locator('#result')).to_be_visible(timeout=30000)
        assert '15' in page.locator('#output-info').inner_text()
        if port==8001:
            page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(700)
            page.locator('#menu-top-menu a',has_text='Tools').click();expect(page).to_have_url(f'http://127.0.0.1:{port}/tools/')
            page.locator('.tool-card').last.click()
            page.locator('#menu-top-menu a',has_text='About').first.click();expect(page).to_have_url(f'http://127.0.0.1:{port}/index.html#about')
            page.set_viewport_size({'width':390,'height':900});page.locator('.navbar-menu-btn').click()
            page.locator('#menu-top-menu-1 a[aria-label="Tools"]').click();expect(page).to_have_url(f'http://127.0.0.1:{port}/tools/')
            page.locator('.tool-card').last.click()
            page.locator('.navbar-menu-btn').click();page.keyboard.press('Escape')
            expect(page.locator('.navbar-menu-btn')).to_have_attribute('aria-expanded','false')
        reports.append({'port':port,'checks':'all passed','verified_outputs':6,'browser':browser.version})
        page.close()
    browser.close()
assert not errors,errors
assert not console_errors,(console_errors,failed)
assert not missing,missing
assert not remote,remote
(OUT/'RESULTS.json').write_text(json.dumps({'results':reports,'page_errors':errors,'console_errors':console_errors,'missing_assets':missing,'remote_requests':remote},indent=2))
print(json.dumps(reports))
