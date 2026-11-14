/* Worker-only export. Reuses the Merger's validated/normalized PDF policy. */
'use strict';
self.ByteXSplitExport = (() => {
  const { PDFDocument, PDFObjectCopier, PDFPage, PDFName, PDFDict, PDFArray } = PDFLib;
  const name=PDFName.of, MAX=150*1048576;
  function omitExcludedLinks(doc, included, warnings) {
    // A single copier must never pull excluded pages in through annotation references.
    const allowed=new Set(included.map(n=>String(doc.getPage(n-1).ref)));
    for (const page of doc.getPages()) {
      const annots=page.node.lookupMaybe(name('Annots'),PDFArray);
      for (const ref of annots?.asArray() || []) {
        const annotation=doc.context.lookup(ref); if (!(annotation instanceof PDFDict)) continue;
        if(annotation.has(name('IRT'))){annotation.delete(name('IRT'));warnings.add('Comment reply threading is omitted; individual comments are retained.');}
        const action=annotation.lookup(name('A'));
        for (const [dict,key,owner,remove] of [[annotation,'Dest',annotation,'Dest'],[action,'D',annotation,'A']]) {
          if (!(dict instanceof PDFDict)) continue;
          if (key==='D' && String(dict.get(name('S')))!=='/GoTo') continue;
          const dest=dict.lookup(name(key));
          if (dest instanceof PDFArray && !allowed.has(String(dest.get(0)))) {
            owner.delete(name(remove));warnings.add('Links to pages outside each exported PDF are omitted.');
          }
        }
        // Parent/pop-up relationships normally stay on the same page. Avoid copying other pages.
        for (const key of ['Popup','Parent']) {
          const related=annotation.lookup(name(key));
          if (related instanceof PDFDict && related.has(name('P')) && !allowed.has(String(related.get(name('P'))))) annotation.delete(name(key));
        }
      }
    }
  }
  async function subset(doc, pages, progress, warnings) {
    const out=await PDFDocument.create(), copier=PDFObjectCopier.for(doc.context,out.context);
    for (let i=0;i<pages.length;i++) {
      progress(`Extracting page ${i+1} of ${pages.length} (source page ${pages[i]})`);
      const ref=copier.copy(doc.getPage(pages[i]-1).ref);
      out.addPage(PDFPage.of(out.context.lookup(ref),ref,out));
    }
    const layers={groups:[],off:[],order:[],radio:[],locked:[],usage:[]};
    ByteXPDF.copyLayers(doc,out,copier,layers);
    if (layers.groups.length) out.catalog.set(name('OCProperties'),out.context.obj({OCGs:layers.groups,D:{BaseState:'ON',OFF:layers.off,Order:layers.order,RBGroups:layers.radio,Locked:layers.locked,AS:layers.usage}}));
    out.setProducer('ByteX PDF Splitter / pdf-lib 1.17.1');out.setCreator('ByteX PDF Splitter');
    const bytes=await out.save();
    if (bytes.length>MAX) throw new Error('Output exceeds 150 MiB. Select fewer pages and try again.');
    const reopened=await PDFDocument.load(bytes,{updateMetadata:false});
    if (reopened.getPageCount()!==pages.length) throw new Error('Export verification failed. Please retry.');
    return bytes;
  }
  async function run(file, selected, mode, progress) {
    if (!file.size || file.size>ByteXPDF.LIMITS.fileBytes) throw new Error('Choose a nonempty PDF no larger than 100 MiB.');
    const {doc,warnings:notes}=await ByteXPDF.prepare(new Uint8Array(await file.arrayBuffer()));
    const pages=[...new Set(selected)].sort((a,b)=>a-b), count=doc.getPageCount(), warnings=new Set(notes.map(n=>n.replaceAll('merged PDF','exported PDF')));
    if (!pages.length || pages.some(n=>!Number.isInteger(n)||n<1||n>count)) throw new Error('Select at least one existing page.');
    if (!['pdf','zip'].includes(mode)) throw new Error('Choose PDF or ZIP output.');
    if (mode==='pdf') {
      omitExcludedLinks(doc,pages,warnings);
      return {bytes:await subset(doc,pages,progress,warnings),pages:pages.length,files:1,warnings:[...warnings]};
    }
    // Every output has one page, so cross-page links cannot survive in a ZIP entry.
    // Remove all cross-page links once, keeping only links within each source page.
    for (const page of doc.getPages()) {
      const annots=page.node.lookupMaybe(name('Annots'),PDFArray);
      for (const ref of annots?.asArray()||[]) {
        const a=doc.context.lookup(ref);if (!(a instanceof PDFDict)) continue;
        if(a.has(name('IRT'))){a.delete(name('IRT'));warnings.add('Comment reply threading is omitted; individual comments are retained.');}
        for(const key of ['Popup','Parent']){const related=a.lookup(name(key));if(related instanceof PDFDict && related.has(name('P')) && String(related.get(name('P')))!==String(page.ref))a.delete(name(key));}
        const action=a.lookup(name('A'));
        for (const [dict,key,remove] of [[a,'Dest','Dest'],[action,'D','A']]) {
          if (!(dict instanceof PDFDict) || (key==='D'&&String(dict.get(name('S')))!=='/GoTo')) continue;
          const d=dict.lookup(name(key));
          if(d instanceof PDFArray && String(d.get(0))!==String(page.ref)) {a.delete(name(remove));warnings.add('Links to pages outside each exported PDF are omitted.');}
        }
      }
    }
    const zip=ByteXZip.create(MAX);
    const basename=String(file.name).normalize('NFKC').replace(/(?:\.pdf)+$/ig,'').replace(/[^\p{L}\p{N}._ -]/gu,'-').replace(/^[. ]+|[. ]+$/g,'').slice(0,70)||'document';
    const pad=Math.max(3,String(count).length);
    for(let i=0;i<pages.length;i++) {
      progress(`Extracting page ${i+1} of ${pages.length} (source page ${pages[i]})`);
      const bytes=await subset(doc,[pages[i]],()=>{},warnings);
      zip.add(`${basename}-page-${String(pages[i]).padStart(pad,'0')}.pdf`,bytes);
    }
    progress('Creating ZIP');const bytes=zip.finish();
    return {bytes,pages:pages.length,files:pages.length,warnings:[...warnings]};
  }
  return {run};
})();
