"""Tests for the automated refresh pipeline (db/fetch_inventory.py +
db/refresh.py), covering idempotency and failure-recovery.

These tests never make a real network call and never touch the real
db/data/, db/database.duckdb, or db/sources.json -- every scenario
monkeypatches the relevant module-level path constants to a fresh temporary
directory and fakes requests.get, so the pipeline's actual orchestration
logic (discover -> download -> build -> validate -> promote-or-roll-back)
is exercised against controlled inputs. One already-committed real source
workbook's bytes are reused (read-only) as valid XLSX content for the
"newly downloaded report" scenarios -- this is a mechanical fixture for
exercising the pipeline, not a claim about real new USCIS data.

A live, un-mocked discovery check against the real USCIS site (confirming
the parser works against today's actual page and that today has zero new
reports) was already run manually; see the P1 completion report.
"""

from pathlib import Path
import json
import shutil
import tempfile

import duckdb

import build
import fetch_inventory as fetch
import refresh

ROOT = Path(__file__).resolve().parents[1]
REAL_DATA_DIR = ROOT / "db" / "data"
REAL_WORKBOOK = REAL_DATA_DIR / "eb_inventory_october_2026_v1.xlsx"

FAKE_NEW_FILENAME = "eb_inventory_december_2026_v1.xlsx"


class FakeResponse:
    def __init__(self, content=b"", status_code=200, text=""):
        self.content = content
        self.status_code = status_code
        self.text = text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise fetch.requests.HTTPError(f"status {self.status_code}")


def _listing_html(filenames_and_dates):
    """Build a minimal fake listing page containing one real-looking row
    per (filename, title_as_of_text) pair, in the same HTML shape the real
    USCIS page uses (confirmed by the manual live discovery check)."""
    rows = []
    for filename, as_of_text in filenames_and_dates:
        rows.append(
            f'<div class="views-row"><a href="/sites/default/files/document/data/{filename}" '
            f'type="application/xlsx" title="{filename}">Pending Applications for Employment-Based '
            f'Preference Categories as of {as_of_text}  <span class="extra-info file-ext-info">'
            f'(XLSX, 1.00 KB)</span></a>'
            f'<time datetime="2026-12-02T04:59:16Z" class="datetime">December 01, 2026</time></div>'
        )
    return "<html><body>" + "".join(rows) + "</body></html>"


KNOWN_LISTING_HTML = _listing_html(
    [
        ("eb_inventory_november_2026_v1.xlsx", "November 9, 2026"),
        ("eb_inventory_october_2026_v1.xlsx", "October 7, 2026"),
        ("eb_inventory_september_2026_v1.xlsx", "September 8, 2026"),
    ]
)
LISTING_HTML_WITH_NEW_REPORT = _listing_html(
    [
        ("eb_inventory_november_2026_v1.xlsx", "November 9, 2026"),
        ("eb_inventory_october_2026_v1.xlsx", "October 7, 2026"),
        ("eb_inventory_september_2026_v1.xlsx", "September 8, 2026"),
        (FAKE_NEW_FILENAME, "December 7, 2026"),
    ]
)


