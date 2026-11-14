/* Pure image operations; no UI event handlers or network requests. */
globalThis.ByteXImage = (() => {
  const LIMITS = Object.freeze({fileBytes:20*1024*1024, sourcePixels:40000000, outputPixels:16000000, edge:8192});
  const extensions = {'image/jpeg':'jpg','image/png':'png','image/webp':'webp'};
  function dimensions(width,height) {
    if (!Number.isInteger(width)||!Number.isInteger(height)||width<1||height<1||width>LIMITS.edge||height>LIMITS.edge) throw new Error('Enter whole-number dimensions from 1 to 8,192 pixels.');
    if(width*height>LIMITS.outputPixels) throw new Error('Output must be 16 megapixels or less. Reduce the width or height.');
  }
  async function load(file) {
    if(!file || !file.size) throw new Error('Choose a non-empty JPG, PNG, or WebP image.');
    if(file.size>LIMITS.fileBytes) throw new Error('This file exceeds 20 MiB. Choose a smaller image.');
    const b=new Uint8Array(await file.slice(0,12).arrayBuffer());
    const type=b[0]===255&&b[1]===216&&b[2]===255?'image/jpeg':b[0]===137&&b[1]===80&&b[2]===78&&b[3]===71&&b[4]===13&&b[5]===10&&b[6]===26&&b[7]===10?'image/png':String.fromCharCode(...b.slice(0,4))==='RIFF'&&String.fromCharCode(...b.slice(8,12))==='WEBP'?'image/webp':null;
    if(!type) throw new Error('Unsupported image. Please choose a JPG, PNG, or WebP file.');
    const url=URL.createObjectURL(file), image=new Image();
    try {image.src=url; await image.decode(); if(!image.naturalWidth||!image.naturalHeight) throw new Error();}
    catch {URL.revokeObjectURL(url);throw new Error('This image could not be opened. It may be corrupt or unsupported by your browser.');}
    if(image.naturalWidth*image.naturalHeight>LIMITS.sourcePixels){URL.revokeObjectURL(url);throw new Error('This image exceeds 40 megapixels. Choose a smaller source image.');}
    return {image,url,file,type,width:image.naturalWidth,height:image.naturalHeight};
  }
  function filename(source,width,height,type) {
    const base=source.file.name.replace(/\.[^.]+$/,'').replace(/[<>:"/\\|?*\x00-\x1f]/g,'_')||'image';
    return `${base}-${width}x${height}.${extensions[type]}`;
  }
  async function render(source,options,onProgress=()=>{}) {
    const {width,height,type,quality,background,targetBytes,allowDecrease}=options;
    dimensions(width,height);
    if(!extensions[type]) throw new Error('Choose JPG, PNG, or WebP.');
    if(targetBytes!==null && targetBytes!==undefined && (!Number.isInteger(targetBytes)||targetBytes<1||targetBytes>LIMITS.fileBytes)) throw new Error('Enter a target from 1 byte to 20 MiB using KB or MB.');
    const limited=Number.isInteger(targetBytes);
    if(limited && source.file.size<=targetBytes && width===source.width && height===source.height && type===source.type) {
      return {blob:source.file,width,height,name:filename(source,width,height,type),original:true,targetBytes,quality:null};
    }
    const canvas=typeof OffscreenCanvas!=='undefined'?new OffscreenCanvas(width,height):document.createElement('canvas');
    const start=Date.now();let attempts=0;
    async function encode(w,h,q) {
      if(Date.now()-start>40000 || ++attempts>1200) throw new Error('Compression reached its processing limit. Try a larger target, smaller dimensions, or another format.');
      canvas.width=w;canvas.height=h;
      const ctx=canvas.getContext('2d');if(!ctx) throw new Error('Canvas is unavailable in this browser.');
      if(type==='image/jpeg'){ctx.fillStyle=background||'#ffffff';ctx.fillRect(0,0,w,h);}
      ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';ctx.drawImage(source.image,0,0,w,h);
      const blob=canvas.convertToBlob?await canvas.convertToBlob({type,quality:q}):await new Promise(resolve=>canvas.toBlob(resolve,type,q));
      if(!blob) throw new Error('Your browser could not generate this image. Try smaller dimensions.');
      if(blob.type!==type) throw new Error('Your browser cannot export this format. Please choose another format.');
      onProgress({width:w,height:h,quality:q,attempts});
      return blob;
    }
    try {
      if(!limited){const blob=await encode(width,height,quality);return {blob,width,height,name:filename(source,width,height,type),quality:type==='image/png'?null:quality};}
      let lastWidth=0,lastHeight=0;
      for(let step=0;step<(allowDecrease?12:1);step++) {
        // Scale from the requested dimensions each time: no accumulated ratio drift.
        const scale=Math.pow(.75,step),w=Math.max(1,Math.round(width*scale)),h=Math.max(1,Math.round(height*scale));
        if(w===lastWidth&&h===lastHeight)break;lastWidth=w;lastHeight=h;
        for(let percent=100;percent>=1;percent--) {
          const q=percent/100,blob=await encode(w,h,q);
          if(blob.size<=targetBytes) return {blob,width:w,height:h,name:filename(source,w,h,type),quality:type==='image/png'?null:q,targetBytes,original:false};
          if(type==='image/png')break; // PNG has no lossy quality setting.
        }
      }
      throw new Error('Could not meet the target within the processing limits. Choose a larger target, smaller dimensions, or another format.'+(allowDecrease?'':' You can also enable “Allow dimensions to decrease”.'));
    } finally {canvas.width=0;canvas.height=0;}
  }
  // A dedicated worker keeps decoding, drawing and compression off the UI thread.
  function process(source,options,{signal,onProgress=()=>{}}={}) {
    return new Promise((resolve,reject)=>{
      if(signal?.aborted){reject(new DOMException('Cancelled','AbortError'));return;}
      const worker=new Worker(new URL('compression-worker.js',document.currentScript?.src||processingURL));
      const abort=()=>finish(new DOMException('Cancelled','AbortError'));
      const timer=setTimeout(()=>finish(new Error('Compression reached its time limit. Try a larger target or smaller dimensions.')),45000);
      function finish(error,result){clearTimeout(timer);signal?.removeEventListener('abort',abort);worker.terminate();error?reject(error):resolve(result);}
      signal?.addEventListener('abort',abort,{once:true});
      worker.onmessage=e=>{if(e.data.progress)onProgress(e.data.progress);else if(e.data.error)finish(new Error(e.data.error));else finish(null,e.data.result);};
      worker.onerror=()=>finish(new Error('Browser image processing is unavailable. Use a current browser supporting Workers and OffscreenCanvas.'));
      worker.postMessage({file:source.file,sourceType:source.type,width:source.width,height:source.height,options});
    });
  }
  const processingURL=typeof document!=='undefined'?document.currentScript.src:null;
  return Object.freeze({LIMITS,load,render,process,dimensions});
})();
