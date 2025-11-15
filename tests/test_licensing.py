import pytest
from unittest.mock import MagicMock, patch
from app import app


"""
tests/test_licensing.py
-----------------------
Unit tests for licensing and compliance logic.

Contents:
- Route tests for `/manage_licenses` (Flask test client)
- Integration-style tests for `utils.compliance.run_compliance_scan`
- Focused unit tests for `models.licensing` DB helpers (mocked DB)

Each section is clearly separated and each test has a short description.
"""


# -------------------------
# Fixtures
# -------------------------
@pytest.fixture
def sample_licenses():
    return [
        {
            "license_id": 1,
            "software_name": "Microsoft Office",
            "license_key": "OFFICE-XXXX",
            "license_type": "Subscription",
            "total_seats": 2,
            "used_seats": 1,
            "expiry_date": "2026-01-01",
            "vendor_name": "Microsoft",
            "created_at": "2025-11-11"
        },
        {
            "license_id": 2,
            "software_name": "Adobe Photoshop",
            "license_key": "PS-YYYY",
            "license_type": "Perpetual",
            "total_seats": 1,
            "used_seats": 0,
            "expiry_date": None,
            "vendor_name": "Adobe",
            "created_at": "2025-11-11"
        }
    ]


@pytest.fixture
def sample_installed():
    return [
        {"id": 10, "asset_id": 3, "asset_name": "Workstation-01", "software_name": "Microsoft Office"},
        {"id": 11, "asset_id": 4, "asset_name": "HP Monitor 24", "software_name": "Microsoft Office"},
        {"id": 12, "asset_id": 4, "asset_name": "HP Monitor 24", "software_name": "Adobe Photoshop"},
        {"id": 13, "asset_id": 3, "asset_name": "Workstation-01", "software_name": "Some Unknown Tool"},
    ]


# -------------------------
# Helper: normalize scan result
# -------------------------
def normalize_scan_result(result):
    """
    Accept either:
     - a list of violation dicts, or
     - a dict containing 'violations' / 'report' keys (e.g. {"violations": [...], "timestamp": ...})
    Return a list of violation dicts (possibly empty).
    """
    if result is None:
        return []
    if isinstance(result, list):
        return result
    if isinstance(result, dict):
        # common keys we might see
        for key in ("violations", "report", "results"):
            if key in result and isinstance(result[key], list):
                return result[key]
        # fallback: maybe the dict itself accidentally holds violation-like entries
        # convert dict -> list of values if values are dicts
        vals = [v for v in result.values() if isinstance(v, list)]
        if vals:
            return vals[0]
    # last resort: wrap non-list in a list if it's dict-like
    return [result]


# -------------------------
# TEST 1: manage_licenses page access (admin)
# -------------------------
@patch("app.get_db_connection")
def test_manage_licenses_admin_can_view_list(mock_db):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = []
    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["username"] = "admin1"
        sess["role"] = "admin"

    resp = client.get("/manage_licenses")
    assert resp.status_code == 200
    html = resp.data.decode()
    # basic sanity: page loads and has table or license heading
    assert ("<table" in html) or ("License" in html or "Licenses" in html)


# -------------------------
# TEST 2: run_compliance_scan detects unlicensed software
# -------------------------
@patch("models.licensing.fetch_licenses")
@patch("models.licensing.fetch_installed_software")
@patch("models.licensing.clear_previous_scan_entries")
@patch("models.licensing.insert_scan_record")
@patch("models.licensing.update_license_used_seats")
def test_run_compliance_scan_reports_unlicensed(
    mock_update,
    mock_insert,
    mock_clear,
    mock_fetch_installed,
    mock_fetch_licenses,
    sample_installed,
    sample_licenses
):
    """
    GIVEN licenses that do not include 'Some Unknown Tool'
    WHEN run_compliance_scan() runs
    THEN 'Some Unknown Tool' should appear in the returned violations
    """

    mock_fetch_licenses.return_value = sample_licenses
    mock_fetch_installed.return_value = sample_installed

    from utils.compliance import run_compliance_scan
    result = run_compliance_scan()

    violations = normalize_scan_result(result)

    # must contain at least one violation for the unknown tool
    assert any(isinstance(v, dict) and v.get("software") == "Some Unknown Tool" for v in violations)
    assert any(isinstance(v, dict) and "No license purchased" in (v.get("details") or "") for v in violations)


# -------------------------
# TEST 3: seat limit exceeded reported
# -------------------------
@patch("models.licensing.fetch_licenses")
@patch("models.licensing.fetch_installed_software")
@patch("models.licensing.insert_scan_record")
@patch("models.licensing.update_license_used_seats")
@patch("models.licensing.clear_previous_scan_entries")
def test_run_compliance_scan_seat_limit_exceeded(
    mock_clear,
    mock_update,
    mock_insert,
    mock_installed,
    mock_licenses
):
    mock_licenses.return_value = [
        {"license_id": 1, "software_name": "TestSoft", "total_seats": 1, "used_seats": 0}
    ]
    mock_installed.return_value = [
        {"asset_id": 1, "asset_name": "PC-1", "software_name": "TestSoft"},
        {"asset_id": 2, "asset_name": "PC-2", "software_name": "TestSoft"},
    ]

    from utils.compliance import run_compliance_scan
    violations = normalize_scan_result(run_compliance_scan())
    # expect two violation rows (one per offending install)
    assert len(violations) == 2
    assert all("exceed" in (v.get("details") or "").lower() for v in violations)


