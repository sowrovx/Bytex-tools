/* Pure limits, renderer-viewport workload and safe output naming. */
import {safeName} from '../pdf-splitter/files.js';
export const LIMITS=Object.freeze({inputBytes:100*1048576,pages:1000,edge:10000,pagePixels:24000000,totalPixels:120000000,outputBytes:150*1048576,deadline:120000,thumbPixels:40000,thumbCache:24,largePixels:1000000});
export function validateSettings(s){
  if(!['png','jpg'].includes(s.format))throw new Error('Choose PNG or JPG.');
  if(!Number.isInteger(s.dpi)||s.dpi<36||s.dpi>600)throw new Error('Enter a whole-number resolution from 36 to 600 DPI.');
  if(!Number.isFinite(s.quality)||s.quality<.1||s.quality>1)throw new Error('JPG quality must be 10–100%.');
}
export const pixelExtent=value=>Math.max(1,Math.ceil(value-1e-7));
export function dimensions(view,s){
  validateSettings(s);const width=pixelExtent(view.width*s.dpi/72),height=pixelExtent(view.height*s.dpi/72);
  return {width,height,pixels:width*height};
}
export function workload(views,pages,s){
  validateSettings(s);let pixels=0;
  for(const n of pages){const d=dimensions(views[n-1],s);
    if(d.width>LIMITS.edge||d.height>LIMITS.edge||d.pixels>LIMITS.pagePixels)throw new Error(`Page ${n} would be ${d.width.toLocaleString()} × ${d.height.toLocaleString()} pixels. Limit: 10,000 per edge and 24 megapixels per page. Lower the resolution.`);
    pixels+=d.pixels;
  }
  if(pixels>LIMITS.totalPixels)throw new Error('Selected output exceeds 120 megapixels. Select fewer pages or lower the resolution.');
  return pixels;
}
export function basename(value){return safeName(String(value).replace(/(?:\.(?:pdf|png|jpe?g|zip))+$/ig,''),'pdf','bytex').slice(0,-4);}
export function entryName(base,n,count,format){return `${basename(base)}-page-${String(n).padStart(Math.max(3,String(count).length),'0')}.${format}`;}
export const transparent=s=>s.format==='png'&&s.transparent;
