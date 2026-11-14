# PDF Splitter & Page Extractor — verification, 18 October 2026

All three new suites passed against standalone port 8000 and integration port 8001 using Chromium 153.0.8010.12 on macOS, Playwright 1.64.0 and PyMuPDF 1.28.2. QA dependencies are in `/private/tmp/bytex-pdf-qa`, outside website runtime files.

## Actual results

| Suite | Standalone | Integration | Evidence |
|---|---|---|---|
| `pdf_splitter_checks.py` | Passed | Passed | `pdf-splitter/RESULTS.json` |
| `pdf_splitter_policy_checks.py` | Passed | Passed | `pdf-splitter/POLICY-RESULTS.json` |
| `pdf_splitter_edge_checks.py` | Passed | Passed | `pdf-splitter/EDGE-RESULTS.json` |
| Existing `pdf_compatibility_checks.py` (Merger regression) | Passed | Passed | `pdf-merger/COMPATIBILITY-RESULTS.json` |

Main coverage:

- Single page, consecutive ranges and nonconsecutive selections; spaces, hyphens/en dashes, overlaps/repeated pages; source-order normalization. Thirteen invalid expressions cover blank/malformed entries, decimals, zero, negatives, reversed ranges and nonexistent pages. `1, 15` leaves the prior six-page selection intact and gives the exact 12-page/out-of-range message.
- Select All, Clear Selection, Split All Pages mode activation, checkboxes/range synchronization, keyboard Space selection and correct export-button state. One-page PDF extraction works; default selection is empty.
- Multi-page PDF extraction and ZIP output, independently reopened with PyMuPDF and Python's ZipFile. ZIP entries retain original source numbers (`004`, `005`, `009`), open successfully, pass CRC checks and preserve original order. A 1,000-page source verifies four-digit `1000` naming; a 1,001-page source is rejected.
- Reopened outputs match source extracted text/page labels, media/crop boxes, rotation, embedded image count and SHA-256 of rendered page pixels. Mixed portrait/landscape sizes, a rotated/cropped page and an image page are included. Source author/title metadata, bookmarks and embedded attachments are absent as disclosed.
- Saved form appearance flattening retains `VISIBLE FORM VALUE`; fields become non-editable. Text comments, highlights and stamps survive. Form flattening has antialiasing differences confined to the original field rectangle, under 1% of page pixels; the remainder of the page and other pages match exactly. Links to included pages retain valid remapped direct/named targets. Links to excluded pages are removed with a result notice; separate ZIP PDFs keep the external link and drop cross-page links. Layer ON/OFF state matches original rendered pixels.
- Invalid, corrupt, encrypted and oversized inputs; parsing/page limit errors; recoverable export failure; real worker termination on Cancel; retry with document/selection retained; replacement during delayed validation ignores old results; reset clears the document/selection/results.
- Selection/mode/input changes hide old output; the old Blob URL is actually passed to URL.revokeObjectURL. Filename handling checks path characters, repeated extensions, empty values and reserved Windows names. ZIP byte guard tested with a reduced synthetic guard threshold (no 150 MiB allocation needed).
- 160-page lazy preview fixture: only eight initial canvases rendered, rather than all 160; scrolling retained no more than 24 thumbnail canvases. A forced canvas allocation exception shows a clear per-page placeholder and the page still exports. Enlarged preview renders actual page content, supports Enter/Escape, restores focus to its opener and clears its canvas on close.
- Picker and drag-and-drop upload; a two-file drop is explicitly rejected without silently replacing the current source.
- Light/dark screenshots at 320, 390 and 1440 pixels for both projects, no horizontal overflow, responsive page grid. Enlarged mobile screenshots show real rendered content.
- Offline PDF **and** ZIP export of the current loaded document succeeds with browser networking disabled, after local assets are loaded. Export workers use cached in-memory local code; no remote processing endpoint is contacted.
- Directory lists all three tools. Merger/Splitter related links, nested-page desktop homepage About link, homepage mobile Tools link and nested Splitter mobile Tools navigation work. Image Resizer smoke decodes a valid generated PNG and successfully exports it. Existing Merger compatibility suite still verifies tiny PDFs, forms, annotations, links and layers.
- Main suite captured zero browser exceptions, console errors, missing HTTP assets, external requests or failed requests on either copy. The other new suites captured zero page errors. Matching renderer worker and support assets loaded locally.

PDFs, ZIPs, unpacked sample entries, fixtures, screenshots and machine-readable results are retained under `tests/pdf-splitter/`. The two processing implementations are byte-identical except for standalone/integration HTML shells; dependency checksums and relative asset/section links are checked separately.

## Not tested / limits

No physical iOS/Android device, Firefox/Safari browser run, full screen-reader audit, production CSP/hosting deployment, exhaustive PDF-producer corpus, real cryptographic signature validation or PDF/A/tagged-accessibility certification. Mobile testing is viewport emulation. No actual user/customer documents were available. The true 150 MiB output boundary and low-memory/OOM stress were not allocated; ZIP guard behavior used a reduced threshold. The two-minute wall-clock processing deadline was not allowed to expire in this task (cancellation and recoverable errors were exercised; the existing Merger suite has accelerated-deadline coverage). Native-page rendering/watchdogs are bounded, but not every slow-codec scenario was forced.

Offline checks cover the currently loaded document, not a clean offline reload/new installation or every not-yet-fetched CMap/font/decoder. Input decoding/object graphs can exceed encoded input bytes. Review unsupported-feature notices and resulting PDFs in a viewer; universal PDF support is not claimed.

No remote push, main merge or production deployment occurred.
