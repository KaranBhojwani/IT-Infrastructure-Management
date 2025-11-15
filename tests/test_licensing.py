# tests/test_licensing.py
from app import app

# -------------------------------------------------------
# Test 1: Admin can view the list of licenses
# -------------------------------------------------------
def test_manage_licenses_admin_can_view_list():
    """
    GIVEN an admin user is logged in
    WHEN the admin accesses /manage_licenses
    THEN the page should load successfully and show the license table.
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

    # Table should render
    assert "<table" in html and "</table>" in html

    # Check presence of seeded license names (or fallback)
    assert (
        "Microsoft Office" in html
        or "Adobe Photoshop" in html
        or "No licenses found" in html
    )

    # Ensure Add License button/link exists
    assert (
        "Add License" in html
        or "Add New License" in html
        or "/add_license" in html
    )
