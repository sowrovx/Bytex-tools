# ByteX PDF Merger

Buildless HTML/CSS/vanilla JavaScript. All PDF processing runs in a local dedicated Web Worker. No uploads, framework, remote runtime assets, account or automatic download.

## Run

From the project root: `python3 -m http.server 8000 --bind 127.0.0.1`.
Open http://localhost:8000/tools/pdf-merger/ . Integration sandbox uses port 8001. Stop with Ctrl+C. Workers require HTTP(S), not a double-clicked file. Current browsers with Web Workers and Web Crypto are required.

## Files and dependency

- `index.html`: tool markup; integrated copy reuses the website's header/footer and `site-shell.js`.
- `tool.css`: styles scoped to `.pdf-tool`; integrated shell adjustments under `.tool-page`.
- `ui.js`: selection, stable ordering, SHA-256 duplicate review, UI events, filenames, worker lifecycle and object URL cleanup. Processing rules live separately.
- `pdf-worker.js`: operation dispatch and transferable output bytes.
- `pdf-processing.js`: parsing, feature policy, validation and page copying, independent of UI state/events.
- `vendor/pdf-lib-1.17.1.min.js`: pinned browser UMD distribution of pdf-lib 1.17.1, MIT. Its unmodified license is `vendor/LICENSE.pdf-lib.md`. No CDN is contacted at runtime.
- `vendor/DEPENDENCY.json`: original URLs, version, and SHA-256 for the vendored distribution.

Official documentation reviewed before implementation: https://pdf-lib.js.org/docs/api/classes/pdfdocument (`load`, `copyPages`, `save`, `isEncrypted`) and https://github.com/Hopding/pdf-lib (limitations and encryption handling). Version 1.17.1 is deliberately pinned; review upstream changes before replacing the bundle. This is not a claim of recent upstream releases or guaranteed future maintenance.

## Limits and behavior

20 selected PDFs, 100 MiB per file, 250 MiB combined inputs, 1,000 combined pages. A MiB is 1,048,576 bytes. Pending duplicates reserve count, size and pages until removed; their explicit Keep action is required before merging. Extension and MIME are hints only: actual contents must parse. Zero-length/size/count checks precede expensive work; page counts can only be checked after parsing. Each validation or merge worker has a two-minute deadline.

Defaults bound common desktop/mobile workloads and avoid unbounded input allocations; they do not guarantee low memory usage for all PDFs. Decompression and object graphs can greatly exceed compressed input size. Workers isolate heavy work from UI interactions. A timeout or Cancel merge terminates the worker. Selecting/editing/reordering files is disabled during processing. Validation is sequential after synchronous row reservation, so completion timing cannot reorder files. Errors stay individual, valid files remain usable, and rejected rows release their File references.

Content hashes flag identical bytes even with renamed files; matching name, size and modification date is also a likely duplicate hint. Users may explicitly keep or remove each copy. Filenames are assigned with textContent. Output names replace unsafe/path characters, strip repeated terminal .pdf extensions, handle reserved Windows device names and default to `bytex-merged.pdf` when empty.

Any input/order/duplicate decision clears previous output and revokes its object URL. Editing only the output name changes the download name without regenerating PDF bytes. Reset clears input references and output. Downloads start only on explicit click; success shows actual bytes and page count. Processing errors/cancellation retain the list and order for retry.

## Supported PDFs and processing policy

There is **no minimum size**: valid 3 KB and 5 KB PDFs work. The maximum limits above still apply. Content parsing determines support, not extension, MIME or file size alone.

- Static text, scanned pages, embedded images, vector graphics, mixed sizes, crop boxes and rotations stay as PDF objects, without rasterization. This does not compress PDFs.
- Bookmarks are accepted, with notices that outlines are omitted.
- Saved AcroForm field appearances are flattened into page content (no longer editable). Existing appearances preserve embedded fonts and saved visual values. Forms requiring regenerated appearances or lacking usable appearances return an actionable error rather than silently losing field values. Dynamic XFA remains unsupported.
- Ordinary URI links (HTTP(S), mailto, tel), local explicit destinations and resolved named destinations are preserved. Internal page references are remapped into the output, including when files change order. Unsupported/unresolvable actions are removed with notices.
- Text comments/popups, highlights, underlines, strikeouts, squiggles, ink, lines, rectangles, circles, polygons, free text, stamps and caret annotations are copied. Rich-media/3D and unknown annotation types require static export.
- Standard optional-content groups are copied with the same object-reference mapping as page resources. Combined catalog groups retain default ON/OFF state, ordering, radio groups, locked groups and usage settings. Alternative layer configurations are omitted with a notice. Exotic layer behavior is not guaranteed across every viewer.
- Opening-page instructions, automatic page/document actions and PDF scripts no longer reject an otherwise usable PDF. Actions are not executed and are omitted from the result with notices.
- Digital signatures do not remain valid after merging. Signature dictionaries are not intentionally carried over; where a signature widget has an appearance, form flattening preserves its visible appearance as static content. A notice explicitly disclaims retained signature validity. Missing/unsupported widget appearances require static export. No real cryptographic-signature validation is performed.
- Embedded/associated attachments and file-attachment annotation icons are excluded with notices. A new output catalog excludes source author/title metadata, bookmarks, scripts, tagging/accessibility structures and viewer preferences. This is not a sanitizer or PDF/A/accessibility-conformance promise.
- Password-protected/encrypted files still require an authorized unencrypted source. No encryption bypass, password removal or ignoreEncryption option is used. Corrupt/truncated PDFs and unsupported dynamic structures are reported individually.

The shared object copier is the pinned pdf-lib `PDFObjectCopier`, used by its own page-copy implementation. Copying source page **references** through one copier per source ensures that annotation page references, link destinations and OCG references point to the same output objects. This low-level API warrants regression checks on any dependency upgrade. Official form-flattening documentation: https://pdf-lib.js.org/docs/api/classes/pdfform#flatten .

Not all PDF variants can be guaranteed. Inspect warnings and review the result in your PDF viewer. Input documents are never modified on disk.

## QA

`tests/pdf_merger_checks.py` uses Python Playwright plus PyMuPDF, only for testing. Serve both projects on 8000/8001 and run the script with those optional dependencies installed. It creates labeled fixtures under `tests/pdf-merger/fixtures/`, downloads real merged PDFs, reopens them independently, and compares page count, extracted text/order, media/crop boxes, rotations, image counts and rendered pixel hashes. Screenshots and results are under `tests/pdf-merger/`. See `tests/PDF-MERGER-RESULTS.md` for actual results and untested platforms.

Broader compatibility regression: `tests/pdf_compatibility_checks.py`; evidence `tests/pdf-merger/COMPATIBILITY-RESULTS.json`. Tests exact 3,000/5,000-byte fixtures, form flattening, comments/highlights/stamps, links and default layer visibility. Form rendering comparisons allow glyph antialiasing changes only within the original field rectangle; other page pixels must match exactly.
