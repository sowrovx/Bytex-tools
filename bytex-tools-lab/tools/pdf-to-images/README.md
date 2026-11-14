# PDF to Images Converter

Plain HTML/CSS/vanilla JavaScript, local browser processing, no build step or upload endpoint. Route: `tools/pdf-to-images/`. Requires HTTP(S), current browser canvas/module workers, IntersectionObserver and native dialog support. No OCR, PDF editing, compression or embedded-image extraction.

## Flow and defaults

One PDF → numbered page thumbnails → select pages → configure → convert → explicit download. Selection initially empty. PNG, 150 DPI pixel resolution, white background and JPG quality 90% are defaults. Quality is shown only for JPG. JPG always flattens onto white. Optional PNG transparency retains unpainted page areas; white already drawn by the PDF stays white. Exported pixels flatten text, links and forms. No digital-signature verification/validity claim.

A thumbnail label toggles one checkbox; Enlarge preview is a separate accessible button. The native modal supports Escape, initial focus and returning focus. Select All, Clear Selection, and the reused PDF Splitter range parser operate atomically: positive whole numbers, inclusive hyphen/en-dash ranges, surrounding spaces, comma separators; overlaps deduplicated; invalid/reversed/nonexistent entries rejected without partial selection. Valid ranges replace selection; checkboxes update canonical ranges. Export order is always source order.

Single selection creates one image with a review preview, source page number, pixel dimensions, format and actual bytes. Multiple selections create a STORE-mode ZIP with exactly one image per selected page, actual ZIP size and settings summary. ZIP is packaging, not a promise of smaller files. No automatic downloads.

Base filename defaults to sanitized source name without its extension. Reuses the Splitter filename sanitizer with additional PDF/PNG/JPG/ZIP suffix removal. Reserved/empty names fall back to `bytex`; entries use source page numbers with at least three digits (four at 1,000 pages): `document-page-005.png`; archive: `document-images.zip`. Settings, selection, filename and document changes revoke old output. Convert Again retains document/selection/settings and hides output. Reset and Start Over remove the PDF, cancel work and restore defaults; Choose Another PDF retains settings but replaces document, name, selection/previews and output.

## Rendering and supported features

Uses existing PDF.js 6.4.299 legacy module build, matching worker and full local CMap/font/WASM/ICC support assets. No interactive HTML annotation layer or scripting manager is created. `isEvalSupported:false`, XFA disabled, and strict rendering errors enabled. PDF contents are passed as local bytes, never a document URL. Scripts, document actions and link targets are never executed or opened by this tool.

Parsing determines acceptance, with a fast PDF header check first; extensions/MIME are not trusted. Password challenges are rejected. Non-null encryption permissions also reject empty-password encrypted PDFs; restrictions are not bypassed. XFA, recognized multimedia/3D annotations and widgets without usable saved appearances are rejected with static-export guidance. Ordinary bookmarks and attachments do not block rendering and do not become page image content.

Each page uses PDF.js `getViewport`, incorporating rotation, visible crop boundaries and user units. Unit-scale viewport dimensions are multiplied by DPI/72; exports render directly at `getViewport({scale:DPI/72})`. Canvas bounds round up with a 0.0000001-pixel tolerance to suppress floating-point extra pixels at exact integer boundaries. Match between predicted and actual dimensions was tested. DPI controls pixel dimensions, not a claimed matching image metadata tag. Mixed page sizes produce mixed image sizes; higher resolution cannot restore missing detail.

Previews and exports use the same display intent and `AnnotationMode.ENABLE_STORAGE`, including supported visible saved form/annotation appearances. No form editing is offered. Default optional-layer visibility is used. Popups/links remain noninteractive; some unsupported annotation appearances, dynamic behavior, missing/unusual fonts, browser color/profile handling and layer differences can affect fidelity. Review unusual PDFs in a PDF reader and export a reviewed static copy if needed. This is not exhaustive PDF conformance validation, a sanitizer, metadata scrubber or print-production color management.

## Workload limits and lifecycle

