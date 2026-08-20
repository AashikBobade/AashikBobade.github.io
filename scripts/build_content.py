from __future__ import annotations
import csv, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
csv_path = ROOT / "content" / "certifications.csv"
out_path = ROOT / "data" / "certifications.generated.json"

if csv_path.exists():
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    out_path.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(rows)} rows to {out_path}")
else:
    print("No content/certifications.csv found; nothing to build.")
