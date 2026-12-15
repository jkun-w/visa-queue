"""Build db/database.duckdb from the versioned USCIS source workbooks in db/data/.

Safety: this script never touches the live database.duckdb until a brand-new
database has been built *and* validated in a temporary file
(database.duckdb.building). The live file is only replaced, in one atomic
filesystem rename, after validation passes. If anything fails -- a bad
source file, a validation check, a crash -- the previous database.duckdb is
left completely untouched, so a bad source snapshot can never take the app
offline.
"""

from datetime import date
from pathlib import Path
import json
import os
import sys

import duckdb
import openpyxl

import reconcile

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "db" / "data"
DATABASE = ROOT / "db" / "database.duckdb"
BUILD_IN_PROGRESS = ROOT / "db" / "database.duckdb.building"
MANIFEST_PATH = ROOT / "db" / "sources.json"


def snapshots_from_manifest(manifest):
    """Convert a db/sources.json-shaped manifest dict (a list of snapshot
    entries with a string report_date) into the {filename: {report_date,
    source_url}} shape build_database()/validate_database() read, newest
    report_date first. The actual numeric snapshot_id a workbook ends up
    with is only ever a surrogate key -- every query that needs a specific
    workbook (for example db/verify.py) looks it up by report_name, not by
    assuming a fixed id, so new snapshots can be added over time without
    renumbering breaking anything."""
    entries = sorted(manifest.get("snapshots", []), key=lambda entry: entry["report_date"], reverse=True)
    return {
        entry["filename"]: {
            "report_date": date.fromisoformat(entry["report_date"]),
            "source_url": entry["source_url"],
        }
        for entry in entries
    }


def load_snapshots_from_manifest(path=MANIFEST_PATH):
    """Read db/sources.json from disk. Raises a clear error if it is
    missing, instead of silently building an empty/stale database -- run
    db/refresh.py or restore db/sources.json from version control first."""
    if not path.exists():
        raise FileNotFoundError(
            f"{path} is missing. db/build.py reads its list of source workbooks "
            "from db/sources.json (see db/fetch_inventory.py and db/refresh.py "
            "for how it is discovered and updated) instead of a hardcoded list."
        )
    with open(path, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)
    return snapshots_from_manifest(manifest)


SNAPSHOTS = load_snapshots_from_manifest()

# Only EB2 and EB3 are in scope for this product. The "China" sheet in every
# source workbook also has rows for EB1, EB4, EB5 (four sub-types), CRW, and
# EW3 -- those rows are intentionally skipped below, not a bug.
CATEGORIES = {
    "Employment-Based 2nd Preference Category (EB2)": ("EB2", "Employment-Based 2nd Preference Category"),
    "Employment-Based 3rd Preference Category (EB3)": ("EB3", "Employment-Based 3rd Preference Category"),
}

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

# Explicit, documented mapping from the source workbook's own "Visa Status"
# labels to the normalized values stored in the database. Any label not in
# this map is a genuine anomaly (recorded, not guessed) -- see
# normalize_visa_status() below.
VISA_STATUS_MAP = {
    "Available": "available",
    "Awaiting Availability": "awaiting_availability",
}


def year_from_header(header):
    text = str(header).strip()
    if text == "Priority Date Year - Prior Years":
        return None
    if text.startswith("Priority Date Year - "):
        return int(text.rsplit(" ", 1)[1])
    return None


def normalize_visa_status(raw_value):
    """Return the normalized visa status for a recognized source label, or
    None if the label is missing/unrecognized (caller records an anomaly)."""
    return VISA_STATUS_MAP.get(raw_value)


def sheet_country_is_uniform(sheet, categories):
    """Return the single country value used by every in-scope data row on
    this sheet, or None if more than one distinct country appears. This is
    the evidence check for whether a blank Country cell can be narrowly
    attributed to "the sheet's one country" -- it is NOT based on the sheet
    being named "China", only on what every other row in the sheet actually
    contains."""
    countries_seen = set()
    for row_number in range(5, sheet.max_row + 1):
        country = sheet.cell(row_number, 1).value
        category_name = sheet.cell(row_number, 2).value
        if category_name in categories and country is not None:
            countries_seen.add(country)
    if len(countries_seen) == 1:
        return next(iter(countries_seen))
    return None


