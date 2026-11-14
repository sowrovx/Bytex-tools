/* Browser-local PDF processing, separate from UI state and events. */
'use strict';
self.ByteXPDF = (() => {
  const LIMITS = Object.freeze({ files: 20, fileBytes: 100 * 1048576, totalBytes: 250 * 1048576, pages: 1000 });
  const { PDFDocument, PDFName, PDFDict, PDFArray, PDFInvalidObject, PDFObjectCopier, PDFPage } = PDFLib;
  const name = PDFName.of;
  const get = (dict, key) => dict instanceof PDFDict ? dict.lookup(name(key)) : undefined;
  const text = object => object?.decodeText ? object.decodeText() : String(object || '');
  const values = object => object instanceof PDFArray ? object.asArray() : [];
  function unsupported(feature) {
    throw new Error(`${feature} cannot be preserved by this merger. Export a regular, static PDF from the original application, review it, then add that copy.`);
  }
  function namedDestination(doc, key) {
    const direct = get(doc.catalog, 'Dests');
    if (direct instanceof PDFDict && direct.has(name(key))) return get(direct, key);
    const root = get(get(doc.catalog, 'Names'), 'Dests');
    const seen = new Set();
    function search(node) {
      if (!(node instanceof PDFDict) || seen.has(node)) return;
      seen.add(node);
      const entries = values(get(node, 'Names'));
      for (let i = 0; i < entries.length; i += 2) if (text(doc.context.lookup(entries[i])) === key) return doc.context.lookup(entries[i + 1]);
      for (const child of values(get(node, 'Kids'))) { const found = search(doc.context.lookup(child)); if (found) return found; }
    }
    return search(root);
  }
  function destination(doc, object) {
    let value = doc.context.lookup(object);
    if (!(value instanceof PDFArray)) value = namedDestination(doc, text(value));
    if (value instanceof PDFDict) value = get(value, 'D');
    if (!(value instanceof PDFArray) || !value.size()) return;
    // A local destination must refer to an actual source page, so copying can remap it.
    if (!doc.getPages().some(p => p.ref.toString() === String(value.get(0)))) return;
    return value;
  }
  function cleanLink(doc, annotation, warnings) {
    const action = get(annotation, 'A');
    if (annotation.has(name('Dest'))) {
      const dest = destination(doc, annotation.get(name('Dest')));
      if (dest) annotation.set(name('Dest'), dest);
      else { annotation.delete(name('Dest')); warnings.add('Unresolvable link destinations are omitted.'); }
    }
    if (!(action instanceof PDFDict)) return;
    action.delete(name('Next'));
    const kind = String(action.get(name('S')));
    if (kind === '/GoTo') {
      const dest = destination(doc, action.get(name('D')));
      if (dest) action.set(name('D'), dest);
      else { annotation.delete(name('A')); warnings.add('Unresolvable link destinations are omitted.'); }
    } else if (kind === '/URI' && /^(https?:|mailto:|tel:)/i.test(text(get(action, 'URI')))) {
      // Preserve ordinary external links; no action is executed by the merger.
    } else {
      annotation.delete(name('A'));
      warnings.add('Scripts, file-launch actions and unsupported link actions are omitted.');
    }
  }
  async function load(bytes) {
    const head = new TextDecoder().decode(bytes.subarray(0, 1024));
    const tail = new TextDecoder().decode(bytes.subarray(Math.max(0, bytes.length - 2048)));
    if (!head.includes('%PDF-') || !tail.includes('%%EOF')) throw new Error('Invalid or truncated PDF. Export a fresh PDF and try again.');
    let doc;
    try { doc = await PDFDocument.load(bytes, { throwOnInvalidObject: true, updateMetadata: false }); }
    catch (error) {
      if (/encrypt/i.test(error.message)) throw new Error('This PDF is encrypted or password-protected. Open it in your PDF application and provide an unencrypted copy you are authorized to use. This merger does not bypass passwords or permissions.');
      throw new Error('Corrupt or unsupported PDF. Export a fresh PDF and try again.');
    }
    if (doc.isEncrypted) unsupported('Encrypted PDFs');
    const warnings = new Set();
    if (doc.catalog.has(name('Outlines'))) warnings.add('Bookmarks will not be included in the merged PDF. Page content is preserved.');
    if (doc.catalog.has(name('OCProperties'))) warnings.add('PDF layers and their default visibility are preserved; alternative layer configurations are omitted.');
    if (get(get(doc.catalog, 'Names'), 'EmbeddedFiles')) warnings.add('Embedded file attachments are omitted.');
    const formDict = get(doc.catalog, 'AcroForm');
    if (formDict instanceof PDFDict && formDict.has(name('XFA'))) unsupported('Dynamic XFA forms');
    if (get(doc.catalog, 'NeedsRendering')?.toString() === 'true') unsupported('Dynamic rendering');
    let signed = doc.catalog.has(name('Perms'));
    for (const [, object] of doc.context.enumerateIndirectObjects()) {
      if (object instanceof PDFInvalidObject) throw new Error('Corrupt PDF object. Export a fresh PDF.');
      const dict = object instanceof PDFDict ? object : object.dict;
      if (!(dict instanceof PDFDict)) continue;
      if (dict.has(name('ByteRange')) || String(dict.get(name('FT'))) === '/Sig' || String(dict.get(name('Type'))) === '/Sig') signed = true;
      if (dict.has(name('XFA'))) unsupported('Dynamic XFA forms');
      if (String(dict.get(name('Subtype'))) === '/FileAttachment') dict.delete(name('FS'));
      if (dict.has(name('JS')) || String(dict.get(name('S'))) === '/JavaScript') warnings.add('PDF scripts and automatic actions are not carried into the merged PDF.');
      for (const key of ['AA','OpenAction','PresSteps']) {
        if (dict.has(name(key))) { dict.delete(name(key)); warnings.add('Automatic opening and page actions are omitted; page content is preserved.'); }
      }
      if (dict.has(name('AF'))) { dict.delete(name('AF')); warnings.add('Embedded and associated file attachments are omitted.'); }
    }
    if (signed) warnings.add('Digital signatures are not retained or valid in the merged PDF. Any available visible signature appearance is preserved as static content.');
    if (formDict instanceof PDFDict) {
      try {
        const form = doc.getForm();
        if (form.getFields().length) {
          if (get(formDict, 'NeedsAppearances')?.toString() === 'true') unsupported('Forms requiring regenerated field appearances');
          // Keep existing appearances, including Unicode fonts, instead of synthesizing values.
          form.flatten({ updateFieldAppearances: false });
          warnings.add('Form fields are flattened to their existing visible appearance; fields cannot be edited in the merged PDF.');
        }
      } catch { unsupported('This form (its saved field appearances are missing or unsupported)'); }
    }
    const pages = doc.getPages();
    if (!pages.length) throw new Error('This PDF has no pages.');
    if (pages.length > LIMITS.pages) throw new Error('Page limit exceeded: at most 1,000 pages in total.');
    const supported = new Set(['/Link','/Text','/Popup','/Highlight','/Underline','/StrikeOut','/Squiggly','/Ink','/Line','/Square','/Circle','/Polygon','/PolyLine','/FreeText','/Stamp','/Caret']);
    for (const page of pages) {
      const { width, height } = page.getSize();
      if (!(Number.isFinite(width) && Number.isFinite(height) && width > 0 && height > 0)) unsupported('Invalid page dimensions');
      const annots = page.node.lookupMaybe(name('Annots'), PDFArray);
      if (!annots) continue;
      const kept = [];
      for (const ref of annots.asArray()) {
        const annotation = doc.context.lookup(ref);
        if (!(annotation instanceof PDFDict)) unsupported('Malformed annotations');
        const type = String(annotation.get(name('Subtype')));
        if (type === '/FileAttachment') { warnings.add('Embedded file attachments and their annotation icons are omitted.'); continue; }
        if (!supported.has(type)) unsupported(`Annotations of type ${type || 'unknown'}`);
        annotation.delete(name('AA'));
        if (type === '/Link') cleanLink(doc, annotation, warnings);
        else if (annotation.has(name('A'))) { annotation.delete(name('A')); warnings.add('Annotation actions are omitted; comments and visible annotations are preserved.'); }
        kept.push(ref);
      }
      page.node.set(name('Annots'), doc.context.obj(kept));
    }
    return { doc, warnings: [...warnings] };
  }
  async function inspect(file) {
    if (!file.size || file.size > LIMITS.fileBytes) throw new Error('Each PDF must be nonempty and no larger than 100 MiB. There is no minimum file size.');
    const bytes = new Uint8Array(await file.arrayBuffer());
    const { doc, warnings } = await load(bytes);
    const digest = await crypto.subtle.digest('SHA-256', bytes);
    return { pages: doc.getPageCount(), warnings, hash: Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, '0')).join('') };
  }
  function copyLayers(doc, out, copier, layers) {
    const props = get(doc.catalog, 'OCProperties');
    if (!(props instanceof PDFDict)) return;
    const config = get(props, 'D');
    const off = new Set(values(get(config, 'OFF')).map(String));
    const on = new Set(values(get(config, 'ON')).map(String));
    const baseOff = String(config?.get(name('BaseState'))) === '/OFF';
    for (const group of values(get(props, 'OCGs'))) {
      const copied = copier.copy(group); layers.groups.push(copied);
      if (off.has(String(group)) || (baseOff && !on.has(String(group)))) layers.off.push(copied);
    }
    for (const [key, target] of [['Order','order'],['RBGroups','radio'],['Locked','locked'],['AS','usage']]) {
      for (const item of values(get(config, key))) layers[target].push(copier.copy(item));
    }
  }
  async function merge(files, progress) {
    if (files.length < 2 || files.length > LIMITS.files) throw new Error('Choose between 2 and 20 valid PDFs.');
    if (files.some(f => !f.size || f.size > LIMITS.fileBytes) || files.reduce((n,f) => n + f.size, 0) > LIMITS.totalBytes) throw new Error('Input size limit exceeded.');
    const out = await PDFDocument.create();
    let count = 0;
    const warnings = new Set(), layers = { groups: [], off: [], order: [], radio: [], locked: [], usage: [] };
    for (let i = 0; i < files.length; i++) {
      progress(`Merging file ${i + 1} of ${files.length}`);
      const { doc, warnings: notes } = await load(new Uint8Array(await files[i].arrayBuffer()));
      notes.forEach(message => warnings.add(message)); count += doc.getPageCount();
      if (count > LIMITS.pages) throw new Error('Page limit exceeded: 1,000 pages in total.');
      // A shared copier maps actual page references, annotation links and layer groups together.
      const copier = PDFObjectCopier.for(doc.context, out.context);
      for (const page of doc.getPages()) {
        const ref = copier.copy(page.ref);
        out.addPage(PDFPage.of(out.context.lookup(ref), ref, out));
      }
      copyLayers(doc, out, copier, layers);
    }
    if (layers.groups.length) out.catalog.set(name('OCProperties'), out.context.obj({ OCGs: layers.groups, D: { BaseState: 'ON', OFF: layers.off, Order: layers.order, RBGroups: layers.radio, Locked: layers.locked, AS: layers.usage } }));
    progress('Preparing download');
    out.setProducer('ByteX PDF Merger / pdf-lib 1.17.1'); out.setCreator('ByteX PDF Merger');
    const bytes = await out.save();
    const reopened = await PDFDocument.load(bytes, { updateMetadata: false });
    if (reopened.getPageCount() !== count) throw new Error('Output verification failed. Please retry.');
    return { bytes, pages: count, warnings: [...warnings] };
  }
  return { LIMITS, inspect, merge, prepare: load, copyLayers };
})();
