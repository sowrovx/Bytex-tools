# Local integration verification

Completed 6 October 2026 (Asia/Kuala_Lumpur), Chromium 153 via Python Playwright. Full website served locally at `http://127.0.0.1:8001/`, tool at `/tools/image-resizer/`. No production services used.

## Checks actually performed

`tool_checks.py` passed:
- PNG/JPG/WebP uploads, file picker, and actual browser drag-and-drop.
- Output width/height resizing; aspect-ratio locking in both directions, unlocking/relocking, and all four presets.
- JPG/PNG/WebP encoding, decoded dimensions, and actual encoded size display.
- Pixel checks for PNG/WebP transparency and white/custom-green JPG backgrounds.
- JPG/WebP quality controls, including keyboard interaction with the quality slider; PNG hides quality.
- Output preview, real downloads with expected filename and exact byte count, clearing stale results after settings change, reset and restored keyboard focus.
- Unsupported, corrupt, empty, over-20-MiB, over-40-megapixel and multiple-file inputs.
- Empty, fractional, zero and over-8,192 dimension inputs; 16-megapixel output rejection.
- Both themes at desktop 1440 px and mobile 390/320 px; loaded assets/fonts and no horizontal overflow or uncaught JavaScript errors.

`site_checks.py` passed:
- Homepage-to-tool desktop/mobile Tools links and return navigation.
- Tool-page About link loads the actual homepage section and scrolls to it; every rewritten homepage section link resolves to an existing ID.
- Shared theme persistence both directions via `bytex-theme`/`body.light`.
- Desktop hover dropdowns; full-screen/mobile opening, submenu expansion, focus trap, Escape and focus restoration.
- Both existing homepage sliders: next by pointer and previous by keyboard.
- Frontend-only footer updates form reveals an email draft without submitting data.
- Full-motion homepage GSAP/ScrollTrigger/ScrollSmoother initialization and reduced-motion behavior. Tool does not load GSAP/Swiper.
- Homepage and tool in dark/light at 1440, 390 and 320 px; no horizontal overflow. Full-page screenshots under `screenshots/`.
- Lazy image loading during homepage scrolling; final run had no console errors, page errors, failed requests or missing assets.

Additional checks passed: local HTML asset/link paths, unique element IDs, `git diff --check`, correct local branch. SHA-256 comparison confirmed the standalone project remained unchanged, and integrated image-processing code is byte-for-byte identical to the standalone module. Visually reviewed the integrated desktop and mobile screenshots.

## Issues found and resolved

- The shared absolute header inherited a low static position on the tool page. A `.tool-page > .navbar { top: 0 }` override fixes it without altering the homepage.
- Decorative full-screen menu text could duplicate accessible link names. Explicit `aria-label` values now name the top-level links in both page menus.
- Test navigation initially bypassed the homepage smooth-scroll API, causing the footer to cover Roadmap controls during the automated click. Testing with the site's own scrolling API confirmed both sliders work without a website slider change.
- The first broad layout run produced two transient local HTTP connection errors during rapid navigation. The final run waited for pending asset loads before navigation and passed with zero request/console errors.
- Asset checks were adapted to lazy footer logos and source/output placeholders without image URLs; these were QA assumptions rather than website faults.

## Remaining limitations

Chromium only; mobile checks use viewport emulation, not physical phones. Safari, Firefox, screen readers and touch gestures were not verified. Every decorative animation/leadership hover/back-to-top interaction was not individually asserted; animation initialization, menus, sliders and reduced motion were verified. External social/site links and email-client launch were not followed.

Image limits reduce memory pressure but source decoding precedes the source-pixel check. Large sources may briefly pause the UI. Canvas exports static raster pixels and removes animation/metadata; original compression and color profiles are not guaranteed.

## Repeat

Start `python3 -m http.server 8001 --bind 127.0.0.1` from the lab root. With Python Playwright and Chromium installed in a separate testing environment, run:

```sh
python tests/tool_checks.py
python tests/site_checks.py
```

The website itself needs no dependencies or build. The testing server was stopped after verification; restart it using the command above.

Latest update: see `TARGET-SIZE-RESULTS.md` for worker-based target-size processing and the regression checks rerun after that change. This document records the preceding baseline.
