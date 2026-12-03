#!/usr/bin/env python3
"""Create watermarked image previews for newly added portfolio documents.

Behavior is intentionally incremental:
- Scan assets/documents recursively on every run (excluding previews).
- Discover document source references in data/*.json (file/certificate fields).
- Process only referenced originals that actually exist in assets/documents or
  private-documents. Missing files are skipped, never treated as batch-fatal.
- Reuse previewPages already recorded in the local manifest or JSON.
- Restore previously generated previewPages into JSON without rendering again.
- Move only successfully processed source files out of the public document tree.
- Never alter already-generated preview directories.

A new source must be referenced by a `file` or `certificate` field in data/*.json
so the script can attach its generated pages to the correct portfolio record.
Unreferenced files are reported but left untouched.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

try:
    import pymupdf as fitz
    from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageStat
except ImportError as exc:  # pragma: no cover - environment-specific message
    raise SystemExit(
        "Missing dependencies. Run: python -m pip install -r requirements-documents.txt"
    ) from exc

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SCRIPT_DIR = ROOT / "scripts"
LOCAL_MANIFEST = SCRIPT_DIR / "documents.local.json"
PRIVATE_ROOT = ROOT / "private-documents"
PUBLIC_DOCS_ROOT = ROOT / "assets" / "documents"
PREVIEW_ROOT = PUBLIC_DOCS_ROOT / "previews"
SUPPORTED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp"}
SOURCE_PREFIX = "assets/documents/"

# The clean resume remains available for the portfolio's main Resume action.
# A separate watermarked preview may still exist under assets/documents/previews.
PRESERVED_PUBLIC_SOURCES = {
    "assets/documents/AashikArunBobadeResume.pdf",
}


def log(message: str = "") -> None:
    print(message, flush=True)


def slugify(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-") or "document"


def manifest_key(entry: dict[str, Any]) -> tuple[str, str, str]:
    """Stable identity independent of list indexes and role ordering."""
    return (
        str(entry.get("dataFile", "")),
        str(entry.get("sourceField", "")),
        str(entry.get("publicSource", "")),
    )


def default_preview_directory(data_file: str, source_field: str, public_source: str, title: str) -> str:
    identity = f"{data_file}|{source_field}|{public_source}"
    digest = hashlib.sha1(identity.encode("utf-8")).hexdigest()[:8]
    return (Path("assets/documents/previews") / f"{slugify(title)}-{digest}").as_posix()


def get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
        "/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size=size)
            except OSError:
                pass
    return ImageFont.load_default()


def add_permanent_watermark(image: Image.Image) -> Image.Image:
    """Apply the fixed tiled watermark and footer used by the current portfolio."""
    base = ImageOps.exif_transpose(image).convert("RGB")
    width, height = base.size
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))

    watermark_text = "AASHIK ARUN BOBADE  •  PORTFOLIO COPY"
    font_size = max(22, min(54, int(width * 0.032)))
    font = get_font(font_size)
    text_layer = Image.new("RGBA", (max(700, int(width * 0.9)), font_size * 3), (0, 0, 0, 0))
    text_draw = ImageDraw.Draw(text_layer)
    average_luminance = sum(ImageStat.Stat(base).mean[:3]) / 3
    watermark_color = (65, 72, 90, 68) if average_luminance >= 145 else (235, 238, 248, 62)
    text_draw.text((18, font_size // 2), watermark_text, font=font, fill=watermark_color)
    rotated = text_layer.rotate(28, expand=True, resample=Image.Resampling.BICUBIC)

    step_x = max(500, int(width * 0.78))
    step_y = max(230, int(height * 0.22))
    for y in range(-height, height * 2, step_y):
        for x in range(-width, width * 2, step_x):
            overlay.paste(rotated, (x, y), rotated)

    stamped_page = Image.alpha_composite(base.convert("RGBA"), overlay).convert("RGB")
    footer_height = max(34, int(height * 0.035))
    output = Image.new("RGB", (width, height + footer_height), (12, 17, 29))
    output.paste(stamped_page, (0, 0))

    footer_draw = ImageDraw.Draw(output)
    footer_font = get_font(max(13, int(width * 0.015)))
    footer_text = "PORTFOLIO COPY  |  SHARED FOR PROFESSIONAL REVIEW  |  AASHIK ARUN BOBADE"
    bbox = footer_draw.textbbox((0, 0), footer_text, font=footer_font)
    text_width = bbox[2] - bbox[0]
    while text_width > width - 28 and getattr(footer_font, "size", 14) > 10:
        footer_font = get_font(max(10, getattr(footer_font, "size", 14) - 1))
        bbox = footer_draw.textbbox((0, 0), footer_text, font=footer_font)
        text_width = bbox[2] - bbox[0]
    footer_draw.text(
        (
            max(12, (width - text_width) // 2),
            height + max(2, (footer_height - (bbox[3] - bbox[1])) // 2 - bbox[1]),
        ),
        footer_text,
        font=footer_font,
        fill=(255, 255, 255),
    )
    return output


def render_source(source: Path, output_dir: Path, dpi: int, quality: int) -> list[str]:
    """Render a PDF or image source into watermarked WebP pages atomically."""
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    pages: list[Image.Image] = []

    if source.suffix.lower() == ".pdf":
        try:
            pdf = fitz.open(source)
        except Exception as exc:
            raise RuntimeError(f"Could not open PDF: {source} ({exc})") from exc
        try:
            if pdf.is_encrypted:
                raise RuntimeError(f"PDF is password-protected: {source}")
            if pdf.page_count == 0:
                raise RuntimeError(f"PDF has no pages: {source}")
            matrix = fitz.Matrix(dpi / 72.0, dpi / 72.0)
            for page_index in range(pdf.page_count):
                page = pdf.load_page(page_index)
                pix = page.get_pixmap(matrix=matrix, alpha=False, colorspace=fitz.csRGB)
                pages.append(Image.frombytes("RGB", [pix.width, pix.height], pix.samples))
        finally:
            pdf.close()
    else:
        try:
            with Image.open(source) as input_image:
                input_image.verify()
            with Image.open(source) as input_image:
                pages.append(ImageOps.exif_transpose(input_image).convert("RGB"))
        except Exception as exc:
            raise RuntimeError(f"Could not open image: {source} ({exc})") from exc

    temp_dir = output_dir.with_name(output_dir.name + ".tmp")
    if temp_dir.exists():
        shutil.rmtree(temp_dir)
    temp_dir.mkdir(parents=True, exist_ok=True)

    generated: list[str] = []
    try:
        for index, page_image in enumerate(pages, start=1):
            stamped = add_permanent_watermark(page_image)
            filename = f"page-{index:03d}.webp"
            stamped.save(
                temp_dir / filename,
                format="WEBP",
                quality=quality,
                method=6,
                optimize=True,
            )
            generated.append(filename)

        # New entries should not collide with established preview directories.
        if output_dir.exists():
            shutil.rmtree(output_dir)
        temp_dir.rename(output_dir)
    except Exception:
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
        raise
    finally:
        for page_image in pages:
            try:
                page_image.close()
            except Exception:
                pass

    return generated


def stable_record_match(record: dict[str, Any]) -> dict[str, Any]:
    """Capture identity fields that survive insertion/reordering of JSON arrays."""
    keys = (
        "title", "name", "period", "role", "organization", "provider",
        "degree", "date", "year", "category", "certificateId", "verificationId",
    )
    return {
        key: record[key]
        for key in keys
        if isinstance(record.get(key), (str, int, float))
    }


def walk_records(node: Any, locator: list[Any] | None = None):
    locator = locator or []
    if isinstance(node, dict):
        for field in ("file", "certificate"):
            value = node.get(field)
            if isinstance(value, str) and value.startswith(SOURCE_PREFIX):
                if Path(value).suffix.lower() in SUPPORTED_EXTENSIONS:
                    title = node.get("title") or node.get("name") or node.get("role") or Path(value).stem
                    yield locator, field, value, str(title), node.get("previewPages"), stable_record_match(node)
        for key, value in node.items():
            yield from walk_records(value, locator + [key])
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk_records(value, locator + [index])


def load_data_files() -> dict[str, Any]:
    data: dict[str, Any] = {}
    for data_file in sorted(DATA_DIR.glob("*.json")):
        try:
            data[data_file.relative_to(ROOT).as_posix()] = json.loads(data_file.read_text(encoding="utf-8"))
        except Exception as exc:
            raise RuntimeError(f"Invalid JSON in {data_file.relative_to(ROOT)}: {exc}") from exc
    return data


def discover_references(data: dict[str, Any]) -> list[dict[str, Any]]:
    discovered: list[dict[str, Any]] = []
    for data_file, content in data.items():
        for locator, field, public_source, title, record_preview_pages, record_match in walk_records(content):
            relative = public_source[len(SOURCE_PREFIX):]
            item = {
                "dataFile": data_file,
                "recordPath": locator,
                "sourceField": field,
                "publicSource": public_source,
                "privateSource": (Path("private-documents") / relative).as_posix(),
                "title": title,
                "recordMatch": record_match,
            }
            item["previewDirectory"] = default_preview_directory(
                data_file, field, public_source, title
            )
            if isinstance(record_preview_pages, list) and record_preview_pages:
                item["previewPages"] = record_preview_pages
            discovered.append(item)
    return discovered


def scan_public_assets() -> list[Path]:
    """Find source documents currently in assets/documents, excluding previews."""
    found: list[Path] = []
    if not PUBLIC_DOCS_ROOT.exists():
        return found
    for path in PUBLIC_DOCS_ROOT.rglob("*"):
        if not path.is_file():
            continue
        try:
            relative = path.relative_to(ROOT).as_posix()
        except ValueError:
            continue
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        if relative in PRESERVED_PUBLIC_SOURCES:
            continue
        if PREVIEW_ROOT in path.parents:
            continue
        found.append(path)
    return sorted(found)


def load_or_update_manifest(
    discovered: list[dict[str, Any]],
    existing_manifest: dict[str, Any] | None,
) -> tuple[dict[str, Any], int, int]:
    manifest = existing_manifest or {"version": 2, "documents": []}
    manifest.setdefault("documents", [])
    known = {manifest_key(entry): entry for entry in manifest["documents"]}
    added = 0
    relocated = 0

    for item in discovered:
        key = manifest_key(item)
        existing = known.get(key)
        if existing is None:
            manifest["documents"].append(item)
            known[key] = item
            added += 1
            continue

        if existing.get("recordPath") != item.get("recordPath"):
            existing["recordPath"] = item["recordPath"]
            relocated += 1
        existing["title"] = item["title"]
        if item.get("recordMatch"):
            existing["recordMatch"] = item["recordMatch"]
        # If JSON already contains a previewPages array and the local manifest
        # does not, retain those pages as the processed state.
        if not existing.get("previewPages") and item.get("previewPages"):
            existing["previewPages"] = item["previewPages"]
        if not existing.get("previewDirectory"):
            existing["previewDirectory"] = item["previewDirectory"]
        if not existing.get("privateSource"):
            existing["privateSource"] = item["privateSource"]

    manifest["version"] = 2
    return manifest, added, relocated


def get_at_path(root: Any, locator: list[Any]) -> Any:
    current = root
    for part in locator:
        current = current[part]
    return current


def set_at_path(root: Any, locator: list[Any], value: Any) -> None:
    if not locator:
        raise ValueError("A document record cannot be the JSON root")
    parent = get_at_path(root, locator[:-1])
    parent[locator[-1]] = value


def existing_preview_pages(entry: dict[str, Any]) -> list[str]:
    preview_directory = ROOT / str(entry.get("previewDirectory", ""))
    if not preview_directory.is_dir():
        return []
    page_files = sorted(preview_directory.glob("page-*.webp"))
    if not page_files:
        return []

    pages: list[str] = []
    for index, page in enumerate(page_files, start=1):
        if page.name != f"page-{index:03d}.webp" or page.stat().st_size <= 0:
            return []
        try:
            with Image.open(page) as image_file:
                image_file.verify()
        except Exception:
            return []
        pages.append((Path(entry["previewDirectory"]) / page.name).as_posix())
    return pages


def source_paths(entry: dict[str, Any]) -> tuple[Path, Path]:
    return ROOT / str(entry["privateSource"]), ROOT / str(entry["publicSource"])


def source_is_available(entry: dict[str, Any]) -> bool:
    private_source, public_source = source_paths(entry)
    return private_source.is_file() or public_source.is_file()


def resolve_existing_source(entry: dict[str, Any]) -> tuple[Path | None, Path | None]:
    private_source, public_source = source_paths(entry)
    if private_source.is_file():
        return private_source, public_source if public_source.is_file() else None
    if public_source.is_file():
        private_source.parent.mkdir(parents=True, exist_ok=True)
        if not private_source.exists():
            shutil.copy2(public_source, private_source)
        return private_source, public_source
    return None, None


def write_json_atomic(path: Path, data: Any) -> None:
    temp_path = path.with_suffix(path.suffix + ".tmp")
    temp_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp_path.replace(path)


def write_manifest_atomic(manifest: dict[str, Any]) -> None:
    LOCAL_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(LOCAL_MANIFEST, manifest)


def find_record_by_match(root: Any, match: dict[str, Any]) -> list[dict[str, Any]]:
    matches: list[dict[str, Any]] = []

    def visit(node: Any) -> None:
        if isinstance(node, dict):
            if all(node.get(key) == value for key, value in match.items()):
                matches.append(node)
            for value in node.values():
                visit(value)
        elif isinstance(node, list):
            for value in node:
                visit(value)

    if match:
        visit(root)
    return matches


def update_records_from_manifest(data: dict[str, Any], manifest: dict[str, Any]) -> tuple[int, list[str]]:
    updated = 0
    warnings: list[str] = []
    for entry in manifest.get("documents", []):
        pages = entry.get("previewPages")
        if not isinstance(pages, list) or not pages:
            continue
        data_file = entry.get("dataFile")
        if data_file not in data:
            continue

        record = None
        match = entry.get("recordMatch")
        if isinstance(match, dict) and match:
            matches = find_record_by_match(data[data_file], match)
            if len(matches) == 1:
                record = matches[0]

        # Use the stable match first; the saved path is a compatibility fallback
        # for older manifest entries and records without enough identity fields.
        if record is None:
            try:
                candidate = get_at_path(data[data_file], entry.get("recordPath", []))
                if isinstance(candidate, dict):
                    if not match or all(candidate.get(key) == value for key, value in match.items()):
                        record = candidate
            except (KeyError, IndexError, TypeError):
                pass

        if not isinstance(record, dict):
            warnings.append(f"Could not uniquely locate JSON record for {entry.get('title', entry.get('publicSource'))}")
            continue
        if record.get("previewPages") != pages or entry.get("sourceField") in record:
            record["previewPages"] = pages
            record.pop(str(entry.get("sourceField", "file")), None)
            updated += 1
    return updated, warnings


def archive_public_original(entry: dict[str, Any]) -> bool:
    public_source = str(entry.get("publicSource", ""))
    if public_source in PRESERVED_PUBLIC_SOURCES:
        return False
    private_path, public_path = source_paths(entry)
    if not public_path.is_file():
        return False
    private_path.parent.mkdir(parents=True, exist_ok=True)
    if not private_path.exists():
        shutil.copy2(public_path, private_path)
    public_path.unlink()
    return True


def run(args: argparse.Namespace) -> int:
    data = load_data_files()
    discovered = discover_references(data)

    existing_manifest: dict[str, Any] | None = None
    if LOCAL_MANIFEST.exists():
        try:
            existing_manifest = json.loads(LOCAL_MANIFEST.read_text(encoding="utf-8"))
        except Exception as exc:
            raise RuntimeError(f"Could not read local manifest {LOCAL_MANIFEST}: {exc}") from exc
        if not isinstance(existing_manifest, dict) or not isinstance(existing_manifest.get("documents", []), list):
            raise RuntimeError(f"Invalid local manifest format: {LOCAL_MANIFEST}")

    manifest, added, relocated = load_or_update_manifest(discovered, existing_manifest)
    public_files = scan_public_assets()
    referenced_sources = {str(entry.get("publicSource", "")) for entry in manifest.get("documents", [])}
    unreferenced = [
        path for path in public_files
        if path.relative_to(ROOT).as_posix() not in referenced_sources
    ]

    ready: list[dict[str, Any]] = []
    already_done = 0
    missing: list[dict[str, Any]] = []

    for entry in manifest.get("documents", []):
        if entry.get("previewPages"):
            already_done += 1
            continue

        # Recover a previous successful render if the manifest write was
        # interrupted after the image files were committed.
        recovered_pages = existing_preview_pages(entry)
        if recovered_pages:
            entry["previewPages"] = recovered_pages
            already_done += 1
            continue

        if source_is_available(entry):
            ready.append(entry)
        else:
            missing.append(entry)

    if args.dry_run:
        log("WATERMARKING DRY RUN")
        log(f"Document source references in data/*.json: {len(discovered)}")
        log(f"Previously processed documents (will not be re-rendered): {already_done}")
        log(f"New/unprocessed documents present and ready: {len(ready)}")
        for entry in ready:
            log(f"  READY  {entry['publicSource']}  ->  {entry['previewDirectory']}")
        log(f"Missing source files skipped (will be detected when added): {len(missing)}")
        for entry in missing:
            log(f"  SKIP   {entry['publicSource']}")
        log(f"Unreferenced source files found under assets/documents: {len(unreferenced)}")
        for path in unreferenced:
            log(f"  NOTE   {path.relative_to(ROOT).as_posix()} (add a JSON file/certificate reference to publish it in the portfolio)")
        log("No files or JSON records were changed.")
        return 0

    skipped_errors: list[str] = []
    generated_pages = 0
    processed_entries = 0

    for entry in ready:
        private_path, public_path = source_paths(entry)
        private_existed_before = private_path.is_file()
        source, _ = resolve_existing_source(entry)
        if source is None:
            # The source may have been moved between the scan and conversion.
            missing.append(entry)
            continue
        preview_dir = ROOT / str(entry["previewDirectory"])
        try:
            page_files = render_source(source, preview_dir, args.dpi, args.quality)
            preview_pages = [
                (Path(entry["previewDirectory"]) / filename).as_posix()
                for filename in page_files
            ]
            if not preview_pages:
                raise RuntimeError("No preview pages were generated")
            entry["previewPages"] = preview_pages
            generated_pages += len(preview_pages)
            processed_entries += 1
            log(f"Processed: {entry.get('title', entry['publicSource'])} ({len(preview_pages)} page(s))")
        except Exception as exc:
            skipped_errors.append(f"{entry.get('title', entry['publicSource'])}: {exc}")
            # If this run made a private safety copy of a bad public source,
            # discard that copy so replacing the public file is enough to retry.
            if not private_existed_before and private_path.is_file() and public_path.is_file():
                private_path.unlink(missing_ok=True)
            log(f"Skipped unreadable source: {entry.get('title', entry['publicSource'])}")

    # Restore all previously processed records and add pages for newly processed
    # documents. This repairs JSON left raw when an unrelated missing file used
    # to abort an earlier run.
    updated_records, record_warnings = update_records_from_manifest(data, manifest)

    for data_file, content in data.items():
        file_path = ROOT / data_file
        original = json.loads(file_path.read_text(encoding="utf-8"))
        if content != original:
            write_json_atomic(file_path, content)

    if not args.keep_public_originals:
        archived = 0
        for entry in manifest.get("documents", []):
            if entry.get("previewPages"):
                try:
                    if archive_public_original(entry):
                        archived += 1
                except OSError as exc:
                    log(f"WARNING: Could not move public original {entry.get('publicSource')}: {exc}")
    else:
        archived = 0

    write_manifest_atomic(manifest)

    log("\nSUCCESS")
    log(f"New documents processed: {processed_entries}")
    log(f"Watermarked pages generated: {generated_pages}")
    log(f"Previously processed documents retained without re-rendering: {already_done}")
    log(f"JSON document records repaired/updated: {updated_records}")
    log(f"Missing source files skipped: {len(missing)}")
    log(f"Public originals moved to local-only storage: {archived}")
    log(f"Unreferenced source files left untouched: {len(unreferenced)}")
    log(f"Public previews: {PREVIEW_ROOT.relative_to(ROOT)}")
    log(f"Local originals (git-ignored): {PRIVATE_ROOT.relative_to(ROOT)}")

    if record_warnings:
        log("\nRecord mapping warnings:")
        for warning in record_warnings:
            log(f"  - {warning}")
    if skipped_errors:
        log("\nUnreadable/corrupt sources skipped (other documents were still processed):")
        for error in skipped_errors:
            log(f"  - {error}")
    if missing:
        log("\nMissing source files (skipped; no longer stop the batch):")
        for entry in missing:
            log(f"  - {entry.get('publicSource')}")
        log("Add a source at the exact path above and run this script again; it will be detected automatically.")
    if unreferenced:
        log("\nUnreferenced files were not processed because no JSON record points to them.")
    if args.keep_public_originals:
        log("WARNING: --keep-public-originals was used. Raw source documents remain public.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Incrementally watermark only new document sources that exist and repair existing preview references."
    )
    parser.add_argument("--dpi", type=int, default=144, help="PDF render DPI (default: 144).")
    parser.add_argument("--quality", type=int, default=86, help="WebP quality 1-100 (default: 86).")
    parser.add_argument("--dry-run", action="store_true", help="Check actual files and report planned work without changes.")
    parser.add_argument("--keep-public-originals", action="store_true", help="Keep raw source files in assets/documents (not recommended).")
    args = parser.parse_args()

    if not 72 <= args.dpi <= 300:
        parser.error("--dpi must be between 72 and 300")
    if not 40 <= args.quality <= 100:
        parser.error("--quality must be between 40 and 100")

    try:
        return run(args)
    except Exception as exc:
        log(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
