"""Automated data-refresh orchestrator for VisaQueue.

Checks the live USCIS data library for EB inventory reports not yet in
db/sources.json, downloads any new ones, builds a candidate database from
them, and only promotes that candidate to the live db/database.duckdb (and
records the new reports in db/sources.json) if every validation check
passes. See db/fetch_inventory.py for discovery/download and db/build.py
for the database build/validate logic this script reuses.

Modes (choose exactly one; default is full):
  --dry-run        Only discover and report what is new. No downloads, no
                    database build, no file changes of any kind.
  --validate-only  Discover, download any new reports, build a candidate
                    database, and validate it -- but do NOT promote it to
                    the live database and do NOT save db/sources.json. Any
                    newly downloaded source files are removed afterwards so
                    db/data/ always matches exactly what db/sources.json
                    lists. Use this to safely preview a refresh.
  (default) full    Same as --validate-only, but on success also promotes
                    the candidate database to db/database.duckdb and saves
                    the updated db/sources.json.

Guarantee: if discovery, any download, the build, or validation fails for
any reason, db/database.duckdb, db/sources.json, and db/data/ are left
exactly as they were before the run -- the last verified dataset is always
preserved. A run that finds zero new reports is a safe no-op in every mode.
"""

from pathlib import Path
import argparse
import os
import sys

import build
import fetch_inventory as fetch

ROOT = Path(__file__).resolve().parents[1]
REFRESH_IN_PROGRESS = ROOT / "db" / "database.duckdb.refreshing"


def _cleanup(downloaded_paths):
    """Undo any partial progress from a failed or not-to-be-promoted run:
    remove the candidate database file and any source workbooks downloaded
    during this run, restoring db/data/ to exactly what it was before."""
    if REFRESH_IN_PROGRESS.exists():
        REFRESH_IN_PROGRESS.unlink()
    for path in downloaded_paths:
        if path.exists():
            path.unlink()


def run(mode):
    manifest = fetch.load_manifest()

    try:
        discovered = fetch.discover_available_reports()
    except fetch.DiscoveryError as exc:
        print(f"DISCOVERY FAILED -- nothing was changed: {exc}")
        return 1

    new_reports = fetch.find_new_reports(discovered, manifest)
    print(f"Reports found on the USCIS listing page: {len(discovered)}")
    print(f"New (not yet in db/sources.json): {len(new_reports)}")
    for report in new_reports:
        print(f"  - {report['filename']} (report_date={report['report_date']})")

    if not new_reports:
        print("Already up to date. No changes made.")
        return 0

    if mode == "dry-run":
        print("Dry run: discovery only, nothing downloaded or built.")
        return 0

    downloaded_paths = []
    try:
        for report in new_reports:
            downloaded_paths.append(fetch.download_report(report))

        new_entries = [
            fetch.manifest_entry(report, path) for report, path in zip(new_reports, downloaded_paths)
        ]
        candidate_manifest = fetch.with_new_entries(manifest, new_entries)
        candidate_snapshots = build.snapshots_from_manifest(candidate_manifest)

        counters = build.build_database(REFRESH_IN_PROGRESS, snapshots=candidate_snapshots)
        failures = build.validate_database(REFRESH_IN_PROGRESS, snapshots=candidate_snapshots)
    except Exception as exc:
        _cleanup(downloaded_paths)
        print(f"\nREFRESH FAILED -- the live database.duckdb and db/sources.json were NOT changed: {exc}")
        return 1

    if failures:
        _cleanup(downloaded_paths)
        print("\nCANDIDATE DATABASE FAILED VALIDATION -- the live database.duckdb and db/sources.json were NOT changed:")
        for failure in failures:
            print(f"  - {failure}")
        return 1

    print(f"\nCandidate database built and validated from {len(candidate_snapshots)} total snapshots "
          f"({len(new_reports)} newly downloaded).")
    print(f"Data-quality anomalies recorded: {len(counters['anomalies'])}")

    if mode == "validate-only":
        _cleanup(downloaded_paths)
        print("Validate-only run: candidate database and downloaded files discarded. "
              "The live database.duckdb and db/sources.json were NOT changed.")
        return 0

    # Promote: the live database file is replaced first (a single
    # same-volume filesystem rename -- the build.py pattern already proven
    # safe), then the manifest is saved. If the manifest save were to fail
    # after this point, db/data/ and database.duckdb would already be
    # correct and self-consistent; the next refresh run would simply
    # re-discover the same report as "new" (since it's not yet listed in
    # sources.json) and safely redo this same promotion, so this ordering
    # has no unrecoverable failure mode.
    os.replace(REFRESH_IN_PROGRESS, build.DATABASE)
    fetch.save_manifest(candidate_manifest)
    print(f"Promoted to {build.DATABASE} and saved {fetch.MANIFEST_PATH}.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--dry-run", action="store_true", help="Discover only; make no changes.")
    group.add_argument(
        "--validate-only",
        action="store_true",
        help="Download, build, and validate a candidate database but do not promote or save it.",
    )
    args = parser.parse_args()

    if args.dry_run:
        mode = "dry-run"
    elif args.validate_only:
        mode = "validate-only"
    else:
        mode = "full"

    return run(mode)


if __name__ == "__main__":
    sys.exit(main())
