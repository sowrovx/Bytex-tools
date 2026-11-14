import {DocumentSession,friendly} from './document.js';
import {LIMITS,dimensions,workload,basename} from './settings.js';
import {parseSelection,formatSelection} from '../pdf-splitter/selection.js';
import {size} from '../pdf-splitter/files.js';
import {Previews} from './previews.js';
import {startExport} from './export.js';
const $=id=>document.getElementById('pti-'+id);
let session=null,previews=null,source=null,selected=new Set(),active=1,revision=0,phase='',job=null,outputURL=null,largeController=null,largeToken=0,previewRevision=0,returnFocus=null;
$('form').addEventListener('submit',e=>e.preventDefault());
const say=s=>{$('status').textContent=s;};
const pages=()=>[...selected].sort((a,b)=>a-b);
const settings=()=>({format:$('format').value,dpi:Number($('dpi').value==='custom'?($('custom-dpi').value.trim()||NaN):$('dpi').value),quality:Number($('quality').value)/100,transparent:$('transparent').checked});
function invalidate(){if(outputURL)URL.revokeObjectURL(outputURL);outputURL=null;$('download').removeAttribute('href');$('result').hidden=true;$('result-image').removeAttribute('src');$('output-info').textContent='';}
function controls(){
 $('drop').disabled=$('file').disabled=false;
 const ready=Boolean(source&&session?.pdf),busy=Boolean(phase);$('settings').disabled=!ready||busy;$('selection-controls').disabled=!ready||busy;
 $('custom-wrap').hidden=$('dpi').value!=='custom';$('quality-wrap').hidden=$('format').value!=='jpg';$('quality-value').textContent=$('quality').value+'%';$('transparent').disabled=!ready||busy||$('format').value!=='png';
 $('quality').disabled=!ready||busy||$('format').value!=='jpg';$('base').disabled=!ready||busy;
 $('selected').textContent=`${selected.size} of ${session?.views.length||0} pages selected`;
 $('cancel').hidden=phase!=='export';$('convert').disabled=!ready||busy||!selected.size;
 for(const button of $('grid').querySelectorAll('button,input'))button.disabled=busy;
 let error='';
 if(ready){try{const s=settings(),d=dimensions(session.views[active-1],s),pixels=workload(session.views,pages(),s);$('dimensions').textContent=`Page ${active}: ${d.width.toLocaleString()} × ${d.height.toLocaleString()} px · Selected output: ${(pixels/1e6).toFixed(2)} megapixels (about ${Math.ceil(pixels*4/1048576)} MiB of RGBA pixels across pages, before overhead).`;}catch(e){error=e.message;}}
 else $('dimensions').textContent='Choose a PDF to see output dimensions.';
 $('settings-error').textContent=error;if(error)$('convert').disabled=true;
}
function syncSelection(){invalidate();$('range').value=formatSelection(pages());$('range-error').textContent='';for(const card of $('grid').children){const yes=selected.has(+card.dataset.page);card.classList.toggle('selected',yes);card.querySelector('input').checked=yes;}controls();}
function buildGrid(){
 $('grid').replaceChildren();for(let n=1;n<=session.views.length;n++){
  const card=document.createElement('article');card.className='pti-card';card.dataset.page=n;
  const label=document.createElement('label'),input=document.createElement('input');input.type='checkbox';input.setAttribute('aria-label',`Select page ${n}`);
  const title=document.createElement('strong');title.textContent=`Page ${n}`;const thumb=document.createElement('span');thumb.className='pti-thumb';thumb.textContent='Scroll to preview';thumb.setAttribute('aria-hidden','true');
  input.onchange=()=>{active=n;input.checked?selected.add(n):selected.delete(n);syncSelection();};label.append(input,title,thumb);
  const enlarge=document.createElement('button');enlarge.type='button';enlarge.textContent='Enlarge preview';enlarge.setAttribute('aria-label',`Enlarge preview of page ${n}`);enlarge.onclick=()=>enlargePage(n,enlarge);card.append(label,enlarge);$('grid').append(card);
 }
 previews=new Previews(session,$('grid'),settings);
}
async function refreshPreviews(){
 const token=++previewRevision,previous=previews;previews=null;
 if(previous){await previous.pause();previous.destroy();}
 if(token!==previewRevision||phase||!source)return;
 previews=new Previews(session,$('grid'),settings);
}
function closeLarge(){largeToken++;largeController?.abort();largeController=null;$('large-canvas').width=$('large-canvas').height=0;if($('dialog').open)$('dialog').close();if(!phase)previews?.resume();returnFocus?.focus();}
async function enlargePage(n,button){
 if(phase||!source)return;active=n;controls();returnFocus=button;const token=++largeToken;
 $('large-title').textContent=`Page ${n} — enlarged preview`;$('large-status').textContent='Rendering preview…';$('dialog').showModal();$('close-preview').focus();
 await previews?.pause();if(token!==largeToken)return;
 largeController=new AbortController();const timer=setTimeout(()=>largeController?.abort(),20000);
 try{await session.render(n,$('large-canvas'),settings(),{maxWidth:1000,maxHeight:1100,maxPixels:LIMITS.largePixels,signal:largeController.signal});if(token===largeToken)$('large-status').textContent='Scaled preview. Export renders directly from the PDF at your chosen resolution.';}
 catch(e){if(token===largeToken)$('large-status').textContent='Preview unavailable. Try a lower export resolution or re-export the PDF.';}
 finally{clearTimeout(timer);}
}
function release(){revision++;previewRevision++;job?.cancel();job=null;closeLarge();previews?.destroy();previews=null;session?.destroy();session=null;source=null;selected.clear();phase='';active=1;invalidate();$('grid').replaceChildren();$('range').value='';$('range-error').textContent='';$('file-info').textContent='No PDF selected.';$('notices').textContent='';$('file').value='';controls();}
function reset(){release();$('form').reset();controls();say('Choose a PDF to get started.');$('drop').focus();}
async function load(file){
 release();if(!file)return;const token=revision,current=session=new DocumentSession();phase='load';controls();say('Loading PDF');let timer;
 try{
  const timed=new Promise((_,reject)=>{timer=setTimeout(()=>{current.destroy();reject(new Error('PDF loading reached its two-minute limit. Try a smaller or re-exported PDF.'));},LIMITS.deadline);});
  await Promise.race([current.open(file,message=>{if(token===revision)say(message);}),timed]);
  if(token!==revision)return;source=file;active=1;phase='';$('base').value=basename(file.name);$('file-info').textContent=`${file.name} · ${size(file.size)} · ${current.views.length} pages`;
  $('notices').textContent=[...current.notices].join(' ');buildGrid();controls();say('PDF ready. Select the pages you want to convert.');
 }catch(error){if(token===revision){current.destroy();session=null;phase='';controls();say(friendly(error));}}
 finally{clearTimeout(timer);}
}
$('file').onchange=e=>{const list=e.target.files;if(list.length)load(list[0]);};$('drop').onclick=$('another').onclick=()=>$('file').click();
for(const type of ['dragover','dragenter'])$('drop').addEventListener(type,e=>{e.preventDefault();$('drop').classList.add('dragging');});
for(const type of ['dragleave','drop'])$('drop').addEventListener(type,e=>{e.preventDefault();$('drop').classList.remove('dragging');});
$('drop').addEventListener('drop',e=>{if(e.dataTransfer.files.length!==1){say('Choose one PDF at a time. Your current document has been kept.');return;}load(e.dataTransfer.files[0]);});
document.addEventListener('dragover',e=>e.preventDefault());document.addEventListener('drop',e=>e.preventDefault());
$('all').onclick=()=>{selected=new Set(session.views.map((_,i)=>i+1));syncSelection();};$('none').onclick=()=>{selected.clear();syncSelection();};
$('range').oninput=()=>{invalidate();$('range-error').textContent='Apply Selection to use these page numbers.';};
$('apply').onclick=()=>{try{const next=parseSelection($('range').value,session.views.length);selected=new Set(next);active=next[0];syncSelection();say(`${next.length} pages selected in document order.`);}catch(error){$('range-error').textContent=error.message;}};
$('settings').addEventListener('input',()=>{invalidate();controls();refreshPreviews();});$('base').oninput=invalidate;
$('reset').onclick=$('start-over').onclick=reset;$('close-preview').onclick=closeLarge;$('dialog').addEventListener('cancel',e=>{e.preventDefault();closeLarge();});
$('convert-again').onclick=()=>{invalidate();say('Document, selection and settings retained. Convert again when ready.');$('convert').focus();};
$('cancel').onclick=()=>job?.cancel();
$('convert').onclick=async()=>{
 if(phase||!selected.size||!source)return;const token=revision,s=settings(),chosen=pages(),base=basename($('base').value);invalidate();phase='export';controls();previewRevision++;
 let cancelledBeforeStart=false;job={cancel(){cancelledBeforeStart=true;}};
 const old=previews;await old?.pause();if(token!==revision)return;
 if(cancelledBeforeStart){phase='';job=null;controls();old?.resume();say('Conversion cancelled. Your document and selection are retained.');return;}
 const current=startExport(session,chosen,s,base,message=>{if(token===revision)say(message);});job=current;
 try{const result=await current.promise;if(token!==revision)return;outputURL=URL.createObjectURL(result.blob);const single=result.items.length===1,item=result.items[0];
  $('download').href=outputURL;$('download').download=single?item.name:`${base}-images.zip`;$('download').textContent=single?'Download Image':'Download ZIP';
  $('result-image').hidden=!single;if(single)$('result-image').src=outputURL;
  $('output-info').textContent=single?`Source page ${item.page} · ${item.width.toLocaleString()} × ${item.height.toLocaleString()} px · ${s.format.toUpperCase()} · ${size(result.blob.size)}`:`${result.items.length} images · ZIP · ${size(result.blob.size)}`;
  $('output-summary').textContent=`${s.dpi} DPI pixel resolution · ${s.format.toUpperCase()}${s.format==='jpg'?` · ${Math.round(s.quality*100)}% quality`:''} · ${s.format==='png'&&s.transparent?'Transparent where unpainted':'White background'} · Source page order`;
  $('result').hidden=false;say('Conversion complete. Review your result, then download.');
 }catch(error){if(token===revision)say(friendly(error));}
 finally{if(token===revision){phase='';job=null;controls();if(previews)previews.resume();else refreshPreviews();}}
};
window.addEventListener('pagehide',release);window.addEventListener('pageshow',e=>{if(e.persisted)reset();});controls();
