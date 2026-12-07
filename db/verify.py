from datetime import date
from pathlib import Path

import duckdb
import openpyxl


ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "db" / "database.duckdb"
SOURCE = ROOT / "db" / "data" / "eb_inventory_november_2026_v1.xlsx"

MONTHS = {
    "January": 1,
    "February": 2,
    "March": 3,
    "April": 4,
    "May": 5,
    "June": 6,
    "July": 7,
    "August": 8,
    "September": 9,
    "October": 10,
    "November": 11,
    "December": 12,
}


def direct_python_earlier_inventory():
    workbook = openpyxl.load_workbook(SOURCE, data_only=True)
    sheet = workbook["China"]
    total = 0
    total_source_rows = 0
    skipped_or_converted = 0

    for row_number in range(5, sheet.max_row + 1):
        total_source_rows += 1
        category_name = sheet.cell(row_number, 2).value
        month_name = sheet.cell(row_number, 4).value
        if category_name != "Employment-Based 2nd Preference Category (EB2)":
            skipped_or_converted += 1
            continue
        if month_name not in MONTHS:
            skipped_or_converted += 1
            continue

        for column in range(5, sheet.max_column + 1):
            header = str(sheet.cell(4, column).value).strip()
            value = sheet.cell(row_number, column).value
            if not header.startswith("Priority Date Year - ") or header.endswith("Prior Years"):
                skipped_or_converted += 1
                continue
            try:
                year = int(header.rsplit(" ", 1)[1])
            except ValueError:
                skipped_or_converted += 1
                continue

            priority_date = date(year, MONTHS[month_name], 1)
            if priority_date < date(2024, 7, 1):
                if isinstance(value, (int, float)) and value >= 0:
                    total += int(value)
                else:
                    skipped_or_converted += 1

    return total, total_source_rows, skipped_or_converted


def main():
    con = duckdb.connect(str(DATABASE), read_only=True)

    rows_before_join = con.execute(
        """
        SELECT COUNT(*)
        FROM pending_inventory pi
        WHERE pi.snapshot_id = 1
          AND pi.category_id = (
              SELECT category_id
              FROM visa_categories
              WHERE country = 'China' AND category_code = 'EB2'
          )
        """
    ).fetchone()[0]

    sql_result = con.execute(
        """
        SELECT SUM(pi.pending_count)
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        JOIN inventory_snapshots ins ON pi.snapshot_id = ins.snapshot_id
        WHERE vc.country = 'China'
          AND vc.category_code = 'EB2'
          AND ins.snapshot_id = 1
          AND pi.priority_date < DATE '2024-07-01'
        """
    ).fetchone()[0]

    rows_after_join = con.execute(
        """
        SELECT COUNT(*)
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        JOIN inventory_snapshots ins ON pi.snapshot_id = ins.snapshot_id
        WHERE vc.country = 'China'
          AND vc.category_code = 'EB2'
          AND ins.snapshot_id = 1
        """
    ).fetchone()[0]
    con.close()

    python_result, source_rows, skipped_or_converted = direct_python_earlier_inventory()
    matches = int(sql_result or 0) == python_result

    print(f"Source China sheet rows examined: {source_rows}")
    print(f"Source rows or values skipped in direct Python calculation: {skipped_or_converted}")
    print(f"Rows before JOIN: {rows_before_join}")
    print(f"Rows after JOIN: {rows_after_join}")
    print(f"SQL earlier-than-July-2024 EB-2 inventory: {int(sql_result or 0)}")
    print(f"Direct Python earlier-than-July-2024 EB-2 inventory: {python_result}")
    print(f"Results match: {matches}")

    if not matches:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
