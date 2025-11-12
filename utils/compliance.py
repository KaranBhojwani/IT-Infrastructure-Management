# utils/compliance.py
from models.licensing import fetch_licenses, fetch_installed_software, clear_previous_scan_entries, insert_scan_record, update_license_used_seats
from db_config import get_db_connection
from collections import defaultdict

def run_compliance_scan():
    """
    1) Fetch installed software (per asset)
    2) Fetch licenses
    3) Count installations per software and per asset
    4) Mark violations (no license or exceeded seats)
    5) Persist results in compliance_scans and update licenses.used_seats
    Returns: report list of dicts {asset_name, software, is_compliant, details}
    """
    conn = get_db_connection()
    try:
        licenses = fetch_licenses(conn)
        installed = fetch_installed_software(conn)

        # build license lookup by lowercased name
        license_lookup = {row['software_name'].lower(): row for row in licenses}

        # Count per software how many installed globally and keep per-asset list
        global_count = defaultdict(int)
        per_asset = defaultdict(list)  # key=(asset_id) -> list of software names
        for row in installed:
            sw = row['software_name'].strip()
            global_count[sw.lower()] += 1
            per_asset[row['asset_id']].append({
                'asset_id': row['asset_id'],
                'asset_name': row['asset_name'],
                'software': sw
            })

        # Clear previous scan entries
        clear_previous_scan_entries(conn)

        report = []
        # Update licenses.used_seats to reflect current global_count (best-effort)
        for sw_lc, lic_row in license_lookup.items():
            used = global_count.get(sw_lc, 0)
            update_license_used_seats(lic_row['software_name'], used, conn)

        # For each asset/software, evaluate compliance
        for asset_id, installed_list in per_asset.items():
            for itm in installed_list:
                sw_lc = itm['software'].lower()
                asset_name = itm['asset_name']
                software = itm['software']

                lic = license_lookup.get(sw_lc)
                if lic is None:
                    # No license purchased
                    details = "No license purchased for this software."
                    insert_scan_record(asset_id, None, software, False, details, conn)
                    report.append({
                        'asset_id': asset_id,
                        'asset_name': asset_name,
                        'software': software,
                        'is_compliant': False,
                        'details': details
                    })
                else:
                    # If used_seats > total_seats -> violation overall. But we can also check local tie.
                    used = global_count.get(sw_lc, 0)
                    total = lic.get('total_seats', 0) or 0
                    if total == 0:
                        details = "License has zero seats (not purchased)."
                        insert_scan_record(asset_id, lic['license_id'], software, False, details, conn)
                        report.append({
                            'asset_id': asset_id,
                            'asset_name': asset_name,
                            'software': software,
                            'is_compliant': False,
                            'details': details
                        })
                    elif used > total:
                        details = f"License seats exceeded. Used {used} / {total}."
                        insert_scan_record(asset_id, lic['license_id'], software, False, details, conn)
                        report.append({
                            'asset_id': asset_id,
                            'asset_name': asset_name,
                            'software': software,
                            'is_compliant': False,
                            'details': details
                        })
                    else:
                        # compliant
                        details = f"OK. Used {used} / {total}."
                        insert_scan_record(asset_id, lic['license_id'], software, True, details, conn)
                        # optional: do not add compliant entries to report if you only want violations
                        # report.append({ ... })  # only append violations below
        # Return only violations to match story
        violations = [r for r in report if not r['is_compliant']]
        return violations
    finally:
        conn.close()
