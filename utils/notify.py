# utils/notify.py
from models.licensing import fetch_expiring_licenses
from models.notifications import insert_notification
from db_config import get_db_connection
from datetime import datetime


def _format_expiry_message(lic):
    """Separated pure function so tests can hit 100%."""
    expiry = lic['expiry_date'].strftime('%Y-%m-%d') if lic['expiry_date'] else 'N/A'
    title = f"License expiring: {lic['software_name']}"
    message = (
        f"License '{lic['software_name']}' (id={lic['license_id']}) "
        f"expires on {expiry}. Total seats: {lic.get('total_seats')}"
    )
    return title, message


def _send_email_if_enabled(notify_email, email_sender, title, message):
    """Isolated branch ensures tests can hit success + failure paths."""
    if notify_email and email_sender:
        try:
            email_sender.send(subject=title, body=message)
        except Exception as e:
            # Coverage branch: test can trigger this by raising inside mock
            print("Email send failed:", e)


def run_expiry_check(days=30, notify_email=False, email_sender=None):
    """
    Returns list of notifications created.
    Testability improved: logic broken into smaller units.
    """
    conn = get_db_connection()
    created = []

    try:
        expiring = fetch_expiring_licenses(days, conn)

        for lic in expiring:
            # Pure function — fully testable
            title, message = _format_expiry_message(lic)

            # DB write (mockable with fake conn)
            insert_notification(title, message, license_id=lic['license_id'], conn=conn)

            created.append({
                'license_id': lic['license_id'],
                'title': title,
                'message': message
            })

            # Email sending
            _send_email_if_enabled(notify_email, email_sender, title, message)

        return created

    finally:
        # More coverage (finally blocks are separate branches)
        conn.close()
