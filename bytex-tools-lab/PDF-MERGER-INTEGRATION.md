# PDF Merger integration handoff

This is local-only work in `bytex-tools` and `bytex-tools-lab`. No push, main merge or deployment. Existing uncommitted lab work is preserved. The merger follows the existing buildless routing and shell conventions.

## Preview and restart

From `/Users/sowrovx/Vibing`, in two terminals:

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory bytex-tools
```

```sh
python3 -m http.server 8001 --bind 127.0.0.1 --directory bytex-tools-lab
```

Integrated: http://localhost:8001/tools/pdf-merger/ and http://localhost:8001/tools/ . Standalone: http://localhost:8000/tools/pdf-merger/ . Ctrl+C stops a server. No build/install step. HTTP(S) is needed for workers.

## Apply later through your normal review process

1. Copy the lab's complete `tools/pdf-merger/` tree, including `vendor/`, README, dependency manifest and MIT license.
2. Add `tools/index.html`. It uses the same ByteX shell as Image Resizer and lists exactly these two working tools. It loads the merger's scoped CSS, without its UI script.
3. Change desktop and mobile homepage Tools links to `tools/`. Change both Tools links on Image Resizer to `../`. Apply only these navigation edits to the existing image page; preserve its form, image-processing.js, compression-worker.js, ui.js and CSS, including target-size controls.
4. Keep existing `assets/js/site-shell.js`, `assets/css/template.css`, `assets/css/bytex.css`, fonts and logos. Merger loads the shared CSS then `tool.css`, plus the safe shell and `ui.js`. Do not load homepage main.js, GSAP or Swiper on tool pages. Theme uses the homepage's `bytex-theme` preference and `body.light`; the standalone project retains its `bytex-tools-theme` preference.
5. Copying uses relative paths: tool assets `../../assets/`, homepage sections `../../index.html#section`, tool listing `../`, sibling image tool `../image-resizer/`. Serve the same tree below a subdirectory or on a subdomain. For a tools-only subdomain without the homepage, deliberately replace homepage section URLs with your actual website URL; a relative URL cannot infer another domain.
6. The processing JS, UI JS, worker, vendor bundle and CSS match byte-for-byte between standalone and lab. Only HTML shell/asset adapters differ. Review both if modifying implementation. No framework, build system or runtime CDN is required.
7. Serve workers and JS with appropriate MIME types. A restrictive CSP must permit same-origin workers (`worker-src 'self'`), scripts and local fonts, and blob downloads. No external processing endpoint is needed.

## Behavior, support and tests

See [PDF Merger README](tools/pdf-merger/README.md) for the complete policy, pinned pdf-lib dependency and rationale for 20 files / 100 MiB each / 250 MiB combined / 1,000 pages. Static page copying preserves dimensions/rotation/content without rasterization. Bookmarked PDFs are accepted with visible notices that bookmarks are omitted. Saved form appearances are flattened; ordinary links/comments/annotations and standard layer visibility are preserved. Opening instructions and scripts no longer reject documents: automatic actions are omitted with notices. Signature validity is not retained. Encryption, XFA, unsupported media annotations and unusable form appearances still require an authorized static/unencrypted export. Valid small PDFs, including 3 KB and 5 KB, have no minimum-size restriction. No signature-validity or compression promise is made. Source attachments and document-level metadata are not intentionally copied.

Validation and merge run in workers. Merge cancellation terminates the worker; conflicting input controls are disabled. Every input/order change revokes the old download. A filename-only edit changes the download name. Valid inputs and order survive failures and cancellation.

Run optional QA with `python tests/pdf_merger_checks.py` from the standalone project after installing Playwright and PyMuPDF in an isolated test environment. Serve both roots as above. See `tests/PDF-MERGER-RESULTS.md`, `tests/pdf-merger/RESULTS.json`, screenshots, labeled fixtures and independently checked output PDFs. QA dependencies are not website dependencies.

The complete delivery file inventory is `tests/PDF-MERGER-FILES.txt`. No shared homepage styles/scripts were changed.

Compatibility checks and limitations are documented in `tools/pdf-merger/README.md` and `tests/pdf-merger/COMPATIBILITY-RESULTS.json`. Follow per-file/download notices; universal PDF compatibility is not guaranteed.

## PDF Splitter addition

The directory now includes a third tool, PDF Splitter & Page Extractor. Merger gains a related-tool link and exposes its existing pure preparation/layer helpers for reuse; its processing behavior is unchanged. See [Splitter handoff](PDF-SPLITTER-INTEGRATION.md).