def build_database(db_path, snapshots=None):
    """Read every source workbook and write a brand-new database at db_path.
    Returns a dict of counters/records used for validation and the printed
    summary. Does not touch the live database.duckdb.

    `snapshots` defaults to the module-level SNAPSHOTS loaded from
    db/sources.json, but db/refresh.py passes a candidate snapshots dict
    (including not-yet-saved newly discovered reports) so a refresh can be
    built and validated before db/sources.json is ever updated."""
    if snapshots is None:
        snapshots = SNAPSHOTS

    snapshot_rows = []
    category_rows = []
    pending_rows = []
    # Prior Years cells have a real number but no specific calendar year (the
    # source only guarantees the priority date is before the snapshot's
    # earliest explicit year column) -- so they are tracked by
    # (snapshot, category, visa status, month-of-year) instead of a full date,
    # never invented as a specific year.
    prior_years_rows = []
    # One row per suppressed ("D") cell actually found, with full context, so
    # suppressed counts can be sliced by visa status/column later without
    # re-reading the source file.
    suppressed_rows = []
    anomalies = []

    source_rows_examined = 0
    rows_skipped_out_of_scope = 0
    converted_or_skipped = 0

    for snapshot_id, (filename, metadata) in enumerate(snapshots.items(), start=1):
        snapshot_rows.append(
            {
                "snapshot_id": snapshot_id,
                "report_date": metadata["report_date"],
                "report_name": filename,
                "source_url": metadata["source_url"],
            }
        )

        workbook = openpyxl.load_workbook(DATA_DIR / filename, data_only=True)
        sheet = workbook["China"]
        uniform_country = sheet_country_is_uniform(sheet, CATEGORIES)

        # The Prior Years cutoff is a per-workbook fact, not a constant: it is
        # the earliest explicit "Priority Date Year - YYYY" column header
        # actually present in this snapshot's report.
        explicit_years = [
            year_from_header(sheet.cell(4, column).value)
            for column in range(5, sheet.max_column + 1)
        ]
        explicit_years = [year for year in explicit_years if year is not None]
        if not explicit_years:
            raise ValueError(f"{filename}: no explicit year columns found in header row")
        prior_years_cutoff_date = date(min(explicit_years), 1, 1)
        for row in snapshot_rows:
            if row["snapshot_id"] == snapshot_id:
                row["prior_years_cutoff_date"] = prior_years_cutoff_date

        for row_number in range(5, sheet.max_row + 1):
            country = sheet.cell(row_number, 1).value
            category_name = sheet.cell(row_number, 2).value
            visa_status_raw = sheet.cell(row_number, 3).value
            month_name = sheet.cell(row_number, 4).value
            source_rows_examined += 1
            source_ref = f"{filename}!China!R{row_number}"

            if category_name not in CATEGORIES:
                # Out-of-scope category row (EB1, EB4, EB5 sub-types, CRW,
                # EW3) or a non-data trailer row (notes, table key, source
                # citation). Expected, not an anomaly.
                rows_skipped_out_of_scope += 1
                continue

            if country != "China":
                if country is None and uniform_country is not None:
                    # Genuine source anomaly: a blank Country cell on a row
                    # whose category/month are otherwise valid. Quarantined
                    # (excluded from pending_inventory) by default. Every
                    # other row of this sheet uses the same country, which is
                    # recorded as evidence for a possible, narrowly-scoped
                    # correction -- but the correction is NOT applied here.
                    numeric_cells = {}
                    for column in range(5, sheet.max_column + 1):
                        header_text = str(sheet.cell(4, column).value).strip()
                        cell_value = sheet.cell(row_number, column).value
                        if isinstance(cell_value, (int, float)) and cell_value != 0:
                            numeric_cells[header_text] = cell_value
                    anomalies.append(
                        {
                            "source_ref": source_ref,
                            "category": "missing_source_field",
                            "field": "Country Of Chargeability",
                            "category_name": category_name,
                            "visa_status_raw": visa_status_raw,
                            "month_raw": month_name,
                            "description": (
                                "Country cell is blank on an otherwise valid "
                                "category/visa-status/month row."
                            ),
                            "proposed_correction": uniform_country,
                            "evidence": (
                                f"Every other in-scope data row on this sheet uses "
                                f"country={uniform_country!r} (checked across all "
                                f"rows, not assumed from the sheet name)."
                            ),
                            "impacted_nonzero_values": repr(numeric_cells),
                        }
                    )
                else:
                    anomalies.append(
                        {
                            "source_ref": source_ref,
                            "category": "unsupported_country_or_category",
                            "field": "Country Of Chargeability",
                            "category_name": category_name,
                            "visa_status_raw": visa_status_raw,
                            "month_raw": month_name,
                            "description": f"Unexpected country value {country!r} on an in-scope category row.",
                            "proposed_correction": None,
                            "evidence": None,
                            "impacted_nonzero_values": None,
                        }
                    )
                converted_or_skipped += 1
                continue

            visa_status = normalize_visa_status(visa_status_raw)
            if visa_status is None:
                anomalies.append(
                    {
                        "source_ref": source_ref,
                        "category": "unrecognized_schema",
                        "field": "Visa Status",
                        "category_name": category_name,
                        "visa_status_raw": visa_status_raw,
                        "month_raw": month_name,
                        "description": f"Visa Status value {visa_status_raw!r} is not in the documented label map.",
                        "proposed_correction": None,
                        "evidence": None,
                        "impacted_nonzero_values": None,
                    }
                )
                converted_or_skipped += 1
                continue

            if month_name not in MONTHS:
                anomalies.append(
                    {
                        "source_ref": source_ref,
                        "category": "unrecognized_schema",
                        "field": "Priority Date Month",
                        "category_name": category_name,
                        "visa_status_raw": visa_status_raw,
                        "month_raw": month_name,
                        "description": f"Priority Date Month value {month_name!r} is not a recognized month name.",
                        "proposed_correction": None,
                        "evidence": None,
                        "impacted_nonzero_values": None,
                    }
                )
                converted_or_skipped += 1
                continue

            category_code, category_label = CATEGORIES[category_name]
            category_rows.append((country, category_code, category_label))
            month_number = MONTHS[month_name]

            for column in range(5, sheet.max_column + 1):
                header_text = str(sheet.cell(4, column).value).strip()
                is_prior_years_column = header_text == "Priority Date Year - Prior Years"
                year = year_from_header(sheet.cell(4, column).value)
                value = sheet.cell(row_number, column).value

                # Every source workbook documents its own legend in the
                # trailer rows of the "China" sheet: "D" means suppressed
                # (handled below) and "-" means "Represents zero or rounds
                # to 0.0." Reports from later snapshots instead write a
                # literal 0 for the same case -- both are the same value,
                # not an anomaly, per the source's own documented key.
                if isinstance(value, str) and value.strip() == "-":
                    value = 0

                if isinstance(value, (int, float)):
                    if value < 0:
                        anomalies.append(
                            {
                                "source_ref": f"{source_ref}!{header_text}",
                                "category": "invalid_numeric_value",
                                "field": header_text,
                                "category_name": category_name,
                                "visa_status_raw": visa_status_raw,
                                "month_raw": month_name,
                                "description": f"Negative pending count {value!r}.",
                                "proposed_correction": None,
                                "evidence": None,
                                "impacted_nonzero_values": repr(value),
                            }
                        )
                        converted_or_skipped += 1
                        continue

                    if is_prior_years_column:
                        prior_years_rows.append(
                            (
                                snapshot_id,
                                category_code,
                                visa_status,
                                month_number,
                                int(value),
                                source_ref,
                            )
                        )
                    else:
                        pending_rows.append(
                            (
                                snapshot_id,
                                category_code,
                                date(year, month_number, 1),
                                visa_status,
                                int(value),
                                source_ref,
                            )
                        )
                elif str(value).strip() == "D":
                    suppressed_rows.append(
                        (
                            snapshot_id,
                            category_code,
                            visa_status,
                            month_number,
                            "prior_years" if is_prior_years_column else "year",
                            None if is_prior_years_column else year,
                            source_ref,
                        )
                    )
                else:
                    # Every cell actually observed across all three source
                    # workbooks is either numeric or "D" (suppressed) -- this
                    # branch exists only to flag anything else honestly as an
                    # anomaly instead of guessing a meaning for it or
                    # silently treating it as zero.
                    anomalies.append(
                        {
                            "source_ref": f"{source_ref}!{header_text}",
                            "category": "ambiguous_source_classification",
                            "field": header_text,
                            "category_name": category_name,
                            "visa_status_raw": visa_status_raw,
                            "month_raw": month_name,
                            "description": f"Cell value {value!r} is neither numeric nor 'D'.",
                            "proposed_correction": None,
                            "evidence": None,
                            "impacted_nonzero_values": repr(value),
                        }
                    )
                    converted_or_skipped += 1

    unique_categories = sorted(set(category_rows))

    # Duplicate-source-record detection: the same (snapshot, category, visa
    # status, priority date) should never be contributed by more than one
    # source row. (The UNIQUE constraint below would also catch this at
    # insert time, but detecting it here gives a clearer, named anomaly
    # instead of a raw constraint-violation crash.)
    seen_pending_keys = {}
    for row in pending_rows:
        key = row[:4]
        if key in seen_pending_keys:
            anomalies.append(
                {
                    "source_ref": f"{row[5]} (duplicate of {seen_pending_keys[key]})",
                    "category": "duplicate_source_record",
                    "field": "priority_date",
                    "category_name": row[1],
                    "visa_status_raw": row[3],
                    "month_raw": row[2].strftime("%B"),
                    "description": "More than one source row produced the same (snapshot, category, visa status, priority date).",
                    "proposed_correction": None,
                    "evidence": None,
                    "impacted_nonzero_values": None,
                }
            )
        seen_pending_keys[key] = row[5]

    counters = {
        "source_rows_examined": source_rows_examined,
        "rows_skipped_out_of_scope": rows_skipped_out_of_scope,
        "converted_or_skipped": converted_or_skipped,
        "anomalies": anomalies,
    }

    if db_path.exists():
        db_path.unlink()
    con = duckdb.connect(str(db_path))
    con.execute(
        """
        CREATE TABLE inventory_snapshots (
            snapshot_id INTEGER PRIMARY KEY,
            report_date DATE NOT NULL,
            report_name VARCHAR NOT NULL,
            source_url VARCHAR NOT NULL,
            prior_years_cutoff_date DATE NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE visa_categories (
            category_id INTEGER PRIMARY KEY,
            country VARCHAR NOT NULL,
            category_code VARCHAR NOT NULL,
            category_name VARCHAR NOT NULL,
            UNIQUE(country, category_code)
        )
        """
    )
    con.execute(
        """
        CREATE TABLE pending_inventory (
            inventory_id INTEGER PRIMARY KEY,
            snapshot_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            priority_date DATE NOT NULL,
            visa_status VARCHAR NOT NULL CHECK (visa_status IN ('available', 'awaiting_availability')),
            pending_count INTEGER NOT NULL CHECK (pending_count >= 0),
            source_ref VARCHAR NOT NULL,
            FOREIGN KEY (snapshot_id) REFERENCES inventory_snapshots(snapshot_id),
            FOREIGN KEY (category_id) REFERENCES visa_categories(category_id),
            UNIQUE (snapshot_id, category_id, priority_date, visa_status)
        )
        """
    )
    con.execute(
        """
        CREATE TABLE prior_years_inventory (
            prior_years_id INTEGER PRIMARY KEY,
            snapshot_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            visa_status VARCHAR NOT NULL CHECK (visa_status IN ('available', 'awaiting_availability')),
            priority_date_month INTEGER NOT NULL CHECK (priority_date_month BETWEEN 1 AND 12),
            pending_count INTEGER NOT NULL CHECK (pending_count >= 0),
            source_ref VARCHAR NOT NULL,
            FOREIGN KEY (snapshot_id) REFERENCES inventory_snapshots(snapshot_id),
            FOREIGN KEY (category_id) REFERENCES visa_categories(category_id),
            UNIQUE (snapshot_id, category_id, visa_status, priority_date_month)
        )
        """
    )
    con.execute(
        """
        CREATE TABLE suppressed_inventory (
            suppressed_id INTEGER PRIMARY KEY,
            snapshot_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            visa_status VARCHAR NOT NULL CHECK (visa_status IN ('available', 'awaiting_availability')),
            priority_date_month INTEGER NOT NULL CHECK (priority_date_month BETWEEN 1 AND 12),
            column_kind VARCHAR NOT NULL CHECK (column_kind IN ('year', 'prior_years')),
            calendar_year INTEGER,
            source_ref VARCHAR NOT NULL,
            FOREIGN KEY (snapshot_id) REFERENCES inventory_snapshots(snapshot_id),
            FOREIGN KEY (category_id) REFERENCES visa_categories(category_id),
            UNIQUE (snapshot_id, category_id, visa_status, priority_date_month, column_kind, calendar_year)
        )
        """
    )
    con.execute(
        """
        CREATE TABLE data_quality_anomalies (
            anomaly_id INTEGER PRIMARY KEY,
            source_ref VARCHAR NOT NULL,
            anomaly_category VARCHAR NOT NULL,
            field VARCHAR,
            category_name VARCHAR,
            visa_status_raw VARCHAR,
            month_raw VARCHAR,
            description VARCHAR NOT NULL,
            proposed_correction VARCHAR,
            evidence VARCHAR,
            impacted_nonzero_values VARCHAR
        )
        """
    )

    for snapshot in snapshot_rows:
        con.execute(
            "INSERT INTO inventory_snapshots VALUES (?, ?, ?, ?, ?)",
            (
                snapshot["snapshot_id"],
                snapshot["report_date"],
                snapshot["report_name"],
                snapshot["source_url"],
                snapshot["prior_years_cutoff_date"],
            ),
        )

    category_id_map = {}
    for category_id, (country, category_code, category_label) in enumerate(unique_categories, start=1):
        category_id_map[category_code] = category_id
        con.execute(
            "INSERT INTO visa_categories VALUES (?, ?, ?, ?)",
            (category_id, country, category_code, category_label),
        )

    for inventory_id, row in enumerate(pending_rows, start=1):
        snapshot_id, category_code, priority_date, visa_status, pending_count, source_ref = row
        con.execute(
            "INSERT INTO pending_inventory VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                inventory_id,
                snapshot_id,
                category_id_map[category_code],
                priority_date,
                visa_status,
                pending_count,
                source_ref,
            ),
        )

    for prior_years_id, row in enumerate(prior_years_rows, start=1):
        snapshot_id, category_code, visa_status, month_number, pending_count, source_ref = row
        con.execute(
            "INSERT INTO prior_years_inventory VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                prior_years_id,
                snapshot_id,
                category_id_map[category_code],
                visa_status,
                month_number,
                pending_count,
                source_ref,
            ),
        )

    for suppressed_id, row in enumerate(suppressed_rows, start=1):
        snapshot_id, category_code, visa_status, month_number, column_kind, calendar_year, source_ref = row
        con.execute(
            "INSERT INTO suppressed_inventory VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                suppressed_id,
                snapshot_id,
                category_id_map[category_code],
                visa_status,
                month_number,
                column_kind,
                calendar_year,
                source_ref,
            ),
        )

    for anomaly_id, anomaly in enumerate(anomalies, start=1):
        con.execute(
            "INSERT INTO data_quality_anomalies VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                anomaly_id,
                anomaly["source_ref"],
                anomaly["category"],
                anomaly["field"],
                anomaly["category_name"],
                str(anomaly["visa_status_raw"]) if anomaly["visa_status_raw"] is not None else None,
                str(anomaly["month_raw"]) if anomaly["month_raw"] is not None else None,
                anomaly["description"],
                anomaly["proposed_correction"],
                anomaly["evidence"],
                anomaly["impacted_nonzero_values"],
            ),
        )

    con.close()
    return counters


