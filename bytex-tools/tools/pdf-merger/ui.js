/* File order and browser UI only. File contents are parsed in pdf-worker.js. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const LIMITS = { files: 20, fileBytes: 100 * 1048576, totalBytes: 250 * 1048576, pages: 1000 };
  let rows = [], nextID = 0, busy = false, job = null, outputURL = null, draggedID = null;
  const size = bytes => `${(bytes / 1048576).toFixed(2)} MiB (${bytes.toLocaleString()} bytes)`;
  const valid = () => rows.filter(r => r.state === 'valid');
  const active = () => rows.filter(r => r.file);
  const totalPages = () => active().reduce((n,r) => n + (r.pages || 0), 0);
  function status(message) { $('status').textContent = message; }
  function invalidate() {
    if (outputURL) URL.revokeObjectURL(outputURL);
    outputURL = null; $('download').removeAttribute('href'); $('result').hidden = true;
    $('output-info').textContent = ''; $('output-notices').textContent = '';
  }
  function filename(value) {
    let clean = value.normalize('NFKC').replace(/[\x00-\x1f\x7f<>:"/\\|?*]/g, '-').trim().replace(/[. ]+$/g, '');
    clean = clean.replace(/(?:\.pdf)+$/ig, '').replace(/[. ]+$/g, '').slice(0, 120);
    if (!clean || /^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/i.test(clean)) clean = 'bytex-merged';
    return clean + '.pdf';
  }
  function workerTask(data) {
    let worker, timer;
    const promise = new Promise((resolve, reject) => {
      const fail = message => { clearTimeout(timer); worker?.terminate(); reject(new Error(message)); };
      try { worker = new Worker('pdf-worker.js'); } catch { fail('Web Workers are unavailable. Open this page over HTTP in a current browser.'); return; }
      job = { cancel: () => fail('Cancelled. Your files and order have been retained.') };
      timer = setTimeout(() => fail('Processing time limit reached. Try fewer or smaller PDFs.'), 120000);
      worker.onmessage = ({ data: message }) => {
        if (message.type === 'progress') status(message.message);
        else {
          clearTimeout(timer); worker.terminate();
          if (message.type === 'error') reject(new Error(message.message)); else resolve(message.result);
        }
      };
      worker.onerror = event => { event.preventDefault(); fail('PDF worker could not run. Check that the local library is available and reload the page.'); };
      worker.postMessage(data);
    });
    return promise.finally(() => { job = null; });
  }
  function action(label, command, row, disabled = false) {
    const button = document.createElement('button'); button.type = 'button';
    button.textContent = label; button.dataset.action = command;
    button.setAttribute('aria-label', `${label}: ${row.name}`); button.disabled = busy || disabled;
    button.onclick = () => change(row.id, command); return button;
  }
  function render(focus) {
    $('files').replaceChildren();
    const selected = valid(); let position = 0;
    for (const row of rows) {
      const li = document.createElement('li'); li.dataset.id = row.id;
      li.className = `pdf-row ${row.state}`; li.draggable = !busy && row.state === 'valid';
      const index = document.createElement('span'); index.className = 'pdf-position'; index.textContent = row.state === 'valid' ? String(++position).padStart(2,'0') : '—';
      const detail = document.createElement('div'); detail.className = 'pdf-detail';
      const title = document.createElement('strong'); title.textContent = row.name;
      const info = document.createElement('p'); info.className = 'fine';
      info.textContent = `${size(row.size)}${row.pages ? ` · ${row.pages} page${row.pages === 1 ? '' : 's'}` : ''}`;
      const note = document.createElement('p'); note.className = 'pdf-note';
      note.textContent = row.state === 'reading' ? 'Reading files — validating this PDF…' : row.state === 'duplicate' ? 'Likely duplicate. Keep this copy or remove it before merging.' : row.message || 'Ready';
      if (row.warnings?.length) note.textContent += ' ' + row.warnings.join(' ');
      detail.append(title, info, note);
      const controls = document.createElement('div'); controls.className = 'pdf-actions';
      if (row.state === 'valid') {
        const i = rows.indexOf(row);
        controls.append(action('Move Up','up',row,i === 0), action('Move Down','down',row,i === rows.length - 1));
      }
      if (row.state === 'duplicate') controls.append(action('Keep duplicate','keep',row));
      controls.append(action('Remove','remove',row)); li.append(index, detail, controls);
      li.addEventListener('dragstart', e => { if (busy) { e.preventDefault(); return; } draggedID = row.id; e.dataTransfer.setData('text/plain', String(row.id)); e.dataTransfer.effectAllowed = 'move'; });
      li.addEventListener('dragover', e => { if (!busy && draggedID !== null) { e.preventDefault(); e.dataTransfer.dropEffect = 'move'; } });
      li.addEventListener('drop', e => {
        if (busy || draggedID === null) return;
        e.preventDefault(); e.stopPropagation();
        const from = rows.findIndex(r => r.id === draggedID), to = rows.indexOf(row);
        if (from < 0 || from === to) return;
        const [moved] = rows.splice(from,1); rows.splice(to,0,moved); draggedID = null;
        invalidate(); render(); status('File order updated.');
      });
      li.addEventListener('dragend', () => { draggedID = null; });
      $('files').append(li);
    }
    $('totals').textContent = `${selected.length} valid files · ${selected.reduce((n,r)=>n+r.pages,0).toLocaleString()} pages · ${size(selected.reduce((n,r)=>n+r.size,0))}`;
    $('merge').disabled = busy || selected.length < 2 || rows.some(r => r.state === 'duplicate');
    for (const id of ['drop','add','clear','reset','output-name','file']) $(id).disabled = busy;
    $('clear').disabled = busy || !rows.length;
    $('cancel').hidden = !busy || $('cancel').dataset.mode !== 'merge';
    $('files').setAttribute('aria-busy', String(busy));
    if (focus) { const item = $('files').querySelector(`[data-id="${focus.id}"]`); const target = item?.querySelector(`[data-action="${focus.command}"]`); (target && !target.disabled ? target : item?.querySelector('button:not(:disabled)'))?.focus(); }
  }
  function change(id, command) {
    if (busy) return;
    const i = rows.findIndex(r => r.id === id); if (i < 0) return;
    invalidate();
    if (command === 'remove') rows.splice(i,1);
    if (command === 'keep') { rows[i].state = 'valid'; rows[i].message = 'Duplicate kept by you.'; }
    if (command === 'up' && i > 0) [rows[i-1],rows[i]] = [rows[i],rows[i-1]];
    if (command === 'down' && i < rows.length-1) [rows[i+1],rows[i]] = [rows[i],rows[i+1]];
    render(command === 'remove' ? null : { id, command }); status('Selection updated. Merge again to create a new download.');
    if (command === 'remove') ($('files').querySelector('button:not(:disabled)') || $('add')).focus();
  }
  async function add(files) {
    if (busy || !files.length) return;
    invalidate(); busy = true; $('cancel').dataset.mode = 'reading';
    const batch = [];
    // Reserve positions synchronously, before any asynchronous read can finish.
    const available = LIMITS.files - active().length;
    let skipped = Math.max(0, files.length - available);
    for (const file of Array.from(files).slice(0, available)) {
      const row = { id: ++nextID, name: file.name, size: file.size, file, state: 'reading' };
      if (!file.size || file.size > LIMITS.fileBytes) { row.state = 'error'; row.message = 'Each PDF must be nonempty and no larger than 100 MiB.'; row.file = null; }
      else if (active().reduce((n,r)=>n+r.size,0) + file.size > LIMITS.totalBytes) { row.state = 'error'; row.message = 'Total input limit: 250 MiB. Remove files and add this PDF again.'; row.file = null; }
      rows.push(row); if (row.state === 'reading') batch.push(row);
    }
    render();
    for (const row of batch) {
      status(`Reading files — ${row.name}`);
      try {
        const result = await workerTask({ type: 'inspect', file: row.file });
        if (totalPages() + result.pages > LIMITS.pages) throw new Error('Total page limit: 1,000. Remove files and add this PDF again.');
        Object.assign(row, result);
        const duplicate = rows.some(r => r !== row && r.hash && (r.hash === row.hash || (r.name === row.name && r.size === row.size && r.file?.lastModified === row.file.lastModified)));
        row.state = duplicate ? 'duplicate' : 'valid';
      } catch (error) { row.state = 'error'; row.message = error.message; row.file = null; }
      render();
    }
    busy = false; $('file').value = ''; render();
    status(`${skipped ? `${skipped} files were not added: maximum 20 selected PDFs. ` : ''}Reading complete. ${valid().length} valid PDFs. ${rows.some(r=>r.state==='error'||r.state==='duplicate'||r.warnings?.length) ? 'Review the file messages below.' : 'Arrange the files, then merge.'}`);
  }
  $('drop').onclick = $('add').onclick = () => $('file').click();
  $('file').onchange = e => add(e.target.files);
  for (const type of ['dragenter','dragover']) $('drop').addEventListener(type,e=>{e.preventDefault();if(!busy && draggedID===null)$('drop').classList.add('dragging');});
  for (const type of ['dragleave','drop']) $('drop').addEventListener(type,e=>{e.preventDefault();$('drop').classList.remove('dragging');});
  $('drop').addEventListener('drop',e=>{if(draggedID===null)add(e.dataTransfer.files);});
  document.addEventListener('dragover',e=>e.preventDefault()); document.addEventListener('drop',e=>e.preventDefault());
  $('merge').onclick = async () => {
    if ($('merge').disabled || busy) return;
    invalidate(); busy = true; $('cancel').dataset.mode = 'merge'; render(); status('Reading files');
    try {
      const result = await workerTask({ type: 'merge', files: valid().map(r=>r.file) });
      const blob = new Blob([result.bytes], { type:'application/pdf' });
      outputURL = URL.createObjectURL(blob); $('download').href = outputURL;
      $('output-name').value = filename($('output-name').value); $('download').download = $('output-name').value;
      $('output-info').textContent = `${result.pages} pages · ${size(blob.size)}`;
      $('output-notices').textContent = (result.warnings || []).join(' ');
      $('result').hidden = false; status('Merged PDF ready. Review the filename and download when you are ready.');
    } catch (error) { status(error.message); }
    finally { busy = false; render(); }
  };
  $('cancel').onclick = () => job?.cancel();
  function reset() { if(busy)return;invalidate();rows=[];$('output-name').value='bytex-merged.pdf';$('file').value='';render();status('Choose at least two PDFs to get started.');$('drop').focus(); }
  $('clear').onclick = $('reset').onclick = reset;
  $('output-name').addEventListener('input',()=>{if(outputURL)$('download').download=filename($('output-name').value);});
  $('output-name').addEventListener('change',()=>{$('output-name').value=filename($('output-name').value);if(outputURL)$('download').download=$('output-name').value;});
  window.addEventListener('pagehide',()=>{job?.cancel();invalidate();});
  // Integrated pages use site-shell.js. Standalone pages retain their existing preference key.
  if ($('theme')) {
    let theme='dark';try{theme=localStorage.getItem('bytex-tools-theme')||'dark';}catch{}
    function apply(value){document.body.dataset.theme=value;$('theme').textContent=value==='light'?'Dark theme ☾':'Light theme ☼';$('theme').setAttribute('aria-pressed',String(value==='light'));}
    apply(theme);$('theme').onclick=()=>{theme=document.body.dataset.theme==='light'?'dark':'light';apply(theme);try{localStorage.setItem('bytex-tools-theme',theme);}catch{}};
  }
  render();
})();
