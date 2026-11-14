/* Streaming STORE-mode ZIP creation: retain ZIP chunks, not a second collection of all PDF buffers. */
'use strict';
self.ByteXZip={create(limit){
  const chunks=[];let total=0;
  const zip=new fflate.Zip((error,chunk)=>{
    if(error)throw error;total+=chunk.length;
    if(total>limit)throw new Error('ZIP output exceeds 150 MiB. Select fewer pages and try again.');
    chunks.push(chunk);
  });
  return {
    add(filename,bytes){const entry=new fflate.ZipPassThrough(filename);zip.add(entry);entry.push(bytes,true);},
    finish(){zip.end();const bytes=new Uint8Array(total);let offset=0;for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.length;}return bytes;}
  };
}};
