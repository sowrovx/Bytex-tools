# ByteX PDF Splitter & Page Extractor

Plain HTML, scoped CSS and vanilla JavaScript ES modules; no build/framework/runtime installation. All documents stay in the browser. Extract selected pages as one PDF or split them into individually named PDFs in one ZIP. Exports copy PDF objects, never thumbnail pixels. No compression, OCR or page reordering is provided.

## Local preview

From `/Users/sowrovx/Vibing`:

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory bytex-tools
```

Standalone: http://localhost:8000/tools/pdf-splitter/ . For integration, use `--directory bytex-tools-lab` and port `8001`: http://localhost:8001/tools/pdf-splitter/ . Ctrl+C stops a server. Use localhost or HTTPS: workers, ES modules and Web Crypto need a suitable served context. Do not open index.html directly with file://.

## Structure

- `index.html`: source/selection/export controls, accessible grid and native preview dialog. Integration HTML adapts the established website shell; the remaining tool implementation matches standalone.
- `tool.css`: `.split-tool` styles; shared shell adjustments use the existing `.tool-page` convention.
- `selection.js`: pure atomic range parser and canonical selection formatter.
- `files.js`: limits, size formatting and filename sanitation.
- `previews.js`: PDF.js loading, lazy bounded thumbnails, enlarged render, cancellation and cleanup.
- `jobs.js`: cancellable/deadlined processing workers. Trusted local worker sources are fetched once and cached as one in-memory Blob, so subsequent extraction/ZIP jobs do not request scripts from the network. This is runtime caching, not a build step or service worker.
- `export-worker.js`: processing dispatcher and transferable result bytes.
- `export-engine.js`: direct PDF subset copying, layer support, link remapping/filtering and output verification.
- `zip-writer.js`: streaming STORE-mode ZIP packaging, original page-number filenames, byte guard and final assembly.
- `../pdf-merger/pdf-processing.js`: existing shared PDF validation/normalization. Two additive exports (`prepare`, `copyLayers`) expose its existing helpers; merger behavior/event handling is unchanged.

## Dependencies and compatibility

All runtime assets are local. Pin and update the library plus matching worker/support assets together.

| Dependency | Version | Local source | License |
|---|---|---|---|
| pdf-lib | 1.17.1 | Existing `../pdf-merger/vendor/pdf-lib-1.17.1.min.js` | Existing MIT license beside bundle |
| PDF.js (`pdfjs-dist`, legacy ES module build) | 6.4.299 | `vendor/pdfjs-6.4.299/legacy/build/` | Apache-2.0 plus bundled CMap/font/decoder notices |
| fflate, browser UMD | 0.8.3 | `vendor/fflate-0.8.3.js` | `vendor/LICENSE.fflate.txt`, MIT |

`vendor/DEPENDENCIES.json` records upstream package URLs, versions and SHA-256 checksums for the shipped dependency files. Local PDF.js assets include its matching module worker, CMaps, standard fonts, WASM image/color decoders and fallback JS, ICC profile and all associated licenses. Source maps are retained. No runtime CDN, remote fonts or document-fetch endpoint is used.

Official documentation checked before selection/implementation:

- PDF.js setup and rendering: https://mozilla.github.io/pdf.js/getting_started/ and https://mozilla.github.io/pdf.js/examples/
- PDF.js loading/worker/font/WASM options: https://mozilla.github.io/pdf.js/api/draft/api.js.html
- Browser compatibility: https://github.com/mozilla/pdf.js/wiki/Frequently-Asked-Questions . The selected legacy build targets Chrome 125+, Firefox ESR/current and mostly Safari 18+ per upstream; only the Chromium version recorded in test evidence was exercised locally. No Node runtime is needed by this website, despite package Node engine metadata.
- fflate ZIP API: https://github.com/101arrowz/fflate and https://github.com/101arrowz/fflate/blob/master/docs/classes/Zip.md
- Existing pdf-lib policy/source references: `../pdf-merger/README.md`.

## Limits and memory

Input: one nonempty PDF, at most 100 MiB, at most 1,000 pages; no minimum file size. Size checks happen before reading; page limits require parsing. Output PDF or complete ZIP: at most 150 MiB. Every validation/export worker has a two-minute deadline; Cancel export and Reset actually terminate it. A recoverable export error keeps the document/selection. Input replacement during validation cancels the old job and ignores late responses using a revision token.

Thumbnails render only near the viewport, at most two at a time, each at most 50,000 pixels, with at most 24 cached canvases. An enlarged preview is separately capped at two million pixels. Canvases are zeroed on eviction/reset; render tasks and PDF.js document/worker are destroyed on replacement/reset. Preview loading has a 30-second watchdog; individual page renders have 20-second deadlines and show a failure placeholder instead of spinning forever. Preview failure does not disable page-number selection or direct export.

ZIPs stream one PDF at a time through fflate ZipPassThrough (STORE; no compression claim). Previous PDF buffers are not kept in a second array; ZIP chunks are counted against the output cap and combined once. Source PDF object graphs, PDF.js decoded resources and final assembly can exceed encoded file size. These are workload bounds, not a hard browser process-memory guarantee; low-memory devices may require smaller documents/selections. Allocation/parsing errors retain usable UI state.

After initial local assets and document previews have loaded, exporting the current document works with browser networking disabled. Opening a different document offline may require not-yet-loaded font/CMap/decoder assets; a full offline installation is not provided. Browser cache is not treated as guaranteed persistent storage.

## Selection and output

No pages are initially selected. Thumbnails/checkboxes toggle pages. Select All/Clear Selection update the canonical range display. Split All Pages selects every page and switches to ZIP mode. A separate Enlarge preview control does not change selection; the native modal supports Escape and keyboard focus.

Ranges accept positive whole page numbers and inclusive ranges separated by commas, spaces around entries and ordinary hyphens/en dashes. Overlaps/repeats are deduplicated. The entire expression is checked before replacing selection. Empty/malformed entries, zero, negatives, decimals, reversed ranges and nonexistent pages fail atomically with a message. Exports always follow source-document order.

PDF filename defaults to `bytex-extracted.pdf`; ZIP defaults to `bytex-split-pages.zip`. Values are sanitized to remove path/control characters and reserved Windows device names and receive exactly one appropriate suffix. ZIP entries use a sanitized source basename and original source page numbers, at least three digits and sufficient padding for source page count: `document-page-001.pdf` (four digits for a 1,000-page source).

Selection, document or mode changes revoke the previous object URL and hide the result. Filename-only edits safely rename the existing output. Actual result bytes, page/file count and feature notices appear before an explicit download click; no automatic download is forced.

## PDF support and fidelity

Uses the Merger's feature policy: retain static text/images/vector content, mixed page sizes/crop boxes/rotation, ordinary external and resolvable local links, common comments/highlights/stamps, and standard default layer visibility. Saved form appearances become non-editable page content; missing/unusable appearances require static export. Digital signatures cannot remain valid; available visible signature appearances may be flattened with a notice. Bookmarks, automatic/script/file-launch actions, arbitrary source metadata and embedded attachments are excluded with notices. Encryption is never bypassed; encrypted PDFs require an authorized unencrypted copy. XFA, unsupported dynamic/3D/media annotations and corrupt structures return actionable errors.

Subset-specific policy: internal links to omitted pages are removed with a notice. In ZIP mode this includes all cross-page links; links within a source page remain. Annotation references to other omitted pages are cut rather than pulling those pages into the output. Individual comments remain; reply-thread relationships are omitted with a notice. New output documents use ByteX creator/producer metadata. The copy uses the same pdf-lib object-reference mapping as Merger, with shared layer resources.

Not a sanitizer, exhaustive conformance checker, signature validator, PDF/A/tagged accessibility preservation tool, or promise to support every PDF producer. Previews reflect renderer support; unusual rendering should be reviewed in a PDF viewer. Inputs are never altered on disk.

## Verification

See `tests/PDF-SPLITTER-RESULTS.md` and runnable optional `tests/pdf_splitter_checks.py`. QA uses Playwright and PyMuPDF outside website dependencies. It reopens exported PDFs and inspects ZIP entries, page labels/order, dimensions, crop boxes, rotation, text, images and rendered content rather than counting downloads alone. The integration guide and delivery inventory are in the lab and `tests/PDF-SPLITTER-FILES.txt`.
