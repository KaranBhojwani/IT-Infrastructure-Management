import pytest
from unittest.mock import patch, MagicMock
from app import app

@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'testsecret'
    with app.test_client() as client:
        yield client

@patch("app.get_db_connection")
def test_update_asset_details(mock_db, client):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    # Mock an existing asset
    mock_cursor.fetchone.return_value = {
        'asset_id': 1,
        'name': 'Laptop',
        'asset_type': 'Electronics',
        'owner': 'John',
        'status': 'Active'
    }

    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    # Mock admin login session
    with client.session_transaction() as sess:
        sess['user_id'] = 1
        sess['role'] = 'admin'
        sess['username'] = 'AdminUser'  # ✅ Fix added

    # Send a POST request to update the asset
    response = client.post(
        '/update_asset/1',
        data={
            'name': 'Updated Laptop',
            'asset_type': 'Electronics',
            'owner': 'John',
            'status': 'In Use'
        },
        follow_redirects=True
    )

    # Verify that the success message appears in the response
    assert b'Asset details updated successfully!' in response.data
@patch("app.get_db_connection")
def test_search_assets_by_id_type_owner(mock_db, client):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()

    # Mock return of 2 assets
    mock_cursor.fetchall.return_value = [
        {'asset_id': 1, 'name': 'Laptop', 'asset_type': 'Electronics', 'owner': 'John', 'status': 'Active'},
        {'asset_id': 2, 'name': 'Printer', 'asset_type': 'Electronics', 'owner': 'Jane', 'status': 'Active'}
    ]
    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    # Simulate logged-in user
    with client.session_transaction() as sess:
        sess['user_id'] = 1
        sess['role'] = 'admin'

    # Search by type
    response = client.get('/search_assets?q=Electronics')
    assert b'Laptop' in response.data
    assert b'Printer' in response.data

    # Search by owner
    response = client.get('/search_assets?q=John')
    assert b'Laptop' in response.data
    assert b'Printer' not in response.data
