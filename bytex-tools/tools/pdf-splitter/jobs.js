import {LIMITS} from './files.js';
// Cache trusted, local worker source once. Subsequent workers need no network requests.
let sourcePromise,sourceURL;
function workerSource() {
  if(sourcePromise)return sourcePromise;
  const files=['../pdf-merger/vendor/pdf-lib-1.17.1.min.js','../pdf-merger/pdf-processing.js','vendor/fflate-0.8.3.js','zip-writer.js','export-engine.js','export-worker.js'];
  sourcePromise=Promise.all(files.map(async path=>{
    const response=await fetch(new URL(path,import.meta.url));
    if(!response.ok)throw new Error('A local PDF dependency could not load. Reload the preview and try again.');
    let source=await response.text();
    if(path==='export-worker.js')source=source.replace(/^importScripts\([^\n]+\);\r?\n/m,'');
    return source;
  })).then(sources=>{sourceURL=URL.createObjectURL(new Blob([sources.join('\n;\n')],{type:'text/javascript'}));return sourceURL;}).catch(error=>{sourcePromise=null;throw error;});
  return sourcePromise;
}
export function startJob(data,onProgress) {
  let worker,timer,rejectJob,settled=false;
  const finish=()=>{settled=true;clearTimeout(timer);worker?.terminate();};
  const promise=new Promise((resolve,reject)=>{
    rejectJob=reject;
    timer=setTimeout(()=>{finish();reject(new Error('Processing time limit reached. Try fewer pages or a smaller PDF.'));},LIMITS.deadline);
    workerSource().then(url=>{
      if(settled)return;
      try{worker=new Worker(url);}catch{finish();reject(new Error('Web Workers are unavailable. Use an HTTP(S) preview in a current browser.'));return;}
      worker.onmessage=({data})=>{
        if(data.type==='progress'){onProgress?.(data.message);return;}
        finish();if(data.type==='error')reject(new Error(data.message));else resolve(data.result);
      };
      worker.onerror=e=>{e.preventDefault();finish();reject(new Error('PDF worker could not run. Reload the page and check the local dependency files.'));};
      worker.postMessage(data);
    }).catch(error=>{if(!settled){finish();reject(error);}});
  });
  return {promise,cancel(){if(!settled){finish();rejectJob(new Error('Cancelled. Your document and selection have been retained.'));}}};
}
window.addEventListener('pagehide',()=>{if(sourceURL)URL.revokeObjectURL(sourceURL);sourceURL=null;sourcePromise=null;});