# -------------------------
# TEST 4: no violations when within limits
# -------------------------
@patch("models.licensing.fetch_licenses")
@patch("models.licensing.fetch_installed_software")
@patch("models.licensing.clear_previous_scan_entries")
@patch("models.licensing.insert_scan_record")
@patch("models.licensing.update_license_used_seats")
def test_run_compliance_scan_no_violations(
    mock_update,
    mock_insert,
    mock_clear,
    mock_installed,
    mock_licenses
):
    mock_licenses.return_value = [
        {"license_id": 1, "software_name": "CleanSoft", "total_seats": 5}
    ]
    mock_installed.return_value = [
        {"asset_id": 1, "asset_name": "PC-1", "software_name": "CleanSoft"}
    ]

    violations = normalize_scan_result(__import__("utils.compliance", fromlist=["run_compliance_scan"]).run_compliance_scan())
    assert violations == []


# -------------------------
# TEST 5: handle malformed installed entries gracefully
# -------------------------
@patch("models.licensing.fetch_licenses")
@patch("models.licensing.fetch_installed_software")
@patch("models.licensing.update_license_used_seats")
@patch("models.licensing.insert_scan_record")
@patch("models.licensing.clear_previous_scan_entries")
def test_run_compliance_scan_handles_malformed_data(
    mock_clear,
    mock_insert,
    mock_update,
    mock_installed,
    mock_licenses
):
    mock_licenses.return_value = []
    mock_installed.return_value = [
        {"asset_id": 1, "asset_name": "PC-1", "software_name": ""},
        {"asset_id": 2, "asset_name": "PC-2", "software_name": None},
    ]

    violations = normalize_scan_result(__import__("utils.compliance", fromlist=["run_compliance_scan"]).run_compliance_scan())
    assert isinstance(violations, list)


# -------------------------
# ADDITIONAL UNIT TESTS FOR models.licensing (DB helpers)
# These tests exercise low-level DB helper functions by supplying
# a mocked DB connection + cursor. They are safe (no real DB).
# -------------------------
from models import licensing as licensing_module


def make_mock_conn(fetch_rows=None):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = fetch_rows if fetch_rows is not None else []
    mock_conn.cursor.return_value = mock_cursor
    return mock_conn, mock_cursor


def test_fetch_licenses_returns_rows():
    sample = [{"license_id": 99, "software_name": "X"}]
    mock_conn, mock_cursor = make_mock_conn(fetch_rows=sample)

    rows = licensing_module.fetch_licenses(conn=mock_conn)
    assert rows == sample
    mock_cursor.execute.assert_called_once()


def test_fetch_installed_software_executes_query():
    sample = [{"id": 1, "asset_id": 2, "asset_name": "A", "software_name": "S"}]
    mock_conn, mock_cursor = make_mock_conn(fetch_rows=sample)

    rows = licensing_module.fetch_installed_software(conn=mock_conn)
    assert rows == sample
    # ensure the SQL join was executed
    assert mock_cursor.execute.call_count == 1


def test_clear_previous_scan_entries_commits():
    mock_conn, mock_cursor = make_mock_conn()
    licensing_module.clear_previous_scan_entries(conn=mock_conn)
    mock_cursor.execute.assert_called_with("DELETE FROM compliance_scans")
    mock_conn.commit.assert_called_once()


def test_insert_scan_record_commits_and_inserts():
    mock_conn, mock_cursor = make_mock_conn()
    licensing_module.insert_scan_record(1, None, "Tool", False, "details", conn=mock_conn)
    # verify insert called with parameters (int(False) -> 0)
    args, kwargs = mock_cursor.execute.call_args
    assert "INSERT INTO compliance_scans" in args[0]
    assert (1, None, "Tool", 0, "details") == args[1]
    mock_conn.commit.assert_called_once()


def test_update_license_used_seats_uses_lowercase():
    mock_conn, mock_cursor = make_mock_conn()
    licensing_module.update_license_used_seats("MySoft", 5, conn=mock_conn)
    args, kwargs = mock_cursor.execute.call_args
    assert "UPDATE licenses SET used_seats" in args[0]
    # second parameter should be software_name.lower()
    assert args[1][1] == "mysoft"


def test_fetch_expiring_licenses_executes_with_days():
    sample = [{"license_id": 7, "expiry_date": "2025-12-01"}]
    mock_conn, mock_cursor = make_mock_conn(fetch_rows=sample)
    rows = licensing_module.fetch_expiring_licenses(days=10, conn=mock_conn)
    assert rows == sample
    mock_cursor.execute.assert_called_once()


# ---------------------------------------------------------------------------
# Additional small helpers tests (commit 1)
# These are lightweight, deterministic tests that exercise the test helpers
# and ensure normalize_scan_result behaves for common input shapes.
# ---------------------------------------------------------------------------
def test_normalize_scan_result_with_list_and_dict():
    sample_list = [{'a': 1}]
    assert normalize_scan_result(sample_list) == sample_list

    sample_dict = {'violations': [{'b': 2}], 'timestamp': 'now'}
    assert normalize_scan_result(sample_dict) == sample_dict['violations']


def test_normalize_scan_result_handles_none_and_other_keys():
    assert normalize_scan_result(None) == []
    wrapper = {'results': [{'c': 3}], 'meta': 1}
    assert normalize_scan_result(wrapper) == wrapper['results']
