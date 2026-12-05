#!/usr/bin/env python3
"""Incrementally create and refresh watermarked portfolio document previews.

The local manifest is the persistent registry. It remembers each document's
source path even after the public JSON has been rewritten from `file` to
`previewPages` and the original has been moved to `private-documents/`.

Each run checks the SHA-256 fingerprint of the available source and validates
the generated WebP pages. Only new, changed, or damaged/missing previews are
rendered. A replacement file at the same path is therefore detected.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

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
MANIFEST_VERSION = 3

# This exact original remains publicly downloadable as the clean hero resume.
# It still receives a separate watermarked preview in the document viewer.
PRESERVED_PUBLIC_SOURCES = {"assets/documents/AashikArunBobadeResume.pdf"}

IDENTITY_FIELDS = (
    "title", "name", "period", "role", "organization", "provider",
    "degree", "date", "year", "category", "certificateId", "verificationId",
)
PARENT_IDENTITY_FIELDS = ("role", "organization", "period", "name", "title", "provider", "degree")


def log(message: str = "") -> None:
    print(message, flush=True)


def normalize_repo_path(value: str) -> str:
    return Path(value.replace("\\", "/")).as_posix()


def is_preserved_public_source(value: str) -> bool:
    return normalize_repo_path(value) in PRESERVED_PUBLIC_SOURCES


def slugify(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-") or "document"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_relative_path(value: str) -> Path:
    """Resolve a repository-relative manifest path without allowing traversal."""
    candidate = Path(value)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError(f"Unsafe repository-relative path in manifest: {value}")
    return ROOT / candidate


def manifest_key(entry: dict[str, Any]) -> tuple[str, str, str]:
    """Identity remains stable when entries in JSON arrays are reordered."""
    return (
        str(entry.get("dataFile", "")),
        str(entry.get("sourceField", "file")),
        normalize_repo_path(str(entry.get("publicSource", ""))),
    )


def default_preview_directory(data_file: str, source_field: str, public_source: str, title: str) -> str:
    identity = f"{data_file}|{source_field}|{normalize_repo_path(public_source)}"
    digest = hashlib.sha1(identity.encode("utf-8")).hexdigest()[:8]
    return (Path("assets/documents/previews") / f"{slugify(title)}-{digest}").as_posix()


def stable_record_match(record: dict[str, Any]) -> dict[str, Any]:
    return {
        key: record[key]
        for key in IDENTITY_FIELDS
        if isinstance(record.get(key), (str, int, float))
    }


def stable_parent_match(ancestors: list[dict[str, Any]]) -> dict[str, Any]:
    """Use the nearest meaningful parent (e.g. an experience role)."""
    for ancestor in reversed(ancestors):
        match = {
            key: ancestor[key]
            for key in PARENT_IDENTITY_FIELDS
            if isinstance(ancestor.get(key), (str, int, float))
        }
        if match:
            return match
    return {}


def walk_records(
    node: Any,
    locator: list[Any] | None = None,
    ancestors: list[dict[str, Any]] | None = None,
) -> Iterator[dict[str, Any]]:
    locator = locator or []
    ancestors = ancestors or []
    if isinstance(node, dict):
        for field in ("file", "certificate"):
            value = node.get(field)
            if isinstance(value, str) and value.startswith(SOURCE_PREFIX):
                normalized = normalize_repo_path(value)
                if Path(normalized).suffix.lower() in SUPPORTED_EXTENSIONS:
                    title = node.get("title") or node.get("name") or node.get("role") or Path(value).stem
                    yield {
                        "recordPath": locator,
                        "sourceField": field,
                        "publicSource": normalized,
                        "title": str(title),
                        "recordMatch": stable_record_match(node),
                        "parentMatch": stable_parent_match(ancestors),
                    }
        next_ancestors = ancestors + [node]
        for key, value in node.items():
            yield from walk_records(value, locator + [key], next_ancestors)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk_records(value, locator + [index], ancestors)


def load_data_files() -> dict[str, Any]:
    data: dict[str, Any] = {}
    if not DATA_DIR.exists():
        return data
    for data_file in sorted(DATA_DIR.glob("*.json")):
        relative = data_file.relative_to(ROOT).as_posix()
        try:
            data[relative] = json.loads(data_file.read_text(encoding="utf-8"))
        except Exception as exc:
            raise RuntimeError(f"Invalid JSON in {relative}: {exc}") from exc
    return data


def discover_preserved_resume_entries(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Keep the hero resume registered after its raw file field is removed."""
    public_source = "assets/documents/AashikArunBobadeResume.pdf"
    found: list[dict[str, Any]] = []

    def visit(node: Any, data_file: str, path: list[Any], ancestors: list[dict[str, Any]]) -> None:
        if isinstance(node, dict):
            title = str(node.get("title", "")).strip().lower()
            file_value = node.get("file")
            pages = node.get("previewPages")
            is_resume = title == "resume" and (
                file_value == public_source or (isinstance(pages, list) and bool(pages))
            )
            if is_resume:
                found.append({
                    "dataFile": data_file,
                    "recordPath": path,
                    "sourceField": "file",
                    "publicSource": public_source,
                    "privateSource": "private-documents/AashikArunBobadeResume.pdf",
                    "title": str(node.get("title") or "Resume"),
                    "recordMatch": stable_record_match(node),
                    "parentMatch": stable_parent_match(ancestors),
                    "previewDirectory": default_preview_directory(
                        data_file, "file", public_source, str(node.get("title") or "Resume")
                    ),
                    "previewPages": pages if isinstance(pages, list) and pages else [],
                })
            next_ancestors = ancestors + [node]
            for key, value in node.items():
                visit(value, data_file, path + [key], next_ancestors)
        elif isinstance(node, list):
            for index, value in enumerate(node):
                visit(value, data_file, path + [index], ancestors)

    for data_file, content in data.items():
        visit(content, data_file, [], [])
    return found


