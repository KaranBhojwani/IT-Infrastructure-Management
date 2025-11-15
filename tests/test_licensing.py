import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from unittest.mock import patch, MagicMock
import pytest
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["SECRET_KEY"] = "testsecret"
    with app.test_client() as client:
        yield client


# ---------------------------------------------------------
# TEST 1 — Admin can view the license list page
# ---------------------------------------------------------
@patch("app.get_db_connection")
def test_manage_licenses_admin_can_view_list(mock_get_db, client):
    """
    GIVEN an admin user logged in
    WHEN they GET /manage_licenses
    THEN the page renders with license list data.
    """

    # --- mock connection + cursor ---
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    # sample fake DB row
    mock_cursor.fetchall.return_value = [
        {
            'license_id': 1,
            'software_name': 'Microsoft Office',
            'license_key': 'OFFICE-XXXX',
            'license_type': 'Subscription',
            'total_seats': 2,
            'used_seats': 1,
            'expiry_date': '2026-01-01',
            'vendor_name': 'Microsoft',
            'created_at': '2025-11-11'
        }
    ]

    mock_conn.cursor.return_value = mock_cursor
    mock_get_db.return_value = mock_conn

    # admin session
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["username"] = "admin1"
        sess["role"] = "admin"

    # call route
    response = client.get("/manage_licenses")
    assert response.status_code == 200

    html = response.data.decode()

    # assert content loaded
    assert "Microsoft Office" in html
