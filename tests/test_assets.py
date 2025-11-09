import os
import sys

# Ensure project root is on sys.path so `from app import app` works during pytest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from unittest.mock import patch, MagicMock
from app import app


# ---------------------------------------------------------
# Pytest fixture: Creates a Flask test client
# ---------------------------------------------------------
@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'testsecret'
    with app.test_client() as client:
        yield client


# ---------------------------------------------------------
# ✅ TC-AM-02 : Update Asset Details (Admin Only)
# ---------------------------------------------------------
@patch("app.get_db_connection")
def test_update_asset_details(mock_db, client):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    # Correct mock data that matches your DB schema
    mock_cursor.fetchone.return_value = {
        'asset_id': 1,
        'asset_name': 'Laptop',
        'asset_type': 'Electronics',
        'assigned_to': 'John',
        'status': 'Active',
        'cost': 800
    }

    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    # Mock admin login
    with client.session_transaction() as sess:
        sess['user_id'] = 1
        sess['username'] = 'AdminUser'
        sess['role'] = 'admin'

    # Send POST update request
    response = client.post(
        '/update_asset/1',
        data={
            'asset_name': 'Updated Laptop',
            'asset_type': 'Electronics',
            'assigned_to': 'John',
            'status': 'In Use',
            'cost': '1200'
        },
        follow_redirects=True
    )

    # ✅ Your flash message contains ✅ so we check partial
    assert b"Asset details updated successfully" in response.data


# ---------------------------------------------------------
# ✅ TC-AM-04 : Search Assets by ID, Type, Owner
# ---------------------------------------------------------
@patch("app.get_db_connection")
def test_search_assets_by_id_type_owner(mock_db, client):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    # Your real DB uses these column names
    all_assets = [
        {
            'asset_id': 1,
            'asset_name': 'Laptop',
            'asset_type': 'Electronics',
            'assigned_to': 'John',
            'status': 'Active',
            'cost': 800
        },
        {
            'asset_id': 2,
            'asset_name': 'Printer',
            'asset_type': 'Electronics',
            'assigned_to': 'Jane',
            'status': 'Active',
            'cost': 400
        }
    ]

    # Simulate filtering logic used by your SQL LIKE query
    def fetchall_side_effect():
        args = mock_cursor.execute.call_args[0][1]
        query_param = args[0].replace("%", "").lower()

        return [
            a for a in all_assets
            if query_param in str(a["asset_id"]).lower()
            or query_param in a["asset_type"].lower()
            or query_param in a["assigned_to"].lower()
        ]

    mock_cursor.fetchall.side_effect = fetchall_side_effect
    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    # Mock logged-in admin
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["role"] = "admin"
        sess["username"] = "AdminUser"

    # ✅ Search by asset type (Electronics) -> should return both
    response = client.get('/search_assets?q=Electronics')
    assert b"Laptop" in response.data
    assert b"Printer" in response.data

    # ✅ Search by assigned_to (John) -> should return ONLY laptop
    response = client.get('/search_assets?q=John')
    assert b"Laptop" in response.data
    assert b"Printer" not in response.data
