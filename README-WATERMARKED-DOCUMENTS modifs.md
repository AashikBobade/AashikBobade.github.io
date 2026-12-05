# Watermarked document previews

The document processor keeps a local registry of source documents and refreshes previews only when needed. It scans `assets/documents/` recursively, excluding the generated `previews/` directory.

## What each run checks

- **New documents:** a new `file` or `certificate` reference in `data/*.json` is registered when its source exists.
- **Updated documents:** each registered source is fingerprinted with SHA-256. Replacing a PDF or image with different contents at the same original path triggers a new preview, even when the filename is unchanged.
- **Missing previews:** deleted, incomplete, or unreadable WebP page previews are regenerated from the retained original.
- **Unchanged documents:** when the source fingerprint and every preview page are valid, the document is skipped and its preview files are not rewritten.
- **Older manifests:** on the first run after upgrading from the previous manifest format, existing valid previews are retained. The public resume is refreshed once to establish a SHA-256 baseline because older manifests did not record its source fingerprint; other valid previews are not needlessly regenerated.
- **Reordered JSON records:** document records are located using their title and surrounding record context, not only their old array index.
- **Missing or corrupt sources:** the affected document is skipped; other documents continue processing.

The local manifest is the registry. It remembers original paths after public JSON entries have been changed from `file`/`certificate` to `previewPages`. Keep `scripts/documents.local.json` and `private-documents/` on the local machine; both are excluded from Git. Do not delete the manifest as part of a normal document update.

## Run on macOS

Run these commands from the repository root:

```bash
source .venv/bin/activate
python -m pip install -r requirements-documents.txt
python scripts/watermark_documents.py --dry-run
python scripts/watermark_documents.py
```

The dry run reports changed sources, missing previews, missing originals, and unreferenced files. It does not modify files, JSON, previews, or the manifest.

## Replacing an existing document

For a document whose original was already moved to `private-documents/`, place the new original at the same path it had under `assets/documents/`. You do not need to add the `file` field back to JSON; the local manifest retains the mapping.

For example, to update the resume, replace:

```text
assets/documents/AashikArunBobadeResume.pdf
```

Then run:

```bash
python scripts/watermark_documents.py --dry-run
python scripts/watermark_documents.py
```

The script compares the new file's SHA-256 fingerprint with the previously processed version and regenerates the preview when the contents differ. The clean resume remains in `assets/documents/` for the portfolio's primary download action, and its local backup is refreshed. On the first run with an older v2 manifest, the resume preview is refreshed once to establish the fingerprint baseline.

For other documents, the script stores the successful latest original in `private-documents/` and removes the raw public source after a successful render. If you reintroduce a changed file at its original public path, the script detects it, regenerates the preview, updates the local original, and removes the raw public copy again.

## Adding a new document

1. Place the original under the appropriate `assets/documents/` subfolder.
2. Add its exact relative path to the correct `file` or `certificate` field in `data/*.json`.
3. Run the dry run, then the processor.

Files that have no corresponding JSON record are reported but left untouched, because the processor cannot safely determine which portfolio item should display them.

The folder names under `assets/documents/` (for example `certificates`, `degrees`, `education`, `internships`, `teaching`, and `workshops`) do not require separate configuration. PDF and common image formats are supported.

## Rendering quality

Defaults are 144 DPI and WebP quality 86. Optional higher-quality rendering:

```bash
python scripts/watermark_documents.py --dpi 180 --quality 90
```

The watermark is deterrence, not access control. Public preview images can still be saved or screenshotted.
