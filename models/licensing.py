# models/licensing.py
from db_config import get_db_connection

def fetch_licenses(conn=None):
    close = False
    if conn is None:
        conn = get_db_connection()
        close = True
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM licenses")
    rows = cursor.fetchall()
    cursor.close()
    if close:
        conn.close()
    return rows

def fetch_installed_software(conn=None):
    close = False
    if conn is None:
        conn = get_db_connection()
        close = True
    cursor = conn.cursor(dictionary=True)
    # join with assets to get asset_name
    cursor.execute("""
        SELECT s.id, s.asset_id, a.name AS asset_name, s.software_name
        FROM installed_software s
        JOIN assets a ON a.asset_id = s.asset_id
        ORDER BY a.name
    """)
    rows = cursor.fetchall()
    cursor.close()
    if close:
        conn.close()
    return rows


def clear_previous_scan_entries(conn=None):
    close = False
    if conn is None:
        conn = get_db_connection()
        close = True
    cursor = conn.cursor()
    cursor.execute("DELETE FROM compliance_scans")
    conn.commit()
    cursor.close()
    if close:
        conn.close()

def insert_scan_record(asset_id, license_id, software_name, is_compliant, scan_details, conn=None):
    close = False
    if conn is None:
        conn = get_db_connection()
        close = True
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO compliance_scans (asset_id, license_id, software_name, is_compliant, scan_details)
        VALUES (%s, %s, %s, %s, %s)
    """, (asset_id, license_id, software_name, int(is_compliant), scan_details))
    conn.commit()
    cursor.close()
    if close:
        conn.close()

def update_license_used_seats(software_name, used_count, conn=None):
    close = False
    if conn is None:
        conn = get_db_connection()
        close = True
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE licenses SET used_seats = %s WHERE LOWER(software_name) = %s
    """, (used_count, software_name.lower()))
    conn.commit()
    cursor.close()
    if close:
        conn.close()