def discover_references(data: dict[str, Any]) -> list[dict[str, Any]]:
    discovered: list[dict[str, Any]] = []
    for data_file, content in data.items():
        for record in walk_records(content):
            public_source = record["publicSource"]
            relative = public_source[len(SOURCE_PREFIX):]
            item = {
                "dataFile": data_file,
                **record,
                "privateSource": (Path("private-documents") / relative).as_posix(),
                "previewDirectory": default_preview_directory(
                    data_file, record["sourceField"], public_source, record["title"]
                ),
            }
            discovered.append(item)
    discovered.extend(discover_preserved_resume_entries(data))

    unique: dict[tuple[str, str, str], dict[str, Any]] = {}
    for item in discovered:
        unique[manifest_key(item)] = item
    return list(unique.values())


def load_or_update_manifest(
    discovered: list[dict[str, Any]],
    existing: dict[str, Any] | None,
) -> tuple[dict[str, Any], int, int]:
    manifest = existing or {"version": MANIFEST_VERSION, "documents": []}
    documents = manifest.setdefault("documents", [])
    known: dict[tuple[str, str, str], dict[str, Any]] = {}
    for entry in documents:
        if not isinstance(entry, dict) or not entry.get("publicSource"):
            continue
        public_source = normalize_repo_path(str(entry["publicSource"]))
        entry["publicSource"] = public_source
        if not entry.get("privateSource") and public_source.startswith(SOURCE_PREFIX):
            relative = public_source[len(SOURCE_PREFIX):]
            entry["privateSource"] = (Path("private-documents") / relative).as_posix()
        if not entry.get("previewDirectory"):
            pages = entry.get("previewPages") or []
            if pages:
                entry["previewDirectory"] = Path(str(pages[0])).parent.as_posix()
        entry.setdefault("sourceSha256", None)
        known[manifest_key(entry)] = entry

    added = 0
    relocated = 0
    for item in discovered:
        key = manifest_key(item)
        existing_entry = known.get(key)
        if existing_entry is None:
            new_entry = dict(item)
            new_entry.setdefault("sourceSha256", None)
            documents.append(new_entry)
            known[key] = new_entry
            added += 1
            continue

        if existing_entry.get("recordPath") != item.get("recordPath"):
            existing_entry["recordPath"] = item.get("recordPath", [])
            relocated += 1
        for field in ("title", "recordMatch", "parentMatch"):
            if item.get(field):
                existing_entry[field] = item[field]
        if not existing_entry.get("privateSource"):
            existing_entry["privateSource"] = item["privateSource"]
        if not existing_entry.get("previewDirectory"):
            pages = item.get("previewPages") or existing_entry.get("previewPages") or []
            if pages:
                existing_entry["previewDirectory"] = Path(pages[0]).parent.as_posix()
            else:
                existing_entry["previewDirectory"] = item.get("previewDirectory") or default_preview_directory(
                    str(item.get("dataFile", "data/documents.json")),
                    str(item.get("sourceField", "file")),
                    str(item.get("publicSource", "assets/documents/document")),
                    str(item.get("title", "document")),
                )
        if item.get("previewPages") and not existing_entry.get("previewPages"):
            existing_entry["previewPages"] = item["previewPages"]
        existing_entry.setdefault("sourceSha256", None)

    manifest["version"] = MANIFEST_VERSION
    return manifest, added, relocated


