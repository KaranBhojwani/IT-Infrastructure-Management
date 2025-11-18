# tests/test_integration.py
import pytest
from unittest.mock import MagicMock, patch
from app import app


@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'integration'
    with app.test_client() as client:
        yield client


# ----------------------------------------------------------------------
# INTEGRATION TEST 1:
# Full login → dashboard redirect → template render
# ----------------------------------------------------------------------
@patch("app.get_db_connection")
def test_integration_login_to_admin_dashboard(mock_db, client):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    # Return password hash as STRING (your code expects .encode())
    mock_cursor.fetchone.return_value = {
        "user_id": 1,
        "username": "admin",
        "password_hash": "$2b$12$abcdefghijklmnopqrstuvwxzyabcdefghi",
        "role": "admin",
    }

    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    with patch("bcrypt.checkpw", return_value=True):
        resp = client.post(
            "/login",
            data={"username": "admin", "password": "pass"},
            follow_redirects=False
        )

    assert resp.status_code == 302
    assert "/admin/dashboard" in resp.headers["Location"]


# ----------------------------------------------------------------------
# INTEGRATION TEST 2:
# Admin dashboard loads (session + template)
# ----------------------------------------------------------------------
def test_integration_admin_dashboard_access(client):
    with client.session_transaction() as s:
        s["user_id"] = 1
        s["username"] = "admin"
        s["role"] = "admin"

    resp = client.get("/admin/dashboard")
    assert resp.status_code == 200
    assert b"Dashboard" in resp.data or b"Admin" in resp.data


# ----------------------------------------------------------------------
# INTEGRATION TEST 3:
# /manage_licenses page loads with mocked DB and real template
# ----------------------------------------------------------------------
@patch("app.get_db_connection")
def test_integration_manage_licenses_view(mock_db, client):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    mock_cursor.fetchall.return_value = [
        {
            "license_id": 5,
            "software_name": "TestSoft",
            "license_key": "ABC",
            "license_type": "Subscription",
            "total_seats": 10,
            "used_seats": 2,
            "expiry_date": "2030-01-01"
        }
    ]

    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    with client.session_transaction() as s:
        s["user_id"] = 1
        s["username"] = "admin"
        s["role"] = "admin"

    resp = client.get("/manage_licenses")
    assert resp.status_code == 200
    assert b"TestSoft" in resp.data



# ----------------------------------------------------------------------
# INTEGRATION TEST 4:
# Compliance Scan page → template + flashing
# ----------------------------------------------------------------------
@patch("app.run_compliance_scan")
def test_integration_compliance_scan_page(mock_scan, client):
    mock_scan.return_value = {
        "violations": [],
        "timestamp": "2025-11-16 10:00:00"
    }

    with client.session_transaction() as s:
        s["user_id"] = 1
        s["username"] = "admin"
        s["role"] = "admin"

    resp = client.get("/admin/compliance_scan")
    assert resp.status_code == 200
    assert b"Compliance" in resp.data


# ----------------------------------------------------------------------
# INTEGRATION TEST 5:
# Check expiry → calls notify + renders dashboard
# ----------------------------------------------------------------------
@patch("app.run_expiry_check")
def test_integration_expiry_check(mock_notify, client):
    mock_notify.return_value = [
        {"license_id": 1, "title": "Expiry", "message": "Expiring Soon!"}
    ]

    with client.session_transaction() as s:
        s["user_id"] = 1
        s["username"] = "admin"
        s["role"] = "admin"

    resp = client.get("/admin/check_expiry", follow_redirects=True)
    assert resp.status_code == 200
    assert b"expiring" in resp.data.lower()
