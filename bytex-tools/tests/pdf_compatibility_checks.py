"""Broader compatibility regression. QA dependencies: Playwright, PyMuPDF; serve 8000/8001."""
from pathlib import Path
import hashlib,json,shutil
import pymupdf as fitz
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'tests/pdf-merger';FIX=OUT/'fixtures'
FIX.mkdir(parents=True,exist_ok=True)
def simple(label):
 d=fitz.open();p=d.new_page(width=420,height=595);p.insert_text((36,70),label,fontsize=20);return d
for size in [3000,5000]:
 d=simple(f'SMALL PDF {size} BYTES');b=d.tobytes();d.close();assert len(b)<size
 i=b.rfind(b'%%EOF');b=b[:i]+b'%'+b'x'*(size-len(b)-2)+b'\n'+b[i:]
 assert len(b)==size;(FIX/f'small-{size}.pdf').write_bytes(b)
d=simple('FORMS AND ANNOTATIONS');d.new_page(width=595,height=420).insert_text((40,50),'INTERNAL LINK TARGET')
first=d[0]
w=fitz.Widget();w.field_name='Full name';w.field_value='VISIBLE FORM VALUE';w.field_type=fitz.PDF_WIDGET_TYPE_TEXT;w.rect=fitz.Rect(40,100,290,135);w.text_font='Helv';w.text_fontsize=14;first.add_widget(w)
first.insert_link({'kind':fitz.LINK_URI,'from':fitz.Rect(40,200,180,225),'uri':'https://example.com/lecture'})
first.insert_link({'kind':fitz.LINK_GOTO,'from':fitz.Rect(40,240,180,265),'page':1,'to':fitz.Point(0,0)})
first.insert_link({'kind':fitz.LINK_GOTO,'from':fitz.Rect(40,275,180,290),'page':1})
first=d.reload_page(first)
named_link=first.get_links()[-1]['xref']
d.xref_set_key(named_link,'A','<< /S /GoTo /D (lecture-target) >>')
d.xref_set_key(named_link,'Dest','null')
d.xref_set_key(d.pdf_catalog(),'Names',f'<< /Dests << /Names [(lecture-target) [{d[1].xref} 0 R /Fit]] >> >>')
first.add_text_annot((300,200),'PRESERVED COMMENT')
a=first.add_highlight_annot(fitz.Rect(35,50,310,75));a.update()
first.add_stamp_annot(fitz.Rect(40,300,180,360),stamp=0)
d.set_toc([[1,'Visible chapter',1],[1,'Destination',2]])
d.xref_set_key(d.pdf_catalog(),'OpenAction',f'[{d[0].xref} 0 R /Fit]')
d.save(FIX/'compat-features.pdf');d.close()
for index,enabled in [(1,False),(2,True)]:
 d=simple(f'LAYER DOCUMENT {index}');oc=d.add_ocg('Lecture layer',on=enabled)
 d[0].insert_text((40,150),'LAYER CONTENT',fontsize=20,oc=oc)
 d.save(FIX/f'compat-layer-{index}.pdf');d.close()
d=simple('SCRIPTED DOCUMENT STATIC CONTENT');d.xref_set_key(d.pdf_catalog(),'OpenAction','<< /S /JavaScript /JS (app.alert) >>');d.save(FIX/'compat-script.pdf');d.close()
shutil.copytree(FIX,ROOT.parent/'bytex-tools-lab/tests/pdf-merger/fixtures',dirs_exist_ok=True)
def pageinfo(p):return (tuple(p.mediabox),tuple(p.cropbox),p.rotation,hashlib.sha256(p.get_pixmap().samples).hexdigest())
results=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=str(Path.home()/'Library/Caches/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-mac-arm64/chrome-headless-shell'))
 for port in [8000,8001]:
  page=browser.new_page(accept_downloads=True);errors=[];failed=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('requestfailed',lambda r:failed.append({'url':r.url,'failure':r.failure}))
  page.goto(f'http://127.0.0.1:{port}/tools/pdf-merger/')
  def add(names):
   page.locator('#file').set_input_files([str(FIX/n) for n in names]);expect(page.locator('#drop')).to_be_enabled(timeout=30000)
  def merge(label,names):
   add(names)
   assert page.locator('.pdf-row.error').count()==0,page.locator('#files').inner_text()
   expect(page.locator('#merge')).to_be_enabled();page.locator('#merge').click();expect(page.locator('#result')).to_be_visible(timeout=30000)
   with page.expect_download() as event:page.locator('#download').click()
   path=OUT/f'{port}-compat-{label}.pdf';event.value.save_as(path);return path
  names=['small-3000.pdf','small-5000.pdf'];path=merge('tiny',names)
  with fitz.open(path) as out:
   assert len(out)==2
   for i,n in enumerate(names):
    with fitz.open(FIX/n) as src:assert pageinfo(out[i])==pageinfo(src[0]) and out[i].get_text()==src[0].get_text()
  page.locator('#clear').click()
  names=['small-3000.pdf','compat-features.pdf','compat-layer-1.pdf','compat-layer-2.pdf','compat-script.pdf']
  path=merge('features',names)
  notes=page.locator('#output-notices').inner_text()
  for word in ['flattened','Bookmarks','layers','actions']:assert word in notes,(word,notes)
  with fitz.open(path) as out:
   assert len(out)==6
   offset=0
   for n in names:
    with fitz.open(FIX/n) as src:
     for original in src:
      actual=out[offset]
      assert pageinfo(actual)[:3]==pageinfo(original)[:3],(n,offset)
      if n=='compat-features.pdf' and original.number==0:
       # Flattening changes text antialiasing slightly; differences must stay inside the widget rectangle.
       a=actual.get_pixmap();b=original.get_pixmap();sa=a.samples;sb=b.samples
       changed=[i//3 for i in range(0,len(sa),3) if sa[i:i+3]!=sb[i:i+3]]
       assert len(changed)<a.width*a.height*.01
       assert all(40<=i%a.width<=290 and 100<=i//a.width<=135 for i in changed)
      else:assert pageinfo(actual)==pageinfo(original),(n,offset)
      # Flattened widget text joins page text, and its original value must survive.
      if n=='compat-features.pdf' and original.number==0:
       assert 'VISIBLE FORM VALUE' in actual.get_text()
       assert not list(actual.widgets() or [])
       annots=list(actual.annots() or []);assert len(annots)==3
       assert any(a.info.get('content')=='PRESERVED COMMENT' for a in annots)
       links=actual.get_links();assert len(links)==3
       assert any(a.get('uri')=='https://example.com/lecture' for a in links)
       assert sum(a.get('page')==2 for a in links)==2,links
      else:assert actual.get_text()==original.get_text()
      offset+=1
   assert len(out.get_ocgs())==2
   assert not out.get_toc()
  page.locator('#clear').click();add(['encrypted.pdf','invalid.pdf','corrupt.pdf'])
  expect(page.locator('.pdf-row.error')).to_have_count(3)
  assert not errors,errors
  results.append({'port':port,'small_pdf_bytes':[3000,5000],'tiny_output_pages':2,'features_output_pages':6,'rendering_and_geometry':'exact outside form field; field-only antialiasing differences under 1% of page','form_value_and_static_flattening':'passed','comments_highlights_stamps_and_external_internal_links':'passed','layer_default_visibility':'passed','opening_instructions_and_scripts':'accepted with notices; actions omitted','page_errors':errors,'failed_requests':failed})
  page.close()
 browser.close()
(OUT/'COMPATIBILITY-RESULTS.json').write_text(json.dumps(results,indent=2));print(json.dumps(results))
