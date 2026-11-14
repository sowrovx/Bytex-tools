"""Target-size QA for both copies. Serve standalone on 8000 and lab on 8001."""
from playwright.sync_api import sync_playwright, expect
from pathlib import Path
import base64,json,re
ROOT=Path(__file__).resolve().parents[1]
reports=[]
with sync_playwright() as p:
 b=p.chromium.launch()
 for port in [8001,8000]:
  page=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
  page.set_default_timeout(60000)
  errors=[];bad=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('response',lambda r:bad.append(r.url) if r.status>=400 else None)
  page.goto(f'http://127.0.0.1:{port}/tools/image-resizer/')
  fixture=page.evaluate('''()=>{let seed=73;const c=document.createElement('canvas');c.width=640;c.height=400;const x=c.getContext('2d'),d=x.createImageData(640,400);for(let i=0;i<d.data.length;i+=4){for(let k=0;k<3;k++){seed=(Math.imul(seed,1664525)+1013904223)>>>0;d.data[i+k]=seed>>>24;}d.data[i+3]=(i/4)%640<80?0:255;}x.putImageData(d,0,0);return c.toDataURL().split(',')[1]}''')
  file={'name':'noise.png','mimeType':'image/png','buffer':base64.b64decode(fixture)}
  small=page.evaluate("()=>{const c=document.createElement('canvas');c.width=64;c.height=32;const x=c.getContext('2d');x.fillStyle='red';x.fillRect(16,0,32,32);return c.toDataURL().split(',')[1]}")
  def upload(f=file):
   page.locator('#file').set_input_files(f);expect(page.locator('#filename')).to_have_text(f['name'])
  def target(value,unit='1000'):
   page.locator('#target-unit').select_option(unit);page.locator('#target-value').fill(str(value))
  def generate(success=True):
   page.locator('#generate').click()
   if success:expect(page.locator('#status')).to_contain_text('Target met:',timeout=60000);expect(page.locator('#result')).to_be_visible()
   else:expect(page.locator('#status')).to_contain_text('Could not meet',timeout=60000);expect(page.locator('#result')).to_be_hidden();assert page.locator('#download').get_attribute('href') is None
  def output():
   return page.evaluate('''async()=>{const i=document.querySelector('#output-preview');await i.decode();const blob=await fetch(i.src).then(r=>r.blob());const c=document.createElement('canvas');c.width=i.naturalWidth;c.height=i.naturalHeight;const x=c.getContext('2d');x.drawImage(i,0,0);return {bytes:blob.size,type:blob.type,width:i.naturalWidth,height:i.naturalHeight,alpha:x.getImageData(0,0,1,1).data[3]}}''')
  upload();page.locator('#limit-size').check();expect(page.locator('#allow-decrease')).not_to_be_checked()
  for mime in ['image/jpeg','image/webp']:
   page.locator('#format').select_option(mime);expect(page.locator('#quality')).to_be_disabled();expect(page.locator('#quality-note')).to_be_visible()
   for label,limit in [('50 KB',50000),('100 KB',100000),('200 KB',200000),('500 KB',500000),('1 MB',1000000)]:
    page.get_by_role('button',name=label,exact=True).click();generate();out=output();assert out['bytes']<=limit and out['type']==mime and out['width']==640 and out['height']==400
    if mime=='image/webp':assert out['alpha']==0
    quality=int(re.search(r'Encoding quality: (\d+)%',page.locator('#output-summary').inner_text())[1])
    if quality<100:
     next_size=page.evaluate('''async ({b64,type,q})=>{const blob=await fetch('data:image/png;base64,'+b64).then(r=>r.blob());const s=await ByteXImage.load(new File([blob],'noise.png',{type:'image/png'}));try{return (await ByteXImage.render(s,{width:640,height:400,type,quality:q,background:'#ffffff'})).blob.size}finally{URL.revokeObjectURL(s.url)}}''',{'b64':fixture,'type':mime,'q':(quality+1)/100});assert next_size>limit
    reports.append({'port':port,'format':mime,'target':limit,'actual':out['bytes'],'quality':quality,'dimensions':[out['width'],out['height']]})
    print(reports[-1],flush=True)
   target(0.075,'1000000');generate();assert output()['bytes']<=75000
   with page.expect_download() as d:page.locator('#download').click()
   assert d.value.suggested_filename==('noise-640x400.jpg' if mime=='image/jpeg' else 'noise-640x400.webp')
   path=Path('/private/tmp')/f'target-{port}-{mime.split("/")[1]}';d.value.save_as(str(path));assert path.stat().st_size==output()['bytes']
  # PNG: original exceeds 50 KB, fail honestly with dimensions fixed; opt-in shrink preserves alpha/ratio.
  page.locator('#format').select_option('image/png');expect(page.locator('#quality-row')).to_be_hidden();expect(page.locator('#png-note')).to_be_visible()
  target(50);generate(False);expect(page.locator('#format')).to_have_value('image/png')
  page.locator('#allow-decrease').check();generate();out=output();assert out['bytes']<=50000 and out['alpha']==0 and out['width']<640 and abs(out['width']/out['height']-1.6)<.02
  reports.append({'port':port,'format':'image/png','target':50000,'actual':out['bytes'],'dimensions':[out['width'],out['height']]})
  # Lossy reduction can also require a smaller canvas, even when ratio lock is off.
  page.locator('#format').select_option('image/jpeg');target(1);page.locator('#lock').uncheck();generate();out=output();assert out['bytes']<=1000 and out['width']<640 and abs(out['width']/out['height']-1.6)<.04
  # A smooth landscape fixture exercises a different image/compression profile.
  gradient=page.evaluate("()=>{const c=document.createElement('canvas');c.width=960;c.height=640;const x=c.getContext('2d');const g=x.createLinearGradient(0,0,960,640);g.addColorStop(0,'#1843fd');g.addColorStop(.5,'#fff9fa');g.addColorStop(1,'#fd1843');x.fillStyle=g;x.fillRect(0,0,960,640);return c.toDataURL().split(',')[1]}")
  page.locator('#reset').click();upload({'name':'landscape.png','mimeType':'image/png','buffer':base64.b64decode(gradient)});page.locator('#limit-size').check();page.locator('#format').select_option('image/jpeg');target(25);page.locator('#width').fill('480');generate();out=output();assert out['bytes']<=25000 and out['width']==480 and out['height']==320
  # Already-small JPG/WebP are also byte-for-byte passthroughs.
  for mime in ['image/jpeg','image/webp']:
   tiny=page.evaluate("(mime)=>{const c=document.createElement('canvas');c.width=64;c.height=32;return c.toDataURL(mime,.8).split(',')[1]}",mime)
   page.locator('#reset').click();upload({'name':'tiny.'+mime.split('/')[1],'mimeType':mime,'buffer':base64.b64decode(tiny)});page.locator('#limit-size').check();generate();assert output()['bytes']==len(base64.b64decode(tiny));expect(page.locator('#output-summary')).to_contain_text('without recompression')
  # Original pass-through and unrealistic targets.
  page.locator('#reset').click();upload({'name':'tiny.png','mimeType':'image/png','buffer':base64.b64decode(small)})
  page.locator('#limit-size').check();generate();out=output();assert out['bytes']==len(base64.b64decode(small));expect(page.locator('#output-summary')).to_contain_text('without recompression')
  actual=page.evaluate("async()=>Array.from(new Uint8Array(await fetch(document.querySelector('#output-preview').src).then(r=>r.arrayBuffer())))");assert bytes(actual)==base64.b64decode(small)
  for mime in ['image/png','image/jpeg','image/webp']:
   page.locator('#format').select_option(mime);page.locator('#allow-decrease').check();target(.001);generate(False)
  # Reset cancels a busy search. Double submits do not launch another worker.
  page.locator('#reset').click();upload();page.locator('#format').select_option('image/webp');page.locator('#limit-size').check();target(.001)
  page.evaluate('''()=>{const RealWorker=Worker;window.workerCount=0;window.Worker=class extends RealWorker{constructor(...a){super(...a);workerCount++}};window.ticks=0;window.tickTimer=setInterval(()=>ticks++,10);}''')
  page.locator('#generate').click();page.locator('#form').evaluate("e=>e.dispatchEvent(new Event('submit',{cancelable:true,bubbles:true}))")
  expect(page.locator('#generate')).to_be_disabled();page.wait_for_timeout(200);assert page.evaluate('ticks')>=5;assert page.evaluate('workerCount')==1
  page.locator('#reset').click();expect(page.locator('#status')).to_have_text('Choose an image to get started.');expect(page.locator('#result')).to_be_hidden();expect(page.locator('#width')).to_be_disabled();page.wait_for_timeout(300);expect(page.locator('#status')).to_have_text('Choose an image to get started.')
  # Changing settings aborts and discards the old result, then permits a fresh job.
  upload();page.locator('#format').select_option('image/webp');page.locator('#limit-size').check();target(.001);page.locator('#generate').click();target(100);expect(page.locator('#generate')).to_be_enabled();generate();assert output()['bytes']<=100000
  # Manual quality and original resize features return when the toggle is off.
  page.locator('#limit-size').uncheck();expect(page.locator('#quality')).to_be_enabled();page.locator('#width').fill('320');expect(page.locator('#height')).to_have_value('200');page.locator('#generate').click();expect(page.locator('#result')).to_be_visible();assert output()['width']==320
  page.evaluate('clearInterval(tickTimer)')
  upload();page.locator('#limit-size').check();page.locator('#format').select_option('image/jpeg');target(50);generate()
  assert not page.locator('#target-value').evaluate("e=>{e.value='0';return e.checkValidity()}");target(50)
  for width in [1440,390,320]:
   page.set_viewport_size({'width':width,'height':900});page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(900);assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
   (ROOT/'tests/screenshots').mkdir(exist_ok=True);page.screenshot(path=str(ROOT/f'tests/screenshots/target-{port}-{width}.png'),full_page=True)
  assert not errors,errors;assert not bad,bad
  print(f'PASS all target-size and cancellation checks on {port}',flush=True);page.close()
 b.close()
(ROOT/'tests/TARGET-SIZE-BYTES.json').write_text(json.dumps(reports,indent=2)+'\n')
