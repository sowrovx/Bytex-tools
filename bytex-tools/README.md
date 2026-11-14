# ByteX Tools

Standalone HTML, CSS and vanilla JavaScript. No build step, package installation, image uploads, remote font requests, framework, or homepage scripts. PDF tools reuse locally bundled libraries.

## Local preview

From this folder run:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open http://localhost:8000/tools/image-resizer/ . Stop the server with Ctrl+C. Use the HTTP preview rather than double-clicking the HTML file: browser workers require a served page.

## Structure

- `tools/image-resizer/index.html`: accessible interface.
- `tools/image-resizer/tool.css`: styles scoped under `.bx-tool`.
- `tools/image-resizer/image-processing.js`: validation, decoding, resizing, encoding and filenames; independent of UI events.
- `tools/image-resizer/compression-worker.js`: cancellable browser worker for compression.
- `tools/image-resizer/ui.js`: UI events, aspect ratio, theme, preview/download state and object URL cleanup.
- `assets/brand/`: copied ByteX logos and Funnel Display/Mona Sans fonts, original font declarations, attribution and SIL OFL licenses.
- `tests/browser_checks.py`: optional Playwright browser verification; screenshots are under `tests/screenshots/`.

## Formats and limits

Accepts one JPG, PNG or WebP. Export the same three formats with default quality 90% for JPG/WebP. PNG has no quality control. PNG/WebP retain alpha; JPG uses a selected background (white by default). Presets use original dimensions; aspect ratio starts locked. Generated dimensions and actual encoded bytes appear before download. Downloads use `originalname-WIDTHxHEIGHT.extension`.

Limits: 20 MiB input, 40 million source pixels; output integer dimensions 1–8,192 per edge, at most 16 million pixels. Initial dimensions are reduced to fit output limits for larger sources. A 100% preset can exceed these limits and requires reducing dimensions before export. Limits reduce browser memory pressure; decoded sources can still use substantial memory, and browsers must decode a source before the source-pixel check. Processing runs on the main browser thread and large files may briefly pause the interface.

Browser canvas exports static raster pixels: animation, EXIF and other metadata are not retained; original compression/color profiles are not guaranteed. Browser decoders handle image orientation. Unsupported encoder formats produce an explicit error rather than silently downloading another format.

## Integration into ByteX

1. Copy `tools/image-resizer/` into the main website's `tools/` directory.
2. Copy `assets/brand/` into the site's `assets/brand/` directory; retain notices and font licenses. These files are deliberately separate from the main site's existing assets.
3. Link the main website navigation to `tools/image-resizer/`. The page uses only relative asset/script paths, so the same tree works on a subdomain or below another path.
4. Keep `tool.css`, `image-processing.js` and `ui.js` on this page. Do not add the homepage animation bundle or scripts requiring homepage sections. If embedding the UI in another page, keep the `.bx-tool` wrapper and load the brand fonts.
5. Review site navigation and theme persistence if integrating: this standalone tool stores only `bytex-tools-theme` and does not assume the homepage theme script.

Reference inspected: https://github.com/ismayel-shekh/byex0.1 at commit `bb3e8f91149ef35cf2e770013b79998badc92e7d`. The reference checkout was unchanged. No remote repository or deployment was created.

## Verification

See `tests/RESULTS.md` for browser results and limitations. To repeat the optional QA, install Python Playwright in a separate virtual environment, run `playwright install chromium`, start the preview above, then run `python tests/browser_checks.py`. These dependencies are for testing only.

## Target file size

Enable **Limit file size** for 50/100/200/500 KB or 1 MB presets, or a custom maximum from 1 byte to 20 MB. KB and MB use decimal units: 1 KB = 1,000 bytes; 1 MB = 1,000,000 bytes. Existing source-file limits still use MiB explicitly (1 MiB = 1,048,576 bytes). The target is a maximum, never an exact-size promise. Original size, selected limit, actual bytes and final dimensions are shown before download.

JPG/WebP search quality from 100% down to 1%, measuring each encoded Blob and returning the highest whole-percent setting that fits at the tested dimensions. Manual quality is disabled with an explanation while automatic management is enabled. If an unchanged original already fits, its exact bytes are retained.

**Allow dimensions to decrease** is off by default. When enabled, failed quality searches retry at 75% of the previous size, calculated from the requested dimensions to avoid accumulated aspect-ratio drift. Up to 12 dimensions, 1,200 encodes, a 40-second search budget and a 45-second worker deadline bound processing. Ratios are preserved within integer-pixel rounding. PNG has no lossy-quality setting: it tries encoding once per dimension. Users may explicitly choose JPG or WebP; formats never change automatically, and PNG/WebP keep transparency. Unreachable limits return an honest error and no successful download result.

`compression-worker.js` runs decoding, drawing and encoding away from the UI thread, importing the separate `image-processing.js` implementation. Reset, selecting another image or editing settings cancels the active worker; duplicate submissions are ignored. A served page and a browser supporting Web Workers, createImageBitmap and OffscreenCanvas are required. Image uploads never leave the browser. Keep the worker beside the other four tool files during integration.

Target-size verification is recorded in `tests/TARGET-SIZE-RESULTS.md`; optional `tests/target_size_checks.py` tests both localhost previews (8000 standalone, 8001 integrated).

## PDF Merger and tools directory

Open `/tools/` for both tools, or `/tools/pdf-merger/` for the browser-local PDF Merger. See [PDF Merger documentation](tools/pdf-merger/README.md) for dependency, limits, feature policy and testing. Image Resizer processing and target-file-size behavior are preserved; its logo now links back to the tools directory.

## PDF Splitter & Page Extractor

Open `/tools/pdf-splitter/` to preview/select pages, extract one PDF, or create separate page PDFs in a ZIP. All processing stays in the browser. See [Splitter documentation](tools/pdf-splitter/README.md), `tests/PDF-SPLITTER-RESULTS.md` and the lab `PDF-SPLITTER-INTEGRATION.md` for limits, dependencies, restart steps and evidence. The Tools directory now lists all three working tools.

## Images to PDF Converter

The fourth tool is available at `tools/images-to-pdf/`. Arrange JPG/PNG/WebP images, configure pages and download one PDF, entirely in the browser. See [tool documentation](tools/images-to-pdf/README.md), [test results](tests/IMAGES-TO-PDF-RESULTS.md) and [file inventory](tests/IMAGES-TO-PDF-FILES.txt).

## PDF to Images Converter

The fifth browser tool is available at `tools/pdf-to-images/`: render selected PDF pages to JPG/PNG, downloading one image or a ZIP. See [tool documentation](tools/pdf-to-images/README.md), [actual test results](tests/PDF-TO-IMAGES-RESULTS.md), and [file inventory](tests/PDF-TO-IMAGES-FILES.txt).
