/* Reuse locally bundled fflate. STORE packages images without recompressing them. */
importScripts('../pdf-splitter/vendor/fflate-0.8.3.js');
let zip,chunks,total,limit;
self.onmessage=({data})=>{
  try{
    if(data.type==='start'){chunks=[];total=0;limit=data.limit;zip=new fflate.Zip((error,chunk)=>{if(error)throw error;total+=chunk.length;if(total>limit)throw new Error('ZIP exceeds 150 MiB. Select fewer pages or lower resolution.');chunks.push(chunk);});}
    if(data.type==='add'){const entry=new fflate.ZipPassThrough(data.name);zip.add(entry);entry.push(new Uint8Array(data.bytes),true);}
    if(data.type==='finish'){zip.end();const bytes=new Uint8Array(total);let offset=0;for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.length;}chunks=[];self.postMessage({type:'done',bytes},[bytes.buffer]);return;}
    self.postMessage({type:'ok'});
  }catch(error){self.postMessage({type:'error',message:error.message});}
};
