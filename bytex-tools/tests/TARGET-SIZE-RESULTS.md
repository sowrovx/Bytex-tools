# Target file size verification

Completed 6 October 2026, Chromium 153 / Playwright, on both standalone (localhost:8000) and website integration (localhost:8001).

## Passed checks

- All five decimal presets for JPG and WebP on a seeded 640×400 noisy image with transparency. Every successful output was measured as an actual Blob and was at or below the selected byte limit. When quality was below 100%, encoding at the next higher whole-percent setting exceeded the limit.
- Custom 0.075 MB (75,000 bytes), and custom 25 KB with a resized smooth landscape fixture.
- PNG reports failure at fixed dimensions when it cannot fit. Explicit dimension reduction fits a 50 KB limit, preserves alpha and keeps the selected aspect ratio within pixel rounding.
- Explicit JPEG dimension reduction fits a 1 KB target while preserving ratio even with manual ratio locking off.
- Already-small PNG/JPG/WebP retain their original bytes and dimensions without recompression; PNG bytes were compared directly as well as by size.
- Unrealistic 1-byte targets fail for PNG/JPG/WebP, even with reduction enabled. Failed results expose no successful preview/download link. Zero custom input is invalid.
- Download filenames and downloaded bytes match the generated results.
- Target mode disables manual quality with an explanation; PNG hides lossy quality and offers explicit alternatives. Turning the mode off restores manual control.
- Worker processing remains responsive (a main-thread timer kept advancing). Duplicate submissions started one worker only. Reset/settings changes cancelled active jobs and discarded stale results.
- New controls fit desktop 1440 px and mobile 390/320 px without horizontal overflow; screenshots recorded. The existing regression suites also passed in both projects, including both themes, resizing, ratio presets, alpha handling, preview, downloads, reset and invalid/oversized inputs.
- Shared processing/worker files are identical in both copies; UI differs only in the pre-existing theme adapter. No page errors or missing resources occurred in the target-size tests.

## Representative actual byte results

| Maximum | JPG output | WebP output |
| --- | ---: | ---: |
| 50 KB (50,000 bytes) | 48,720 | 48,460 |
| 100 KB (100,000 bytes) | 99,651 | 99,322 |
| 200 KB (200,000 bytes) | 198,040 | 198,104 |
| 500 KB (500,000 bytes) | 298,780 | 250,164 |
| 1 MB (1,000,000 bytes) | 657,804 | 674,340 |

These are fixture results, not expected sizes for arbitrary images. Full measurements are in `TARGET-SIZE-BYTES.json`; reproduction is `target_size_checks.py`.

## Limits and unverified behavior

Current Chromium only; physical phones, Safari/Firefox and screen readers were not tested. The unchanged homepage interaction suite was not rerun for this feature update; both tool regression suites and new target-size suites were run. Encoder size/quality varies by browser and content.

Quality is searched at whole-percent settings (100 down to 1), not continuous fractional values. Optional reduction uses up to 12 dimensions at a 75% scale per step, preserving ratios within integer rounding. Processing is bounded by 1,200 encodes, a 40-second search budget and a 45-second worker deadline; reaching a budget produces an error, never an oversized success. Timeout behavior was not stress-tested on slow hardware.

Use a served HTTP/HTTPS page with Workers, createImageBitmap and OffscreenCanvas support. Direct `file://` opening is no longer supported by the processing worker. Input decoding still precedes source-pixel validation; canvas exports remove metadata/animation and do not guarantee original color profiles.
