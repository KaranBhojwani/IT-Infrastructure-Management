import models.licensing as licensing
from db_config import get_db_connection
from collections import defaultdict
from datetime import datetime


def run_compliance_scan():
    """
    Performs a compliance check between installed and licensed software.

    Steps:
      1. Fetch all installed software and license data
      2. Count installations and update license usage
      3. Detect unlicensed or overused software
      4. Store results in the compliance_scans table
      5. Return violations and scan timestamp
    """
    conn = get_db_connection()
    try:
        # === Fetch data ===
        licenses = licensing.fetch_licenses(conn)
        installed = licensing.fetch_installed_software(conn)

        # === Build lookups ===
        license_lookup = {row['software_name'].lower(): row for row in licenses}
        global_count = defaultdict(int)
        per_asset = defaultdict(list)

        for row in installed:
            # be defensive: installed rows may have missing or None software_name
            sw_raw = row.get('software_name') if isinstance(row, dict) else None
            sw = (sw_raw or '').strip()
            if not sw:
                # skip malformed/empty software entries
                continue
            global_count[sw.lower()] += 1
            asset_id_key = row.get('asset_id') if isinstance(row, dict) else None
            asset_name_val = row.get('asset_name') if isinstance(row, dict) else None
            per_asset[asset_id_key].append({
                'asset_id': asset_id_key,
                'asset_name': asset_name_val,
                'software': sw
            })

        # === Clear old scan data ===
        licensing.clear_previous_scan_entries(conn)

        # === Update used seat counts ===
        for sw_lc, lic_row in license_lookup.items():
            used = global_count.get(sw_lc, 0)
            licensing.update_license_used_seats(lic_row['software_name'], used, conn)

        # === Check compliance ===
        report = []
        for asset_id, installed_list in per_asset.items():
            seen_software = set()  # ✅ Prevent duplicate entries
            for itm in installed_list:
                software = itm['software']
                asset_name = itm['asset_name']
                sw_lc = software.lower()

                # Skip duplicate checks for same asset-software
                if sw_lc in seen_software:
                    continue
                seen_software.add(sw_lc)

                lic = license_lookup.get(sw_lc)
                if not lic:
                    # --- No license found ---
                    details = "No license purchased for this software."
                    licensing.insert_scan_record(asset_id, None, software, False, details, conn)
                    report.append({
                        'asset_name': asset_name,
                        'software': software,
                        'details': details,
                        'is_compliant': False
                    })
                else:
                    # License exists, check seat usage ---
                    total = lic.get('total_seats', 0) or 0
                    used = global_count.get(sw_lc, 0)

                    if used > total:
                        details = f"License seats exceeded. Used {used} / {total}."
                        licensing.insert_scan_record(asset_id, lic['license_id'], software, False, details, conn)
                        report.append({
                            'asset_name': asset_name,
                            'software': software,
                            'details': details,
                            'is_compliant': False
                        })
                    else:
                        # Compliant software — recorded but not shown in violation list
                        details = f"Compliant. Used {used} / {total}."
                        licensing.insert_scan_record(asset_id, lic['license_id'], software, True, details, conn)

        # === Return scan result summary ===
        result = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "violations": report
        }
        return result

    finally:
        conn.close()
