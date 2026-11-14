# Image tool integration

Local lab: `bytex-tools-lab`, branch `test/image-tool`, based on ByteX commit `bb3e8f91149ef35cf2e770013b79998badc92e7d`. All changes are local and uncommitted for review. The separate `bytex-tools` project remains available. Target-size processing and UI behavior are kept consistent in both copies; the integrated page retains its website shell/theme adapter.

## Preview

From this lab directory:

```sh
python3 -m http.server 8001 --bind 127.0.0.1
```

Homepage: http://localhost:8001/ . Image tool: http://localhost:8001/tools/image-resizer/ . Ctrl+C stops the server. No installation or build is required.

## Apply to the website later

1. Copy `tools/image-resizer/` and `assets/js/site-shell.js` to the corresponding website directories. Copy the two font OFL notices into `assets/fonts/`; use the website's existing fonts, logos, CSS and decor assets.
2. Apply the two additions in the lab's `index.html`: the desktop `#menu-top-menu` Tools entry and the full-screen/mobile `#menu-top-menu-1` Tools entry. Both point to `tools/image-resizer/`. Apply the explicit `aria-label` values on all six top-level full-screen menu links as well; they prevent decorative labels from duplicating accessible names.
3. The tool page copies the website's header and footer markup. Its section links use `../../index.html#section`; asset links use `../../assets/`. Its Tools entries use `./` and `aria-current="page"`. Keep these relative paths if hosted beneath a directory or on a separate subdomain with the same tree.
4. Load shared `template.css` then `bytex.css`, followed by tool-specific `tool.css`. Tool styles are scoped under `.bx-tool` or `.tool-page`, and the shared header/footer sit outside the tool wrapper. The absolute header has a tool-page-only `top:0` fix.
5. Load `site-shell.js`, `image-processing.js`, then `ui.js`. The shell reuses the relevant functions from `main.js` for theme, menus, keyboard controls, rolling text, header behavior and the frontend-only footer updates form. It uses the same `body.light` class and `bytex-theme` localStorage key as the homepage. Keep those copied shared functions aligned when the website's shell changes.
6. Do not load `main.js`, GSAP, Swiper, the homepage loader or smooth-scroll wrappers on the tool page. The homepage retains all its original script/style files. No shared CSS or homepage JavaScript was edited.
7. Before publishing through your normal process, repeat the tests described in `tests/RESULTS.md` and review Safari/Firefox and actual phones. This lab performs no deployment, remote push or merge.

## Processing

One JPG, PNG or WebP at a time; all decoding/resizing/encoding is browser-local. Default ratio lock and 90% quality. PNG/WebP preserve alpha; JPG fills transparency with the selected color (default white). Results report dimensions and actual encoded size before downloading `originalname-WIDTHxHEIGHT.extension`.

Limits: 20 MiB file, 40 million source pixels; output dimensions are integer values 1–8,192 each, up to 16 million total pixels. Source decoding precedes its pixel-limit check. Canvas output drops metadata and animation; source color profiles are not guaranteed. Large images may briefly pause the browser UI.

## Files

See `tests/CHANGED-FILES.txt` for the complete added/modified file list, including QA screenshots. Only `index.html` was modified among the original website files (Tools links and explicit accessible names for the full-screen menu labels). All remaining changes are additions. Testing dependencies (Python Playwright and Chromium) live outside this project and are not needed to run the website.

## Target file size

Enable **Limit file size** for 50/100/200/500 KB or 1 MB presets, or a custom maximum from 1 byte to 20 MB. KB and MB use decimal units: 1 KB = 1,000 bytes; 1 MB = 1,000,000 bytes. Existing source-file limits still use MiB explicitly (1 MiB = 1,048,576 bytes). The target is a maximum, never an exact-size promise. Original size, selected limit, actual bytes and final dimensions are shown before download.

JPG/WebP search quality from 100% down to 1%, measuring each encoded Blob and returning the highest whole-percent setting that fits at the tested dimensions. Manual quality is disabled with an explanation while automatic management is enabled. If an unchanged original already fits, its exact bytes are retained.

**Allow dimensions to decrease** is off by default. When enabled, failed quality searches retry at 75% of the previous size, calculated from the requested dimensions to avoid accumulated aspect-ratio drift. Up to 12 dimensions, 1,200 encodes, a 40-second search budget and a 45-second worker deadline bound processing. Ratios are preserved within integer-pixel rounding. PNG has no lossy-quality setting: it tries encoding once per dimension. Users may explicitly choose JPG or WebP; formats never change automatically, and PNG/WebP keep transparency. Unreachable limits return an honest error and no successful download result.

`compression-worker.js` runs decoding, drawing and encoding away from the UI thread, importing the separate `image-processing.js` implementation. Reset, selecting another image or editing settings cancels the active worker; duplicate submissions are ignored. A served page and a browser supporting Web Workers, createImageBitmap and OffscreenCanvas are required. Image uploads never leave the browser. Keep the worker beside the other four tool files during integration.

Target-size verification is recorded in `tests/TARGET-SIZE-RESULTS.md`; optional `tests/target_size_checks.py` tests both localhost previews (8000 standalone, 8001 integrated).

## PDF Merger addition

The Tools destination is now `tools/` on the homepage and `../` from Image Resizer, pointing to a two-tool listing. These supersede the direct image-tool destinations described above. The Image Resizer implementation and target-size feature are unchanged. See [PDF Merger integration handoff](PDF-MERGER-INTEGRATION.md) for the added merger, file inventory and current navigation instructions.
