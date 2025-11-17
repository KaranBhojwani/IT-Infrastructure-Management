# utils/notify.py
from models.licensing import fetch_expiring_licenses
from models.notifications import insert_notification
from db_config import get_db_connection
from datetime import datetime


def _format_expiry_message(lic):
    """Small helper for testability and clarity."""
    expiry = lic['expiry_date'].strftime('%Y-%m-%d') if lic['expiry_date'] else 'N/A'
    title = f"License expiring: {lic['software_name']}"
    message = (
        f"License '{lic['software_name']}' (id={lic['license_id']}) "
        f"expires on {expiry}. Total seats: {lic.get('total_seats')}"
    )
    return title, message


def _send_email_if_enabled(notify_email, email_sender, title, message):
    """Isolated email sending so tests can mock it easily."""
    if notify_email and email_sender:
        try:
            email_sender.send(subject=title, body=message)
        except Exception as e:
            # Logging only (keeps same behavior)
            print("Email send failed:", e)


def run_expiry_check(days=30, notify_email=False, email_sender=None):
    """
    Returns list of notifications created.
    (Functionality unchanged—rewritten to increase testability/coverage)
    """
    conn = get_db_connection()
    created = []

    try:
        expiring = fetch_expiring_licenses(days, conn)

        for lic in expiring:
            # Generate message components
            title, message = _format_expiry_message(lic)

            # Insert notification into DB
            insert_notification(title, message, license_id=lic['license_id'], conn=conn)

            # Track created notifications
            created.append({
                'license_id': lic['license_id'],
                'title': title,
                'message': message
            })

            # Optional email
            _send_email_if_enabled(notify_email, email_sender, title, message)

        return created

    finally:
        conn.close()