- One nonempty input up to 100 MiB and 1,000 pages; no minimum byte-size cutoff.
- DPI presets: 72, 150, 300. Custom whole-number 36–600 DPI; never silently reduced.
- Export: 10,000 pixels per edge, 24 million pixels per page, 120 million selected pixels and 150 MiB accumulated image/ZIP output.
- Load/conversion deadline: two minutes; preview tasks: 20 seconds.
- Thumbnails: sequential lazy rendering near viewport, maximum 40,000 pixels each, 24 cached canvases. Enlarged preview: at most one million pixels.

All selected dimensions are estimated before conversion using parsed viewport metadata; compressed PDF size alone is insufficient. The UI estimates RGBA pixel bytes (4 per pixel) and explains additional overhead. Preview jobs pause during export; pages render/encode sequentially. Full-size canvases are zeroed after each page; PDF.js page resources are cleaned and document render caches are cleaned between export pages. ZIP uses a dedicated cancellable worker, reusing fflate ZipPassThrough; image buffers transfer one at a time rather than accumulating a second source array. ZIP chunks still accumulate and final assembly needs another contiguous buffer; output near 150 MiB may consume substantially more memory.

Cancel stops current rendering, terminates ZIP packaging and abandons pending page requests/native encoding callbacks safely; native image encoding itself is not forcibly terminated. Late results cannot produce output. Reset/replacement destroys the old PDF.js loading task/document/worker, aborts previews/exports, clears canvases and revokes result URLs. Revision guards prevent old jobs updating new UI. Resource/selected-page failure produces no incomplete download and retains selection/settings for retry. These workload bounds reduce memory risk; a hard browser process-memory cap or success on every low-memory device is not guaranteed.

## Modules and dependencies

- `document.js`: parser/loading policy, viewport metadata, annotation checks and renderer lifecycle.
- `settings.js`: limits, safe naming, dimensions and workload preflight.
- `previews.js`: bounded lazy thumbnail cache; UI handles enlarged modal.
- `export.js`: sequential full-resolution render/encode, stages and abort handling.
- `archive.js` / `zip-worker.js`: worker ZIP protocol and fflate STORE packaging.
- `ui.js`: atomic selection, state, accessible controls, invalidation and cleanup.
- `index.html` / `tool.css`: project shell and scoped `.pti-tool` styles.

No runtime dependency was added or updated. Existing PDF.js **6.4.299** and fflate **0.8.3** are reused from `../pdf-splitter/vendor/`; retain the complete folder (including legacy worker, CMaps, fonts, WASM/fallback decoders, ICC and licenses). PDF.js Apache-2.0 and asset-specific licenses and fflate MIT license remain bundled there. `DEPENDENCIES.json` pins references/checksums; the Splitter manifest lists checksums for all shared assets. Also reuses `../pdf-splitter/selection.js` and `files.js` unchanged.

Official pinned source/API references checked: [PDF.js 6.4.299 API source](https://github.com/mozilla/pdf.js/blob/v6.4.299/src/display/api.js), [PDF.js viewport source](https://github.com/mozilla/pdf.js/blob/v6.4.299/src/display/page_viewport.js), [PDF.js API documentation](https://mozilla.github.io/pdf.js/api/draft/module-pdfjsLib.html), [fflate 0.8.3 ZIP API](https://github.com/101arrowz/fflate/tree/v0.8.3). Live draft docs are cross-checked against the installed version's source.

## Local preview / QA

From `/Users/sowrovx/Vibing`:

```sh
python3 -m http.server 8001 --bind 127.0.0.1 --directory bytex-tools-lab
```

Open http://localhost:8001/tools/pdf-to-images/ . Ctrl+C stops it; reuse an existing server if the port is occupied. Standalone: substitute port 8000 and directory `bytex-tools`. No production deployment is included.

QA-only Python packages: Playwright, PyMuPDF, Pillow, plus local Chromium. Run `tests/pdf_to_images_fixtures.py` then `pdf_to_images_checks.py`, `pdf_to_images_policy_checks.py` `pdf_to_images_regression_checks.py`, `pdf_to_images_lifecycle_checks.py`, `pdf_to_images_timeout_checks.py` and `pdf_to_images_final_checks.py` from the standalone project with both servers running. Synchronize fixture folders first for tests that fetch local fixtures. Test browser executable can be adjusted for the installed Playwright browser. These are not website dependencies. Actual results and untested behavior: `tests/PDF-TO-IMAGES-RESULTS.md`.
