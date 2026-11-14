import {LIMITS,entryName,workload} from './settings.js';
import {Archive} from './archive.js';
export function encode(canvas,s,signal){return new Promise((resolve,reject)=>{
 const cancel=()=>reject(new DOMException('Cancelled','AbortError'));
 if(signal?.aborted){cancel();return;}signal?.addEventListener('abort',cancel,{once:true});
 const done=blob=>{signal?.removeEventListener('abort',cancel);if(signal?.aborted){cancel();return;}if(!blob)reject(new Error('Image encoding failed. Lower the resolution or use fewer pages.'));else if(blob.type!==(s.format==='jpg'?'image/jpeg':'image/png'))reject(new Error('This browser cannot encode the selected format.'));else resolve(blob);};
 try{canvas.toBlob(done,s.format==='jpg'?'image/jpeg':'image/png',s.quality);}catch(error){signal?.removeEventListener('abort',cancel);reject(error);}
});}
export function startExport(session,pages,s,base,progress){
 const controller=new AbortController();let archive,cancelled=false;
 const check=()=>{if(controller.signal.aborted)throw new DOMException('Cancelled. Document and selection retained.','AbortError');};
 const cancel=()=>{cancelled=true;controller.abort();archive?.destroy();};
 const timer=setTimeout(cancel,LIMITS.deadline);
 const promise=(async()=>{
  let total=0,current=pages[0],single,items=[];
  try{
   workload(session.views,pages,s);
   if(pages.length>1){archive=new Archive(LIMITS.outputBytes);await archive.start();}
   for(let i=0;i<pages.length;i++){
    current=pages[i];check();const canvas=document.createElement('canvas');
    try{
     progress(`Rendering page ${current} — ${i+1} of ${pages.length} selected pages`);
     const d=await session.render(current,canvas,s,{signal:controller.signal});check();
     progress(`Encoding image ${i+1} of ${pages.length}`);const blob=await encode(canvas,s,controller.signal);check();
     total+=blob.size;if(total>LIMITS.outputBytes)throw new Error('Images exceed 150 MiB. Select fewer pages or lower resolution.');
     const name=entryName(base,current,session.views.length,s.format);items.push({page:current,...d,name,bytes:blob.size});
     if(archive)await archive.add(name,blob);else single=blob;
    }finally{canvas.width=canvas.height=0;}
    check();await session.pdf.cleanup();check();
    await new Promise(resolve=>setTimeout(resolve,0));check();
   }
   progress(archive?'Preparing ZIP':'Preparing download');const blob=archive?new Blob([await archive.finish()],{type:'application/zip'}):single;check();
   return {blob,items};
  }catch(error){if(cancelled)throw new Error('Conversion cancelled or reached its two-minute limit. Your document, selection and settings are retained.');throw new Error(`Page ${current}: ${error.message||'rendering failed'}. No partial download was created. Retry with fewer pages or lower resolution.`);}
  finally{clearTimeout(timer);archive?.destroy();}
 })();
 return {promise,cancel};
}
