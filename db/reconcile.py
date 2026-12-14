"""Independent reconciliation checks for db/database.duckdb.

These checks do not re-derive numbers from the source spreadsheet (see
verify.py for that); instead they check internal consistency of the built
database: that the three-way earlier/same-month/later split used by app.py
always adds back up to the total, and that no impossible negative counts
exist anywhere.
"""

from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "db" / "database.duckdb"


def check_no_negative_counts(con):
    """pending_count, prior-years counts, and suppressed-cell counts must
    never be negative; a negative value would indicate corrupted ingestion."""
    checks = [
        ("pending_inventory.pending_count", "SELECT COUNT(*) FROM pending_inventory WHERE pending_count < 0"),
        ("prior_years_inventory.pending_count", "SELECT COUNT(*) FROM prior_years_inventory WHERE pending_count < 0"),
        ("suppressed_inventory.suppressed_cell_count", "SELECT COUNT(*) FROM suppressed_inventory WHERE suppressed_cell_count < 0"),
    ]
    failures = []
    for label, sql in checks:
        bad_rows = con.execute(sql).fetchone()[0]
        print(f"Negative-value rows in {label}: {bad_rows}")
        if bad_rows:
            failures.append(label)
    return failures


def check_three_way_split(con):
    """For every (category, snapshot) and every month that appears as a
    priority_date in that category/snapshot, earlier + same-month + later
    must equal the total. This is the same split app.py shows on the KPI
    cards, checked here against every real month in the data rather than
    only the one month a person happens to select."""
    combos = con.execute(
        """
        SELECT DISTINCT vc.country, vc.category_code, pi.snapshot_id
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        """
    ).fetchall()

    mismatches = []
    months_checked = 0
    for country, category_code, snapshot_id in combos:
        total = con.execute(
            """
            SELECT SUM(pi.pending_count)
            FROM pending_inventory pi
            JOIN visa_categories vc ON pi.category_id = vc.category_id
            WHERE vc.country = ? AND vc.category_code = ? AND pi.snapshot_id = ?
            """,
            [country, category_code, snapshot_id],
        ).fetchone()[0]
        total = int(total or 0)

        months = con.execute(
            """
            SELECT DISTINCT pi.priority_date
            FROM pending_inventory pi
            JOIN visa_categories vc ON pi.category_id = vc.category_id
            WHERE vc.country = ? AND vc.category_code = ? AND pi.snapshot_id = ?
            """,
            [country, category_code, snapshot_id],
        ).fetchall()

        for (month,) in months:
            months_checked += 1
            parts = con.execute(
                """
                SELECT
                    SUM(CASE WHEN pi.priority_date < ? THEN pi.pending_count ELSE 0 END),
                    SUM(CASE WHEN pi.priority_date = ? THEN pi.pending_count ELSE 0 END),
                    SUM(CASE WHEN pi.priority_date > ? THEN pi.pending_count ELSE 0 END)
                FROM pending_inventory pi
                JOIN visa_categories vc ON pi.category_id = vc.category_id
                WHERE vc.country = ? AND vc.category_code = ? AND pi.snapshot_id = ?
                """,
                [month, month, month, country, category_code, snapshot_id],
            ).fetchone()
            earlier, same, later = (int(p or 0) for p in parts)
            if earlier + same + later != total:
                mismatches.append((country, category_code, snapshot_id, month, earlier, same, later, total))

    print(f"Category/snapshot combinations checked: {len(combos)}")
    print(f"Distinct priority-date months checked as split points: {months_checked}")
    print(f"Mismatches (earlier + same + later != total): {len(mismatches)}")
    for row in mismatches[:10]:
        print("  mismatch:", row)
    return mismatches


def main():
    con = duckdb.connect(str(DATABASE), read_only=True)
    try:
        negative_failures = check_no_negative_counts(con)
        mismatches = check_three_way_split(con)
    finally:
        con.close()

    if negative_failures or mismatches:
        print("Reconciliation FAILED.")
        raise SystemExit(1)

    print("Reconciliation passed: no negative counts, no split mismatches.")


if __name__ == "__main__":
    main()
