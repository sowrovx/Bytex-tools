import {LIMITS} from './settings.js';
/* One preview render at a time. Only small visible thumbnails are retained. */
export class Previews{
  constructor(session,grid,settings){this.session=session;this.grid=grid;this.settings=settings;this.queue=[];this.cache=new Map();this.visible=new Set();this.epoch=0;this.paused=false;
    this.observer=new IntersectionObserver(entries=>{for(const e of entries){const n=+e.target.dataset.page;if(e.isIntersecting){this.visible.add(n);this.enqueue(n);}else this.visible.delete(n);}this.pump();},{rootMargin:'200px'});
    for(const card of grid.children)this.observer.observe(card);
  }
  enqueue(n){if(!this.cache.has(n)&&!this.queue.includes(n)&&this.activePage!==n)this.queue.push(n);}
  pump(){if(this.paused||this.running)return;const n=this.queue.shift();if(!n)return;if(!this.visible.has(n)){this.pump();return;}
    this.activePage=n;const epoch=this.epoch,canvas=document.createElement('canvas'),controller=this.controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),20000);
    this.running=this.session.render(n,canvas,this.settings(),{maxWidth:180,maxHeight:220,maxPixels:LIMITS.thumbPixels,signal:controller.signal}).then(()=>{
      if(this.paused||epoch!==this.epoch)return;
      const slot=this.grid.querySelector(`[data-page="${n}"] .pti-thumb`);slot?.replaceChildren(canvas);this.cache.set(n,canvas);
      while(this.cache.size>LIMITS.thumbCache){const key=[...this.cache.keys()].find(k=>!this.visible.has(k))??this.cache.keys().next().value;this.cache.get(key).width=this.cache.get(key).height=0;this.cache.delete(key);const old=this.grid.querySelector(`[data-page="${key}"] .pti-thumb`);if(old)old.textContent='Scroll to preview';}
    }).catch(()=>{if(!this.paused&&epoch===this.epoch){const slot=this.grid.querySelector(`[data-page="${n}"] .pti-thumb`);if(slot)slot.textContent='Preview unavailable. Enlarge or convert to retry.';}}).finally(()=>{clearTimeout(timer);if(!this.cache.has(n))canvas.width=canvas.height=0;this.running=null;this.activePage=null;this.pump();});
  }
  async pause(){this.paused=true;this.epoch++;this.controller?.abort();await this.running;}
  resume(){this.paused=false;for(const n of this.visible)this.enqueue(n);this.pump();}
  async refresh(){await this.pause();this.clear();this.resume();}
  clear(){for(const [n,c]of this.cache){c.width=c.height=0;const slot=this.grid.querySelector(`[data-page="${n}"] .pti-thumb`);if(slot)slot.textContent='Scroll to preview';}this.cache.clear();this.queue=[];}
  destroy(){this.paused=true;this.epoch++;this.observer.disconnect();this.controller?.abort();this.clear();}
}
