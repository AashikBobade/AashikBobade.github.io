from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_FILES = ["data/certifications.json", "data/documents.json", "data/projects.json"]

def is_local(path: str) -> bool:
    return not path.startswith(("http://", "https://", "mailto:", "#"))

def main() -> int:
    errors = 0
    for data_file in DATA_FILES:
        data = json.loads((ROOT / data_file).read_text(encoding="utf-8"))
        for item in (data if isinstance(data, list) else [data]):
            for key in ("certificate", "file", "image", "thumbnail"):
                value = item.get(key)
                if value and is_local(value) and not (ROOT / value).exists():
                    print(f"ERROR: {data_file} -> missing {key}: {value}")
                    errors += 1
    if errors:
        print(f"Found {errors} missing local asset(s).")
        return 1
    print("All checked local assets exist.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
