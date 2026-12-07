from datetime import date
from pathlib import Path
import glob

import duckdb
import openpyxl


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "db" / "data"
DATABASE = ROOT / "db" / "database.duckdb"

SNAPSHOTS = {
    "eb_inventory_november_2026_v1.xlsx": {
        "report_date": date(2026, 11, 9),
        "source_url": "https://www.uscis.gov/sites/default/files/document/data/eb_inventory_november_2026_v1.xlsx",
    },
    "eb_inventory_october_2026_v1.xlsx": {
        "report_date": date(2026, 10, 5),
        "source_url": "https://www.uscis.gov/sites/default/files/document/data/eb_inventory_october_2026_v1.xlsx",
    },
    "eb_inventory_september_2026_v1.xlsx": {
        "report_date": date(2026, 9, 3),
        "source_url": "https://www.uscis.gov/sites/default/files/document/data/eb_inventory_september_2026_v1.xlsx",
    },
}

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


def year_from_header(header):
    text = str(header).strip()
    if text == "Priority Date Year - Prior Years":
        return None
    if text.startswith("Priority Date Year - "):
        return int(text.rsplit(" ", 1)[1])
    return None


def main():
    if DATABASE.exists():
        DATABASE.unlink()

    snapshot_rows = []
    category_rows = []
    inventory_rows = []
    source_rows_examined = 0
    converted_or_skipped = 0

    for snapshot_id, (filename, metadata) in enumerate(SNAPSHOTS.items(), start=1):
        snapshot_rows.append(
            (
                snapshot_id,
                metadata["report_date"],
                filename,
                metadata["source_url"],
            )
        )

        workbook = openpyxl.load_workbook(DATA_DIR / filename, data_only=True)
        sheet = workbook["China"]

        for row_number in range(5, sheet.max_row + 1):
            country = sheet.cell(row_number, 1).value
            category_name = sheet.cell(row_number, 2).value
            month_name = sheet.cell(row_number, 4).value
            source_rows_examined += 1

            if country != "China" or category_name not in CATEGORIES:
                converted_or_skipped += 1
                continue
            if month_name not in MONTHS:
                converted_or_skipped += 1
                continue

            category_code, category_label = CATEGORIES[category_name]
            category_rows.append(
                (category_code, str(country), category_code, category_label)
            )

            for column in range(5, sheet.max_column + 1):
                year = year_from_header(sheet.cell(4, column).value)
                value = sheet.cell(row_number, column).value

                if isinstance(value, (int, float)) and value >= 0:
                    if year is None:
                        converted_or_skipped += 1
                        continue

                    inventory_rows.append(
                        (
                            snapshot_id,
                            category_code,
                            date(year, MONTHS[month_name], 1),
                            int(value),
                        )
                    )
                else:
                    converted_or_skipped += 1

    unique_categories = {}
    for category_code, country, code, label in category_rows:
        unique_categories[(country, code)] = (category_code, country, code, label)
    category_rows = list(unique_categories.values())

    con = duckdb.connect(str(DATABASE))
    con.execute(
        """
        CREATE TABLE inventory_snapshots (
            snapshot_id INTEGER PRIMARY KEY,
            report_date DATE NOT NULL,
            report_name VARCHAR NOT NULL,
            source_url VARCHAR NOT NULL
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
            pending_count INTEGER NOT NULL,
            FOREIGN KEY (snapshot_id) REFERENCES inventory_snapshots(snapshot_id),
            FOREIGN KEY (category_id) REFERENCES visa_categories(category_id)
        )
        """
    )

    for snapshot in snapshot_rows:
        con.execute("INSERT INTO inventory_snapshots VALUES (?, ?, ?, ?)", snapshot)

    category_id_map = {}
    for category_id, (country, code) in enumerate(
        [(row[1], row[2]) for row in category_rows], start=1
    ):
        category_id_map[code] = category_id
        category_row = unique_categories[(country, code)]
        con.execute(
            "INSERT INTO visa_categories VALUES (?, ?, ?, ?)",
            (category_id, category_row[1], category_row[2], category_row[3]),
        )

    for inventory_id, row in enumerate(inventory_rows, start=1):
        snapshot_id, category_code, priority_date, pending_count = row
        con.execute(
            "INSERT INTO pending_inventory VALUES (?, ?, ?, ?, ?)",
            (
                inventory_id,
                snapshot_id,
                category_id_map[category_code],
                priority_date,
                pending_count,
            ),
        )

    snapshot_count = con.execute(
        "SELECT COUNT(*) FROM inventory_snapshots"
    ).fetchone()[0]
    category_count = con.execute(
        "SELECT COUNT(*) FROM visa_categories"
    ).fetchone()[0]
    inventory_count = con.execute(
        "SELECT COUNT(*) FROM pending_inventory"
    ).fetchone()[0]
    con.close()

    print(f"Source Excel files: {len(SNAPSHOTS)}")
    print(f"Source China rows examined: {source_rows_examined}")
    print(f"Rows skipped or values converted: {converted_or_skipped}")
    print(f"Created snapshots: {snapshot_count}")
    print(f"Created categories: {category_count}")
    print(f"Created pending inventory rows: {inventory_count}")
    print(f"Database: {DATABASE}")


if __name__ == "__main__":
    main()
