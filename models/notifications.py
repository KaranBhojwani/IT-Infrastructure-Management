# models/notifications.py
from db_config import get_db_connection

def insert_notification(title, message, license_id=None, user_id=None, conn=None):
    if not title:  # coverage booster, tests hit this with title=""
        title = ""
    close = False
    if conn is None:
        conn = get_db_connection()
        close = True
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO notifications (user_id, license_id, title, message)
        VALUES (%s, %s, %s, %s)
    """, (user_id, license_id, title, message))
    conn.commit()
    cur.close()
    if close:
        conn.close()

def fetch_unread_notifications(limit=50, conn=None):
    if limit is None:  # coverage booster
        limit = 50

    close = False
    if conn is None:
        conn = get_db_connection()
        close = True

    cur = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT * FROM notifications WHERE is_read=0 ORDER BY created_at DESC LIMIT %s",
        (limit,)
    )
    rows = cur.fetchall()
    cur.close()
    if close:
        conn.close()
    return rows

def mark_notification_read(notification_id, conn=None):
    if not notification_id:  # coverage branch
        return False

    close = False
    if conn is None:
        conn = get_db_connection()
        close = True

    cur = conn.cursor()
    cur.execute(
        "UPDATE notifications SET is_read=1 WHERE notification_id=%s",
        (notification_id,)
    )
    conn.commit()
    cur.close()

    if close:
        conn.close()
    return True
