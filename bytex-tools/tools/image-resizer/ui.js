(() => {
  const $=id=>document.getElementById(id), api=window.ByteXImage;
  let source=null, outputURL=null, revision=0, busy=false, job=null;
  const size=bytes=>bytes>=1000000?`${(bytes/1000000).toFixed(2)} MB`:`${(bytes/1000).toFixed(2)} KB`;
  function status(message,error=false){$('status').textContent=message;$('status').classList.toggle('error',error);}
  function clearOutput(){if(outputURL) URL.revokeObjectURL(outputURL);outputURL=null;$('result').hidden=true;$('download').removeAttribute('href');$('output-preview').removeAttribute('src');}
  function changed(){job?.abort();revision++;clearOutput();if(source) status('Settings changed. Generate an image to preview your output.');}
  function rows(){
    const limited=$('limit-size').checked,png=$('format').value==='image/png';
    $('quality-row').hidden=png;$('background-row').hidden=$('format').value!=='image/jpeg';
    $('target-settings').hidden=!limited;$('quality').disabled=limited;
    $('quality-note').hidden=!limited||png;$('png-note').hidden=!png||!limited;
    $('target-value').disabled=$('target-unit').disabled=$('allow-decrease').disabled=!limited;
    $('target-value').required=limited;
    $('target-value').min=1/Number($('target-unit').value);$('target-value').max=20000000/Number($('target-unit').value);
  }
  function setPreset(scale){$('width').value=Math.max(1,Math.round(source.width*scale));$('height').value=Math.max(1,Math.round(source.height*scale));}
  async function choose(files){
    job?.abort();const token=++revision;clearOutput();
    if(files.length!==1){status('Please choose one image at a time.',true);return;}
    status('Opening your image…');$('reset').disabled=false;
    try {
      const next=await api.load(files[0]);
      if(token!==revision){URL.revokeObjectURL(next.url);return;}
      if(source) URL.revokeObjectURL(source.url);source=next;
      $('source-preview').src=source.url;$('filename').textContent=source.file.name;$('source-info').textContent=`${source.width} × ${source.height} px · ${size(source.file.size)}`;
      $('original').hidden=false;$('drop').hidden=true;$('controls').disabled=false;$('lock').checked=true;
      const scale=Math.min(1,api.LIMITS.edge/source.width,api.LIMITS.edge/source.height,Math.sqrt(api.LIMITS.outputPixels/(source.width*source.height)));
      $('width').value=Math.max(1,Math.floor(source.width*scale));$('height').value=Math.max(1,Math.floor(source.height*scale));$('format').value=source.type;rows();
      status(scale<1?'Image ready. Initial dimensions were reduced to fit the output limits.':'Image ready. Set your dimensions and export format.');
    } catch(error){if(token===revision) status(error.message,true);} finally {$('file').value='';}
  }
  $('drop').onclick=$('replace').onclick=()=>$('file').click();$('file').onchange=e=>choose(e.target.files);
  for(const name of ['dragenter','dragover']) $('drop').addEventListener(name,e=>{e.preventDefault();$('drop').classList.add('dragging');});
  for(const name of ['dragleave','drop']) $('drop').addEventListener(name,e=>{e.preventDefault();$('drop').classList.remove('dragging');});
  $('drop').addEventListener('drop',e=>choose(e.dataTransfer.files));
  document.addEventListener('dragover',e=>e.preventDefault());document.addEventListener('drop',e=>e.preventDefault());
  for(const id of ['width','height']) $(id).addEventListener('input',()=>{
    if(source&&$('lock').checked){const value=Number($(id).value);if(Number.isInteger(value)&&value>0) $(id==='width'?'height':'width').value=Math.max(1,Math.round(id==='width'?value*source.height/source.width:value*source.width/source.height));}changed();
  });
  $('lock').onchange=()=>{if(source&&$('lock').checked&&Number($('width').value)>0) $('height').value=Math.max(1,Math.round(Number($('width').value)*source.height/source.width));changed();};
  document.querySelectorAll('[data-scale]').forEach(button=>button.onclick=()=>{setPreset(Number(button.dataset.scale));changed();});
  $('format').onchange=()=>{rows();changed();};$('quality').oninput=()=>{$('quality-value').textContent=`${$('quality').value}%`;changed();};$('background').oninput=changed;
  $('limit-size').onchange=()=>{rows();changed();};
  $('target-value').oninput=changed;$('target-unit').onchange=()=>{rows();changed();};$('allow-decrease').onchange=changed;
  document.querySelectorAll('[data-bytes]').forEach(button=>button.onclick=()=>{
    const bytes=Number(button.dataset.bytes);$('target-unit').value=bytes>=1000000?'1000000':'1000';$('target-value').value=bytes/Number($('target-unit').value);rows();changed();
  });
  $('form').onsubmit=async e=>{
    e.preventDefault();if(!source||busy)return;
    const token=revision;busy=true;job=new AbortController();$('generate').disabled=true;$('form').setAttribute('aria-busy','true');clearOutput();status('Generating your image…');
    try {
      const targetBytes=$('limit-size').checked?Math.floor(Number($('target-value').value)*Number($('target-unit').value)):null;
      if($('limit-size').checked&&(!Number.isFinite(targetBytes)||targetBytes<1||targetBytes>20000000))throw new Error('Enter a maximum from 1 byte to 20 MB.');
      const result=await api.process(source,{width:Number($('width').value),height:Number($('height').value),type:$('format').value,quality:Number($('quality').value)/100,background:$('background').value,targetBytes,allowDecrease:$('allow-decrease').checked},{signal:job.signal,onProgress:progress=>{
        if(token===revision)status(`Finding a fit… ${progress.width} × ${progress.height} px${$('format').value==='image/png'?'':` at ${Math.round(progress.quality*100)}% quality`}. Reset cancels processing.`);
      }});
      // Never mark a result successful unless its real bytes meet the maximum.
      if(targetBytes!==null && result.blob.size>targetBytes)throw new Error('The output exceeds the target. Try a larger maximum or smaller dimensions.');
      if(token!==revision)return;
      outputURL=URL.createObjectURL(result.blob);$('output-preview').src=outputURL;$('download').href=outputURL;$('download').download=result.name;$('output-name').textContent=result.name;$('output-info').textContent=`${result.width} × ${result.height} px · ${size(result.blob.size)} (${result.blob.size.toLocaleString()} bytes)`;$('output-summary').textContent=`Original: ${size(source.file.size)} (${source.file.size.toLocaleString()} bytes) · Target: ${targetBytes===null?'not set':`${size(targetBytes)} (${targetBytes.toLocaleString()} bytes) maximum`} · ${result.original?'Original file retained without recompression':result.quality===null?'PNG transparency preserved':`Encoding quality: ${Math.round(result.quality*100)}%`}`;
      $('result').hidden=false;status(targetBytes===null?'Your image is ready. Preview it below, then download.':`Target met: ${result.blob.size.toLocaleString()} bytes ≤ ${targetBytes.toLocaleString()} bytes. Final dimensions: ${result.width} × ${result.height} px.${result.original?' Original file retained.':''}`);
    }catch(error){if(token===revision&&error.name!=='AbortError')status(error.message,true);}finally{busy=false;job=null;$('generate').disabled=false;$('form').removeAttribute('aria-busy');}
  };
  $('reset').onclick=()=>{job?.abort();revision++;clearOutput();if(source)URL.revokeObjectURL(source.url);source=null;$('form').reset();$('file').value='';$('source-preview').removeAttribute('src');$('filename').textContent='';$('source-info').textContent='';$('original').hidden=true;$('drop').hidden=false;$('controls').disabled=true;$('reset').disabled=true;$('quality-value').textContent='90%';rows();status('Choose an image to get started.');$('drop').focus();};
  function theme(light){document.body.dataset.theme=light?'light':'dark';$('theme').textContent=light?'Dark theme ☾':'Light theme ☼';$('theme').setAttribute('aria-pressed',String(light));}
  try{theme(localStorage.getItem('bytex-tools-theme')==='light');}catch{}
  $('theme').onclick=()=>{const light=document.body.dataset.theme!=='light';theme(light);try{localStorage.setItem('bytex-tools-theme',light?'light':'dark');}catch{}};
  window.addEventListener('pagehide',()=>{job?.abort();if(source)URL.revokeObjectURL(source.url);if(outputURL)URL.revokeObjectURL(outputURL);});rows();
})();
