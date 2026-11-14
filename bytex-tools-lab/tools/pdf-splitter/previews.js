/* Lazy, bounded thumbnail rendering; PDF.js never supplies pixels to PDF exports. */
let library;
export class PagePreviews {
  constructor(grid,onEnlarge) {
    this.grid=grid;this.onEnlarge=onEnlarge;this.destroyed=false;
    this.queue=[];this.active=0;this.visible=new Set();this.cache=new Map();this.tasks=new Set();this.version=0;
  }
  async open(file) {
    library ||= import('./vendor/pdfjs-6.4.299/legacy/build/pdf.mjs');
    const pdfjs=await library;if(this.destroyed)return;
    pdfjs.GlobalWorkerOptions.workerSrc=new URL('./vendor/pdfjs-6.4.299/legacy/build/pdf.worker.mjs',import.meta.url).href;
    const asset=path=>new URL(`./vendor/pdfjs-6.4.299/${path}/`,import.meta.url).href;
    const data=new Uint8Array(await file.arrayBuffer());if(this.destroyed)return;
    this.loading=pdfjs.getDocument({data,cMapUrl:asset('cmaps'),cMapPacked:true,standardFontDataUrl:asset('standard_fonts'),wasmUrl:asset('wasm'),iccUrl:asset('iccs'),isEvalSupported:false,enableXfa:false,canvasMaxAreaInBytes:8*1048576});
    const timer=setTimeout(()=>this.loading?.destroy(),30000);
    try {this.pdf=await this.loading.promise;} finally {clearTimeout(timer);}
    if(this.destroyed){await this.pdf.destroy();return;}
    this.observer=new IntersectionObserver(entries=>{
      for(const e of entries) {
        const n=Number(e.target.dataset.page);
        if(e.isIntersecting){this.visible.add(n);this.enqueue(n);}
        else this.visible.delete(n);
      }
      this.pump();
    },{rootMargin:'250px'});
    for(const card of this.grid.children)this.observer.observe(card);
  }
  enqueue(n) {
    const card=this.grid.querySelector(`[data-page="${n}"]`);
    if(!card||card.dataset.rendering||card.dataset.failed||this.cache.has(n)||this.queue.includes(n))return;
    this.queue.push(n);
  }
  pump() {
    if(this.destroyed)return;
    while(this.active<2 && this.queue.length) {
      const n=this.queue.shift();if(!this.visible.has(n))continue;
      this.active++;
      this.thumbnail(n).finally(()=>{this.active--;this.pump();});
    }
  }
  async render(n,canvas,maxWidth,maxHeight,maxPixels,largeToken) {
    let page,task,timer;
    const deadline=new Promise((_,reject)=>{timer=setTimeout(()=>{task?.cancel();reject(new Error('Preview timed out. You can still select and export this page.'));},20000);});
    try {
      page=await Promise.race([this.pdf.getPage(n),deadline]);
      if(this.destroyed || (largeToken!==undefined && largeToken!==this.largeVersion))return;
      const natural=page.getViewport({scale:1});
      const scale=Math.min(maxWidth/natural.width,maxHeight/natural.height,Math.sqrt(maxPixels/(natural.width*natural.height)));
      const viewport=page.getViewport({scale});
      canvas.width=Math.max(1,Math.ceil(viewport.width));canvas.height=Math.max(1,Math.ceil(viewport.height));
      task=page.render({canvasContext:canvas.getContext('2d'),viewport});this.tasks.add(task);if(largeToken!==undefined)this.largeTask=task;
      await Promise.race([task.promise,deadline]);
    }finally{clearTimeout(timer);if(task)this.tasks.delete(task);if(this.largeTask===task)this.largeTask=null;page?.cleanup();}
  }
  async thumbnail(n) {
    const card=this.grid.querySelector(`[data-page="${n}"]`);if(!card)return;
    card.dataset.rendering='true';const slot=card.querySelector('.split-thumb');slot.textContent='Loading preview…';
    const canvas=document.createElement('canvas');canvas.setAttribute('aria-hidden','true');
    try {
      await this.render(n,canvas,200,250,50000);
      if(this.destroyed)return;
      slot.replaceChildren(canvas);this.cache.set(n,canvas);this.evict();
    }catch{
      if(!this.destroyed){slot.textContent=`Preview unavailable · Page ${n}. You can still select and export this page.`;card.dataset.failed='true';}
      canvas.width=canvas.height=0;
    }finally{delete card.dataset.rendering;}
  }
  evict() {
    while(this.cache.size>24) {
      const n=[...this.cache.keys()].find(n=>!this.visible.has(n))??this.cache.keys().next().value;
      const canvas=this.cache.get(n);canvas.width=canvas.height=0;this.cache.delete(n);
      const slot=this.grid.querySelector(`[data-page="${n}"] .split-thumb`);if(slot)slot.textContent='Scroll to preview';
    }
  }
  async enlarge(n,canvas) {
    if(!this.pdf)throw new Error('Page previews are not available. You can still select pages and export.');
    const token=this.largeVersion=(this.largeVersion||0)+1;
    await this.render(n,canvas,1100,1400,2000000,token);
  }
  cancelEnlarge(){this.largeVersion=(this.largeVersion||0)+1;this.largeTask?.cancel();}
  cancelRenders(){for(const task of this.tasks)task.cancel();}
  destroy() {
    this.destroyed=true;this.observer?.disconnect();this.queue=[];this.cancelRenders();
    for(const canvas of this.cache.values())canvas.width=canvas.height=0;
    this.cache.clear();this.visible.clear();
    const result=this.loading?.destroy();result?.catch(()=>{});
    this.pdf=null;
  }
}
