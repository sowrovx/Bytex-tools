/* PDF.js is used as a renderer only: no scripting or interactive annotation layer. */
import * as pdfjs from '../pdf-splitter/vendor/pdfjs-6.4.299/legacy/build/pdf.mjs';
import {LIMITS,transparent,pixelExtent} from './settings.js';
pdfjs.GlobalWorkerOptions.workerSrc=new URL('../pdf-splitter/vendor/pdfjs-6.4.299/legacy/build/pdf.worker.mjs',import.meta.url).href;
const asset=path=>new URL(`../pdf-splitter/vendor/pdfjs-6.4.299/${path}/`,import.meta.url).href;
function abortable(promise,signal){
 if(!signal)return promise;
 return new Promise((resolve,reject)=>{const cancel=()=>reject(new DOMException('Cancelled','AbortError'));if(signal.aborted){cancel();return;}signal.addEventListener('abort',cancel,{once:true});promise.then(value=>{signal.removeEventListener('abort',cancel);resolve(value);},error=>{signal.removeEventListener('abort',cancel);reject(error);});});
}
export class DocumentSession{
  constructor(){this.destroyed=false;this.tasks=new Set();this.views=[];this.notices=new Set();}
  async open(file,progress){
    if(!file.size||file.size>LIMITS.inputBytes)throw new Error('Choose a nonempty PDF no larger than 100 MiB.');
    const data=new Uint8Array(await file.arrayBuffer());if(this.destroyed)throw new Error('Document replaced.');
    // Header is a fast hint, not the acceptance decision: the PDF parser validates the contents.
    if(!new TextDecoder('latin1').decode(data.subarray(0,1024)).includes('%PDF-'))throw new Error('This is not a PDF. Choose a PDF exported by your document editor.');
    this.loading=pdfjs.getDocument({data,cMapUrl:asset('cmaps'),cMapPacked:true,standardFontDataUrl:asset('standard_fonts'),wasmUrl:asset('wasm'),iccUrl:asset('iccs'),isEvalSupported:false,enableXfa:false,stopAtErrors:true,verbosity:0});
    this.pdf=await this.loading.promise;
    if(this.destroyed)throw new Error('Document replaced.');
    if(await this.pdf.getPermissions()!==null)throw new Error('Encrypted PDFs are not supported. Export an authorized, unencrypted copy in your PDF editor first.');
    if(this.pdf.numPages>LIMITS.pages)throw new Error('This PDF exceeds 1,000 pages. Split it into smaller documents first.');
    const metadata=await this.pdf.getMetadata();
    if(metadata.info?.IsXFAPresent||this.pdf.isPureXfa)throw new Error('Dynamic XFA forms cannot be rendered reliably here. Export and review a static PDF first.');
    const unsupported=new Set(['RichMedia','3D','Movie','Sound','Screen']);
    for(let n=1;n<=this.pdf.numPages;n++){
      if(this.destroyed)throw new Error('Document replaced.');progress(`Checking page ${n} of ${this.pdf.numPages}`);
      const page=await this.pdf.getPage(n),v=page.getViewport({scale:1});
      if(!Number.isFinite(v.width)||!Number.isFinite(v.height)||v.width<=0||v.height<=0)throw new Error(`Page ${n} has invalid page dimensions. Re-export this PDF.`);
      this.views.push({width:v.width,height:v.height,rotation:v.rotation,userUnit:page.userUnit});
      for(const a of await page.getAnnotations({intent:'display'})){
        if(unsupported.has(a.subtype))throw new Error(`Page ${n} contains unsupported ${a.subtype} content. Export and review a static PDF first.`);
        if(a.subtype==='Widget'){
          if(!a.hasAppearance)throw new Error(`Page ${n} has a form field without a saved appearance. Flatten/export and review a static PDF first.`);
          this.notices.add('Form fields use the renderer’s supported saved appearances. Review the images before sharing.');
        }
        if(a.fieldType==='Sig')this.notices.add('Visible signature appearances may render; signatures are not verified and images have no digital-signature validity.');
        if(['Text','FileAttachment','Popup','Link'].includes(a.subtype))this.notices.add('Links, comment popups and attachments are not interactive in images. Only supported visible page appearances are rendered.');
      }
      page.cleanup();
    }
    return this.views;
  }
  async render(n,canvas,s,{maxWidth,maxHeight,maxPixels,signal}={}){
    if(this.destroyed||signal?.aborted)throw new DOMException('Cancelled','AbortError');
    const page=await abortable(this.pdf.getPage(n),signal);let task;
    const cancel=()=>task?.cancel();
    try{
      if(this.destroyed||signal?.aborted)throw new DOMException('Cancelled','AbortError');
      let scale=s.dpi/72;
      if(maxPixels){const v=page.getViewport({scale:1});scale=Math.min(maxWidth/v.width,maxHeight/v.height,Math.sqrt(maxPixels/(v.width*v.height)));}
      const viewport=page.getViewport({scale});
      canvas.width=pixelExtent(viewport.width);canvas.height=pixelExtent(viewport.height);
      const ctx=canvas.getContext('2d',{alpha:true});if(!ctx)throw new Error('Browser canvas unavailable.');
      task=page.render({canvasContext:ctx,viewport,annotationMode:pdfjs.AnnotationMode.ENABLE_STORAGE,intent:'display',background:transparent(s)?'rgba(0,0,0,0)':'rgb(255,255,255)'});
      this.tasks.add(task);signal?.addEventListener('abort',cancel,{once:true});await task.promise;
      if(this.destroyed||signal?.aborted)throw new DOMException('Cancelled','AbortError');
      return {width:canvas.width,height:canvas.height};
    }finally{signal?.removeEventListener('abort',cancel);if(task)this.tasks.delete(task);page.cleanup();}
  }
  cancelRenders(){for(const task of this.tasks)task.cancel();}
  destroy(){this.destroyed=true;this.cancelRenders();const p=this.loading?.destroy();p?.catch(()=>{});this.pdf=null;this.views=[];}
}
export function friendly(error){if(error?.name==='PasswordException')return 'Password-protected PDFs are not supported. Export an authorized, unencrypted copy first.';return error?.message||'The PDF could not be processed. Try a smaller PDF or re-export it in your PDF editor.';}
