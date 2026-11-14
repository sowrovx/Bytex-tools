/* Shared, pure page geometry. Used unchanged by layout preview and PDF export. */
(function(root){
  const PT_PER_MM=72/25.4, PX_TO_PT=72/96, MAX_PAGE_PT=2880;
  const pageSizes={a4:[210*PT_PER_MM,297*PT_PER_MM],letter:[612,792]};
  function validate(settings){
    if(!['a4','letter','image'].includes(settings.size))throw new Error('Choose A4, Letter or Match Image.');
    if(!['auto','portrait','landscape'].includes(settings.orientation))throw new Error('Choose a page orientation.');
    if(!Number.isFinite(settings.margin)||settings.margin<0||settings.margin>500)throw new Error('Enter a margin from 0 to 500 mm.');
    if(!/^#[0-9a-f]{6}$/i.test(settings.background))throw new Error('Choose a valid page background color.');
  }
  function calculate(image,settings){
    validate(settings);
    const w=image.width,h=image.height,m=settings.margin*PT_PER_MM;
    if(!(Number.isFinite(w)&&Number.isFinite(h)&&w>0&&h>0))throw new Error('This image has invalid dimensions.');
    let pageWidth,pageHeight,orientation='portrait',notice='';
    if(settings.size==='image'){
      const available=MAX_PAGE_PT-2*m;
      if(available<=0)throw new Error('Margins leave no usable image area within the 40-inch page limit.');
      const scale=Math.min(1,available/(Math.max(w,h)*PX_TO_PT));
      pageWidth=w*PX_TO_PT*scale+2*m;pageHeight=h*PX_TO_PT*scale+2*m;
      orientation=w>h?'landscape':'portrait';
      if(scale<1)notice='Match Image physical size was reduced to fit the 40-inch page limit. Image pixels are unchanged.';
    }else{
      const [pw,ph]=pageSizes[settings.size];
      if(2*m>=Math.min(pw,ph))throw new Error('These margins leave no usable image area. Choose a smaller margin.');
      orientation=settings.orientation;
      if(orientation==='auto'){
        const portraitScale=Math.min((pw-2*m)/w,(ph-2*m)/h),landscapeScale=Math.min((ph-2*m)/w,(pw-2*m)/h);
        orientation=landscapeScale>portraitScale+1e-10?'landscape':'portrait';
      }
      [pageWidth,pageHeight]=orientation==='landscape'?[ph,pw]:[pw,ph];
    }
    const availableW=pageWidth-2*m,availableH=pageHeight-2*m;
    if(availableW<=0||availableH<=0)throw new Error('Margins leave no usable image area.');
    const fit=Math.min(availableW/w,availableH/h),drawWidth=w*fit,drawHeight=h*fit;
    return {pageWidth,pageHeight,x:(pageWidth-drawWidth)/2,y:(pageHeight-drawHeight)/2,drawWidth,drawHeight,margin:m,orientation,notice};
  }
  function orientationMatrix(orientation,w,h){
    return ({1:[1,0,0,1,0,0],2:[-1,0,0,1,w,0],3:[-1,0,0,-1,w,h],4:[1,0,0,-1,0,h],5:[0,1,1,0,0,0],6:[0,1,-1,0,h,0],7:[0,-1,-1,0,h,w],8:[0,-1,1,0,0,w]})[orientation||1];
  }
  function pdfMatrix(image,layout){
    const w=image.rawWidth,h=image.rawHeight,[a,b,c,d,e,f]=orientationMatrix(image.orientation,w,h);
    const sx=layout.drawWidth/image.width,sy=layout.drawHeight/image.height;
    return [a*w*sx,-b*w*sy,-c*h*sx,d*h*sy,layout.x+(c*h+e)*sx,layout.y+(image.height-d*h-f)*sy];
  }
  root.ByteXImageLayout=Object.freeze({PT_PER_MM,PX_TO_PT,MAX_PAGE_PT,calculate,validate,orientationMatrix,pdfMatrix});
})(globalThis);
