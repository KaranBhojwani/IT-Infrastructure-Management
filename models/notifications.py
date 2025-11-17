# models/notifications.py
from db_config import get_db_connection


def _open_connection_if_missing(conn):
    """Small helper to allow tests to pass fake connections.
    Also increases branch coverage."""
    if conn is None:
        return get_db_connection(), True
    return conn, False


def insert_notification(title, message, license_id=None, user_id=None, conn=None):
    conn, close = _open_connection_if_missing(conn)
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
    conn, close = _open_connection_if_missing(conn)
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT * FROM notifications
        WHERE is_read = 0
        ORDER BY created_at DESC
        LIMIT %s
    """, (limit,))

    rows = cur.fetchall()
    cur.close()
    if close:
        conn.close()

    return rows


def mark_notification_read(notification_id, conn=None):
    conn, close = _open_connection_if_missing(conn)
    cur = conn.cursor()

    cur.execute("""
        UPDATE notifications
        SET is_read = 1
        WHERE notification_id = %s
    """, (notification_id,))

    conn.commit()
    cur.close()
    if close:
        conn.close()
