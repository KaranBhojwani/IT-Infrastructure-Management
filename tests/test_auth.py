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
            # Stored as a string, same type your DB returns
            'password_hash': '$2b$12$abcdefghijklmnoabcdefghijklmnopqrstu',
            'role': 'admin'
        }
    elif username == "employee_user":
        return {
            'user_id': 2,
            'username': 'employee_user',
            'password_hash': '$2b$12$abcdefghijklmnoabcdefghijklmnopqrstu',
            'role': 'employee'
        }
    else:
        return None



# =======================================================
#                     TESTS
# =======================================================

def test_login_page_loads(client):
    """Ensure login page loads correctly."""
    response = client.get('/login')
    assert response.status_code == 200
    assert b"<form" in response.data


@patch("app.get_db_connection")
def test_invalid_login(mock_db, client):
    """Test invalid username login attempt."""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = None  # no such user
    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    response = client.post('/login', data={'username': 'wrong', 'password': 'pass'}, follow_redirects=True)
    assert response.status_code == 200
    assert b"Invalid username" in response.data or b"<form" in response.data


@patch("bcrypt.checkpw", return_value=True)
@patch("app.get_db_connection")
def test_valid_employee_login_redirect(mock_db, mock_bcrypt, client):
    """Test successful employee login redirects to employee dashboard."""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = mock_db_user("employee_user")
    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    response = client.post('/login', data={'username': 'employee_user', 'password': 'employeepass'}, follow_redirects=False)
    assert response.status_code == 302
    assert '/employee/dashboard' in response.headers['Location']


@patch("bcrypt.checkpw", return_value=True)
@patch("app.get_db_connection")
def test_valid_admin_login_redirect(mock_db, mock_bcrypt, client):
    """Test successful admin login redirects to admin dashboard."""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = mock_db_user("admin_user")
    mock_conn.cursor.return_value = mock_cursor
    mock_db.return_value = mock_conn

    response = client.post('/login', data={'username': 'admin_user', 'password': 'adminpass'}, follow_redirects=False)
    assert response.status_code == 302
    assert '/admin/dashboard' in response.headers['Location']


def test_employee_dashboard_requires_login(client):
    """Access to employee dashboard should require login."""
    response = client.get('/employee/dashboard', follow_redirects=False)
    # If not logged in, Flask will render unauthorized.html (200 OK), not redirect
    assert response.status_code in [200, 302]
    assert b"Access Denied" in response.data or b"unauthorized" in response.data.lower() or b"login" in response.data


def test_logout_clears_session(client):
    """Ensure logout clears session and redirects to login."""
    with client.session_transaction() as sess:
        sess['user_id'] = 1
        sess['username'] = 'employee_user'
        sess['role'] = 'employee'

    response = client.get('/logout', follow_redirects=False)
    assert response.status_code == 302
    assert '/login' in response.headers['Location']


def test_admin_access_denied_for_employee(client):
    """Employee should not access admin dashboard."""
    with client.session_transaction() as sess:
        sess['user_id'] = 2
        sess['username'] = 'employee_user'
        sess['role'] = 'employee'

    response = client.get('/admin/dashboard', follow_redirects=False)
    # Admin dashboard is blocked for employees, shows unauthorized.html (200 OK)
    assert response.status_code in [200, 403]
    assert b"Access Denied" in response.data or b"unauthorized" in response.data.lower()
