import sys, os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import pytest
from app import app
from unittest.mock import patch, MagicMock


@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'testsecret'
    with app.test_client() as client:
        yield client


def mock_db_user(username):
    """Return fake users for testing."""
    if username == "admin_user":
        return {
            'user_id': 1,
            'username': 'admin_user',
            'password_hash': 'fakehash',
            'role': 'admin'
        }
    elif username == "employee_user":
        return {
            'user_id': 2,
            'username': 'employee_user',
            'password_hash': 'fakehash',
            'role': 'employee'
        }
    else:
        return None


def test_login_page_loads(client):
    response = client.get('/login')
    assert response.status_code == 200
    assert b"<form" in response.data


@patch("app.get_db_connection")
def test_invalid_login(mock_db, client):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = None
    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    response = client.post('/login', data={'username': 'wrong', 'password': 'pass'}, follow_redirects=True)
    assert response.status_code == 200
    assert b"<form" in response.data


@patch("bcrypt.checkpw", return_value=True)
@patch("app.get_db_connection")
def test_valid_employee_login_redirect(mock_db, mock_bcrypt, client):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = mock_db_user("employee_user")
    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    response = client.post('/login', data={'username': 'employee_user', 'password': 'employeepass'}, follow_redirects=False)
    assert response.status_code == 302
    assert '/employee_dashboard' in response.headers['Location']


@patch("bcrypt.checkpw", return_value=True)
@patch("app.get_db_connection")
def test_valid_admin_login_redirect(mock_db, mock_bcrypt, client):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = mock_db_user("admin_user")
    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    response = client.post('/login', data={'username': 'admin_user', 'password': 'adminpass'}, follow_redirects=False)
    assert response.status_code == 302
    assert '/admin_dashboard' in response.headers['Location']


def test_employee_dashboard_requires_login(client):
    response = client.get('/employee_dashboard', follow_redirects=False)
    assert response.status_code == 302
    assert '/login' in response.headers['Location']


def test_logout_clears_session(client):
    with client.session_transaction() as sess:
        sess['user_id'] = 1
        sess['username'] = 'employee_user'
        sess['role'] = 'employee'

    response = client.get('/logout', follow_redirects=False)
    assert response.status_code == 302
    assert '/login' in response.headers['Location']


def test_admin_access_denied_for_employee(client):
    with client.session_transaction() as sess:
        sess['user_id'] = 2
        sess['username'] = 'employee_user'
        sess['role'] = 'employee'

    response = client.get('/admin_dashboard', follow_redirects=False)
    assert response.status_code in [302, 403]