def get_at_path(root: Any, locator: list[Any]) -> Any:
    current = root
    for part in locator:
        current = current[part]
    return current


def iter_dict_nodes(
    node: Any,
    path: list[Any] | None = None,
    ancestors: list[dict[str, Any]] | None = None,
) -> Iterator[tuple[dict[str, Any], list[Any], list[dict[str, Any]]]]:
    path = path or []
    ancestors = ancestors or []
    if isinstance(node, dict):
        yield node, path, ancestors
        next_ancestors = ancestors + [node]
        for key, value in node.items():
            yield from iter_dict_nodes(value, path + [key], next_ancestors)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from iter_dict_nodes(value, path + [index], ancestors)


def parent_matches(ancestors: list[dict[str, Any]], parent_match: dict[str, Any]) -> bool:
    if not parent_match:
        return True
    return any(all(parent.get(key) == value for key, value in parent_match.items()) for parent in ancestors)


def resolve_record_path(root: Any, entry: dict[str, Any]) -> tuple[list[Any] | None, str | None]:
    """Resolve a record even after experience/education arrays have been reordered."""
    title = str(entry.get("title", "")).strip()
    record_match = entry.get("recordMatch") if isinstance(entry.get("recordMatch"), dict) else {}
    parent_match = entry.get("parentMatch") if isinstance(entry.get("parentMatch"), dict) else {}

    # First trust the saved path only when its current contents still identify
    # the intended document. This avoids accidentally updating a different item
    # after an array insertion.
    try:
        candidate = get_at_path(root, entry.get("recordPath", []))
        if isinstance(candidate, dict):
            candidate_title = str(candidate.get("title", "")).strip()
            record_ok = all(candidate.get(key) == value for key, value in record_match.items())
            title_ok = not title or candidate_title == title
            if title_ok and record_ok and parent_matches(_ancestors_for_path(root, entry.get("recordPath", [])), parent_match):
                return list(entry.get("recordPath", [])), None
    except (KeyError, IndexError, TypeError):
        pass

    candidates: list[tuple[dict[str, Any], list[Any], list[dict[str, Any]]]] = []
    for node, path, ancestors in iter_dict_nodes(root):
        if title and str(node.get("title", "")).strip() != title:
            continue
        if record_match and not all(node.get(key) == value for key, value in record_match.items()):
            continue
        if not parent_matches(ancestors, parent_match):
            continue
        candidates.append((node, path, ancestors))

    if len(candidates) == 1:
        return candidates[0][1], None

    # Legacy manifest entries may contain a weak recordMatch or an obsolete
    # parent match. Retry by title plus the strongest current parent identity.
    if len(candidates) > 1 and parent_match:
        narrowed = [item for item in candidates if parent_matches(item[2], parent_match)]
        if len(narrowed) == 1:
            return narrowed[0][1], None
    if len(candidates) > 1:
        return None, f"Ambiguous document record for '{title}' in {entry.get('dataFile')}; add a distinguishing period or parent context to its JSON record."

    if not candidates and title:
        title_matches = [
            (node, path, ancestors)
            for node, path, ancestors in iter_dict_nodes(root)
            if str(node.get("title", "")).strip() == title
        ]
        if len(title_matches) == 1:
            return title_matches[0][1], None
        if len(title_matches) > 1 and parent_match:
            narrowed = [item for item in title_matches if parent_matches(item[2], parent_match)]
            if len(narrowed) == 1:
                return narrowed[0][1], None
        if len(title_matches) > 1:
            return None, f"Ambiguous document title '{title}' in {entry.get('dataFile')}; add a distinguishing period or parent context to its JSON record."

    # Final legacy fallback: a still-valid path whose title matches (even if
    # old optional identity fields changed over time).
    try:
        candidate = get_at_path(root, entry.get("recordPath", []))
        if isinstance(candidate, dict) and (not title or str(candidate.get("title", "")).strip() == title):
            return list(entry.get("recordPath", [])), None
    except (KeyError, IndexError, TypeError):
        pass
    return None, None