def validate_database(db_path, snapshots=None):
    """Independent sanity checks run against a freshly-built database before
    it is allowed to replace the live database.duckdb. Returns a list of
    human-readable failure descriptions (empty list means the database may
    be promoted).

    `snapshots` must be the same dict passed to build_database() for this
    db_path (defaults to the module-level SNAPSHOTS) so the expected-count
    check reflects what was actually meant to be built."""
    if snapshots is None:
        snapshots = SNAPSHOTS

    failures = []
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        snapshot_count = con.execute("SELECT COUNT(*) FROM inventory_snapshots").fetchone()[0]
        if snapshot_count != len(snapshots):
            failures.append(f"Expected {len(snapshots)} snapshots, found {snapshot_count}")

        category_count = con.execute("SELECT COUNT(*) FROM visa_categories").fetchone()[0]
        if category_count != len(CATEGORIES):
            failures.append(f"Expected {len(CATEGORIES)} categories, found {category_count}")

        inventory_count = con.execute("SELECT COUNT(*) FROM pending_inventory").fetchone()[0]
        if inventory_count == 0:
            failures.append("pending_inventory is empty")
    finally:
        con.close()

    # Reuse the same internal-consistency checks the legacy reconcile.py runs
    # against the live database, here against the candidate database instead.
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        negative_failures = reconcile.check_no_negative_counts(con)
        mismatches = reconcile.check_three_way_split(con)
        bad_duplicates = reconcile.check_visa_status_rows_are_distinct(con)
    finally:
        con.close()
    if negative_failures:
        failures.append(f"Negative values found in: {negative_failures}")
    if mismatches:
        failures.append(f"{len(mismatches)} earlier+same+later != total mismatches")
    if bad_duplicates:
        failures.append(f"{len(bad_duplicates)} duplicate visa-status rows")

    return failures