class Harness:
    """Points every module-level path constant used by fetch_inventory.py,
    build.py, and refresh.py at a fresh temp directory for the duration of
    one test, and restores the real values afterwards -- regardless of
    whether the test passes, fails, or raises."""

    def __init__(self, seed_from_real_manifest=True):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="visaqueue_refresh_test_"))
        self.data_dir = self.tmp_dir / "data"
        self.data_dir.mkdir()
        self.manifest_path = self.tmp_dir / "sources.json"
        self.database_path = self.tmp_dir / "database.duckdb"
        self.refreshing_path = self.tmp_dir / "database.duckdb.refreshing"
        self._originals = {}
        self._get_calls = []
        self.seeded_snapshot_count = 0

        if seed_from_real_manifest:
            real_manifest = json.loads((ROOT / "db" / "sources.json").read_text(encoding="utf-8"))
            self.manifest_path.write_text(json.dumps(real_manifest, indent=2), encoding="utf-8")
            self.seeded_snapshot_count = len(real_manifest["snapshots"])
            for entry in real_manifest["snapshots"]:
                shutil.copy(REAL_DATA_DIR / entry["filename"], self.data_dir / entry["filename"])

    def __enter__(self):
        self._originals = {
            (fetch, "DATA_DIR"): fetch.DATA_DIR,
            (fetch, "MANIFEST_PATH"): fetch.MANIFEST_PATH,
            (build, "DATA_DIR"): build.DATA_DIR,
            (build, "DATABASE"): build.DATABASE,
            (refresh, "REFRESH_IN_PROGRESS"): refresh.REFRESH_IN_PROGRESS,
        }
        fetch.DATA_DIR = self.data_dir
        fetch.MANIFEST_PATH = self.manifest_path
        build.DATA_DIR = self.data_dir
        build.DATABASE = self.database_path
        refresh.REFRESH_IN_PROGRESS = self.refreshing_path
        return self

    def __exit__(self, *exc_info):
        for (module, attr), value in self._originals.items():
            setattr(module, attr, value)
        shutil.rmtree(self.tmp_dir, ignore_errors=True)
        return False

    def fake_get(self, discovery_html, download_content=None, download_error=None):
        """Install a fetch.requests.get replacement: the discovery URL
        returns discovery_html; any other URL (a download) returns
        download_content, or raises download_error if given."""
        real_get = fetch.requests.get

        def _get(url, *args, **kwargs):
            self._get_calls.append(url)
            if url == fetch.LISTING_URL:
                return FakeResponse(text=discovery_html)
            if download_error is not None:
                raise download_error
            return FakeResponse(content=download_content)

        fetch.requests.get = _get
        self._originals[(fetch.requests, "get")] = real_get

    def data_dir_filenames(self):
        return sorted(p.name for p in self.data_dir.glob("*.xlsx"))

    def manifest_filenames(self):
        return sorted(e["filename"] for e in json.loads(self.manifest_path.read_text(encoding="utf-8"))["snapshots"])


def case_dry_run_no_new_reports_is_noop_and_idempotent():
    with Harness() as h:
        h.fake_get(KNOWN_LISTING_HTML)
        before_data = h.data_dir_filenames()
        before_manifest = h.manifest_filenames()

        result1 = refresh.run("dry-run")
        result2 = refresh.run("dry-run")

        assert result1 == 0 and result2 == 0, (result1, result2)
        assert h.data_dir_filenames() == before_data, "dry-run must never change db/data/"
        assert h.manifest_filenames() == before_manifest, "dry-run must never change the manifest"
        assert not h.database_path.exists(), "dry-run must never create a database file"


def case_validate_only_new_report_builds_but_does_not_promote():
    with Harness() as h:
        h.fake_get(LISTING_HTML_WITH_NEW_REPORT, download_content=REAL_WORKBOOK.read_bytes())
        before_data = h.data_dir_filenames()
        before_manifest = h.manifest_filenames()

        result = refresh.run("validate-only")

        assert result == 0, result
        assert h.data_dir_filenames() == before_data, "validate-only must leave db/data/ exactly as it was"
        assert h.manifest_filenames() == before_manifest, "validate-only must not save the manifest"
        assert not h.database_path.exists(), "validate-only must not promote a live database"
        assert not h.refreshing_path.exists(), "validate-only must clean up its temp database"


