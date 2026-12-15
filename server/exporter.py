import csv
import json
from pathlib import Path


def export_rows(rows, path: Path, fmt: str) -> None:
    if not isinstance(rows, list):
        rows = [rows]
    rows = [r if isinstance(r, dict) else {"value": r} for r in rows]
    keys = list({k: None for r in rows for k in r})   # order thikh rekhe unique

    if fmt == "json":
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    elif fmt == "csv":
        # utf-8-sig: Excel-e Bangla/Unicode thik dekhabe
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            w.writerows(rows)
    elif fmt == "xlsx":
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.append(keys)
        for r in rows:
            ws.append([r.get(k) for k in keys])
        wb.save(path)
    else:
        raise ValueError(f"Unsupported export format: {fmt}")
