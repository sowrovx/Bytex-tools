/* Dedicated browser worker; no network or upload operations. */
importScripts('image-processing.js');
self.onmessage=async ({data})=>{
  let bitmap;
  try {
    const {file,sourceType,width,height,options}=data;
    const source={file,type:sourceType,width,height};
    // Keep an already-small unchanged file byte-for-byte, without decoding again.
    if(!(Number.isInteger(options.targetBytes)&&file.size<=options.targetBytes&&options.type===sourceType&&options.width===width&&options.height===height)) {
      if(typeof OffscreenCanvas==='undefined')throw new Error('This feature requires a current browser with OffscreenCanvas support.');
      bitmap=await createImageBitmap(file);source.image=bitmap;
    }
    const result=await ByteXImage.render(source,options,progress=>self.postMessage({progress}));
    self.postMessage({result});
  }catch(error){self.postMessage({error:error.message});}finally{bitmap?.close();}
};
