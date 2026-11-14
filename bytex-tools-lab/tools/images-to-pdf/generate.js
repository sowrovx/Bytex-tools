/* PDF generation from full-resolution originals or the cached, documented PNG conversion. */
(function(root){
  async function generate(images,settings,progress){
    const limits=ByteXImageCodec.LIMITS;
    if(!images.length||images.length>limits.files)throw new Error('Choose between 1 and 50 valid images.');
    if(images.reduce((n,r)=>n+r.file.size,0)>limits.totalBytes||images.reduce((n,r)=>n+r.info.pixels,0)>limits.totalPixels)throw new Error('Input size or pixel workload limit exceeded. Use fewer images.');
    ByteXImageLayout.validate(settings);
    const {PDFDocument,rgb,pushGraphicsState,popGraphicsState,concatTransformationMatrix,PDFRawStream}=PDFLib;
    const pdf=await PDFDocument.create(),notes=new Set(),layouts=[];
    const color=[1,3,5].map(i=>parseInt(settings.background.slice(i,i+2),16)/255);
    for(let i=0;i<images.length;i++){
      progress(`Preparing image ${i+1} of ${images.length}`);
      const source=images[i],info=source.info;
      if(!source.file.size||source.file.size>limits.fileBytes||info.pixels>limits.pixels)throw new Error('An image exceeds the processing limits. Remove it and try again.');
      info.notices?.forEach(n=>notes.add(n));
      const pageLayout=ByteXImageLayout.calculate(info,settings);if(pageLayout.notice)notes.add(pageLayout.notice);
      const bytes=new Uint8Array(await (source.prepared||source.file).arrayBuffer());
      const encoded=ByteXImageCodec.parse(bytes);
      const expectedW=source.prepared?info.width:info.rawWidth,expectedH=source.prepared?info.height:info.rawHeight;
      if(encoded.rawWidth!==expectedW||encoded.rawHeight!==expectedH)throw new Error('Image dimensions changed unexpectedly. Remove this image and add it again.');
      const embedded=encoded.type==='image/jpeg'?await pdf.embedJpg(bytes):await pdf.embedPng(bytes);
      progress(`Adding page ${i+1} of ${images.length}`);
      const page=pdf.addPage([pageLayout.pageWidth,pageLayout.pageHeight]);
      page.drawRectangle({x:0,y:0,width:pageLayout.pageWidth,height:pageLayout.pageHeight,color:rgb(...color)});
      const geometry=source.prepared?{...info,rawWidth:info.width,rawHeight:info.height,orientation:1}:info;
      page.pushOperators(pushGraphicsState(),concatTransformationMatrix(...ByteXImageLayout.pdfMatrix(geometry,pageLayout)));
      page.drawImage(embedded,{x:0,y:0,width:1,height:1});page.pushOperators(popGraphicsState());
      // Eager embedding frees the PNG embedder's decoded channel buffers before the next image.
      await embedded.embed();
      let streams=0;for(const [,object]of pdf.context.enumerateIndirectObjects())if(object instanceof PDFRawStream)streams+=object.contents.length;
      if(streams>limits.outputBytes)throw new Error('PDF image data exceeds 150 MiB. Use fewer or smaller source images.');
      layouts.push(pageLayout);
    }
    progress('Preparing download');pdf.setProducer('ByteX Images to PDF / pdf-lib 1.17.1');pdf.setCreator('ByteX Images to PDF');
    const bytes=await pdf.save();if(bytes.length>limits.outputBytes)throw new Error('PDF exceeds 150 MiB. Use fewer or smaller images.');
    const reopened=await PDFDocument.load(bytes,{updateMetadata:false});if(reopened.getPageCount()!==images.length)throw new Error('PDF page-count verification failed. Please retry.');
    const pageDescription=settings.size==='image'?'Match Image at 96 px/in':settings.size==='a4'?'A4':'Letter';
    const summary=`${pageDescription} · ${settings.size==='image'?'Image orientation':settings.orientation==='auto'?'Auto orientation per image':settings.orientation} · ${settings.margin} mm margins · Background ${settings.background.toUpperCase()} · Proportions preserved`;
    return {bytes,pages:images.length,summary,notes:[...notes],layouts};
  }
  root.ByteXImagesPDF={generate};
})(globalThis);
