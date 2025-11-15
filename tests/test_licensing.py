import pytest
from app import app


# ---------------------------------------------------------
# Test 1: Admin can view the list of licenses (TC-LM-01 UI)
# ---------------------------------------------------------
def test_manage_licenses_admin_can_view_list():
    """
    GIVEN an admin user is logged in
    WHEN /manage_licenses is accessed
    THEN the page should render and show the licenses table
    """

    # Create a test client
    client = app.test_client()

    # Begin session as admin
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["username"] = "admin1"
        sess["role"] = "admin"

    # Call the route
    response = client.get("/manage_licenses")

    # Assertions
    assert response.status_code == 200
    html = response.data.decode()

    # Page must show table headers
    assert "Software Name" in html
    assert "License Key" in html
    assert "Vendor" in html
    assert "Total Seats" in html

    # Page must include button to add license
    assert "Add New License" in html
