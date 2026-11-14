# Images to PDF Converter

Local HTML/CSS/JavaScript tool at `tools/images-to-pdf/`. No upload, analytics, framework, build step, account or external runtime request. Serve over HTTP(S); requires a current browser with Web Workers, createImageBitmap and OffscreenCanvas.

## Behavior and defaults

JPG, PNG and WebP are inspected by content and decoded sequentially. Animated PNG/WebP, multi-picture JPEG, unsupported formats and damaged files are rejected individually. Filename and MIME labels do not determine acceptance. Valid files remain available. Duplicate candidates can be kept or removed. Drag rows or use labeled Up/Down buttons; one valid image is sufficient.

Defaults: A4, Auto orientation, 10 mm margins, white background, `bytex-images.pdf`. Letter, Match Image, portrait/landscape, 0/10/20/custom mm margins and a shared background are available. Transparent areas show that background. Clear All removes images but retains settings; Start Over cancels work and restores defaults. Cancel generation terminates its worker and retains the selection/settings. Changes to images/order/layout revoke the previous download. Downloads are explicit and show actual bytes, pages and layout. Filenames are sanitized with one `.pdf` suffix.

## Limits

- 50 images; 20 MiB each; 100 MiB total input (MiB = 1,048,576 bytes).
- 12,000 pixels per edge; 24 million pixels per image; 120 million source pixels total.
- Converted full-resolution PNG: 64 MiB per image and 100 MiB cached total.
- PDF output: 150 MiB. Each reading/generation job: two minutes.
- Physical page edge: 2,880 points / 40 inches. Custom margins: 0–500 mm, further constrained by usable page area.

Header dimensions/workload are checked before full decoding. Only one source is decoded at a time; thumbnails have a 320-pixel maximum edge. Generation also retains the PDF library's output objects, so these limits reduce memory risk but cannot guarantee success on every device. Resource failures recommend fewer/smaller images. No minimum file byte size: valid tiny images are supported.

## Geometry and quality

72 PDF points = one inch; millimeters multiply by 72/25.4. A4 = 210 × 297 mm; Letter = 612 × 792 points. Auto chooses the orientation with the larger fitted image; ties use portrait. Fit is `min(usableWidth/imageWidth, usableHeight/imageHeight)`; images are centered, never cropped or stretched. Layout preview and export share `layout.js`; preview uses thumbnails, export never does.

Match Image uses oriented pixels × 72/96 points, ignoring DPI metadata, then adds margins. Its separate orientation control is disabled. If the resulting page exceeds 40 inches, physical image dimensions are reduced proportionally with an explicit notice; source pixels are unchanged. A one-pixel image with no margins produces a 0.75-point page; some PDF viewers impose a larger minimum display box.

EXIF orientations 1–8, including mirrors, are applied once. Ordinary JPEG bytes are embedded unchanged with a placement transform. Ordinary PNG is embedded directly. WebP is decoded once into a full-resolution oriented PNG, cached for subsequent settings/order changes. CMYK/profiled JPEG and PNG with color/gamma profile chunks are likewise normalized once through browser RGB canvas handling to avoid divergent preview/export interpretation. No lossy recompression or pixel resizing is requested. PNG 16-bit decoding in the PDF library uses an 8-bit path and is disclosed. Browser color conversion is not print-production color management; HDR/wide-gamut/profile fidelity is not promised. Output is not guaranteed smaller and has no target-size control.

Only ByteX creator/producer metadata is intentionally set. Arbitrary metadata is not added to the PDF catalog, but preserved encoded JPEG streams may still contain EXIF/ICC data. This is not a metadata scrubber.

## Code and dependencies

`image-codec.js`: content validation, EXIF, sequential decoding and cached conversions. `layout.js`: shared pure geometry/transforms. `generate.js`: full-resolution PDF embedding. `jobs.js` / `worker.js`: local worker sources, progress, deadlines and genuine termination. `preview.js`: bounded canvas preview. `ui.js`: list/order/state, safe text, output and resource cleanup. `tool.css`: scoped `.itp-tool` styling. `index.html`: accessible page using the project's established shell/theme.

Reuses bundled pdf-lib **1.17.1** and its existing license at `../pdf-merger/vendor/`; version/hash recorded in `DEPENDENCIES.json`. Reuses `safeName`/size helpers from `../pdf-splitter/files.js`. Neither existing utility nor dependency was changed. No new runtime package.

## Preview and verification

From `/Users/sowrovx/Vibing`:

```sh
python3 -m http.server 8001 --bind 127.0.0.1 --directory bytex-tools-lab
```

Open http://localhost:8001/tools/images-to-pdf/ . Stop with Ctrl+C; if the port is occupied, use the existing server or stop it before restarting. Standalone: replace directory with `bytex-tools` and port with `8000`.

QA scripts: `tests/images_to_pdf_fixtures.py`, `tests/images_to_pdf_checks.py`, `tests/images_to_pdf_policy_checks.py`. Test-only dependencies: Playwright, Pillow and PyMuPDF, with Chromium installed. Serve both roots on 8000/8001 and run the checks from the standalone project. See `tests/IMAGES-TO-PDF-RESULTS.md` for actual coverage and limitations. These packages are not shipped to browsers.
