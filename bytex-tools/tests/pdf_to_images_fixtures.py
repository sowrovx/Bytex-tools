from pathlib import Path
import pymupdf as fitz
from PIL import Image,ImageDraw
import io,shutil
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'tests/pdf-to-images/fixtures';OUT.mkdir(parents=True,exist_ok=True)
doc=fitz.open()
for n,(w,h) in enumerate([(300,400),(420,260),(300,300),(300,400),(500,400),(180,120)],1):
 p=doc.new_page(width=w,height=h)
 p.draw_rect(fitz.Rect(20,20,w-20,90),fill=[(1,0,0),(0,1,0),(0,0,1),(1,0,1),(0,1,1),(1,.5,0)][n-1])
 p.insert_text((30,65),f'PAGE {n}',fontsize=22,color=(0,0,0))
 p.draw_circle((w/2,h/2),25,color=(0,0,0),fill=(1,1,0))
 im=Image.new('RGB',(60,40),'blue');ImageDraw.Draw(im).text((5,5),'IMAGE',fill='white');buf=io.BytesIO();im.save(buf,format='PNG');p.insert_image(fitz.Rect(30,h-70,110,h-20),stream=buf.getvalue())
 if n==4:p.set_rotation(90)
 if n==5:p.set_cropbox(fitz.Rect(10,10,460,360))
 if n==6:doc.xref_set_key(p.xref,'UserUnit','2')
doc.set_toc([[1,'Harmless bookmark',1]]);doc.embfile_add('note.txt',b'This attachment must not block rendering.');doc.save(OUT/'mixed.pdf');doc.close()
doc=fitz.open();p=doc.new_page(width=240,height=180);p.insert_text((20,40),'TRANSPARENT',fontsize=16);p.draw_rect(fitz.Rect(20,60,100,120),fill=(1,0,0));doc.save(OUT/'transparent.pdf');doc.close()
doc=fitz.open();p=doc.new_page(width=300,height=220);p.insert_text((20,35),'FORM AND ANNOTATIONS');w=fitz.Widget();w.field_name='Name';w.field_type=fitz.PDF_WIDGET_TYPE_TEXT;w.field_value='SAVED VALUE';w.rect=fitz.Rect(20,55,250,90);w.text_fontsize=16;p.add_widget(w);p.add_rect_annot(fitz.Rect(30,110,180,150)).update();p.add_highlight_annot(fitz.Rect(20,20,180,38));doc.save(OUT/'forms.pdf');doc.close()
doc=fitz.open();p=doc.new_page(width=300,height=220);p.insert_font(fontname='embedded',fontfile='/System/Library/Fonts/Supplemental/Arial.ttf');p.insert_text((20,40),'Embedded café résumé',fontsize=17,fontname='embedded');p.insert_text((20,100),'中文 日本語',fontname='china-s',fontsize=24);doc.save(OUT/'fonts.pdf');doc.close()
doc=fitz.open();doc.new_page(width=100,height=100);doc.save(OUT/'encrypted.pdf',encryption=fitz.PDF_ENCRYPT_AES_256,owner_pw='owner',user_pw='secret');doc.save(OUT/'encrypted-empty.pdf',encryption=fitz.PDF_ENCRYPT_AES_256,owner_pw='owner',user_pw='');doc.close()
for name,w,h in [('edge',10000,1),('over-edge',10001,1),('pixels',6000,4000),('over-pixels',6000,4001)]:
 doc=fitz.open();doc.new_page(width=w,height=h);doc.save(OUT/f'{name}.pdf');doc.close()
for name,count in [('large',60),('over-pages',1001)]:
 doc=fitz.open()
 for i in range(count):p=doc.new_page(width=120,height=160);p.insert_text((10,40),f'LARGE {i+1}')
 doc.save(OUT/f'{name}.pdf');doc.close()
for name in ['xfa','missing-appearance','media']:
 doc=fitz.open();p=doc.new_page(width=300,height=200);p.insert_text((20,30),name)
 if name=='xfa':
  stream=doc.get_new_xref();doc.update_object(stream,'<<>>');doc.update_stream(stream,b'<xdp></xdp>');acro=doc.get_new_xref();doc.update_object(acro,f'<< /XFA {stream} 0 R >>');doc.xref_set_key(doc.pdf_catalog(),'AcroForm',f'{acro} 0 R')
 elif name=='missing-appearance':
  w=fitz.Widget();w.field_name='Missing';w.field_type=fitz.PDF_WIDGET_TYPE_TEXT;w.field_value='DATA';w.rect=fitz.Rect(20,50,200,80);p.add_widget(w);ref=next(p.widgets()).xref;doc.xref_set_key(ref,'AP','null')
 else:
  a=doc.get_new_xref();doc.update_object(a,'<< /Type /Annot /Subtype /Screen /Rect [20 20 200 100] >>');doc.xref_set_key(p.xref,'Annots',f'[{a} 0 R]')
 doc.save(OUT/f'{name}.pdf');doc.close()
(OUT/'corrupt.pdf').write_bytes(b'%PDF-1.7\nnot a PDF body');(OUT/'unsupported.pdf').write_text('not a PDF');
shutil.copy2(OUT/'mixed.pdf',OUT/'misleading.dat')
print(OUT)
