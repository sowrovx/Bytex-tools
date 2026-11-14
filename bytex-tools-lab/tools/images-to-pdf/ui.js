import './layout.js';
import './image-codec.js';
import {startJob} from './jobs.js';
import {LayoutPreview} from './preview.js';
import {safeName,size} from '../pdf-splitter/files.js';
const $=id=>document.getElementById(id),limits=ByteXImageCodec.LIMITS;
let rows=[],nextID=0,revision=0,busy=false,phase='',job=null,outputURL=null,activeID=null,draggedID=null,previewToken=0;
const preview=new LayoutPreview($('itp-preview'));
const valid=()=>rows.filter(r=>r.state==='valid'),active=()=>rows.filter(r=>r.file);
const totalPixels=()=>active().reduce((n,r)=>n+(r.info?.pixels||0),0);
const conversionBytes=()=>active().reduce((n,r)=>n+(r.prepared?.size||0),0);
const say=message=>{$('itp-status').textContent=message;};
function settings(){return {size:$('itp-size').value,orientation:$('itp-orientation').value,margin:Number($('itp-margin').value==='custom'?($('itp-custom-margin').value.trim()===''?NaN:$('itp-custom-margin').value):$('itp-margin').value),background:$('itp-background').value};}
function invalidate(){if(outputURL)URL.revokeObjectURL(outputURL);outputURL=null;$('itp-download').removeAttribute('href');$('itp-result').hidden=true;$('itp-output-info').textContent='';$('itp-output-summary').textContent='';$('itp-output-notices').textContent='';}
function geometryError(){try{const values=settings();ByteXImageLayout.validate(values);for(const row of valid())ByteXImageLayout.calculate(row.info,values);return '';}catch(error){return error.message;}}
function controls(){
  const ready=valid(),values=settings();
  $('itp-settings').disabled=busy;$('itp-orientation').disabled=busy||values.size==='image';
  $('itp-custom-wrap').hidden=$('itp-margin').value!=='custom';
  $('itp-custom-margin').disabled=busy||$('itp-margin').value!=='custom';
  for(const id of ['itp-drop','itp-add','itp-file','itp-output-name'])$(id).disabled=busy;
  $('itp-clear').disabled=busy||!rows.length;
  $('itp-cancel').hidden=!busy||phase!=='generate';
  const error=geometryError();$('itp-layout-error').textContent=error;
  $('itp-generate').disabled=busy||!ready.length||rows.some(r=>r.state==='duplicate')||Boolean(error);
  $('itp-totals').textContent=`${ready.length} ready images · ${active().length} selected · ${size(active().reduce((n,r)=>n+r.size,0))} · ${(totalPixels()/1e6).toFixed(2)} megapixels`;
  const position=ready.findIndex(r=>r.id===activeID);
  $('itp-previous').disabled=busy||position<=0;$('itp-next').disabled=busy||position<0||position>=ready.length-1;
  for(const item of $('itp-images').children){
    const row=rows.find(r=>r.id===Number(item.dataset.id));item.classList.toggle('previewing',row?.id===activeID);item.draggable=!busy&&row?.state==='valid';
    for(const button of item.querySelectorAll('button'))button.disabled=busy||button.dataset.boundary==='true';
  }
}
function action(label,command,row,disabled=false){
  const button=document.createElement('button');button.type='button';button.textContent=label;button.dataset.action=command;
  button.dataset.boundary=String(disabled);button.setAttribute('aria-label',`${label}: ${row.name}`);button.disabled=busy||disabled;
  button.onclick=()=>change(row.id,command);return button;
}
function renderList(focus){
  $('itp-images').replaceChildren();const ready=valid();let position=0;
  for(const row of rows){
    const li=document.createElement('li');li.className=`itp-row ${row.state}`;li.dataset.id=row.id;
    const number=document.createElement('span');number.className='itp-position';number.textContent=row.state==='valid'?String(++position).padStart(2,'0'):'—';
    const thumb=document.createElement(row.state==='valid'?'button':'div');thumb.className='itp-thumb';
    if(thumb.tagName==='BUTTON'){thumb.type='button';thumb.dataset.action='preview';thumb.setAttribute('aria-label',`Inspect page: ${row.name}`);thumb.onclick=()=>{activeID=row.id;updatePreview();controls();};}
    if(row.url){const img=document.createElement('img');img.src=row.url;img.alt='';thumb.append(img);}else thumb.textContent=row.state==='reading'?'Reading…':'Image unavailable';
    const detail=document.createElement('div');detail.className='itp-detail';const title=document.createElement('strong');title.textContent=row.name;
    const info=document.createElement('p');info.className='fine';info.textContent=`${size(row.size)}${row.info?` · ${row.info.width.toLocaleString()} × ${row.info.height.toLocaleString()} px (oriented)`:''}`;
    const note=document.createElement('p');note.className='itp-note';
    note.textContent=row.state==='reading'?'Validating image…':row.state==='duplicate'?'Likely duplicate. Keep this copy or remove it before generating.':row.message||'Ready';
    if(row.info?.notices.length)note.textContent+=' '+row.info.notices.join(' ');
    detail.append(title,info,note);
    const actions=document.createElement('div');actions.className='itp-actions';
    if(row.state==='valid'){const index=ready.indexOf(row);actions.append(action('Move Up','up',row,index===0),action('Move Down','down',row,index===ready.length-1));}
    if(row.state==='duplicate')actions.append(action('Keep duplicate','keep',row));
    actions.append(action('Remove','remove',row));li.append(number,thumb,detail,actions);
    li.addEventListener('dragstart',e=>{if(busy||row.state!=='valid'){e.preventDefault();return;}draggedID=row.id;e.dataTransfer.setData('text/plain',String(row.id));e.dataTransfer.effectAllowed='move';});
    li.addEventListener('dragover',e=>{if(!busy&&draggedID!==null&&row.state==='valid'){e.preventDefault();e.dataTransfer.dropEffect='move';}});
    li.addEventListener('drop',e=>{
      if(busy||draggedID===null||row.state!=='valid')return;e.preventDefault();e.stopPropagation();
      const from=rows.findIndex(r=>r.id===draggedID),to=rows.indexOf(row);
      if(from<0||from===to)return;
      const [moved]=rows.splice(from,1);rows.splice(to,0,moved);draggedID=null;invalidate();renderList();updatePreview();say('Image order updated. Generate again to create a current PDF.');
    });
    li.addEventListener('dragend',()=>{draggedID=null;});$('itp-images').append(li);
  }
  controls();
  if(focus){const item=$('itp-images').querySelector(`[data-id="${focus.id}"]`),button=item?.querySelector(`[data-action="${focus.command}"]`);(button&&!button.disabled?button:item?.querySelector('.itp-actions button:not(:disabled)'))?.focus();}
}
function dispose(row){if(row.url)URL.revokeObjectURL(row.url);row.file=row.thumb=row.prepared=null;row.url=null;}
function change(id,command){
  if(busy)return;const index=rows.findIndex(r=>r.id===id);if(index<0)return;
  invalidate();const row=rows[index],ready=valid(),position=ready.indexOf(row);
  if(command==='remove'){dispose(row);rows.splice(index,1);}
  if(command==='keep'){row.state='valid';row.message='Duplicate kept by you.';}
  const other=command==='up'?ready[position-1]:command==='down'?ready[position+1]:null;
  if(other){const target=rows.indexOf(other);[rows[index],rows[target]]=[rows[target],rows[index]];}
  if(!valid().some(r=>r.id===activeID))activeID=valid()[0]?.id??null;
  renderList(command==='remove'?null:{id,command});updatePreview();say('Image list updated. Generate again for a current PDF.');
  if(command==='remove')($('itp-images').querySelector('.itp-actions button:not(:disabled)')||$('itp-add')).focus();
}
async function updatePreview(){
  const token=++previewToken,ready=valid();if(!ready.some(r=>r.id===activeID))activeID=ready[0]?.id??null;
  const index=ready.findIndex(r=>r.id===activeID),row=ready[index];
  $('itp-page-label').textContent=row?`Layout preview · Page ${index+1} of ${ready.length}`:'Layout preview';
  $('itp-preview-name').textContent=row?.name||'';
  $('itp-preview-empty').hidden=Boolean(row);$('itp-preview').hidden=!row;
  if(!row){preview.clear();$('itp-preview-info').textContent='Choose an image to inspect its page layout.';return;}
  try{
    const values=settings();const layout=await preview.show(row,values);if(token!==previewToken||!layout)return;
    const unit=ByteXImageLayout.PT_PER_MM;
    $('itp-preview-info').textContent=`${(layout.pageWidth/unit).toFixed(1)} × ${(layout.pageHeight/unit).toFixed(1)} mm · ${layout.orientation} · ${values.margin} mm margins.${layout.notice?' '+layout.notice:''}`;
  }catch(error){if(token===previewToken){preview.clear();$('itp-preview').hidden=true;$('itp-preview-info').textContent=error.message;}}
}
async function add(files){
  if(busy||!files.length)return;
  const selected=Array.from(files),token=revision;invalidate();busy=true;phase='read';
  const slots=Math.max(0,limits.files-active().length),skipped=Math.max(0,selected.length-slots),batch=[];
  for(const file of selected.slice(0,slots)){
    const row={id:++nextID,file,name:file.name,size:file.size,state:'reading'};
    if(!file.size||file.size>limits.fileBytes){row.state='error';row.message='Each image must be nonempty and no larger than 20 MiB.';row.file=null;}
    else if(active().reduce((n,r)=>n+r.size,0)+file.size>limits.totalBytes){row.state='error';row.message='Combined input limit: 100 MiB. Remove images and add this file again.';row.file=null;}
    rows.push(row);if(row.state==='reading')batch.push(row);
  }
  renderList();
  for(const row of batch){
    if(token!==revision)return;say(`Reading image: ${row.name}`);
    const current=startJob({type:'inspect',file:row.file,remainingPixels:limits.totalPixels-totalPixels()},say);job=current;
    try{
      const result=await current.promise;if(token!==revision)return;
      const {thumb,prepared,...info}=result;
      if(conversionBytes()+(prepared?.size||0)>limits.totalConversions)throw new Error('Converted-image cache exceeds 100 MiB. Remove images or resize this source before adding it.');
      row.info=info;row.thumb=thumb;row.prepared=prepared;row.url=URL.createObjectURL(thumb);
      const duplicate=rows.some(r=>r!==row&&r.info&&(r.info.hash===info.hash||(r.name===row.name&&r.size===row.size&&r.file?.lastModified===row.file.lastModified)));
      row.state=duplicate?'duplicate':'valid';
    }catch(error){if(token!==revision)return;row.state='error';row.message=error.message;dispose(row);}
    finally{if(token===revision)job=null;}
    renderList();
  }
  if(token!==revision)return;
  busy=false;phase='';$('itp-file').value='';renderList();updatePreview();
  say(`${skipped?`${skipped} images were not added: maximum 50 selected images. `:''}Reading complete. ${valid().length} ready images. ${rows.some(r=>r.state==='error'||r.state==='duplicate')?'Review individual file messages.':'Arrange your images and configure the pages.'}`);
}
function reset(){
  revision++;job?.cancel();job=null;for(const row of rows)dispose(row);rows=[];activeID=null;draggedID=null;busy=false;phase='';previewToken++;preview.clear();invalidate();
  $('itp-file').value='';$('itp-size').value='a4';$('itp-orientation').value='auto';$('itp-margin').value='10';$('itp-custom-margin').value='10';$('itp-background').value='#ffffff';$('itp-output-name').value='bytex-images.pdf';
  renderList();updatePreview();say('Choose JPG, PNG or WebP images to get started.');$('itp-drop').focus();
}
$('itp-drop').onclick=$('itp-add').onclick=()=>$('itp-file').click();$('itp-file').onchange=e=>add(e.target.files);
for(const type of ['dragenter','dragover'])$('itp-drop').addEventListener(type,e=>{e.preventDefault();if(!busy&&draggedID===null)$('itp-drop').classList.add('dragging');});
for(const type of ['dragleave','drop'])$('itp-drop').addEventListener(type,e=>{e.preventDefault();$('itp-drop').classList.remove('dragging');});
$('itp-drop').addEventListener('drop',e=>{if(draggedID===null)add(e.dataTransfer.files);});document.addEventListener('dragover',e=>e.preventDefault());document.addEventListener('drop',e=>e.preventDefault());
$('itp-previous').onclick=()=>{const images=valid(),i=images.findIndex(r=>r.id===activeID);if(i>0){activeID=images[i-1].id;updatePreview();controls();}};
$('itp-next').onclick=()=>{const images=valid(),i=images.findIndex(r=>r.id===activeID);if(i>=0&&i<images.length-1){activeID=images[i+1].id;updatePreview();controls();}};
for(const id of ['itp-size','itp-orientation','itp-margin','itp-custom-margin','itp-background'])$(id).addEventListener('input',()=>{invalidate();controls();updatePreview();say('Page settings changed. Generate again to update the PDF.');});
$('itp-output-name').addEventListener('input',()=>{if(outputURL)$('itp-download').download=safeName($('itp-output-name').value,'pdf','bytex-images');});
$('itp-output-name').addEventListener('change',()=>{$('itp-output-name').value=safeName($('itp-output-name').value,'pdf','bytex-images');if(outputURL)$('itp-download').download=$('itp-output-name').value;});
$('itp-generate').onclick=async()=>{
  if(busy||$('itp-generate').disabled)return;
  const values=settings(),token=revision,images=valid().map(r=>({file:r.file,prepared:r.prepared,info:r.info}));
  invalidate();busy=true;phase='generate';controls();say(`Preparing image 1 of ${images.length}`);
  const current=startJob({type:'generate',images,settings:values},say);job=current;
  try{
    const result=await current.promise;if(token!==revision)return;
    const blob=new Blob([result.bytes],{type:'application/pdf'});outputURL=URL.createObjectURL(blob);$('itp-download').href=outputURL;
    $('itp-output-name').value=safeName($('itp-output-name').value,'pdf','bytex-images');$('itp-download').download=$('itp-output-name').value;
    $('itp-output-info').textContent=`${result.pages} pages · ${size(blob.size)}`;$('itp-output-summary').textContent=result.summary;$('itp-output-notices').textContent=result.notes.join(' ');
    $('itp-result').hidden=false;say('PDF ready. Review the result and download when you are ready.');
  }catch(error){if(token===revision)say(error.message);}
  finally{if(token===revision){busy=false;phase='';job=null;controls();}}
};
$('itp-clear').onclick=()=>{if(busy)return;revision++;invalidate();for(const row of rows)dispose(row);rows=[];activeID=null;preview.clear();renderList();updatePreview();say('Image list cleared. Page settings have been kept.');};
$('itp-reset').onclick=reset;$('itp-cancel').onclick=()=>job?.cancel();
window.addEventListener('pagehide',()=>{revision++;job?.cancel();for(const row of rows)dispose(row);preview.clear();invalidate();});
window.addEventListener('pageshow',e=>{if(e.persisted)reset();});
renderList();updatePreview();