def _ancestors_for_path(root: Any, locator: list[Any]) -> list[dict[str, Any]]:
    ancestors: list[dict[str, Any]] = []
    current = root
    for part in locator:
        if isinstance(current, dict):
            if isinstance(current, dict):
                ancestors.append(current)
            current = current[part]
        elif isinstance(current, list):
            current = current[part]
        else:
            break
    return ancestors


def get_preview_directory(entry: dict[str, Any]) -> str:
    directory = entry.get("previewDirectory")
    if directory:
        return normalize_repo_path(str(directory))
    pages = entry.get("previewPages")
    if isinstance(pages, list) and pages:
        return Path(pages[0]).parent.as_posix()
    directory = default_preview_directory(
        str(entry.get("dataFile", "data/documents.json")),
        str(entry.get("sourceField", "file")),
        str(entry.get("publicSource", "document")),
        str(entry.get("title", "document")),
    )
    entry["previewDirectory"] = directory
    return directory


def validate_preview_pages(entry: dict[str, Any]) -> list[str]:
    """Return all valid sequential preview pages, or [] when anything is missing."""
    preview_directory = safe_relative_path(get_preview_directory(entry))
    if not preview_directory.is_dir():
        return []

    stored = entry.get("previewPages")
    if isinstance(stored, list) and stored:
        candidate_paths = [safe_relative_path(str(path)) for path in stored]
    else:
        candidate_paths = sorted(preview_directory.glob("page-*.webp"))

    if not candidate_paths:
        return []

    pages: list[str] = []
    for index, page in enumerate(candidate_paths, start=1):
        if page.parent != preview_directory or page.name != f"page-{index:03d}.webp" or not page.is_file():
            return []
        try:
            if page.stat().st_size <= 0:
                return []
            with Image.open(page) as image_file:
                image_file.verify()
        except Exception:
            return []
        pages.append((Path(get_preview_directory(entry)) / page.name).as_posix())
    return pages


def source_paths(entry: dict[str, Any]) -> tuple[Path, Path]:
    return safe_relative_path(str(entry["privateSource"])), safe_relative_path(str(entry["publicSource"]))


def choose_source(entry: dict[str, Any]) -> tuple[Path | None, str | None, str | None]:
    """Choose the newest/intentional source and return path, digest, reason.

    A changed file re-added at the original public path takes precedence over
    an older private original. For the clean resume, the public copy always has
    precedence because that is the user's explicitly maintained source.
    """
    private_path, public_path = source_paths(entry)
    private_exists = private_path.is_file()
    public_exists = public_path.is_file()
    if not private_exists and not public_exists:
        return None, None, None

    saved_digest = entry.get("sourceSha256")
    if public_exists and is_preserved_public_source(str(entry.get("publicSource", ""))):
        selected = public_path
    elif public_exists and private_exists:
        public_digest = sha256_file(public_path)
        private_digest = sha256_file(private_path)
        if public_digest == private_digest:
            selected = private_path
        elif saved_digest and public_digest == saved_digest and private_digest != saved_digest:
            selected = private_path
        elif saved_digest and private_digest == saved_digest and public_digest != saved_digest:
            selected = public_path
        elif saved_digest and public_digest != saved_digest and private_digest != saved_digest:
            # If both copies were independently edited, prefer the newly
            # reintroduced public asset; it is the normal replacement workflow.
            selected = public_path
        else:
            # Legacy manifest has no fingerprint: a differing public file is
            # treated as a replacement and compared with its private backup.
            selected = public_path
    else:
        selected = public_path if public_exists else private_path

    digest = sha256_file(selected)
    return selected, digest, "source changed" if saved_digest and digest != saved_digest else None


def preview_is_complete(entry: dict[str, Any]) -> tuple[bool, list[str]]:
    pages = validate_preview_pages(entry)
    return bool(pages), pages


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
    base.close()
    stamped_page.close()
    overlay.close()
    text_layer.close()
    rotated.close()
    return output


