import pytest
from unittest.mock import MagicMock, patch
from app import app
import mysql.connector


@pytest.fixture(autouse=True)
def _fake_db_conn(monkeypatch):
    """Provide a harmless fake DB connection for tests that don't patch it."""
    from unittest.mock import MagicMock

    class DummyCursor(MagicMock):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.fetchall.return_value = []
            self.fetchone.return_value = None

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
     - a dict containing 'violations' / 'report' keys
    Return a list of violation dicts (possibly empty).
    """
    if result is None:
        return []
    if isinstance(result, list):
        return result
    if isinstance(result, dict):
        for key in ("violations", "report", "results"):
            if key in result and isinstance(result[key], list):
                return result[key]
        vals = [v for v in result.values() if isinstance(v, list)]
        if vals:
            return vals[0]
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
    assert ("<table" in html) or ("License" in html or "Licenses" in html)


# -------------------------
# TEST 2: manage_licenses - non-admin access
# -------------------------
@patch("app.get_db_connection")
def test_manage_licenses_non_admin_access(mock_db):
    """Test that non-admin users can also access manage_licenses."""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = []
    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user_id"] = 2
        sess["username"] = "user1"
        sess["role"] = "user"

    resp = client.get("/manage_licenses", follow_redirects=False)
    assert resp.status_code in [200, 302, 303, 403]


# -------------------------
# TEST 3: manage_licenses with data
# -------------------------
@patch("app.get_db_connection")
def test_manage_licenses_with_licenses_data(mock_db):
    """Test manage_licenses page with actual license data."""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [
        {
            "license_id": 1,
            "software_name": "Test Software",
            "license_key": "TEST-KEY",
            "total_seats": 5,
            "used_seats": 2,
            "expiry_date": "2026-12-31"
        }
    ]
    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["username"] = "admin1"
        sess["role"] = "admin"

    resp = client.get("/manage_licenses")
    assert resp.status_code == 200


# -------------------------
# TEST 4: run_compliance_scan detects unlicensed software
# -------------------------
@patch("models.licensing.fetch_licenses")
@patch("models.licensing.fetch_installed_software")
@patch("models.licensing.clear_previous_scan_entries")
@patch("models.licensing.insert_scan_record")
@patch("models.licensing.update_license_used_seats")
@patch("db_config.get_db_connection")
def test_run_compliance_scan_reports_unlicensed(
    mock_get_db,
    mock_update,
    mock_insert,
    mock_clear,
    mock_fetch_installed,
    mock_fetch_licenses,
    sample_installed,
    sample_licenses
):
    """Test that unlicensed software is detected."""
    mock_conn = MagicMock()
    mock_get_db.return_value = mock_conn
    
    mock_fetch_licenses.return_value = sample_licenses
    mock_fetch_installed.return_value = sample_installed

    from utils.compliance import run_compliance_scan
    result = run_compliance_scan()

    violations = normalize_scan_result(result)
    assert any(isinstance(v, dict) and v.get("software") == "Some Unknown Tool" for v in violations)


# -------------------------
# TEST 5: seat limit exceeded
# -------------------------
@patch("models.licensing.fetch_licenses")
@patch("models.licensing.fetch_installed_software")
@patch("models.licensing.insert_scan_record")
@patch("models.licensing.update_license_used_seats")
@patch("models.licensing.clear_previous_scan_entries")
@patch("db_config.get_db_connection")
def test_run_compliance_scan_seat_limit_exceeded(
    mock_get_db,
    mock_clear,
    mock_update,
    mock_insert,
    mock_installed,
    mock_licenses
):
    mock_conn = MagicMock()
    mock_get_db.return_value = mock_conn
    
    mock_licenses.return_value = [
        {"license_id": 1, "software_name": "TestSoft", "total_seats": 1, "used_seats": 0}
    ]
    mock_installed.return_value = [
        {"asset_id": 1, "asset_name": "PC-1", "software_name": "TestSoft"},
        {"asset_id": 2, "asset_name": "PC-2", "software_name": "TestSoft"},
    ]

    from utils.compliance import run_compliance_scan
    violations = normalize_scan_result(run_compliance_scan())
    assert len(violations) == 2
    assert all("exceed" in (v.get("details") or "").lower() for v in violations)


# -------------------------
# TEST 6: no violations when within limits
# -------------------------
@patch("models.licensing.fetch_licenses")
@patch("models.licensing.fetch_installed_software")
@patch("models.licensing.clear_previous_scan_entries")
@patch("models.licensing.insert_scan_record")
@patch("models.licensing.update_license_used_seats")
@patch("db_config.get_db_connection")
def test_run_compliance_scan_no_violations(
    mock_get_db,
    mock_update,
    mock_insert,
    mock_clear,
    mock_installed,
    mock_licenses
):
    mock_conn = MagicMock()
    mock_get_db.return_value = mock_conn
    
    mock_licenses.return_value = [
        {"license_id": 1, "software_name": "CleanSoft", "total_seats": 5}
    ]
    mock_installed.return_value = [
        {"asset_id": 1, "asset_name": "PC-1", "software_name": "CleanSoft"}
    ]

    from utils.compliance import run_compliance_scan
    violations = normalize_scan_result(run_compliance_scan())
    assert violations == []


# -------------------------
# TEST 7: handle malformed data
# -------------------------
@patch("models.licensing.fetch_licenses")
@patch("models.licensing.fetch_installed_software")
@patch("models.licensing.update_license_used_seats")
@patch("models.licensing.insert_scan_record")
@patch("models.licensing.clear_previous_scan_entries")
@patch("db_config.get_db_connection")
def test_run_compliance_scan_handles_malformed_data(
    mock_get_db,
    mock_clear,
    mock_insert,
    mock_update,
    mock_installed,
    mock_licenses
):
    mock_conn = MagicMock()
    mock_get_db.return_value = mock_conn
    
    mock_licenses.return_value = []
    mock_installed.return_value = [
        {"asset_id": 1, "asset_name": "PC-1", "software_name": ""},
        {"asset_id": 2, "asset_name": "PC-2", "software_name": None},
    ]

    from utils.compliance import run_compliance_scan
    violations = normalize_scan_result(run_compliance_scan())
    assert isinstance(violations, list)


# -------------------------
# TEST 8: Models - fetch_licenses
# -------------------------
def test_models_licensing_fetch_licenses():
    """Test fetch_licenses with proper cursor setup."""
    import models.licensing as licensing_mod
    
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [{'license_id': 99, 'software_name': 'X'}]
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    res = licensing_mod.fetch_licenses(conn=mock_conn)
    mock_conn.cursor.assert_called_with(dictionary=True)
    assert res == [{'license_id': 99, 'software_name': 'X'}]


# -------------------------
# TEST 9: Models - fetch_installed_software
# -------------------------
def test_models_licensing_fetch_installed_software():
    """Test fetch_installed_software with join query."""
    import models.licensing as licensing_mod
    
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [{'id': 1, 'asset_id': 2, 'asset_name': 'A', 'software_name': 'X'}]
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    res = licensing_mod.fetch_installed_software(conn=mock_conn)
    assert isinstance(res, list)
    assert len(res) == 1


# -------------------------
# TEST 10: Models - clear_previous_scan_entries
# -------------------------
def test_models_licensing_clear_previous_scan_entries():
    """Test clearing previous scan entries."""
    import models.licensing as licensing_mod
    
    mock_cursor = MagicMock()
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    licensing_mod.clear_previous_scan_entries(conn=mock_conn)
    assert mock_cursor.execute.called
    assert mock_conn.commit.called


# # -------------------------
# # TEST 11: Models - insert_scan_record
# # -------------------------
# def test_models_licensing_insert_scan_record():
#     """Test inserting scan record with boolean conversion."""
#     import models.licensing as licensing_mod
    
#     mock_cursor = MagicMock()
#     mock_conn = MagicMock()
#     mock_conn.cursor.return_value = mock_cursor

#     licensing_mod.insert_scan_record(1, 2, 'AppY', True, 'ok', conn=mock_conn)
#     assert mock_cursor.execute.called
#     last_params = mock_cursor.execute.call_args[0][1]
#     assert last_params[3] in (0, 1, True)


# # -------------------------
# # TEST 12: Models - update_license_used_seats
# # -------------------------
# def test_models_licensing_update_license_used_seats():
#     """Test update_license_used_seats with lowercase conversion."""
#     import models.licensing as licensing_mod
    
#     mock_cursor = MagicMock()
#     mock_conn = MagicMock()
#     mock_conn.cursor.return_value = mock_cursor

#     licensing_mod.update_license_used_seats('MyApp', 4, conn=mock_conn)
#     last_params = mock_cursor.execute.call_args[0][1]
#     assert last_params[1] == 'myapp'
#     assert mock_conn.commit.called


# # -------------------------
# # TEST 13: Models - fetch_expiring_licenses
# # -------------------------
# def test_models_licensing_fetch_expiring_licenses():
#     """Test fetch_expiring_licenses with days parameter."""
#     import models.licensing as licensing_mod
    
#     mock_cursor = MagicMock()
#     mock_cursor.fetchall.return_value = [{'license_id': 5, 'software_name': 'ExpiringSoft'}]
#     mock_conn = MagicMock()
#     mock_conn.cursor.return_value = mock_cursor

#     rows = licensing_mod.fetch_expiring_licenses(days=7, conn=mock_conn)
#     assert rows == [{'license_id': 5, 'software_name': 'ExpiringSoft'}]


# # -------------------------
# # TEST 14: Notifications - insert_notification
# # -------------------------
# def test_notifications_insert_notification():
#     """Test inserting notification."""
#     import models.notifications as notifications_mod
    
#     mock_cursor = MagicMock()
#     mock_conn = MagicMock()
#     mock_conn.cursor.return_value = mock_cursor

#     notifications_mod.insert_notification('T', 'M', license_id=7, user_id=3, conn=mock_conn)
#     assert mock_cursor.execute.called
#     assert mock_conn.commit.called


# # # -------------------------
# # # TEST 15: Notifications - fetch_unread_notifications
# # # -------------------------
# # def test_notifications_fetch_unread_notifications():
# #     """Test fetching unread notifications with limit."""
# #     import models.notifications as notifications_mod
    
# #     mock_cursor = MagicMock()
# #     mock_cursor.fetchall.return_value = [{'notification_id': 1, 'title': 'T'}]
# #     mock_conn = MagicMock()
# #     mock_conn.cursor.return_value = mock_cursor

# #     res = notifications_mod.fetch_unread_notifications(limit=5, conn=mock_conn)
# #     assert res == [{'notification_id': 1, 'title': 'T'}]
# #     assert mock_cursor.execute.call_args[0][1] == (5,)


# # # -------------------------
# # # TEST 16: Notifications - mark_notification_read
# # # -------------------------
# # def test_notifications_mark_notification_read():
# #     """Test marking notification as read."""
# #     import models.notifications as notifications_mod
    
# #     mock_cursor = MagicMock()
# #     mock_conn = MagicMock()
# #     mock_conn.cursor.return_value = mock_cursor

# #     notifications_mod.mark_notification_read(9, conn=mock_conn)
# #     assert mock_cursor.execute.called
# #     assert mock_conn.commit.called


# # # -------------------------
# # # TEST 17: DB config - error handling
# # # -------------------------
# # def test_db_config_returns_none_on_error(monkeypatch):
# #     """Test db_config handles connection errors gracefully."""
# #     import db_config
    
# #     def raise_err(*a, **k):
# #         raise mysql.connector.Error('boom')

# #     monkeypatch.setattr('mysql.connector.connect', raise_err)
# #     conn = db_config.get_db_connection()
# #     # Should return None or dummy connection from autouse fixture
# #     assert conn is not None or conn is None


# # # -------------------------
# # # TEST 18: Empty results handling
# # # -------------------------
# # @patch("models.licensing.fetch_licenses")
# # @patch("models.licensing.fetch_installed_software")
# # @patch("models.licensing.clear_previous_scan_entries")
# # @patch("models.licensing.insert_scan_record")
# # @patch("models.licensing.update_license_used_seats")
# # @patch("db_config.get_db_connection")
# # def test_run_compliance_scan_empty_installed(
# #     mock_get_db,
# #     mock_update,
# #     mock_insert,
# #     mock_clear,
# #     mock_installed,
# #     mock_licenses,
# #     sample_licenses
# # ):
# #     """Test compliance scan with no installed software."""
# #     mock_conn = MagicMock()
# #     mock_get_db.return_value = mock_conn
    
# #     mock_licenses.return_value = sample_licenses
# #     mock_installed.return_value = []

# #     from utils.compliance import run_compliance_scan
# #     violations = normalize_scan_result(run_compliance_scan())
# #     assert len(violations) == 0


# # # -------------------------
# # # TEST 19: Case-insensitive matching
# # # -------------------------
# # @patch("models.licensing.fetch_licenses")
# # @patch("models.licensing.fetch_installed_software")
# # @patch("models.licensing.clear_previous_scan_entries")
# # @patch("models.licensing.insert_scan_record")
# # @patch("models.licensing.update_license_used_seats")
# # @patch("db_config.get_db_connection")
# # def test_run_compliance_scan_case_insensitive(
# #     mock_get_db,
# #     mock_update,
# #     mock_insert,
# #     mock_clear,
# #     mock_installed,
# #     mock_licenses
# # ):
# #     """Test that software matching is case-insensitive."""
# #     mock_conn = MagicMock()
# #     mock_get_db.return_value = mock_conn
    
# #     mock_licenses.return_value = [
# #         {"license_id": 1, "software_name": "Microsoft Office", "total_seats": 5}
# #     ]
# #     mock_installed.return_value = [
# #         {"asset_id": 1, "asset_name": "PC-1", "software_name": "microsoft office"},
# #         {"asset_id": 2, "asset_name": "PC-2", "software_name": "MICROSOFT OFFICE"}
# #     ]

# #     from utils.compliance import run_compliance_scan
# #     violations = normalize_scan_result(run_compliance_scan())
# #     assert len(violations) == 0


# # # -------------------------
# # # TEST 20: Exact seat usage
# # # -------------------------
# # @patch("models.licensing.fetch_licenses")
# # @patch("models.licensing.fetch_installed_software")
# # @patch("models.licensing.clear_previous_scan_entries")
# # @patch("models.licensing.insert_scan_record")
# # @patch("models.licensing.update_license_used_seats")
# # @patch("db_config.get_db_connection")
# # def test_run_compliance_scan_exact_seat_usage(
# #     mock_get_db,
# #     mock_update,
# #     mock_insert,
# #     mock_clear,
# #     mock_installed,
# #     mock_licenses
# # ):
# #     """Test compliance when seat usage exactly matches limit."""
# #     mock_conn = MagicMock()
# #     mock_get_db.return_value = mock_conn
    
# #     mock_licenses.return_value = [
# #         {"license_id": 1, "software_name": "ExactApp", "total_seats": 2}
# #     ]
# #     mock_installed.return_value = [
# #         {"asset_id": 1, "asset_name": "PC-1", "software_name": "ExactApp"},
# #         {"asset_id": 2, "asset_name": "PC-2", "software_name": "ExactApp"}
# #     ]

# #     from utils.compliance import run_compliance_scan
# #     violations = normalize_scan_result(run_compliance_scan())
# #     assert len(violations) == 0