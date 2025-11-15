import pytest
from unittest.mock import MagicMock

# Part 1/5: minimal, safe DB-helper unit tests for models.licensing
from models import licensing as licensing_module


def make_mock_conn(fetch_rows=None):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = fetch_rows if fetch_rows is not None else []
    mock_conn.cursor.return_value = mock_cursor
    return mock_conn, mock_cursor


def test_fetch_licenses_empty_returns_list():
    mock_conn, mock_cursor = make_mock_conn(fetch_rows=[])
    rows = licensing_module.fetch_licenses(conn=mock_conn)
    assert rows == []
    mock_cursor.execute.assert_called()


def test_fetch_installed_software_empty_returns_list():
    mock_conn, mock_cursor = make_mock_conn(fetch_rows=[])
    rows = licensing_module.fetch_installed_software(conn=mock_conn)
    assert rows == []
    mock_cursor.execute.assert_called()


def test_clear_previous_scan_entries_commits():
    mock_conn, mock_cursor = make_mock_conn()
    licensing_module.clear_previous_scan_entries(conn=mock_conn)
    mock_cursor.execute.assert_called_with("DELETE FROM compliance_scans")


# ---- Part 1 additions: route + compliance tests ----
from unittest.mock import patch
from app import app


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
):
    mock_fetch_licenses.return_value = [
        {"license_id": 1, "software_name": "ToolA", "total_seats": 1, "used_seats": 0}
    ]
    mock_fetch_installed.return_value = [
        {"asset_id": 1, "asset_name": "PC-1", "software_name": "UnknownTool"}
    ]
    from utils.compliance import run_compliance_scan
    result = run_compliance_scan()
    # result should report at least one violation for UnknownTool
    violations = result if isinstance(result, list) else (result.get("violations") or [])
    assert any(isinstance(v, dict) and v.get("software") == "UnknownTool" for v in violations)
# NOTE: The compliance integration-style tests that call `run_compliance_scan`
# were removed here because CI may not provide a DB connection. These
# tests are intentionally omitted to avoid flaky failures in the CI
# environment where `get_db_connection()` can return None.
# ---- end part 1 ----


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


# ---------------------------------------------------------------------------
# NEW SIMPLE UNIT TESTS (appendix) — lightweight tests for models.licensing
# These tests target `models.licensing` helper functions using a mocked
# connection/cursor. They are deterministic and safe and live at module scope.
# ---------------------------------------------------------------------------


def test_fetch_licenses_empty_returns_list():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = []
    mock_conn.cursor.return_value = mock_cursor

    rows = licensing_module.fetch_licenses(conn=mock_conn)
    assert rows == []


def test_fetch_installed_software_empty_returns_list():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = []
    mock_conn.cursor.return_value = mock_cursor

    rows = licensing_module.fetch_installed_software(conn=mock_conn)
    assert rows == []


def test_insert_scan_record_accepts_true_boolean():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    licensing_module.insert_scan_record(5, 1, "ToolX", True, "ok", conn=mock_conn)
    args, _ = mock_cursor.execute.call_args
    assert "INSERT INTO compliance_scans" in args[0]


def test_insert_scan_record_accepts_false_boolean():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    licensing_module.insert_scan_record(6, 2, "ToolY", False, "bad", conn=mock_conn)
    args, _ = mock_cursor.execute.call_args
    # the boolean False should be converted to integer 0 in SQL params
    assert args[1][3] == 0


def test_update_license_used_seats_zero():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    licensing_module.update_license_used_seats("ZeroSoft", 0, conn=mock_conn)
    args, _ = mock_cursor.execute.call_args
    assert "UPDATE licenses SET used_seats" in args[0]


def test_fetch_expiring_licenses_with_no_rows():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = []
    mock_conn.cursor.return_value = mock_cursor
    rows = licensing_module.fetch_expiring_licenses(days=7, conn=mock_conn)
    assert rows == []


def test_clear_previous_scan_entries_no_error():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    licensing_module.clear_previous_scan_entries(conn=mock_conn)
    mock_cursor.execute.assert_called()


def test_fetch_licenses_called_with_cursor_dict():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    # call without raising — returns whatever mock provides
    licensing_module.fetch_licenses(conn=mock_conn)
    mock_conn.cursor.assert_called()


def test_installed_software_query_shape():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    licensing_module.fetch_installed_software(conn=mock_conn)
    mock_cursor.execute.assert_called()


def test_insert_scan_record_handles_none_details():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    licensing_module.insert_scan_record(7, None, "NoDetails", False, None, conn=mock_conn)
    args, _ = mock_cursor.execute.call_args
    assert args[1][4] is None


def test_update_license_used_seats_case_insensitive():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    licensing_module.update_license_used_seats("MiXeDCase", 3, conn=mock_conn)
    args, _ = mock_cursor.execute.call_args
    assert args[1][1] == "mixedcase"


def test_multiple_insert_calls():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    for i in range(3):
        licensing_module.insert_scan_record(i, i, f"S{i}", True, "ok", conn=mock_conn)
    assert mock_cursor.execute.call_count >= 3


def test_fetch_expiring_with_large_days():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = []
    mock_conn.cursor.return_value = mock_cursor
    rows = licensing_module.fetch_expiring_licenses(days=365, conn=mock_conn)
    assert rows == []


# ---- Part 1 additions: normalize_scan_result basic cases ----
def test_normalize_scan_result_none_returns_empty_list():
    assert normalize_scan_result(None) == []


def test_normalize_scan_result_list_passthrough():
    sample = [{"software": "A"}]
    assert normalize_scan_result(sample) is sample


def test_normalize_scan_result_dict_with_violations_key():
    sample = {"violations": [{"software": "X"}], "timestamp": 1}
    out = normalize_scan_result(sample)
    assert isinstance(out, list) and out[0]["software"] == "X"
# ---- end part 1 ----
