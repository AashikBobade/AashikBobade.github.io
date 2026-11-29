#!/usr/bin/env python3
"""Convert public document sources to permanently watermarked WebP previews.

Expected source paths in data/*.json use the existing public-style prefix:
  assets/documents/<relative-file-path>

For normal documents, the first run copies each referenced original to the
ignored local folder private-documents/<relative-file-path>, generates
watermarked WebP pages, rewrites the JSON record to previewPages, and removes
the original from the public assets/documents tree.

EXCEPTION: assets/documents/AashikArunBobadeResume.pdf is intentionally kept
public as the clean, downloadable resume used by the hero button. The script
still renders a separately watermarked preview for the Document Vault, but
never moves or deletes this exact source file.

The ignored local manifest preserves the relationship between original files
and generated previews. Each run also discovers newly added JSON references
and merges them into the existing manifest, so future documents are picked up
without deleting the manifest.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Any

try:
    import pymupdf as fitz
    from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageStat
except ImportError as exc:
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

# This exact file is deliberately public for the hero's clean Resume download.
# It is ALSO rendered into watermarked page images for the Document Vault.
PRESERVED_PUBLIC_SOURCES = {
    "assets/documents/AashikArunBobadeResume.pdf",
}


def log(message: str) -> None:
    print(message, flush=True)


def normalize_repo_path(value: str) -> str:
    return Path(value.replace("\\", "/")).as_posix()


def is_preserved_public_source(value: str) -> bool:
    return normalize_repo_path(value) in PRESERVED_PUBLIC_SOURCES


def slugify(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-") or "document"


def get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            try:
                return ImageFont.truetype(candidate, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def add_permanent_watermark(image: Image.Image) -> Image.Image:
    """Add a diagonal tiled name watermark plus a footer strip to a page image."""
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
    output_dir.mkdir(parents=True, exist_ok=True)
    pages: list[Image.Image] = []

    if source.suffix.lower() == ".pdf":
        try:
            pdf = fitz.open(source)
        except Exception as exc:
            raise RuntimeError(f"Could not open PDF: {source} ({exc})") from exc
        if pdf.is_encrypted:
            raise RuntimeError(f"PDF is password-protected: {source}. Remove protection locally before processing.")
        if pdf.page_count == 0:
            raise RuntimeError(f"PDF has no pages: {source}")
        scale = dpi / 72.0
        matrix = fitz.Matrix(scale, scale)
        for page_index in range(pdf.page_count):
            page = pdf.load_page(page_index)
            pix = page.get_pixmap(matrix=matrix, alpha=False, colorspace=fitz.csRGB)
            page_image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            pages.append(page_image)
        pdf.close()
    else:
        with Image.open(source) as input_image:
            pages.append(ImageOps.exif_transpose(input_image).convert("RGB"))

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

        if output_dir.exists():
            shutil.rmtree(output_dir)
        temp_dir.rename(output_dir)
    except Exception:
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
        raise

    return generated


def walk_records(node: Any, locator: list[Any] | None = None):
    locator = locator or []
    if isinstance(node, dict):
        for field in ("file", "certificate"):
            value = node.get(field)
            if isinstance(value, str) and value.startswith(SOURCE_PREFIX):
                suffix = Path(value).suffix.lower()
                if suffix in SUPPORTED_EXTENSIONS:
                    title = node.get("title") or node.get("name") or node.get("role") or Path(value).stem
                    yield locator, field, value, str(title)
        for key, value in node.items():
            yield from walk_records(value, locator + [key])
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk_records(value, locator + [index])


def manifest_identity(entry: dict[str, Any]) -> tuple[str, str, str, str]:
    return (
        str(entry["dataFile"]),
        json.dumps(entry["recordPath"], separators=(",", ":")),
        str(entry["sourceField"]),
        normalize_repo_path(str(entry["publicSource"])),
    )


def make_manifest_entry(
    data_file: Path,
    locator: list[Any],
    field: str,
    public_source: str,
    title: str,
    existing_preview_pages: list[str] | None = None,
) -> dict[str, Any]:
    relative = public_source[len(SOURCE_PREFIX):]
    private_source = (Path("private-documents") / relative).as_posix()
    identity = f"{data_file.relative_to(ROOT).as_posix()}|{locator}|{field}|{public_source}"
    digest = hashlib.sha1(identity.encode("utf-8")).hexdigest()[:8]
    slug = f"{slugify(title)}-{digest}"
    if existing_preview_pages:
        preview_directory = Path(existing_preview_pages[0]).parent.as_posix()
    else:
        preview_directory = (Path("assets/documents/previews") / slug).as_posix()

    entry: dict[str, Any] = {
        "dataFile": data_file.relative_to(ROOT).as_posix(),
        "recordPath": locator,
        "sourceField": field,
        "publicSource": normalize_repo_path(public_source),
        "privateSource": private_source,
        "previewDirectory": preview_directory,
        "title": str(title),
    }
    if existing_preview_pages:
        entry["previewPages"] = existing_preview_pages
    return entry


def discover_preserved_resume_entry() -> list[dict[str, Any]]:
    """Recover the Resume preview mapping even after its `file` field was replaced.

    This is useful if the ignored local manifest is recreated while the clean
    hero resume still exists at its intentionally public path.
    """
    public_source = "assets/documents/AashikArunBobadeResume.pdf"
    if not (ROOT / public_source).exists():
        return []

    data_file = DATA_DIR / "documents.json"
    if not data_file.exists():
        return []
    content = json.loads(data_file.read_text(encoding="utf-8"))
    found: list[dict[str, Any]] = []

    def visit(node: Any, locator: list[Any] | None = None) -> None:
        locator = locator or []
        if isinstance(node, dict):
            title = str(node.get("title", "")).strip().lower()
            file_value = node.get("file")
            preview_pages = node.get("previewPages")
            matches_resume = title == "resume" and (
                file_value == public_source or isinstance(preview_pages, list)
            )
            if matches_resume:
                pages = preview_pages if isinstance(preview_pages, list) else None
                found.append(
                    make_manifest_entry(
                        data_file,
                        locator,
                        "file",
                        public_source,
                        str(node.get("title") or "Resume"),
                        pages,
                    )
                )
            for key, value in node.items():
                visit(value, locator + [key])
        elif isinstance(node, list):
            for index, value in enumerate(node):
                visit(value, locator + [index])

    visit(content)
    return found


def discover_manifest() -> dict[str, Any]:
    documents: list[dict[str, Any]] = []
    for data_file in sorted(DATA_DIR.glob("*.json")):
        try:
            content = json.loads(data_file.read_text(encoding="utf-8"))
        except Exception as exc:
            raise RuntimeError(f"Invalid JSON in {data_file.relative_to(ROOT)}: {exc}") from exc
        for locator, field, public_source, title in walk_records(content):
            documents.append(
                make_manifest_entry(data_file, locator, field, public_source, title)
            )

    documents.extend(discover_preserved_resume_entry())

    # De-duplicate entries discovered both from the `file` field and the
    # special Resume recovery path.
    unique: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for entry in documents:
        unique[manifest_identity(entry)] = entry

    if not unique:
        raise RuntimeError(
            "No supported assets/documents/*.pdf or image references were found in data/*.json. "
            "Check your JSON paths before running this script."
        )
    return {"version": 2, "documents": list(unique.values())}


def load_or_create_manifest(dry_run: bool) -> dict[str, Any]:
    """Load prior mappings and merge in newly referenced documents."""
    discovered = discover_manifest()

    if LOCAL_MANIFEST.exists():
        try:
            existing = json.loads(LOCAL_MANIFEST.read_text(encoding="utf-8"))
        except Exception as exc:
            raise RuntimeError(f"Could not read local manifest {LOCAL_MANIFEST}: {exc}") from exc
        entries = existing.get("documents", [])
        merged: dict[tuple[str, str, str, str], dict[str, Any]] = {
            manifest_identity(entry): entry for entry in entries
        }
        new_count = 0
        for entry in discovered["documents"]:
            key = manifest_identity(entry)
            if key not in merged:
                merged[key] = entry
                new_count += 1
        manifest = {"version": 2, "documents": list(merged.values())}
        if new_count:
            log(f"Discovered {new_count} newly added document reference(s).")
    else:
        manifest = discovered
        if not dry_run:
            log(f"Creating local-only manifest: {LOCAL_MANIFEST.relative_to(ROOT)}")

    if not dry_run:
        LOCAL_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        LOCAL_MANIFEST.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    return manifest


def resolve_source(entry: dict[str, Any]) -> tuple[Path, Path | None]:
    """Resolve originals, preferring the public clean Resume when applicable."""
    public_source = ROOT / entry["publicSource"]
    private_source = ROOT / entry["privateSource"]

    if is_preserved_public_source(entry["publicSource"]):
        # Use the explicitly public clean resume as the source when present.
        # Never copy it to private storage and never return it for deletion.
        if public_source.exists():
            return public_source, None
        if private_source.exists():
            return private_source, None
        raise FileNotFoundError(
            f"Clean public resume not found at {entry['publicSource']}, and no local backup exists at {entry['privateSource']}"
        )

    if private_source.exists():
        return private_source, public_source if public_source.exists() else None
    if public_source.exists():
        private_source.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(public_source, private_source)
        return private_source, public_source
    raise FileNotFoundError(
        f"Original not found. Expected either {entry['privateSource']} or {entry['publicSource']}"
    )


def get_at_path(root: Any, locator: list[Any]) -> Any:
    current = root
    for part in locator:
        current = current[part]
    return current


def migrate(args: argparse.Namespace) -> int:
    manifest = load_or_create_manifest(args.dry_run)
    if args.dry_run:
        log(f"DRY RUN: {len(manifest['documents'])} document source(s) in the local manifest.")
        for entry in manifest["documents"]:
            marker = " [KEEP CLEAN PUBLIC RESUME]" if is_preserved_public_source(entry["publicSource"]) else ""
            log(f"  {entry['publicSource']}  ->  {entry['previewDirectory']}{marker}")
        return 0

    errors: list[str] = []
    updates: dict[str, Any] = {}
    public_sources_to_remove: set[Path] = set()
    generated_count = 0
    processed_count = 0

    for entry in manifest["documents"]:
        try:
            source, public_source = resolve_source(entry)
            preview_dir = ROOT / entry["previewDirectory"]
            page_files = render_source(source, preview_dir, args.dpi, args.quality)
            preview_paths = [
                (Path(entry["previewDirectory"]) / filename).as_posix()
                for filename in page_files
            ]
            entry["previewPages"] = preview_paths

            if public_source is not None and not is_preserved_public_source(entry["publicSource"]):
                public_sources_to_remove.add(public_source)

            generated_count += len(preview_paths)
            processed_count += 1
            if is_preserved_public_source(entry["publicSource"]):
                log(f"Processed clean Resume for watermarked vault preview; kept public original: {entry['publicSource']}")
            else:
                log(f"Processed: {entry['title']} ({len(preview_paths)} page(s))")
        except Exception as exc:
            errors.append(f"{entry.get('title', entry['publicSource'])}: {exc}")

    if errors:
        log("\nERROR: Some documents could not be processed. JSON files and public originals were left unchanged.")
        for error in errors:
            log(f"  - {error}")
        log("Fix the missing/corrupt sources and run the script again.")
        return 1

    # Rewrite all JSON records to reference only generated public page images.
    # The hero's clean Resume button is hard-coded to the preserved path in
    # index.html, so the documents.json Resume record can remain preview-only.
    for entry in manifest["documents"]:
        data_file = ROOT / entry["dataFile"]
        if str(data_file) not in updates:
            updates[str(data_file)] = json.loads(data_file.read_text(encoding="utf-8"))
        record = get_at_path(updates[str(data_file)], entry["recordPath"])
        record["previewPages"] = entry["previewPages"]
        record.pop(entry["sourceField"], None)

    for path_text, data in updates.items():
        Path(path_text).write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    # Remove only ordinary public originals, and only after every source has
    # been processed successfully. The exact Resume path is exempt.
    if not args.keep_public_originals:
        for public_source in public_sources_to_remove:
            try:
                public_source.unlink(missing_ok=True)
            except OSError as exc:
                log(f"WARNING: Could not remove public original {public_source}: {exc}")

        if PUBLIC_DOCS_ROOT.exists():
            for leftover in PUBLIC_DOCS_ROOT.rglob("*"):
                if not leftover.is_file() or PREVIEW_ROOT in leftover.parents:
                    continue
                if leftover.suffix.lower() not in SUPPORTED_EXTENSIONS:
                    continue
                relative = leftover.relative_to(ROOT).as_posix()
                if is_preserved_public_source(relative):
                    log(f"Kept intentionally public clean Resume: {relative}")
                    continue
                relative_under_docs = leftover.relative_to(PUBLIC_DOCS_ROOT)
                private_target = PRIVATE_ROOT / relative_under_docs
                private_target.parent.mkdir(parents=True, exist_ok=True)
                if not private_target.exists():
                    shutil.copy2(leftover, private_target)
                leftover.unlink(missing_ok=True)
                log(f"Moved unreferenced public document to local-only storage: {relative_under_docs}")

    LOCAL_MANIFEST.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    preserved = sorted(PRESERVED_PUBLIC_SOURCES)
    log("\nSUCCESS")
    log(f"Documents processed: {processed_count}")
    log(f"Watermarked pages generated: {generated_count}")
    log(f"Public previews: {PREVIEW_ROOT.relative_to(ROOT)}")
    log(f"Local originals (git-ignored): {PRIVATE_ROOT.relative_to(ROOT)}")
    log("Clean public resume intentionally preserved:")
    for path in preserved:
        log(f"  {path}")
    if args.keep_public_originals:
        log("WARNING: --keep-public-originals was used. Other raw documents may remain publicly accessible.")
    else:
        log("All other referenced and unreferenced source documents under assets/documents were removed from the public tree after processing.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Watermark documents referenced by data/*.json while preserving the "
            "clean public hero resume at assets/documents/AashikArunBobadeResume.pdf."
        )
    )
    parser.add_argument("--dpi", type=int, default=144, help="PDF render DPI (default: 144).")
    parser.add_argument("--quality", type=int, default=86, help="WebP quality 1-100 (default: 86).")
    parser.add_argument("--dry-run", action="store_true", help="List references without changing files.")
    parser.add_argument(
        "--keep-public-originals",
        action="store_true",
        help="Keep all source files in assets/documents (not recommended; raw files remain public).",
    )
    args = parser.parse_args()

    if not 72 <= args.dpi <= 300:
        parser.error("--dpi must be between 72 and 300")
    if not 40 <= args.quality <= 100:
        parser.error("--quality must be between 40 and 100")

    try:
        return migrate(args)
    except Exception as exc:
        log(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
