"""Discover and download official USCIS Employment-Based I-485 pending
inventory reports ("eb_inventory_*.xlsx") from the live USCIS data library
page, and maintain db/sources.json as the provenance record of every
workbook db/build.py reads.

This module only ever appends new, previously-unseen reports -- it never
silently replaces or deletes an existing db/data/*.xlsx file or an existing
db/sources.json entry. All network and filesystem writes here are designed
to fail safely: a network error, a malformed page, or a partial download
raises DiscoveryError (or lets the underlying exception propagate) without
touching any existing file. db/refresh.py is the orchestrator that decides
what to do with the result; this module never rebuilds or promotes the
database itself.
"""

from datetime import date, datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import re

import requests

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "db" / "data"
MANIFEST_PATH = ROOT / "db" / "sources.json"

LISTING_URL = "https://www.uscis.gov/tools/reports-and-studies/immigration-and-citizenship-data"
REQUEST_TIMEOUT = 30
# Identifies this project and gives USCIS a way to see why the request was
# made, consistent with being a transparent, polite automated client.
USER_AGENT = (
    "VisaQueue-data-refresh/1.0 (https://github.com/jkun-w/visa-queue; "
    "student project fetching only the public EB inventory XLSX reports)"
)

# The default (no query string) listing page mixes in dozens of unrelated
# USCIS report types and shows only a handful of items, so after a long
# scheduled-refresh pause it could show only the single newest EB inventory
# report -- or none at all -- if other reports crowd it out. This is the same
# page's own built-in search/filter form (confirmed while manually locating
# all 32 historical reports for this project): filtering by this report's
# exact title and asking for the page's maximum page size reliably surfaces
# many months of EB inventory reports in one fetch, which is a much wider
# safety margin against missing a report than the unfiltered page. This only
# widens which rows of HTML reach the existing _ROW_RE pattern below -- it
# does not change what counts as a match, so it carries the same low risk of
# false positives as before.
DISCOVERY_QUERY_PARAMS = {
    "query": '"Pending Applications for Employment-Based Preference Categories"',
    "items_per_page": "100",
}

MONTHS = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}

# Narrowly scoped to the one report series this product uses
# (eb_inventory_<month>_<year>_v<n>.xlsx). The USCIS listing page links
# dozens of unrelated report files; this pattern, matched against the raw
# HTML, only ever captures rows for this exact series, so a change elsewhere
# on the page cannot silently pull in the wrong data.
_ROW_RE = re.compile(
    r'<a href="(?P<href>/sites/default/files/document/data/'
    r'(?P<filename>eb_inventory_[a-z]+_\d{4}_v\d+\.xlsx))"[^>]*>'
    r'(?P<title>.*?)<span class="extra-info.*?</a>'
    r'.*?<time datetime="(?P<published>[^"]+)"',
    re.DOTALL,
)
_AS_OF_RE = re.compile(r"as of ([A-Za-z]+) (\d{1,2}),\s*(\d{4})")


class DiscoveryError(RuntimeError):
    """Raised when the USCIS listing page could not be fetched, or was
    fetched but no eb_inventory_*.xlsx report could be found in it (most
    likely because USCIS changed the page's HTML structure)."""


class DownloadError(RuntimeError):
    """Raised when a discovered report could not be fully downloaded."""


def _clean_title(raw_title):
    text = re.sub(r"<[^>]+>", " ", raw_title)
    return re.sub(r"\s+", " ", text).strip()


def _parse_report_date(title):
    match = _AS_OF_RE.search(title)
    if not match:
        return None
    month_name, day, year = match.groups()
    month_number = MONTHS.get(month_name.lower())
    if month_number is None:
        return None
    try:
        return date(int(year), month_number, int(day))
    except ValueError:
        return None


