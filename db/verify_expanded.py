"""Independently verify both the legacy and expanded Earlier-PD methodologies
for the November 2026 mainland China EB-2, priority-date-earlier-than-
July-2024 scenario, directly from the raw source workbook *and* from the
candidate database, so neither number is ever hardcoded or trusted from a
single source.

Legacy methodology (monthly_known_inventory_v1): only the explicit
year-column pending counts (db/verify.py already covers this independently;
this script re-derives the same number as a cross-check).

Expanded methodology (known_inventory_including_prior_years_v2): legacy
total plus the known Prior Years inventory, included only because July 2024
is on/after this snapshot's prior_years_cutoff_date (2017-01-01) -- every
Prior Years row is provably from before that date regardless of its month
label, so the whole bucket is includable without inventing a specific date
for any individual application.
"""

from datetime import date
from pathlib import Path

import duckdb
import openpyxl

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "db" / "database.duckdb"
SOURCE = ROOT / "db" / "data" / "eb_inventory_november_2026_v1.xlsx"

MONTHS = {
    "January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6,
    "July": 7, "August": 8, "September": 9, "October": 10, "November": 11, "December": 12,
}

SELECTED_PRIORITY_DATE = date(2024, 7, 1)  # month-truncated, per db/verify.py


def direct_python_legacy_and_prior_years():
    """Read the raw November workbook directly (not via the database) and
    compute both the legacy earlier-than-July-2024 total and the Prior Years
    known inventory, for mainland China EB-2, summed across both Visa
    Status rows."""
    workbook = openpyxl.load_workbook(SOURCE, data_only=True)
    sheet = workbook["China"]
    legacy_total = 0
    prior_years_total = 0
    prior_years_suppressed_cells = 0

    for row_number in range(5, sheet.max_row + 1):
        country = sheet.cell(row_number, 1).value
        category_name = sheet.cell(row_number, 2).value
        month_name = sheet.cell(row_number, 4).value
        if country != "China" or category_name != "Employment-Based 2nd Preference Category (EB2)":
            continue
        if month_name not in MONTHS:
            continue

        for column in range(5, sheet.max_column + 1):
            header = str(sheet.cell(4, column).value).strip()
            value = sheet.cell(row_number, column).value
            is_prior_years_column = header == "Priority Date Year - Prior Years"

            if is_prior_years_column:
                if isinstance(value, (int, float)) and value >= 0:
                    prior_years_total += int(value)
                elif str(value).strip() == "D":
                    prior_years_suppressed_cells += 1
                continue

            if not header.startswith("Priority Date Year - "):
                continue
            year = int(header.rsplit(" ", 1)[1])
            priority_date = date(year, MONTHS[month_name], 1)
            if priority_date < SELECTED_PRIORITY_DATE and isinstance(value, (int, float)) and value >= 0:
                legacy_total += int(value)

    return legacy_total, prior_years_total, prior_years_suppressed_cells


def database_legacy_and_prior_years():
    """Compute the same two numbers from the candidate database instead of
    the raw workbook, as the second independent source for both numbers."""
    con = duckdb.connect(str(DATABASE), read_only=True)
    try:
        snapshot_id, cutoff_date = con.execute(
            "SELECT snapshot_id, prior_years_cutoff_date FROM inventory_snapshots "
            "WHERE report_name LIKE 'eb_inventory_november%'"
        ).fetchone()

        legacy_total = con.execute(
            """
            SELECT SUM(pi.pending_count)
            FROM pending_inventory pi
            JOIN visa_categories vc ON pi.category_id = vc.category_id
            WHERE vc.country = 'China' AND vc.category_code = 'EB2'
              AND pi.snapshot_id = ?
              AND pi.priority_date < ?
            """,
            (snapshot_id, SELECTED_PRIORITY_DATE),
        ).fetchone()[0]
        legacy_total = int(legacy_total or 0)

        prior_years_total = con.execute(
            """
            SELECT SUM(py.pending_count)
            FROM prior_years_inventory py
            JOIN visa_categories vc ON py.category_id = vc.category_id
            WHERE vc.country = 'China' AND vc.category_code = 'EB2'
              AND py.snapshot_id = ?
            """,
            (snapshot_id,),
        ).fetchone()[0]

        prior_years_suppressed_cells = con.execute(
            """
            SELECT COUNT(*)
            FROM suppressed_inventory s
            JOIN visa_categories vc ON s.category_id = vc.category_id
            WHERE vc.country = 'China' AND vc.category_code = 'EB2'
              AND s.snapshot_id = ? AND s.column_kind = 'prior_years'
            """,
            (snapshot_id,),
        ).fetchone()[0]
    finally:
        con.close()

    cutoff_applies = SELECTED_PRIORITY_DATE >= cutoff_date
    return legacy_total, int(prior_years_total or 0), prior_years_suppressed_cells, cutoff_date, cutoff_applies


def main():
    (
        source_legacy,
        source_prior_years,
        source_prior_years_suppressed,
    ) = direct_python_legacy_and_prior_years()

    (
        db_legacy,
        db_prior_years,
        db_prior_years_suppressed,
        cutoff_date,
        cutoff_applies,
    ) = database_legacy_and_prior_years()

    print(f"Scenario: mainland China EB-2, November 2026 snapshot, priority dates earlier than {SELECTED_PRIORITY_DATE.isoformat()}")
    print(f"Prior Years cutoff date for this snapshot: {cutoff_date} (selected date is on/after cutoff: {cutoff_applies})")
    print()
    print("-- Legacy methodology (monthly_known_inventory_v1) --")
    print(f"  Direct from raw workbook: {source_legacy}")
    print(f"  From candidate database: {db_legacy}")
    print(f"  Match: {source_legacy == db_legacy}")
    print()
    print("-- Prior Years known inventory, China EB-2, Nov 2026 snapshot --")
    print(f"  Direct from raw workbook: {source_prior_years} (suppressed cells: {source_prior_years_suppressed})")
    print(f"  From candidate database: {db_prior_years} (suppressed cells: {db_prior_years_suppressed})")
    print(f"  Match: {source_prior_years == db_prior_years}")
    print()

    if cutoff_applies:
        source_expanded = source_legacy + source_prior_years
        db_expanded = db_legacy + db_prior_years
        print("-- Expanded methodology (known_inventory_including_prior_years_v2) --")
        print(f"  Direct from raw workbook: {source_legacy} + {source_prior_years} = {source_expanded}")
        print(f"  From candidate database: {db_legacy} + {db_prior_years} = {db_expanded}")
        print(f"  Match: {source_expanded == db_expanded}")
        print()
        print(f"Previously documented legacy result: 7,493")
        print(f"Newly investigated Prior Years inventory: 158")
        print(f"User's expected expanded result: 7,651")
        print(f"Independently verified expanded result: {source_expanded}")
        if source_expanded != 7651:
            print("NOTE: independently verified result differs from the expected regression value -- see explanation below.")
    else:
        print("Selected priority-date month precedes this snapshot's Prior Years cutoff date.")
        print("The expanded Earlier-PD metric is UNAVAILABLE for this scenario: the historical")
        print("Prior Years aggregate cannot be allocated to specific months before the cutoff")
        print("without inventing data, so it cannot be safely included or excluded for dates in")
        print("that range.")

    if source_legacy != db_legacy or source_prior_years != db_prior_years:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
