# Browser verification

Verified locally on 5 October 2026 using Chromium 153 / Playwright, served at `http://127.0.0.1:8000/tools/image-resizer/`.

Passed:
- Width and height resizing, locked ratio in both directions, unlocking and relocking.
- All four original-size presets.
- JPG, PNG and WebP encoding and decoded output dimensions.
- Transparent PNG/WebP alpha and white/custom green JPG backgrounds (pixel checks).
- Displayed actual encoded file size and downloaded byte count; required filenames.
- Generated output invalidation after settings edits and complete reset.
- File picker and drag-and-drop; multiple-file rejection.
- Unsupported, corrupt, empty, over-20-MiB and over-40-megapixel sources.
- Invalid dimensions (zero, fractional, empty, over-edge limit) and 16-megapixel output limit.
- Desktop 1440 px and mobile 390/320 px in both themes; no horizontal overflow, working image assets/fonts.
- Reset keyboard focus and theme activation by Enter; no uncaught JavaScript errors.
- Visual inspection of desktop dark and mobile light screenshots.

Screenshots: `screenshots/`. Reproduction: `browser_checks.py`.

Limitations: automated browser checks used Chromium only, with responsive viewport emulation rather than physical mobile devices. Safari/Firefox and assistive technology were not tested. Source image decoding happens before the source-pixel limit can be checked. Canvas output is static and does not retain original metadata/animation or guarantee source color profiles. Very large sources can briefly block the browser UI.

Latest update: see `TARGET-SIZE-RESULTS.md` for worker-based target-size processing and the regression checks rerun after that change. This document records the preceding baseline.
