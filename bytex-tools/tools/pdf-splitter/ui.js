import {parseSelection,formatSelection} from './selection.js';
import {safeName,size,LIMITS} from './files.js';
import {startJob} from './jobs.js';
import {PagePreviews} from './previews.js';
const $=id=>document.getElementById(id);
let file=null,count=0,selected=new Set(),revision=0,job=null,previews=null,resultURL=null,busy=false,reading=false,modalToken=0;
const names={pdf:'bytex-extracted.pdf',zip:'bytex-split-pages.zip'};
const say=message=>{$('split-status').textContent=message;};
const mode=()=>$('split-mode').value;
function clearResult(){if(resultURL)URL.revokeObjectURL(resultURL);resultURL=null;$('split-download').removeAttribute('href');$('split-result').hidden=true;$('split-result-info').textContent='';$('split-result-notices').textContent='';}
function closePreview(){modalToken++;$('split-dialog').close();const canvas=$('split-large-canvas');canvas.width=canvas.height=0;previews?.cancelEnlarge();}
function setControls() {
  $('split-source').hidden=!file;
  $('split-editor').hidden=!count;
  $('split-selected').textContent=`${selected.size} of ${count} pages selected`;
  for(const id of ['split-all','split-none','split-all-zip','split-ranges','split-apply','split-mode','split-output-name'])$(id).disabled=busy||!count;
  $('split-export').disabled=busy||!selected.size;
  $('split-export').textContent=mode()==='zip'?'Create Separate PDFs in ZIP ↗':'Extract as One PDF ↗';
  $('split-cancel').hidden=!busy||reading;
  $('split-drop').disabled=busy&&!reading;
  $('split-replace').disabled=busy&&!reading;
  $('split-grid').setAttribute('aria-busy',String(reading));
  for(const input of $('split-grid').querySelectorAll('input'))input.disabled=busy;
  for(const button of $('split-grid').querySelectorAll('button'))button.disabled=busy;
}
function syncSelection() {
  $('split-ranges').value=formatSelection(selected);
  for(const card of $('split-grid').children){const active=selected.has(Number(card.dataset.page));card.classList.toggle('chosen',active);card.querySelector('input').checked=active;}
  $('split-range-error').textContent='';$('split-ranges').removeAttribute('aria-invalid');setControls();
}
function changeSelection(pages){if(busy)return;clearResult();selected=new Set(pages);syncSelection();say(`${selected.size} pages selected. Exports keep the original document order.`);}
function reset({focus=true}={}) {
  revision++;job?.cancel();job=null;previews?.destroy();previews=null;closePreview();clearResult();
  file=null;count=0;selected.clear();busy=reading=false;
  $('split-grid').replaceChildren();$('split-file').value='';$('split-file-info').textContent='';$('split-notices').textContent='';
  $('split-preview-status').textContent='';$('split-ranges').value='';$('split-range-error').textContent='';$('split-ranges').removeAttribute('aria-invalid');
  $('split-mode').value='pdf';names.pdf='bytex-extracted.pdf';names.zip='bytex-split-pages.zip';$('split-output-name').value=names.pdf;
  setControls();say('Choose one PDF to get started.');if(focus)$('split-drop').focus();
}
function makeGrid() {
  const fragment=document.createDocumentFragment();
  for(let n=1;n<=count;n++) {
    const card=document.createElement('article');card.className='split-page';card.dataset.page=n;
    const label=document.createElement('label');label.className='split-select-label';
    const slot=document.createElement('span');slot.className='split-thumb';slot.textContent='Scroll to preview';
    const row=document.createElement('span');row.className='split-page-label';
    const checkbox=document.createElement('input');checkbox.type='checkbox';checkbox.setAttribute('aria-label',`Select page ${n}`);
    checkbox.addEventListener('change',()=>{if(busy)return;if(checkbox.checked)selected.add(n);else selected.delete(n);clearResult();syncSelection();say(`${selected.size} pages selected.`);});
    row.append(checkbox,`Page ${n}`);label.append(slot,row);
    const enlarge=document.createElement('button');enlarge.type='button';enlarge.textContent='Enlarge preview';enlarge.setAttribute('aria-label',`Enlarge preview of page ${n}`);
    enlarge.onclick=()=>showPreview(n,enlarge);card.append(label,enlarge);fragment.append(card);
  }
  $('split-grid').replaceChildren(fragment);
}
async function showPreview(n,trigger) {
  if(busy)return;
  const token=++modalToken,session=revision,engine=previews;
  $('split-dialog-title').textContent=`Page ${n} preview`;$('split-dialog-status').textContent='Rendering enlarged preview…';
  const canvas=$('split-large-canvas');canvas.width=canvas.height=0;
  $('split-dialog').showModal();$('split-close-preview').focus();
  try{await engine.enlarge(n,canvas);if(token===modalToken&&session===revision)$('split-dialog-status').textContent=`Page ${n} of ${count}`;}
  catch(error){if(token===modalToken&&session===revision)$('split-dialog-status').textContent=error.message;}
}
async function choose(files) {
  if(busy&&!reading)return;
  if(files.length!==1){say('Choose exactly one PDF.');return;}
  const next=files[0];reset({focus:false});
  if(!next.size||next.size>LIMITS.inputBytes){say('Choose a nonempty PDF no larger than 100 MiB. Valid small PDFs have no minimum size.');return;}
  const token=revision;busy=reading=true;setControls();say('Reading PDF');
  const current=startJob({type:'inspect',file:next},say);job=current;
  try {
    const info=await current.promise;if(token!==revision)return;
    file=next;count=info.pages;selected.clear();$('split-file-info').textContent=`${file.name} · ${size(file.size)} · ${count.toLocaleString()} pages`;
    $('split-notices').textContent=info.warnings.join(' ');
    makeGrid();busy=reading=false;job=null;syncSelection();say('PDF ready. Choose the pages you need.');
    const engine=new PagePreviews($('split-grid'));previews=engine;$('split-preview-status').textContent='Loading page previews…';
    try {
      await engine.open(file);if(token!==revision)return;
      $('split-preview-status').textContent='Previews load as you scroll. Use checkboxes or page ranges to select pages.';
    }catch(error){if(token===revision){$('split-preview-status').textContent='Previews unavailable. You can still select page numbers and export. Try a current browser or reload the local preview.';for(const slot of $('split-grid').querySelectorAll('.split-thumb'))slot.textContent='Preview unavailable';}}
  }catch(error){if(token===revision){say(error.message.replaceAll('this merger','this tool'));busy=reading=false;job=null;setControls();}}
}
$('split-drop').onclick=$('split-replace').onclick=()=>$('split-file').click();
$('split-file').onchange=e=>choose(e.target.files);
for(const type of ['dragenter','dragover'])$('split-drop').addEventListener(type,e=>{e.preventDefault();if(!busy)$('split-drop').classList.add('dragging');});
for(const type of ['dragleave','drop'])$('split-drop').addEventListener(type,e=>{e.preventDefault();$('split-drop').classList.remove('dragging');});
$('split-drop').addEventListener('drop',e=>choose(e.dataTransfer.files));
document.addEventListener('dragover',e=>e.preventDefault());document.addEventListener('drop',e=>e.preventDefault());
$('split-all').onclick=()=>changeSelection(Array.from({length:count},(_,i)=>i+1));$('split-none').onclick=()=>changeSelection([]);
$('split-apply').onclick=()=>{
  if(busy)return;
  try{const pages=parseSelection($('split-ranges').value,count);changeSelection(pages);}
  catch(error){$('split-range-error').textContent=error.message;$('split-ranges').setAttribute('aria-invalid','true');}
};
$('split-ranges').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();$('split-apply').click();}});
function switchMode() {
  clearResult();$('split-output-name').value=names[mode()];$('split-name-help').textContent=mode()==='zip'?'One PDF per selected source page, packaged in a ZIP.':'Selected pages become one PDF in original order.';setControls();
}
$('split-mode').onchange=switchMode;
$('split-all-zip').onclick=()=>{changeSelection(Array.from({length:count},(_,i)=>i+1));$('split-mode').value='zip';switchMode();};
$('split-output-name').addEventListener('input',()=>{names[mode()]=$('split-output-name').value;if(resultURL)$('split-download').download=safeName(names[mode()],mode(),mode()==='zip'?'bytex-split-pages':'bytex-extracted');});
$('split-output-name').addEventListener('change',()=>{$('split-output-name').value=safeName($('split-output-name').value,mode(),mode()==='zip'?'bytex-split-pages':'bytex-extracted');names[mode()]=$('split-output-name').value;if(resultURL)$('split-download').download=names[mode()];});
$('split-export').onclick=async()=>{
  if(busy||!selected.size)return;
  const token=revision,chosenMode=mode(),pages=[...selected].sort((a,b)=>a-b);
  clearResult();busy=true;setControls();say('Reading PDF');
  const current=startJob({type:'export',file,pages,mode:chosenMode},say);job=current;
  try {
    const result=await current.promise;if(token!==revision)return;
    const blob=new Blob([result.bytes],{type:chosenMode==='zip'?'application/zip':'application/pdf'});
    resultURL=URL.createObjectURL(blob);$('split-download').href=resultURL;
    $('split-output-name').value=safeName($('split-output-name').value,chosenMode,chosenMode==='zip'?'bytex-split-pages':'bytex-extracted');names[chosenMode]=$('split-output-name').value;
    $('split-download').download=names[chosenMode];$('split-download').textContent=chosenMode==='zip'?'Download ZIP ↓':'Download PDF ↓';
    $('split-result-info').textContent=chosenMode==='zip'?`${result.files} separate PDFs · ${size(blob.size)}`:`${result.pages} pages · ${size(blob.size)}`;
    $('split-result-notices').textContent=result.warnings.join(' ');$('split-result').hidden=false;say('Export ready. Review the result and download when you are ready.');
  }catch(error){if(token===revision)say(error.message);}
  finally{if(token===revision){job=null;busy=false;setControls();}}
};
$('split-cancel').onclick=()=>job?.cancel();$('split-reset').onclick=()=>reset();
$('split-close-preview').onclick=closePreview;
$('split-dialog').addEventListener('cancel',e=>{e.preventDefault();closePreview();});
$('split-dialog').addEventListener('close',()=>{modalToken++;const c=$('split-large-canvas');c.width=c.height=0;});
window.addEventListener('pagehide',()=>{revision++;job?.cancel();previews?.destroy();clearResult();});
setControls();

window.addEventListener('pageshow',event=>{if(event.persisted)reset({focus:false});});
