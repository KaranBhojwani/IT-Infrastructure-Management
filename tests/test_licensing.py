# tests/test_licensing.py
import sys, os
# make sure project root is importable so `from app import app` works in CI
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from unittest.mock import patch, MagicMock
from app import app


@patch("app.get_db_connection")
def test_manage_licenses_admin_can_view_list(mock_get_db):
    """
    GIVEN an admin user is logged in
    WHEN the admin accesses /manage_licenses
    THEN the page should load successfully and show the license table.
    """
    # --- prepare mock DB/cursor ---
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    # Provide sample license rows as dicts (cursor.fetchall will return these)
    sample_licenses = [
        {
            'license_id': 1,
            'software_name': 'Microsoft Office',
            'license_key': 'OFFICE-XXXX',
            'license_type': 'Subscription',
            'total_seats': 2,
            'used_seats': 1,
            'expiry_date': '2026-01-01',
            'vendor_name': 'Microsoft',
            'created_at': '2025-11-11 17:04:39'
        }
    ]

    # Mock behavior: cursor() -> mock_cursor, fetchall() -> sample_licenses
    mock_cursor.fetchall.return_value = sample_licenses
    mock_conn.cursor.return_value = mock_cursor
    mock_get_db.return_value = mock_conn

    client = app.test_client()

    # Mock admin login session
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["username"] = "admin1"
        sess["role"] = "admin"

    response = client.get("/manage_licenses")
    assert response.status_code == 200

    html = response.data.decode()

    # Basic structure checks
    assert "<table" in html and "</table>" in html

    # Check that license data from mock is rendered
    assert "Microsoft Office" in html
    assert "OFFICE-XXXX" in html

    # Template header check (accept either exact header or simpler text)
    assert "Software Name" in html or "Software" in html
