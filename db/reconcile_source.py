"""Independent source-to-database reconciliation.

Unlike db/reconcile.py (which only checks internal consistency *within* the
database), this script re-reads every source workbook directly and compares
its own independent aggregates against the candidate database, for every
(snapshot, category) combination -- not just the one scenario db/verify.py
and db/verify_expanded.py already cover in depth.

It also reports the Visa Status reconciliation the user explicitly asked
for: that summing pending_inventory across *all* Visa Status values
reproduces the same per-(snapshot, category) totals that existed before the
Visa Status column was added (since the source has always reported two rows
per month, one per status, and the previous database already summed them
together without a column to distinguish them).
"""

from pathlib import Path

import duckdb
import openpyxl

import build as build_module

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "db" / "database.duckdb"
DATA_DIR = ROOT / "db" / "data"


def source_aggregates_for_workbook(filename):
    """Independently re-read one workbook and return, per category code,
    the same three aggregates the database stores: total pending (explicit
    year columns, numeric cells only, quarantined rows excluded), total
    Prior Years inventory, and suppressed ("D") cell count -- each split out
    by Visa Status, matching the database's grain exactly."""
    workbook = openpyxl.load_workbook(DATA_DIR / filename, data_only=True)
    sheet = workbook["China"]
    aggregates = {}

    for row_number in range(5, sheet.max_row + 1):
        country = sheet.cell(row_number, 1).value
        category_name = sheet.cell(row_number, 2).value
        visa_status_raw = sheet.cell(row_number, 3).value
        month_name = sheet.cell(row_number, 4).value

        if category_name not in build_module.CATEGORIES:
            continue
        if country != "China":
            continue  # matches build.py's quarantine of the blank-Country row
        visa_status = build_module.normalize_visa_status(visa_status_raw)
        if visa_status is None or month_name not in build_module.MONTHS:
            continue

        category_code, _ = build_module.CATEGORIES[category_name]
        key = (category_code, visa_status)
        bucket = aggregates.setdefault(key, {"pending": 0, "prior_years": 0, "suppressed": 0})

        for column in range(5, sheet.max_column + 1):
            header = str(sheet.cell(4, column).value).strip()
            is_prior_years_column = header == "Priority Date Year - Prior Years"
            value = sheet.cell(row_number, column).value

            if isinstance(value, (int, float)) and value >= 0:
                if is_prior_years_column:
                    bucket["prior_years"] += int(value)
                else:
                    bucket["pending"] += int(value)
            elif str(value).strip() == "D":
                bucket["suppressed"] += 1

    return aggregates


def database_aggregates_for_snapshot(con, snapshot_id):
    """Same three aggregates, read from the candidate database, split out by
    (category_code, visa_status) for one snapshot."""
    aggregates = {}
    rows = con.execute(
        """
        SELECT vc.category_code, pi.visa_status, SUM(pi.pending_count)
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        WHERE pi.snapshot_id = ? AND vc.country = 'China'
        GROUP BY vc.category_code, pi.visa_status
        """,
        (snapshot_id,),
    ).fetchall()
    for category_code, visa_status, pending in rows:
        aggregates.setdefault((category_code, visa_status), {"pending": 0, "prior_years": 0, "suppressed": 0})
        aggregates[(category_code, visa_status)]["pending"] = int(pending)

    rows = con.execute(
        """
        SELECT vc.category_code, py.visa_status, SUM(py.pending_count)
        FROM prior_years_inventory py
        JOIN visa_categories vc ON py.category_id = vc.category_id
        WHERE py.snapshot_id = ? AND vc.country = 'China'
        GROUP BY vc.category_code, py.visa_status
        """,
        (snapshot_id,),
    ).fetchall()
    for category_code, visa_status, prior_years in rows:
        aggregates.setdefault((category_code, visa_status), {"pending": 0, "prior_years": 0, "suppressed": 0})
        aggregates[(category_code, visa_status)]["prior_years"] = int(prior_years)

    rows = con.execute(
        """
        SELECT vc.category_code, s.visa_status, COUNT(*)
        FROM suppressed_inventory s
        JOIN visa_categories vc ON s.category_id = vc.category_id
        WHERE s.snapshot_id = ? AND vc.country = 'China'
        GROUP BY vc.category_code, s.visa_status
        """,
        (snapshot_id,),
    ).fetchall()
    for category_code, visa_status, suppressed in rows:
        aggregates.setdefault((category_code, visa_status), {"pending": 0, "prior_years": 0, "suppressed": 0})
        aggregates[(category_code, visa_status)]["suppressed"] = int(suppressed)

    return aggregates


def main():
    con = duckdb.connect(str(DATABASE), read_only=True)
    try:
        snapshot_ids = {
            row[0]: row[1]
            for row in con.execute("SELECT report_name, snapshot_id FROM inventory_snapshots").fetchall()
        }

        mismatches = []
        legacy_total_mismatches = []

        for filename in build_module.SNAPSHOTS:
            snapshot_id = snapshot_ids[filename]
            source_aggregates = source_aggregates_for_workbook(filename)
            db_aggregates = database_aggregates_for_snapshot(con, snapshot_id)

            all_keys = set(source_aggregates) | set(db_aggregates)
            for key in sorted(all_keys):
                source_bucket = source_aggregates.get(key, {"pending": 0, "prior_years": 0, "suppressed": 0})
                db_bucket = db_aggregates.get(key, {"pending": 0, "prior_years": 0, "suppressed": 0})
                if source_bucket != db_bucket:
                    mismatches.append((filename, key, source_bucket, db_bucket))

            # Visa Status reconciliation: summing pending_count across both
            # statuses for a category must reproduce the same per-category
            # total the pre-Visa-Status database would have stored (the
            # source has always had two rows per month; only the column
            # distinguishing them is new).
            categories_seen = {key[0] for key in all_keys}
            for category_code in sorted(categories_seen):
                source_total = sum(
                    bucket["pending"]
                    for key, bucket in source_aggregates.items()
                    if key[0] == category_code
                )
                db_total = sum(
                    bucket["pending"]
                    for key, bucket in db_aggregates.items()
                    if key[0] == category_code
                )
                if source_total != db_total:
                    legacy_total_mismatches.append((filename, category_code, source_total, db_total))
                print(
                    f"{filename} {category_code}: pending total across all Visa Status values = "
                    f"{db_total} (source: {source_total})"
                )
    finally:
        con.close()

    print()
    print(f"Per (snapshot, category, visa_status) mismatches: {len(mismatches)}")
    for filename, key, source_bucket, db_bucket in mismatches:
        print(f"  {filename} {key}: source={source_bucket} db={db_bucket}")

    print(f"Visa-status-aggregated-total mismatches (vs pre-Visa-Status grain): {len(legacy_total_mismatches)}")
    for filename, category_code, source_total, db_total in legacy_total_mismatches:
        print(f"  {filename} {category_code}: source={source_total} db={db_total}")

    if mismatches or legacy_total_mismatches:
        print("\nSource-to-database reconciliation FAILED.")
        raise SystemExit(1)

    print(
        f"\nSource-to-database reconciliation passed for all {len(build_module.SNAPSHOTS)} "
        "snapshots and both categories."
    )


if __name__ == "__main__":
    main()