def case_full_refresh_promotes_and_second_run_is_idempotent():
    with Harness() as h:
        h.fake_get(LISTING_HTML_WITH_NEW_REPORT, download_content=REAL_WORKBOOK.read_bytes())

        result = refresh.run("full")
        assert result == 0, result
        assert FAKE_NEW_FILENAME in h.data_dir_filenames(), "full refresh must keep the newly downloaded file"
        assert FAKE_NEW_FILENAME in h.manifest_filenames(), "full refresh must record the new report in the manifest"
        assert h.database_path.exists(), "full refresh must promote a live database"

        con = duckdb.connect(str(h.database_path), read_only=True)
        snapshot_count = con.execute("SELECT COUNT(*) FROM inventory_snapshots").fetchone()[0]
        con.close()
        expected_count = h.seeded_snapshot_count + 1
        assert snapshot_count == expected_count, (
            f"expected {expected_count} snapshots ({h.seeded_snapshot_count} original + 1 new), "
            f"found {snapshot_count}"
        )

        # Running again against the *same* listing (the new report is now
        # already known) must be a safe no-op -- this is the idempotency
        # guarantee for re-running a refresh with no new data.
        data_after_first_run = h.data_dir_filenames()
        manifest_after_first_run = h.manifest_filenames()
        result2 = refresh.run("full")
        assert result2 == 0, result2
        assert h.data_dir_filenames() == data_after_first_run, "second run must not change db/data/ further"
        assert h.manifest_filenames() == manifest_after_first_run, "second run must not change the manifest further"


def case_download_failure_leaves_everything_untouched():
    with Harness() as h:
        h.fake_get(
            LISTING_HTML_WITH_NEW_REPORT,
            download_error=fetch.requests.exceptions.ConnectionError("simulated network failure"),
        )
        before_data = h.data_dir_filenames()
        before_manifest = h.manifest_filenames()

        result = refresh.run("full")

        assert result == 1, result
        assert h.data_dir_filenames() == before_data, "a download failure must not leave a partial file"
        assert h.manifest_filenames() == before_manifest, "a download failure must not change the manifest"
        assert not h.database_path.exists(), "a download failure must not create/replace the live database"
        assert not h.refreshing_path.exists(), "a download failure must not leave a temp database behind"


def case_corrupt_download_fails_build_and_rolls_back():
    with Harness() as h:
        h.fake_get(LISTING_HTML_WITH_NEW_REPORT, download_content=b"this is not a real xlsx file")
        before_data = h.data_dir_filenames()
        before_manifest = h.manifest_filenames()

        result = refresh.run("full")

        assert result == 1, result
        assert h.data_dir_filenames() == before_data, "a build failure must remove the bad downloaded file"
        assert h.manifest_filenames() == before_manifest, "a build failure must not change the manifest"
        assert not h.database_path.exists(), "a build failure must not create/replace the live database"
        assert not h.refreshing_path.exists(), "a build failure must not leave a temp database behind"


def case_discovery_failure_touches_nothing():
    with Harness() as h:
        h.fake_get("<html><body>no reports here, USCIS changed their page</body></html>")
        before_data = h.data_dir_filenames()
        before_manifest = h.manifest_filenames()

        result = refresh.run("full")

        assert result == 1, result
        assert h.data_dir_filenames() == before_data
        assert h.manifest_filenames() == before_manifest
        assert not h.database_path.exists()


CASES = [
    case_dry_run_no_new_reports_is_noop_and_idempotent,
    case_validate_only_new_report_builds_but_does_not_promote,
    case_full_refresh_promotes_and_second_run_is_idempotent,
    case_download_failure_leaves_everything_untouched,
    case_corrupt_download_fails_build_and_rolls_back,
    case_discovery_failure_touches_nothing,
]


def run():
    failures = []
    for case in CASES:
        try:
            case()
            print(f"[PASS] {case.__name__}")
        except Exception as exc:  # noqa: BLE001 -- intentionally broad: report and keep testing remaining cases
            print(f"[FAIL] {case.__name__}: {exc}")
            failures.append(case.__name__)

    print()
    if failures:
        print(f"{len(failures)} of {len(CASES)} case(s) FAILED: {failures}")
        raise SystemExit(1)
    print(f"All {len(CASES)} case(s) PASSED.")


if __name__ == "__main__":
    run()