def main():
    try:
        counters = build_database(BUILD_IN_PROGRESS)
        failures = validate_database(BUILD_IN_PROGRESS)
    except Exception:
        # Any crash while reading sources, writing the temp database, or
        # validating it (a missing/corrupt source file, a schema surprise,
        # an unexpected query error, etc.) must still leave the live
        # database.duckdb untouched, and must not leave a half-written
        # .building file lying around for the next run to trip over.
        if BUILD_IN_PROGRESS.exists():
            BUILD_IN_PROGRESS.unlink()
        print("\nBUILD FAILED -- the live database.duckdb was NOT changed.")
        raise

    print(f"Source Excel files: {len(SNAPSHOTS)}")
    print(f"Source China rows examined: {counters['source_rows_examined']}")
    print(f"Rows skipped (out-of-scope category or non-data row): {counters['rows_skipped_out_of_scope']}")
    print(f"Other rows/values skipped or converted: {counters['converted_or_skipped']}")
    print(f"Data-quality anomalies recorded: {len(counters['anomalies'])}")
    for anomaly in counters["anomalies"]:
        print(f"  [{anomaly['category']}] {anomaly['source_ref']}: {anomaly['description']}")

    if failures:
        print("\nBUILD VALIDATION FAILED -- the live database.duckdb was NOT changed:")
        for failure in failures:
            print(f"  - {failure}")
        if BUILD_IN_PROGRESS.exists():
            BUILD_IN_PROGRESS.unlink()
        sys.exit(1)

    # Atomic promotion: os.replace is a single filesystem rename on the same
    # volume, so there is no instant where database.duckdb is missing or
    # half-written.
    os.replace(BUILD_IN_PROGRESS, DATABASE)
    print(f"\nBuild validated and promoted to {DATABASE}")


if __name__ == "__main__":
    main()
