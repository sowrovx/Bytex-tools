/* Only thumbnail pixels are decoded here. PDF exports never use this canvas. */
export class LayoutPreview{
  constructor(canvas){this.canvas=canvas;this.version=0;this.bitmap=null;}
  async show(row,settings){
    const token=++this.version;this.bitmap?.close();this.bitmap=null;
    if(!row){this.canvas.width=this.canvas.height=0;return null;}
    const layout=ByteXImageLayout.calculate(row.info,settings),bitmap=await createImageBitmap(row.thumb);
    if(token!==this.version){bitmap.close();return null;}
    this.bitmap=bitmap;const scale=Math.min(600/layout.pageWidth,640/layout.pageHeight);
    const canvas=this.canvas;canvas.width=Math.max(1,Math.floor(layout.pageWidth*scale));canvas.height=Math.max(1,Math.floor(layout.pageHeight*scale));
    const ctx=canvas.getContext('2d');if(!ctx)throw new Error('Layout preview is unavailable; the PDF export still uses your page settings.');
    ctx.fillStyle=settings.background;ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
    ctx.drawImage(bitmap,layout.x*scale,(layout.pageHeight-layout.y-layout.drawHeight)*scale,layout.drawWidth*scale,layout.drawHeight*scale);
    // Preview-only guide; it is never drawn into the PDF.
    if(layout.margin>0){ctx.strokeStyle='#fd184388';ctx.setLineDash([4,4]);ctx.lineWidth=1;ctx.strokeRect(layout.margin*scale,layout.margin*scale,(layout.pageWidth-2*layout.margin)*scale,(layout.pageHeight-2*layout.margin)*scale);}
    return layout;
  }
  clear(){this.version++;this.bitmap?.close();this.bitmap=null;this.canvas.width=this.canvas.height=0;}
}
