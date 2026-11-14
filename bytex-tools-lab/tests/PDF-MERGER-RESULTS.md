# PDF Merger verification — 18 October 2026

Main automated suite passed against both standalone (`8000`) and integration (`8001`) using Chromium 153.0.8010.12, Playwright 1.64.0 and PyMuPDF 1.28.2 on macOS. Test dependencies live in `/private/tmp/bytex-pdf-qa`; the website needs none of them.

## Verified

- Two simple PDFs; four files reordered by keyboard controls; native row dragging; upload dropping; add/remove/reset.
- Explicit duplicate keep/remove decisions; pending duplicates prevent merging.
- Portrait, landscape, mixed page sizes, 90-degree rotation, a non-default crop box and an embedded raster image.
- Six downloaded PDFs per copy (12 total) reopened independently with PyMuPDF. Every page matched source page order, extracted text, media/crop boxes, rotation, image count and SHA-256 of rendered pixels. This verifies visible content beyond a download or successful parse.
- Source author/title metadata and a document-level embedded attachment are absent from merged output, while page contents remain identical.
- Valid PDF with `.bin` extension, invalid contents, corrupt PDF, AES-256 encrypted PDF, interactive text form, comment annotation and bookmarks. Invalid files are rejected individually; valid inputs merge afterward.
- 21-file selection accepts at most 20 and reports skipped files; 100 MiB + 1 byte rejected; five 51 MiB candidates exercise the 250 MiB pre-read check; 1,001-page file rejected with recovery.
- Filename default, repeated `.pdf` suffix, unsafe path characters, empty name and reserved `CON` name.
- Stale output hidden and href removed after selection/order changes. Reset empties selection. Worker failure and genuine worker termination on cancellation preserve selection and allow retry.
- Light/dark screenshots at 320, 390 and 1440 pixels for both copies; no horizontal overflow. Enabled ordering controls have at least 44 px touch height. Keyboard reordering works; focus is restored to a usable control at boundaries.
- Tools listing, links to/from Image Resizer, desktop Tools navigation, mobile homepage Tools navigation, PDF-to-homepage About section link, menu Escape behavior.
- Existing Image Resizer regression smoke: decode PNG, ratio-linked resize from 30×20 to 15×10, enable a 100 KB target and generate a successful result on both copies. Its processing code, worker, CSS and target-size UI JS were untouched.
- Zero captured browser page exceptions, console errors, missing HTTP assets, or non-local network requests throughout the main suite, including worker loading and navigation.
- Standalone/integrated processing, UI, worker, CSS, library and license are byte-identical. `git diff --check` passes for tracked integration edits.

Supplemental policy suite also passed on both copies: synthetic signature permission dictionary, optional layers, JavaScript document action and associated-file attachment rejection; combined 600 + 401 page limit with the 600-page selection retained; accelerated real worker deadline and termination cleanup; theme preference persistence from merger through Tools listing into Image Resizer. Evidence: `pdf-merger/POLICY-RESULTS.json`; runnable `pdf_merger_policy_checks.py`.

All relative local links, asset paths and homepage section fragments resolve on all six tool/listing pages.

Machine-readable evidence: `pdf-merger/RESULTS.json`. Screenshots, synthetic fixtures and 12 merged outputs are retained in `pdf-merger/`. Optional runnable suite: `pdf_merger_checks.py`.

## Limits of verification

No Safari/Firefox, physical iOS/Android device, assistive technology audit, production hosting/CSP deployment, low-memory hardware stress test, every possible PDF producer, archival PDF/A or tagged-PDF conformance check. Mobile coverage is browser viewport emulation. The actual two-minute wall-clock timeout is tested with its timer accelerated, rather than waiting two minutes. A synthetic signature dictionary tests rejection; no real cryptographically signed customer document is used. No claim is made of exhaustive PDF validity checking or removal of arbitrary embedded malicious content. Unsupported features are conservatively rejected; retained content should still be reviewed in the user's PDF viewer.

See `tools/pdf-merger/README.md` for the support policy and `PDF-MERGER-INTEGRATION.md` in the lab for restart/integration instructions. No push, merge or deployment occurred.

## Larger input limits

Raised both UI and worker limits to 100 MiB per PDF and 250 MiB combined input, in both local copies. File count, page count and feature policy remain unchanged. Upload guidance, error messages, integration notes and automated limit checks were updated together.

Limit-upgrade verification: the updated full browser run reached and passed all functional assertions on both copies, including the 100 MiB + 1 byte rejection and 250 MiB combined-input check. Its final console-clean assertion failed with one `net::ERR_CONNECTION_RESET` from the local preview, reproduced on retry. The earlier clean-run JSON above predates the limit upgrade; it is retained as historical evidence, not presented as a clean current run.

## Bookmark acceptance fix

The original bookmark-rejection policy above is superseded: bookmarked PDFs are accepted, with a notice beside each file and at download that bookmarks are omitted. `pdf_bookmark_checks.py` passed on both ports. Two newly downloaded outputs were independently reopened: all five pages per output matched the requested order, extracted text, media/crop boxes, rotation and rendered pixel hashes; output outlines are absent as disclosed. Warning persistence on kept duplicates and clearing warnings for subsequent plain PDFs passed. Encrypted files, forms, annotations, signatures and scripts still reject. No console errors were captured in this scoped run. Actual user PDFs were not available for testing. See `pdf-merger/BOOKMARK-RESULTS.json`. The broader browser suite was updated for the policy change but was not rerun for this focused fix.

## Broader compatibility and small PDFs

This update supersedes the original blanket rejection policy. Both copies now accept ordinary opening instructions, scripts (actions omitted, never executed), saved AcroForms (static appearance flattening), common comments/highlights/stamps, standard URI links and local/named internal links, signatures with usable visible appearances (no retained signature validity), ordinary associated-attachment dictionaries (attachments omitted) and standard optional-content layers. There is no minimum file size.

`pdf_compatibility_checks.py` passed on Chromium against both previews. Exact 3,000-byte and 5,000-byte PDFs merged and reopened successfully. A six-page output per copy verified text, page boxes, rotation, retained comment contents, highlight/stamp appearance, flattened form value, external links, direct and named link targets remapped after a preceding input PDF, two independently configured ON/OFF layer groups, and explicit notices for discarded automatic actions and bookmarks. All other page pixels matched; form flattening changed 450 antialiased pixels within the original field rectangle (under 1% of the page), with field text retained. No page exceptions or failed requests occurred. Evidence: `pdf-merger/COMPATIBILITY-RESULTS.json` and four `*-compat-*.pdf` outputs.

The updated full `pdf_merger_checks.py` also passed on both copies: 12 outputs independently reopened, ordering/duplicates/reset/stale output, limits, error recovery, true cancellation, 320/390/1440-pixel light/dark layouts, navigation, Image Resizer target-size smoke, and zero console errors or missing/external assets. Its `RESULTS.json` now represents this compatibility update and supersedes the earlier local connection-reset note.

Remaining limits: encrypted/password-protected inputs require an authorized unencrypted copy; XFA and other dynamic rendering, 3D/rich-media/unknown annotations, unusable/missing form appearances, and corrupt documents still require static export. No cryptographic signature validation or preservation, universal format guarantee, physical-device testing, Firefox/Safari coverage, or PDF/A/accessibility certification is claimed. Actual user-uploaded lecture PDFs are not available in the workspace and were not tested.

Supplemental updated policy/deadline/theme and bookmark regression suites also passed on both copies after this compatibility update. See `POLICY-RESULTS.json` and `BOOKMARK-RESULTS.json`.