def discover_available_reports(html=None):
    """Return every EB inventory report currently linked from the USCIS data
    library listing page, as a list of dicts with filename, source_url,
    title, report_date (ISO string, or None if it could not be parsed from
    the title), and published_at (the page's own <time datetime> value).

    Pass `html` (page text already fetched elsewhere) to run this against a
    captured page without making a network call -- this is how the
    automated tests exercise the parser without depending on the live
    internet or on USCIS being reachable.
    """
    if html is None:
        try:
            response = requests.get(
                LISTING_URL,
                params=DISCOVERY_QUERY_PARAMS,
                headers={"User-Agent": USER_AGENT},
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise DiscoveryError(f"Could not fetch {LISTING_URL}: {exc}") from exc
        html = response.text

    reports = []
    seen_filenames = set()
    for match in _ROW_RE.finditer(html):
        filename = match.group("filename")
        if filename in seen_filenames:
            continue
        seen_filenames.add(filename)
        title = _clean_title(match.group("title"))
        report_date = _parse_report_date(title)
        reports.append(
            {
                "filename": filename,
                "source_url": f"https://www.uscis.gov{match.group('href')}",
                "title": title,
                "report_date": report_date.isoformat() if report_date else None,
                "published_at": match.group("published"),
            }
        )

    if not reports:
        raise DiscoveryError(
            "USCIS listing page was fetched successfully but zero eb_inventory_*.xlsx "
            "reports were found in it. The page's HTML structure may have changed; "
            "the parser in db/fetch_inventory.py (_ROW_RE) needs to be reviewed and "
            "updated. The existing db/sources.json and database.duckdb are untouched."
        )
    return reports


def load_manifest(path=None):
    """Return the current db/sources.json contents, or an empty manifest
    shape if the file does not exist yet.

    `path` defaults to the current MANIFEST_PATH, read at call time (not a
    mutable default argument) so tests can monkeypatch
    fetch_inventory.MANIFEST_PATH and have it actually take effect."""
    if path is None:
        path = MANIFEST_PATH
    if not path.exists():
        return {"listing_url": LISTING_URL, "snapshots": []}
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def known_filenames(manifest):
    return {entry["filename"] for entry in manifest.get("snapshots", [])}


def find_new_reports(discovered, manifest):
    """Return the subset of `discovered` reports not already recorded in
    `manifest` -- these are the ones a refresh needs to download."""
    known = known_filenames(manifest)
    return [report for report in discovered if report["filename"] not in known]


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_report(report, dest_dir=None):
    """Download one discovered report into dest_dir. Writes to a temporary
    "<filename>.downloading" file first and only renames it into its final
    name after the download completes successfully and is non-empty, so a
    network failure partway through can never leave a half-written or
    zero-byte workbook in db/data/. Returns the final Path.

    `dest_dir` defaults to the current DATA_DIR, read at call time (not a
    mutable default argument) so tests can monkeypatch
    fetch_inventory.DATA_DIR and have it actually take effect.

    Raises DownloadError (and leaves dest_dir exactly as it was before the
    call) on any failure."""
    if dest_dir is None:
        dest_dir = DATA_DIR
    dest_dir.mkdir(parents=True, exist_ok=True)
    final_path = dest_dir / report["filename"]
    temp_path = dest_dir / (report["filename"] + ".downloading")
    try:
        try:
            response = requests.get(report["source_url"], headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise DownloadError(f"Could not download {report['source_url']}: {exc}") from exc
        if not response.content:
            raise DownloadError(f"Downloaded 0 bytes for {report['filename']}")
        with open(temp_path, "wb") as fh:
            fh.write(response.content)
        os.replace(temp_path, final_path)
    except Exception:
        if temp_path.exists():
            temp_path.unlink()
        raise
    return final_path


def manifest_entry(report, file_path, discovered_by="automated"):
    """Build one db/sources.json snapshot entry for a just-downloaded
    report, including its sha256 so a future audit can confirm the exact
    bytes db/build.py read for this snapshot."""
    return {
        "filename": report["filename"],
        "report_date": report["report_date"],
        "source_url": report["source_url"],
        "title": report["title"],
        "downloaded_at": datetime.now(timezone.utc).date().isoformat(),
        "sha256": sha256_of(file_path),
        "discovered_by": discovered_by,
    }


def with_new_entries(manifest, new_entries):
    """Return a new manifest dict (does not mutate `manifest`) with
    `new_entries` appended to its snapshots list."""
    return {
        "listing_url": manifest.get("listing_url", LISTING_URL),
        "snapshots": list(manifest.get("snapshots", [])) + list(new_entries),
    }


def save_manifest(manifest, path=None):
    """Write db/sources.json atomically: write to a temp file, then a
    single filesystem rename, so a crash mid-write can never leave a
    truncated or invalid manifest on disk.

    `path` defaults to the current MANIFEST_PATH, read at call time (not a
    mutable default argument) so tests can monkeypatch
    fetch_inventory.MANIFEST_PATH and have it actually take effect."""
    if path is None:
        path = MANIFEST_PATH
    temp_path = path.with_name(path.name + ".writing")
    with open(temp_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
        fh.write("\n")
    os.replace(temp_path, path)


def main():
    """Manual/CLI entry point: report what discovery finds without
    downloading or changing anything. Use db/refresh.py to actually apply a
    refresh."""
    manifest = load_manifest()
    try:
        discovered = discover_available_reports()
    except DiscoveryError as exc:
        print(f"DISCOVERY FAILED: {exc}")
        return 1

    new_reports = find_new_reports(discovered, manifest)
    print(f"Reports found on the USCIS listing page: {len(discovered)}")
    print(f"Already in db/sources.json: {len(discovered) - len(new_reports)}")
    print(f"New (not yet in db/sources.json): {len(new_reports)}")
    for report in new_reports:
        print(f"  - {report['filename']} (report_date={report['report_date']}, source_url={report['source_url']})")
    if not new_reports:
        print("Nothing new to download. Run db/refresh.py to apply a full refresh when a new report appears.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
