# PDF Splitter & Page Extractor — website handoff

Local-only changes in `bytex-tools` and `bytex-tools-lab`; no remote push, main merge or production deployment. The existing Image Resizer & Converter and PDF Merger remain working tools.

## Preview / restart

From `/Users/sowrovx/Vibing` in separate terminals:

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory bytex-tools
```

```sh
python3 -m http.server 8001 --bind 127.0.0.1 --directory bytex-tools-lab
```

Integrated: http://localhost:8001/tools/pdf-splitter/ . Directory: http://localhost:8001/tools/ . Standalone uses port 8000 with the same route. Ctrl+C stops a server. There is no build step or website package installation.

## Files to apply later through normal review

1. Copy the complete lab `tools/pdf-splitter/` tree, including vendor assets, licenses and dependency manifest. It uses the existing `tools/pdf-merger/vendor/pdf-lib-1.17.1.min.js`; retain its MIT license and existing shared assets.
2. Apply the additive helper exports (`prepare`, `copyLayers`) at the end of `tools/pdf-merger/pdf-processing.js`. Its processing behavior is unchanged. Do not replace the rest of the Merger with an older copy.
3. Apply the new Splitter card to `tools/index.html` and the small Splitter related-tool link in `tools/pdf-merger/index.html`. The Splitter links back to Merger and the directory. Existing desktop/mobile Tools navigation already points to this directory and does not need a homepage rewrite.
4. Keep existing fonts, logos, `template.css`, `bytex.css`, and `assets/js/site-shell.js`. Integrated Splitter HTML reuses the existing safe header/footer shell and the `bytex-theme` preference. Standalone uses `tools/theme.js` and its established `bytex-tools-theme` preference.
5. The Splitter loads its own scoped `tool.css` and an ES-module `ui.js`. Do not load homepage `main.js`, GSAP, Swiper or homepage-only sections. Keep the native dialog and labelled selection/export controls.
6. Preserve relative paths: `../../assets/`, `../../index.html#section`, sibling `../pdf-merger/` and listing `../`. The same tree works beneath a path prefix or on a separate tools subdomain. If the tools subdomain does not contain the homepage, deliberately change section URLs to your actual main-site URL; relative URLs cannot infer another origin.
7. Serve ES modules with a JavaScript MIME type and WASM as `application/wasm`. Worker/font/CMap/ICC/decoder URLs are same-origin local assets. A restrictive CSP must allow same-origin scripts, module workers, `worker-src 'self' blob:`, local font/image requests and blob downloads. WASM decoding may require the site's usual `wasm-unsafe-eval` allowance; ordinary simple PDFs do not depend on every optional image codec.
8. Keep new implementation files byte-identical across both copies; only shell HTML differs. Image Resizer files and homepage scripts/styles were not modified by this task.

## Behavior and limits

One browser-local PDF, at most 100 MiB and 1,000 pages; no minimum size. PDF or ZIP output at most 150 MiB. Selected pages always use original order; range input validates atomically. Separate PDF filenames retain original source page numbers. ZIP packaging uses STORE mode and is not compression. No OCR, editing, reordering, account or cloud service was added.

Workers have real cancellation and a two-minute deadline; selection/document/mode changes invalidate downloads. Cached local worker code allows current-document exports with networking disabled after assets are loaded. PDF.js previews are independent of exported PDF bytes and use bounded lazy rendering, with failure placeholders. Reset/replacement disposes old worker, document, canvases and object URLs and ignores late jobs.

See `tools/pdf-splitter/README.md` for dependency versions/licensing, memory limits, browser requirements, support policy and limitations. The support policy follows Merger with subset-specific notices for links to excluded pages and comment-thread relationships. Existing digital signatures do not remain valid. No encryption restrictions are bypassed.

## Review evidence

`tests/PDF-SPLITTER-RESULTS.md`, machine-readable `tests/pdf-splitter/RESULTS.json`, local labelled fixtures, exported PDFs/ZIPs and screenshots. Optional QA dependencies live outside the website. Full added/modified inventory: `tests/PDF-SPLITTER-FILES.txt`. Physical devices, other browser engines and production CSP behavior must be reviewed separately before publishing.
