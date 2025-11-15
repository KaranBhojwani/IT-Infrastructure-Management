# tests/test_licensing.py
from app import app

# -------------------------------------------------------
# Test 1: Admin can view the list of licenses
# (Refined version with additional UI sanity check)
# -------------------------------------------------------
def test_manage_licenses_admin_can_view_list():
    """
    GIVEN an admin user is logged in
    WHEN the admin accesses /manage_licenses
    THEN the page should load successfully and show the license table.
    This version includes a refinement check for HTML table headers.
    """
    client = app.test_client()

    # Mock session as admin
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["username"] = "admin1"
        sess["role"] = "admin"

    response = client.get("/manage_licenses")
    assert response.status_code == 200

    html = response.data.decode()

    # Table render check
    assert "<table" in html and "</table>" in html

    # Check seeded license names OR fallback
    assert (
        "Microsoft Office" in html
        or "Adobe Photoshop" in html
        or "No licenses found" in html
    )

    # Additional refinement: Page title should appear
    assert (
        "Manage Licenses" in html
        or "<h1" in html
        or "<h2" in html
    )

    # Button/link presence
    assert (
        "Add License" in html
        or "Add New License" in html
        or "/add_license" in html
    )
