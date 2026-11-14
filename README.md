# ByteX Tools

A collection of browser-based image and PDF utilities built with HTML, CSS, and vanilla JavaScript. Resize images, combine or split PDFs, and convert between images and PDF documents without uploading your files to a server.

The repository includes a standalone tools collection and a version integrated into the ByteX website.

## Available tools

| Tool | What it does |
| --- | --- |
| **Image Resizer & Converter** | Resize JPG, PNG, and WebP images, convert formats, and optionally compress to a maximum file size. |
| **PDF Merger** | Combine multiple PDFs in your chosen order into one document. |
| **PDF Splitter & Page Extractor** | Preview and select pages, extract a PDF, or download individual page PDFs in a ZIP. |
| **Images to PDF** | Arrange JPG, PNG, and WebP images, configure page layout, and export one PDF. |
| **PDF to Images** | Convert selected PDF pages to JPG or PNG and download an image or ZIP archive. |

## Run locally

You need a modern browser and Python 3 for the local preview server. There is no build step or runtime package installation.

```sh
git clone https://github.com/sowrovx/Bytex-tools.git
cd Bytex-tools
python3 -m http.server 8000 --bind 127.0.0.1 --directory bytex-tools
```

Open **http://localhost:8000/tools/** to browse the standalone tools.

To preview the integrated ByteX website, run this command in a second terminal from the repository root:

```sh
python3 -m http.server 8001 --bind 127.0.0.1 --directory bytex-tools-lab
```

Open **http://localhost:8001/** for the website or **http://localhost:8001/tools/** for its tools directory. Press `Ctrl+C` in either terminal to stop its server.

Use an HTTP or HTTPS server instead of opening HTML files directly: the tools use browser workers and other features that require a served page. Some operations also require APIs such as Web Crypto, OffscreenCanvas, and createImageBitmap; support varies by browser.

## Repository structure

```text
Bytex-tools/
├── README.md
├── bytex-tools/                 # Standalone tools collection
│   ├── index.html               # Redirects to the tools directory
│   ├── assets/                  # Brand assets and fonts
│   ├── tools/
│   │   ├── image-resizer/
│   │   ├── pdf-merger/
│   │   ├── pdf-splitter/
│   │   ├── images-to-pdf/
│   │   └── pdf-to-images/
│   └── tests/                   # QA scripts, fixtures, and recorded results
└── bytex-tools-lab/             # ByteX website with integrated tools
    ├── index.html               # Website homepage
    ├── assets/                  # Website styles, scripts, fonts, and images
    ├── tools/
    ├── tests/
    ├── EDITING-GUIDE.md
    └── *-INTEGRATION.md         # Tool integration notes
```

## Processing and limitations

- Image and PDF processing happens locally in your browser. The tools do not require an account or a processing backend.
- Runtime libraries and fonts are bundled locally. PDF functionality uses dependencies including pdf-lib and PDF.js; relevant license notices are included beside their files.
- Each tool enforces its own file, page, dimension, and processing limits. Large documents can still exceed the memory available on a device.
- PDF support depends on the operation and document features. Read displayed notices and the individual tool documentation, especially for encrypted documents, forms, annotations, and signatures.
- Image conversion may change metadata and color handling. Review exported files before relying on them.

## Documentation

- [Standalone tools overview](bytex-tools/README.md), including Image Resizer behavior and limits
- [PDF Merger](bytex-tools/tools/pdf-merger/README.md)
- [PDF Splitter & Page Extractor](bytex-tools/tools/pdf-splitter/README.md)
- [Images to PDF](bytex-tools/tools/images-to-pdf/README.md)
- [PDF to Images](bytex-tools/tools/pdf-to-images/README.md)
- [Integrated website overview](bytex-tools-lab/README.md)
- [Website editing guide](bytex-tools-lab/EDITING-GUIDE.md)

## Verification

Both project folders include browser QA scripts and recorded results under `tests/`. These cover image processing, PDF output, worker lifecycles, and supported document features. See the relevant `*-RESULTS.md` files for coverage and limitations.

The optional QA environment uses Python Playwright with Chromium; some scripts also require Pillow or PyMuPDF. Follow each tool's documentation and script instructions. Checks that compare both versions expect the standalone server on port `8000` and the integrated website on port `8001`.

## Static hosting

Publish the contents of **`bytex-tools/`** for the standalone tools or **`bytex-tools-lab/`** for the integrated website. Keep the selected folder's complete asset and tools structure: some tools share dependencies through relative paths.

The repository root contains documentation rather than a website entry point, so configure your host's publish directory or deployment workflow to use the project folder you want to serve.

## Attribution and licenses

ByteX is a student-led technology, innovation, and solutions initiative at Albukhary International University, Malaysia. The integrated site's documentation records the website template and asset origins.

Retain the bundled dependency notices, font licenses, and asset attributions when copying or publishing these projects. This repository does not currently include a top-level project license; bundled third-party components retain their respective licenses.
