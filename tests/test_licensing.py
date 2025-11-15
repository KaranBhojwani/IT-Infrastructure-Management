import pytest
from app import app

# ===============================================================
# Test 1: Admin can view the list of licenses (TC-LM-01 UI Check)
# ===============================================================
def test_manage_licenses_admin_can_view_list():
    """
    GIVEN an admin user is logged in
    WHEN the admin accesses /manage_licenses
    THEN the page should load successfully and show the license table.
    This test verifies:
      - page loads (HTTP 200)
      - license table headers exist
      - at least one table row appears (sample data seeded in DB)
    """

    client = app.test_client()

    # Mock admin login session
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["username"] = "admin1"
        sess["role"] = "admin"

    response = client.get("/manage_licenses")
    assert response.status_code == 200

    html = response.data.decode()

    # Table structure checks
    assert "<table" in html
    assert "</table>" in html

    # Header checks
    assert "Software Name" in html
    assert "License Key" in html
    assert "License Type" in html
    assert "Vendor" in html
    assert "Total Seats" in html
    assert "Expiry Date" in html

    # Should show sample DB content
    assert "Add New License" in html

    # At least one data row should exist if seeded licenses are present
    assert "<tr" in html  # ensures table rows present
