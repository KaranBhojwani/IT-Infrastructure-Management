import pytest
from unittest.mock import MagicMock, patch
from app import app


@pytest.fixture(autouse=True)
def _fake_db_conn(monkeypatch):
    """Provide a harmless fake DB connection for tests that don't patch it.

    Many tests call `run_compliance_scan()` which does `get_db_connection()` and
    expects a connection with `cursor()`, `commit()`, and `close()` methods.
    Patch `db_config.get_db_connection` to return a lightweight dummy.
    """
    class DummyCursor(MagicMock):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.fetchall.return_value = []

    class DummyConn:
        def cursor(self, *a, **k):
            return DummyCursor()
        def commit(self):
            return None
        def close(self):
            return None

    monkeypatch.setattr('db_config.get_db_connection', lambda: DummyConn())
    yield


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
# Additional tests to increase coverage for models and db config
# -------------------------
import db_config
import models.licensing as licensing_mod
import models.notifications as notifications_mod
from unittest.mock import MagicMock


def test_models_licensing_db_calls():
    # Prepare a fake cursor and connection
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [{'license_id': 99, 'software_name': 'X'}]
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    # fetch_licenses should use dictionary=True and return rows
    res = licensing_mod.fetch_licenses(conn=mock_conn)
    mock_conn.cursor.assert_called()
    assert res == [{'license_id': 99, 'software_name': 'X'}]

    # fetch_installed_software should call the join query
    mock_cursor.fetchall.return_value = [{'id': 1, 'asset_id': 2, 'asset_name': 'A', 'software_name': 'X'}]
    res2 = licensing_mod.fetch_installed_software(conn=mock_conn)
    assert isinstance(res2, list)

    # clear_previous_scan_entries should delete and commit
    licensing_mod.clear_previous_scan_entries(conn=mock_conn)
    assert mock_cursor.execute.called
    assert mock_conn.commit.called

    # insert_scan_record should insert with int(is_compliant)
    licensing_mod.insert_scan_record(1, 2, 'AppY', True, 'ok', conn=mock_conn)
    assert mock_cursor.execute.called
    # last call parameters should include int for is_compliant
    last_params = mock_cursor.execute.call_args[0][1]
    assert last_params[3] in (0, 1)
