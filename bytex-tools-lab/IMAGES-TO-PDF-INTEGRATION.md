# Images to PDF integration

The local sandbox includes the fourth Tools card and `/tools/images-to-pdf/`. No production resource, remote repository or deployment was changed.

Copy the new `tools/images-to-pdf/` directory and its Tools listing entry into the website while preserving the other three cards. Keep existing `tools/pdf-merger/vendor/pdf-lib-1.17.1.min.js`, its `LICENSE.pdf-lib.md`, and `tools/pdf-splitter/files.js`: the new tool references them by relative path. See the dependency manifest and tool README. No installation/build step.

Use the integration HTML, which already includes the site's header/footer, local fonts, logo, theme behavior and safe `assets/js/site-shell.js`. The standalone HTML intentionally has a smaller shell; do not replace the integrated page with it. New tool CSS is scoped under `.itp-tool`. Existing tools' processing code and shared helpers were preserved. Nested section links target `../../index.html#...`; tool links remain relative. Keep folder structure intact. Only serve HTTP(S), not file://.

Local restart from `/Users/sowrovx/Vibing`:

```sh
python3 -m http.server 8001 --bind 127.0.0.1 --directory bytex-tools-lab
```

Preview: http://localhost:8001/tools/images-to-pdf/ . Ctrl+C stops the server. If already running on 8001, use it without launching a duplicate.

Before any separate production release, use the checked-in QA results and test unsupported browsers/devices as appropriate. This task authorizes no deployment. Detailed limits, calculations, conversions and known limitations: `tools/images-to-pdf/README.md`. Actual validation: `tests/IMAGES-TO-PDF-RESULTS.md`. File inventory: `tests/IMAGES-TO-PDF-FILES.txt`.
