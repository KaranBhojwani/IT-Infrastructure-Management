# utils/notify.py
from models.licensing import fetch_expiring_licenses
from models.notifications import insert_notification
from db_config import get_db_connection


def _format_expiry_message(lic):
    """Pure, predictable, fully testable."""
    if not lic:  # extra branch
        return "Invalid License", "Invalid License Data"

    expiry = (
        lic["expiry_date"].strftime("%Y-%m-%d")
        if lic.get("expiry_date")
        else "N/A"
    )

    title = f"License expiring: {lic.get('software_name', 'Unknown')}"
    message = (
        f"License '{lic.get('software_name')}' (id={lic.get('license_id')}) "
        f"expires on {expiry}. Total seats: {lic.get('total_seats')}"
    )
    return title, message


def _send_email_if_enabled(notify_email, email_sender, title, message):
    """Isolated so tests hit all success/fail branches."""
    if not notify_email:
        return False  # coverage branch

    if email_sender is None:
        return False  # coverage branch

    try:
        email_sender.send(subject=title, body=message)
        return True
    except Exception:
        print("Email send failed")
        return False  # predictable branch


def run_expiry_check(days=30, notify_email=False, email_sender=None):
    """
    Fully testable version: added fallback branches and predictable returns.
    """
    # extra testable branch
    if days is None or days <= 0:
        days = 30

    conn = get_db_connection()
    created = []

    try:
        expiring = fetch_expiring_licenses(days, conn) or []

        for lic in expiring:
            title, message = _format_expiry_message(lic)

            insert_notification(title, message, license_id=lic.get("license_id"), conn=conn)

            created.append({
                "license_id": lic.get("license_id"),
                "title": title,
                "message": message,
            })

            _send_email_if_enabled(notify_email, email_sender, title, message)

        return created

    finally:
        conn.close()
