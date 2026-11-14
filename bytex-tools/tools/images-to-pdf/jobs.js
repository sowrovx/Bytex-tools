/* Local source cache + real worker cancellation; no document network requests. */
let generation=0;const cache=new Map(),urls=new Set();
async function workerSource(kind){
  if(cache.has(kind))return cache.get(kind);
  const token=generation;
  const paths=kind==='inspect'?['layout.js','image-codec.js','worker.js']:['../pdf-merger/vendor/pdf-lib-1.17.1.min.js','layout.js','image-codec.js','generate.js','worker.js'];
  const promise=Promise.all(paths.map(async path=>{
    const response=await fetch(new URL(path,import.meta.url));if(!response.ok)throw new Error('A local image/PDF dependency could not load. Reload the preview.');
    const text=await response.text();return path==='worker.js'?text.replace(/^importScripts\([^\n]+\);\r?\n/m,''):text;
  })).then(sources=>{
    if(token!==generation)throw new Error('Old processing session was closed.');
    const url=URL.createObjectURL(new Blob([sources.join('\n;\n')],{type:'text/javascript'}));urls.add(url);return url;
  }).catch(error=>{if(token===generation)cache.delete(kind);throw error;});
  cache.set(kind,promise);return promise;
}
export function startJob(data,onProgress){
  let worker,timer,rejectJob,settled=false;
  const finish=()=>{settled=true;clearTimeout(timer);worker?.terminate();};
  const promise=new Promise((resolve,reject)=>{
    rejectJob=reject;timer=setTimeout(()=>{finish();reject(new Error('Processing reached its two-minute limit. Try fewer or smaller images.'));},120000);
    workerSource(data.type==='inspect'?'inspect':'generate').then(url=>{
      if(settled)return;
      try{worker=new Worker(url);}catch{finish();reject(new Error('Browser workers are unavailable. Use a current browser on localhost or HTTPS.'));return;}
      worker.onmessage=({data})=>{if(data.type==='progress'){onProgress?.(data.message);return;}finish();data.type==='error'?reject(new Error(data.message)):resolve(data.result);};
      worker.onerror=e=>{e.preventDefault();finish();reject(new Error('Processing failed or ran out of resources. Retry with fewer or smaller images.'));};
      worker.postMessage(data);
    }).catch(error=>{if(!settled){finish();reject(error);}});
  });
  return {promise,cancel(){if(!settled){finish();rejectJob(new Error('Cancelled. Your image list, order and settings are retained.'));}}};
}
window.addEventListener('pagehide',()=>{generation++;cache.clear();for(const url of urls)URL.revokeObjectURL(url);urls.clear();});
