#!/usr/bin/env python3
"""convert_credits.py — Convert credits_report.json to CSV and/or Excel."""

import json
import csv
import sys
import argparse
from pathlib import Path


FIELDNAMES = [
    "account_name",
    "account_id",
    "status",
    "credit_name",
    "amount_issued",
    "expiration_date",
    "amount_used",
    "amount_remaining",
]


def load_rows(json_path: Path) -> list[dict]:
    with open(json_path) as f:
        data = json.load(f)

    rows = []
    for account_key, info in data.items():
        # Parse "name (id)" format
        if "(" in account_key and account_key.endswith(")"):
            name, _, rest = account_key.rpartition(" (")
            account_id = rest.rstrip(")")
        else:
            name = account_key
            account_id = ""

        status = info.get("status", "")
        credits = info.get("credits", [])

        if credits:
            for credit in credits:
                rows.append({
                    "account_name": name,
                    "account_id": account_id,
                    "status": status,
                    "credit_name": credit.get("credit_name", ""),
                    "amount_issued": credit.get("amount_issued", ""),
                    "expiration_date": credit.get("expiration_date", ""),
                    "amount_used": credit.get("amount_used", ""),
                    "amount_remaining": credit.get("amount_remaining", ""),
                })
        else:
            rows.append({
                "account_name": name,
                "account_id": account_id,
                "status": status,
                "credit_name": "",
                "amount_issued": "",
                "expiration_date": "",
                "amount_used": "",
                "amount_remaining": "",
            })

    return rows


def write_csv(rows: list[dict], output_path: Path) -> None:
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)
    print(f"CSV written to: {output_path}")


def write_excel(rows: list[dict], output_path: Path) -> None:
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError:
        print("openpyxl not installed. Run: pip install openpyxl")
        sys.exit(1)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Credits"

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")

    ws.append(FIELDNAMES)
    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for row in rows:
        ws.append([row[field] for field in FIELDNAMES])

    # Auto-fit column widths
    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 60)

    wb.save(output_path)
    print(f"Excel written to: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Convert credits_report.json to CSV/Excel")
    parser.add_argument(
        "input", nargs="?", default="credits_report.json",
        help="Path to the JSON file (default: credits_report.json)"
    )
    parser.add_argument(
        "--format", choices=["csv", "excel", "both"], default="both",
        help="Output format (default: both)"
    )
    parser.add_argument(
        "--output", default=None,
        help="Output file path (without extension; defaults to input filename stem)"
    )
    args = parser.parse_args()

    json_path = Path(args.input)
    if not json_path.exists():
        print(f"Error: {json_path} not found.")
        sys.exit(1)

    stem = args.output or json_path.stem
    rows = load_rows(json_path)
    print(f"Loaded {len(rows)} rows from {len(rows)} credit records.")

    if args.format in ("csv", "both"):
        write_csv(rows, Path(stem + ".csv"))
    if args.format in ("excel", "both"):
        write_excel(rows, Path(stem + ".xlsx"))


if __name__ == "__main__":
    main()
