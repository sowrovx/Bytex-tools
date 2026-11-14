'use strict';
importScripts('../pdf-merger/vendor/pdf-lib-1.17.1.min.js','../pdf-merger/pdf-processing.js','vendor/fflate-0.8.3.js','zip-writer.js','export-engine.js');
self.onmessage=async({data})=>{
  try {
    let result;
    if(data.type==='inspect') {
      result=await ByteXPDF.inspect(data.file);
      result.warnings=result.warnings.map(n=>n.replaceAll('merged PDF','exported PDF'));
    } else result=await ByteXSplitExport.run(data.file,data.pages,data.mode,message=>self.postMessage({type:'progress',message}));
    self.postMessage({type:'done',result},result.bytes?[result.bytes.buffer]:[]);
  }catch(error){self.postMessage({type:'error',message:(error.message||'PDF export failed. Try fewer pages or a static export of your document.').replace(/\bmerger\b/gi,'tool')});}
};
