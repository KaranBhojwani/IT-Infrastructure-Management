import os
import sys

# Ensure project root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from unittest.mock import patch, MagicMock
from app import app


# ---------------------------------------------------------
# Pytest fixture: Flask test client
# ---------------------------------------------------------
@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'testsecret'
    with app.test_client() as client:
        yield client


# ---------------------------------------------------------
# ✅ TC-AM-01 : Add New Asset (Admin Only)
# ---------------------------------------------------------
@patch("app.get_db_connection")
def test_add_asset(mock_db, client):
    """Simulate admin adding a new asset."""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    # Mock admin session
    with client.session_transaction() as sess:
        sess['user_id'] = 1
        sess['username'] = 'AdminUser'
        sess['role'] = 'admin'

    # POST new asset data
    response = client.post(
        '/add_asset',
        data={
            'name': 'New Laptop',
            'asset_type': 'Electronics',
            'owner': 'Alice',
            'status': 'Active',
            'purchase_date': '2024-04-01',
            'cost': '900',
            'user_id': '2'
        },
        follow_redirects=True
    )

    # ✅ Validate insertion query was executed
    executed_calls = [call[0][0] for call in mock_cursor.execute.call_args_list]
    assert any("INSERT INTO assets" in q for q in executed_calls)
    mock_conn.commit.assert_called_once()

    assert response.status_code == 200
    assert b"Asset added successfully" in response.data


# ---------------------------------------------------------
# ✅ TC-AM-02 : Update Asset Details (Admin Only)
# ---------------------------------------------------------
@patch("app.get_db_connection")
def test_update_asset_details(mock_db, client):
    """Simulate admin updating an asset's details."""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    mock_cursor.fetchone.return_value = {
        'asset_id': 1,
        'name': 'Laptop',
        'asset_type': 'Electronics',
        'owner': 'John',
        'status': 'Active',
        'purchase_date': '2024-03-01',
        'cost': 800.00,
        'user_id': 2
    }

    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    with client.session_transaction() as sess:
        sess['user_id'] = 1
        sess['username'] = 'AdminUser'
        sess['role'] = 'admin'

    response = client.post(
        '/update_asset/1',
        data={
            'name': 'Updated Laptop',
            'asset_type': 'Electronics',
            'owner': 'John',
            'status': 'In Use',
            'purchase_date': '2024-03-01',
            'cost': '1200',
            'user_id': '2'
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Asset updated successfully" in response.data


# ---------------------------------------------------------
# ✅ TC-AM-03 : Delete Asset (Admin Only)
# ---------------------------------------------------------
@patch("app.get_db_connection")
def test_delete_asset(mock_db, client):
    """Simulate admin deleting an asset."""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    with client.session_transaction() as sess:
        sess['user_id'] = 1
        sess['username'] = 'AdminUser'
        sess['role'] = 'admin'

    response = client.get('/delete_asset/1', follow_redirects=True)

    # ✅ Check DELETE query was executed
    executed_calls = [call[0][0] for call in mock_cursor.execute.call_args_list]
    assert any("DELETE FROM assets" in q for q in executed_calls)
    mock_conn.commit.assert_called_once()

    assert response.status_code == 200
    assert b"Asset deleted successfully" in response.data


# ---------------------------------------------------------
# ✅ TC-AM-04 : Search Assets by Name or Type
# ---------------------------------------------------------
@patch("app.get_db_connection")
def test_search_assets_by_name_or_type(mock_db, client):
    """Simulate admin searching for assets."""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    all_assets = [
        {'asset_id': 1, 'name': 'Laptop', 'asset_type': 'Electronics', 'owner': 'John', 'status': 'Active', 'purchase_date': '2024-03-01', 'cost': 800.00},
        {'asset_id': 2, 'name': 'Printer', 'asset_type': 'Electronics', 'owner': 'Jane', 'status': 'Active', 'purchase_date': '2023-12-10', 'cost': 400.00},
        {'asset_id': 3, 'name': 'Office Chair', 'asset_type': 'Furniture', 'owner': 'Bob', 'status': 'In Use', 'purchase_date': '2022-06-15', 'cost': 250.00}
    ]

    def fetchall_side_effect():
        args = mock_cursor.execute.call_args[0][1]
        search_term = args[0].replace("%", "").lower()
        return [asset for asset in all_assets if search_term in asset["name"].lower() or search_term in asset["asset_type"].lower()]

    mock_cursor.fetchall.side_effect = fetchall_side_effect
    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    with client.session_transaction() as sess:
        sess['user_id'] = 1
        sess['username'] = 'AdminUser'
        sess['role'] = 'admin'

    # ✅ Search using the correct route (/manage_assets)
    response = client.get('/manage_assets?q=Electronics')
    assert response.status_code == 200

    response = client.get('/manage_assets?q=Chair')
    assert response.status_code == 200
