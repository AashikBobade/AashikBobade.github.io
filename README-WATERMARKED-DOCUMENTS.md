# Watermarked document previews

This utility converts PDF and common image files referenced by `file` or `certificate` fields in `data/*.json` into permanently watermarked WebP page images. The portfolio viewer displays these images instead of embedding the original PDF files.

## How it works

1. Add a source document under `assets/documents/` and reference its path in the appropriate JSON file.
2. The script discovers supported references and records their source-to-preview mapping in a local manifest.
3. It renders each PDF page or source image, adds a tiled watermark and footer, and writes WebP previews under `assets/documents/previews/`.
4. It updates the relevant JSON records to use `previewPages` and moves ordinary source originals into the local-only `private-documents/` directory after successful processing.

The watermark text is configured in `add_permanent_watermark()` in `scripts/watermark_documents.py`. Replace the sample labels with project-specific placeholders, for example `YOUR NAME · PORTFOLIO COPY` and `PORTFOLIO COPY | SHARED FOR PROFESSIONAL REVIEW | YOUR NAME`.

## Run the script

From the repository root, install the dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-documents.txt
```

Preview the documents that will be processed:

```bash
python scripts/watermark_documents.py --dry-run
```

Generate or refresh the previews:

```bash
python scripts/watermark_documents.py
```

The script also discovers newly added JSON references on subsequent runs and merges them into the local manifest.

## Optional rendering quality

The script defaults to **144 DPI** for PDF rendering and **WebP quality 86**. These settings balance preview clarity and file size. For sharper previews, increase both values:

```bash
python scripts/watermark_documents.py --dpi 180 --quality 90
```

Higher DPI and quality can improve fine text and image details, but they also increase generated preview sizes and processing time. The script accepts DPI values from 72 to 300 and WebP quality values from 40 to 100.

## Git ignore rules

Keep local originals, the processing manifest and development artifacts out of the public repository. The relevant `.gitignore` entries are:

```gitignore
private-documents/
scripts/documents.local.json
.venv/
venv/
__pycache__/
*.py[cod]
.DS_Store
```

Generated files in `assets/documents/previews/` are intended to be committed because the public portfolio viewer needs them.

> Watermarking is a visual deterrent, not access control. Public previews can still be saved or captured, so only process documents intended for public viewing.
