'use strict';
// The UI caches local source into a Blob worker. This direct entry remains useful for local debugging.
importScripts('../pdf-merger/vendor/pdf-lib-1.17.1.min.js','layout.js','image-codec.js','generate.js');
self.onmessage=async({data})=>{
  try{
    const result=data.type==='inspect'?await ByteXImageCodec.inspect(data.file,data.remainingPixels):await ByteXImagesPDF.generate(data.images,data.settings,message=>self.postMessage({type:'progress',message}));
    self.postMessage({type:'done',result},result.bytes?[result.bytes.buffer]:[]);
  }catch(error){self.postMessage({type:'error',message:error.message||'Image processing ran out of resources. Retry with fewer or smaller images.'});}
};
