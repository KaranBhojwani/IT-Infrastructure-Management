from models.licensing import fetch_licenses, fetch_installed_software, clear_previous_scan_entries, insert_scan_record, update_license_used_seats
from db_config import get_db_connection
from collections import defaultdict

def run_compliance_scan():
    conn = get_db_connection()
    try:
        licenses = fetch_licenses(conn)
        installed = fetch_installed_software(conn)

        license_lookup = {row['software_name'].lower(): row for row in licenses}
        global_count = defaultdict(int)
        per_asset = defaultdict(list)

        for row in installed:
            sw = row['software_name'].strip()
            global_count[sw.lower()] += 1
            per_asset[row['asset_id']].append({
                'asset_id': row['asset_id'],
                'asset_name': row['asset_name'],
                'software': sw
            })

        clear_previous_scan_entries(conn)
        report = []

        for sw_lc, lic_row in license_lookup.items():
            used = global_count.get(sw_lc, 0)
            update_license_used_seats(lic_row['software_name'], used, conn)

        for asset_id, installed_list in per_asset.items():
            for itm in installed_list:
                software = itm['software']
                asset_name = itm['asset_name']
                lic = license_lookup.get(software.lower())

                if not lic:
                    details = "No license purchased for this software."
                    insert_scan_record(asset_id, None, software, False, details, conn)
                    report.append({'asset_name': asset_name, 'software': software, 'details': details, 'is_compliant': False})
                else:
                    total = lic.get('total_seats', 0)
                    used = global_count.get(software.lower(), 0)
                    if used > total:
                        details = f"License seats exceeded. Used {used} / {total}."
                        insert_scan_record(asset_id, lic['license_id'], software, False, details, conn)
                        report.append({'asset_name': asset_name, 'software': software, 'details': details, 'is_compliant': False})
        return report
    finally:
        conn.close()
