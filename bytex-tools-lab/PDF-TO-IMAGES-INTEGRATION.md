# PDF to Images integration

Local sandbox route: `/tools/pdf-to-images/`. Tools directory entry **005 / DOCUMENTS + IMAGES** follows Images to PDF (**004**); existing four cards remain. The homepage is unchanged and has no added Tools section.

Copy `tools/pdf-to-images/` plus the fifth card from `tools/index.html`. Keep all of `tools/pdf-splitter/vendor/` with its licenses/support assets, and `tools/pdf-splitter/selection.js` / `files.js`; relative imports depend on these. No package installation/build step or library upgrade. Existing tools and shared utilities were not modified. `DEPENDENCIES.json` records exact references and hashes.

Use this sandbox's integrated HTML (site header/footer, local fonts/logo and safe `assets/js/site-shell.js`), not the smaller standalone HTML. Tool CSS is scoped under `.pti-tool`; light footer fix is confined to `.pti-page`. Preserve relative folder paths. No homepage scripts that require absent elements are loaded. Related links point to Images to PDF, PDF Splitter and Image Resizer. Desktop/mobile Tools navigation and nested About links were tested. The existing site theme preferences are reused.

Serve via HTTP(S), never file://. Restart from `/Users/sowrovx/Vibing`:

```sh
python3 -m http.server 8001 --bind 127.0.0.1 --directory bytex-tools-lab
```

Visit http://localhost:8001/tools/pdf-to-images/ or http://localhost:8001/tools/ . Reuse a running server on that port; Ctrl+C stops it. Standalone preview uses port 8000 with directory `bytex-tools`.

Documentation: `tools/pdf-to-images/README.md`. Actual checks/limitations: `tests/PDF-TO-IMAGES-RESULTS.md`. Exact changed/added files: `tests/PDF-TO-IMAGES-FILES.txt`. Run cross-browser/device checks before a separately authorized production release. No push, merge, remote repository or deployment was performed in this task.