def render_source(source: Path, output_dir: Path, dpi: int, quality: int) -> list[str]:
    """Render pages to a temporary folder, then atomically swap the preview set."""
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
    backup_dir = output_dir.with_name(output_dir.name + ".previous")
    for stale in (temp_dir, backup_dir):
        if stale.exists():
            shutil.rmtree(stale)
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
            stamped.close()
            generated.append(filename)

        if output_dir.exists():
            output_dir.rename(backup_dir)
        try:
            temp_dir.rename(output_dir)
        except Exception:
            if backup_dir.exists() and not output_dir.exists():
                backup_dir.rename(output_dir)
            raise
        if backup_dir.exists():
            shutil.rmtree(backup_dir)
    except Exception:
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
        if backup_dir.exists() and not output_dir.exists():
            backup_dir.rename(output_dir)
        raise
    finally:
        for page_image in pages:
            try:
                page_image.close()
            except Exception:
                pass

    return generated


def write_json_atomic(path: Path, data: Any) -> None:
    temp_path = path.with_suffix(path.suffix + ".tmp")
    temp_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temp_path, path)


def write_manifest_atomic(manifest: dict[str, Any]) -> None:
    LOCAL_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(LOCAL_MANIFEST, manifest)


def copy_file_atomic(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_path = destination.with_name(destination.name + ".incoming")
    shutil.copy2(source, temp_path)
    os.replace(temp_path, destination)


def archive_successful_source(
    entry: dict[str, Any], selected_source: Path, keep_public_originals: bool = False
) -> bool:
    """Store the successful source privately; retain the clean resume publicly."""
    private_path, public_path = source_paths(entry)
    public_source = normalize_repo_path(str(entry.get("publicSource", "")))
    if is_preserved_public_source(public_source):
        # Keep a local backup in sync, but never remove the hero's public PDF.
        if selected_source == public_path:
            copy_file_atomic(public_path, private_path)
        return False

    if selected_source == public_path and public_path.is_file():
        copy_file_atomic(public_path, private_path)
    elif not private_path.is_file():
        # Defensive fallback: this should not happen because the selected source
        # was resolved before rendering, but keep the registry recoverable.
        copy_file_atomic(selected_source, private_path)

    # Consolidate the successful version in private storage. If both copies
    # differed, choose_source() already decided which one matched the saved
    # fingerprint or was the newly supplied public replacement.
    if keep_public_originals:
        copy_file_atomic(private_path, public_path)
        return False

    # Removing the now-stale public copy prevents it being mistaken for another
    # update on the very next run.
    if public_path.is_file():
        public_path.unlink()
        return True
    return False


def update_records_from_manifest(
    data: dict[str, Any], manifest: dict[str, Any]
) -> tuple[int, list[str]]:
    updated = 0
    warnings: list[str] = []
    for entry in manifest.get("documents", []):
        pages = entry.get("previewPages")
        if not isinstance(pages, list) or not pages:
            continue
        data_file = str(entry.get("dataFile", ""))
        if data_file not in data:
            continue
        path, resolution_warning = resolve_record_path(data[data_file], entry)
        if path is None:
            # A document may have been intentionally removed from the portfolio.
            # Only warn when a title is present but cannot be disambiguated.
            if resolution_warning:
                warnings.append(resolution_warning)
            continue
        entry["recordPath"] = path
        try:
            record = get_at_path(data[data_file], path)
        except (KeyError, IndexError, TypeError):
            continue
        if not isinstance(record, dict):
            continue
        source_field = str(entry.get("sourceField", "file"))
        if record.get("previewPages") != pages or source_field in record:
            record["previewPages"] = pages
            record.pop(source_field, None)
            updated += 1
    return updated, warnings


def load_manifest() -> dict[str, Any] | None:
    if not LOCAL_MANIFEST.exists():
        return None
    try:
        manifest = json.loads(LOCAL_MANIFEST.read_text(encoding="utf-8"))
    except Exception as exc:
        raise RuntimeError(f"Could not read local manifest {LOCAL_MANIFEST}: {exc}") from exc
    if not isinstance(manifest, dict) or not isinstance(manifest.get("documents", []), list):
        raise RuntimeError(f"Invalid local manifest format: {LOCAL_MANIFEST}")
    return manifest


def scan_public_assets() -> list[Path]:
    found: list[Path] = []
    if not PUBLIC_DOCS_ROOT.exists():
        return found
    for path in PUBLIC_DOCS_ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        if PREVIEW_ROOT in path.parents:
            continue
        found.append(path)
    return sorted(found)


def plan_entries(
    manifest: dict[str, Any], dpi: int, quality: int
) -> tuple[list[dict[str, Any]], int, list[dict[str, Any]]]:
    ready: list[dict[str, Any]] = []
    already_current = 0
    missing: list[dict[str, Any]] = []

    for entry in manifest.get("documents", []):
        try:
            source, digest, _source_reason = choose_source(entry)
        except (OSError, ValueError, KeyError) as exc:
            missing.append({**entry, "planningError": str(exc)})
            continue
        previews_valid, valid_pages = preview_is_complete(entry)
        if valid_pages:
            entry["previewPages"] = valid_pages
        if source is None or digest is None:
            if previews_valid:
                already_current += 1
            else:
                missing.append(entry)
            continue

        saved_digest = entry.get("sourceSha256")
        has_source_mismatch = bool(saved_digest and saved_digest != digest)
        has_changed_copies_without_baseline = False
        private_path, public_path = source_paths(entry)
        if not saved_digest and is_preserved_public_source(str(entry.get("publicSource", ""))) and public_path.is_file():
            # The clean resume intentionally remains public. On the one-time
            # migration from v2, refresh its preview once because no historical
            # SHA-256 exists to prove whether the public PDF was replaced before
            # this version was installed.
            has_changed_copies_without_baseline = True
        elif not saved_digest and public_path.is_file():
            if private_path.is_file():
                try:
                    has_changed_copies_without_baseline = sha256_file(private_path) != sha256_file(public_path)
                except OSError:
                    has_changed_copies_without_baseline = True
            else:
                # A public source reappearing without its local archived copy is
                # treated as a replacement, not silently adopted as unchanged.
                has_changed_copies_without_baseline = True

        if not previews_valid:
            reason = "preview pages missing or invalid"
        elif has_source_mismatch or has_changed_copies_without_baseline:
            reason = "source contents changed"
        elif (
            "renderDpi" in entry
            and "renderQuality" in entry
            and (
                int(entry.get("renderDpi") or 144) != dpi
                or int(entry.get("renderQuality") or 86) != quality
            )
        ):
            reason = "rendering settings changed"
        elif not saved_digest or "renderDpi" not in entry or "renderQuality" not in entry:
            # One-time adoption of old v2 manifests: trust an existing preview
            # when only one known original exists. If both copies differ, the
            # differing public source is handled above as a replacement.
            entry["sourceSha256"] = digest
            entry["sourceSize"] = source.stat().st_size
            entry["sourceMtimeNs"] = source.stat().st_mtime_ns
            # Legacy v2 manifests did not store render settings. Adopt the
            # settings requested on this migration run without rerendering all
            # 26 existing previews merely because their old settings are unknown.
            entry["renderDpi"] = dpi
            entry["renderQuality"] = quality
            already_current += 1
            continue
        else:
            already_current += 1
            continue

        ready.append({"entry": entry, "source": source, "digest": digest, "reason": reason})

    return ready, already_current, missing


def run(args: argparse.Namespace) -> int:
    data = load_data_files()
    discovered = discover_references(data)
    existing_manifest = load_manifest()
    manifest, added, relocated = load_or_update_manifest(discovered, existing_manifest)

    # Build a path registry from the manifest, including documents whose JSON
    # now contains only previewPages and no longer has a source-file reference.
    registry_sources = {normalize_repo_path(str(item.get("publicSource", ""))) for item in manifest.get("documents", [])}
    public_files = scan_public_assets()
    unreferenced = [
        path for path in public_files
        if path.relative_to(ROOT).as_posix() not in registry_sources
    ]

    ready, already_current, missing = plan_entries(manifest, args.dpi, args.quality)

    if args.dry_run:
        log("WATERMARKING DRY RUN")
        log(f"New/updated JSON source references discovered: {len(discovered)}")
        log(f"Documents tracked in local manifest: {len(manifest.get('documents', []))}")
        log(f"Documents requiring processing: {len(ready)}")
        for item in ready:
            log(f"  REFRESH  {item['entry'].get('title')} — {item['reason']}")
            log(f"           {item['entry'].get('publicSource')}")
        log(f"Already current (source and previews verified): {already_current}")
        log(f"Missing sources with no usable preview: {len(missing)}")
        for entry in missing:
            reason = entry.get("planningError")
            log(f"  SKIP     {entry.get('title')} — {reason or entry.get('publicSource')}")
        log(f"Unreferenced source files under assets/documents: {len(unreferenced)}")
        for path in unreferenced:
            log(f"  NOTE     {path.relative_to(ROOT).as_posix()} (add a matching JSON record)")
        log("No files, JSON records or manifest entries were changed.")
        return 0

    processed = 0
    generated_pages = 0
    errors: list[str] = []

    for item in ready:
        entry = item["entry"]
        source: Path = item["source"]
        expected_digest: str = item["digest"]
        preview_directory = get_preview_directory(entry)
        output_dir = safe_relative_path(preview_directory)
        try:
            page_files = render_source(source, output_dir, args.dpi, args.quality)
            pages = [(Path(preview_directory) / filename).as_posix() for filename in page_files]
            if not pages:
                raise RuntimeError("No preview pages were generated")
            actual_digest = sha256_file(source)
            if actual_digest != expected_digest:
                raise RuntimeError("Source changed during processing; run the script again")

            entry["previewPages"] = pages
            entry["sourceSha256"] = actual_digest
            entry["sourceSize"] = source.stat().st_size
            entry["sourceMtimeNs"] = source.stat().st_mtime_ns
            entry["renderDpi"] = args.dpi
            entry["renderQuality"] = args.quality
            entry["lastWatermarkedAt"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            archive_successful_source(entry, source, args.keep_public_originals)
            processed += 1
            generated_pages += len(pages)
            log(f"Processed: {entry.get('title')} — {item['reason']} ({len(pages)} page(s))")
        except Exception as exc:
            errors.append(f"{entry.get('title', entry.get('publicSource'))}: {exc}")
            log(f"Skipped: {entry.get('title')} — {exc}")

    # Legacy manifests may have previewPages but no source fingerprint. For
    # unchanged old previews we initialise the digest without re-rendering.
    # This also happens in --dry-run only in memory, never on disk.
    for entry in manifest.get("documents", []):
        if entry.get("sourceSha256"):
            continue
        source, digest, _ = choose_source(entry)
        if source and digest and validate_preview_pages(entry):
            entry["sourceSha256"] = digest
            entry["sourceSize"] = source.stat().st_size
            entry["sourceMtimeNs"] = source.stat().st_mtime_ns
            entry.setdefault("renderDpi", args.dpi)
            entry.setdefault("renderQuality", args.quality)

    updated_records, record_warnings = update_records_from_manifest(data, manifest)

    # Commit JSON only after rendering and manifest state are known.
    for data_file, content in data.items():
        file_path = ROOT / data_file
        try:
            original = json.loads(file_path.read_text(encoding="utf-8"))
        except Exception:
            original = None
        if content != original:
            write_json_atomic(file_path, content)

    write_manifest_atomic(manifest)

    log("\nSUCCESS")
    log(f"Documents newly processed/refreshed: {processed}")
    log(f"Watermarked pages generated: {generated_pages}")
    log(f"Previously current documents retained: {already_current}")
    log(f"JSON document records repaired/updated: {updated_records}")
    log(f"Missing sources with no usable preview: {len(missing)}")
    log(f"Unreferenced source files left untouched: {len(unreferenced)}")
    log(f"Public previews: {PREVIEW_ROOT.relative_to(ROOT)}")
    log(f"Local originals (git-ignored): {PRIVATE_ROOT.relative_to(ROOT)}")

    if record_warnings:
        log("\nRecord mapping warnings:")
        for warning in record_warnings:
            log(f"  - {warning}")
    else:
        log("Record mapping warnings: none")
    if errors:
        log("\nFiles that could not be processed (other documents continued):")
        for error in errors:
            log(f"  - {error}")
    if missing:
        log("\nMissing source files (existing valid previews, when present, were retained):")
        for entry in missing:
            log(f"  - {entry.get('publicSource')}")
    if unreferenced:
        log("\nUnreferenced source files were left untouched because no manifest/JSON record maps them to a portfolio entry.")
    if args.keep_public_originals:
        log("NOTE: --keep-public-originals was used. Successful originals remain in assets/documents.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create or refresh document previews only when sources change or previews are missing/invalid."
    )
    parser.add_argument("--dpi", type=int, default=144, help="PDF render DPI (default: 144).")
    parser.add_argument("--quality", type=int, default=86, help="WebP quality 1-100 (default: 86).")
    parser.add_argument("--dry-run", action="store_true", help="Show planned changes without writing JSON, manifest or preview files.")
    parser.add_argument(
        "--keep-public-originals",
        action="store_true",
        help="Keep non-resume originals under assets/documents as well as the local backup.",
    )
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
