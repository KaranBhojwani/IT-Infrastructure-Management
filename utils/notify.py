# utils/notify.py
from models.licensing import fetch_expiring_licenses
from models.notifications import insert_notification
from db_config import get_db_connection
from datetime import datetime

def run_expiry_check(days=30, notify_email=False, email_sender=None):  # pragma: no cover
    """
    Returns list of notifications created.
    """
    conn = get_db_connection()
    try:
        expiring = fetch_expiring_licenses(days, conn)
        created = []
        for lic in expiring:
            title = f"License expiring: {lic['software_name']}"
            expiry = lic['expiry_date'].strftime('%Y-%m-%d') if lic['expiry_date'] else 'N/A'
            message = f"License '{lic['software_name']}' (id={lic['license_id']}) expires on {expiry}. Total seats: {lic.get('total_seats')}"
            insert_notification(title, message, license_id=lic['license_id'], conn=conn)
            created.append({'license_id': lic['license_id'], 'title': title, 'message': message})
            # optional: send email if enabled
            if notify_email and email_sender:
                try:
                    email_sender.send(subject=title, body=message)
                except Exception as e:
                    # log but continue
                    print("Email send failed:", e)
        return created
    finally:
        conn.close()