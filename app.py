import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from datetime import datetime
from db_config import get_db_connection  # ✅ Using external DB config
from utils.compliance import run_compliance_scan
import bcrypt  # ✅ For bcrypt password checking
from utils.notify import run_expiry_check
from models.notifications import fetch_unread_notifications, mark_notification_read



app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-only-change-me")


# =======================================================
#                     LOGIN / LOGOUT
# =======================================================

@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        if conn is None:
            flash("Database connection failed. Please check configuration.", "error")
            return render_template("login.html")

        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()

        if not user:
            flash("Invalid username", "error")
            cursor.close()
            conn.close()
            return render_template("login.html")

        # ✅ Verify password using bcrypt
        stored_hash = user['password_hash'].encode('utf-8')
        entered_password = password.encode('utf-8')

        if not bcrypt.checkpw(entered_password, stored_hash):
            flash("Incorrect password", "error")
            cursor.close()
            conn.close()
            return render_template("login.html")

        # ✅ Store session info
        session['username'] = user['username']
        session['role'] = user['role']
        session['user_id'] = user['user_id']

        cursor.close()
        conn.close()

        # ✅ Redirect based on role
        if user['role'] == 'admin':
            return redirect(url_for('admin_dashboard'))
        elif user['role'] == 'employee':
            return redirect(url_for('employee_dashboard'))
        else:
            flash("Unknown role detected.", "error")
            return render_template("unauthorized.html")

    return render_template("login.html")


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# =======================================================
#                     DASHBOARDS
# =======================================================

@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') != 'admin':
        return render_template("unauthorized.html")
    return render_template("admin_dashboard.html", username=session['username'])


@app.route('/employee/dashboard')
def employee_dashboard():
    if session.get('role') != 'employee':
        return render_template("unauthorized.html")
    return render_template("employee_dashboard.html", username=session['username'])


# =======================================================
#                ADMIN: MANAGE ASSETS
# =======================================================

@app.route('/manage_assets')
def manage_assets():
    if session.get('role') != 'admin':
        return render_template("unauthorized.html")

    query = request.args.get('q', '').strip()

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if query:
        like = f"%{query}%"
        cursor.execute("""
            SELECT * FROM assets
            WHERE asset_name LIKE %s OR asset_type LIKE %s
            ORDER BY asset_id DESC
        """, (like, like))
    else:
        cursor.execute("SELECT * FROM assets ORDER BY asset_id DESC")

    assets = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("manage_assets.html", assets=assets, search_query=query)


@app.route('/add_asset', methods=['GET', 'POST'])
def add_asset():
    if session.get('role') != 'admin':
        return render_template("unauthorized.html")

    if request.method == 'POST':
        name = request.form['name']
        asset_type = request.form['asset_type']
        owner = request.form['owner']
        status = request.form['status']
        purchase_date = request.form['purchase_date']
        cost = request.form['cost']
        user_id = request.form.get('user_id')

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO assets (asset_name, asset_type, owner, status, purchase_date, cost, user_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (name, asset_type, owner, status, purchase_date, cost, user_id))
        conn.commit()

        cursor.close()
        conn.close()

        flash("Asset added successfully!", "success")
        return redirect(url_for('manage_assets'))

    return render_template("add_asset.html")


@app.route('/update_asset/<int:asset_id>', methods=['GET', 'POST'])
def update_asset(asset_id):
    if session.get('role') != 'admin':
        return render_template("unauthorized.html")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        if request.method == 'POST':
            asset_name = request.form.get('name', '').strip()
            asset_type = request.form.get('asset_type', '').strip()
            owner = request.form.get('owner', '').strip() or None
            status = request.form.get('status', '').strip() or None
            purchase_date = request.form.get('purchase_date') or None
            cost = request.form.get('cost') or None
            user_id = request.form.get('user_id') or None

            if not asset_name or not asset_type:
                flash("Name and asset type are required.", "error")
                cursor.execute("SELECT * FROM assets WHERE asset_id = %s", (asset_id,))
                asset = cursor.fetchone()
                return render_template("update_asset.html", asset=asset)

            cursor.execute("""
                UPDATE assets SET 
                    asset_name=%s, asset_type=%s, owner=%s, status=%s,
                    purchase_date=%s, cost=%s, user_id=%s
                WHERE asset_id=%s
            """, (asset_name, asset_type, owner, status, purchase_date, cost, user_id, asset_id))

            flash("Asset updated successfully!", "success")
            return redirect(url_for('manage_assets'))

        cursor.execute("SELECT * FROM assets WHERE asset_id = %s", (asset_id,))
        asset = cursor.fetchone()
        return render_template("update_asset.html", asset=asset)

    except Exception as e:
        print("❌ Update asset error:", e)
        flash("An error occurred while updating asset.", "error")
        return redirect(url_for('manage_assets'))
    finally:
        cursor.close()
        conn.close()


@app.route('/delete_asset/<int:asset_id>')
def delete_asset(asset_id):
    if session.get('role') != 'admin':
        return render_template("unauthorized.html")

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("DELETE FROM assets WHERE asset_id=%s", (asset_id,))
        conn.commit()  # ✅ Add this line
        flash("Asset deleted successfully!", "success")
    except Exception as e:
        print("❌ Delete asset error:", e)
        flash("Error deleting asset. Please try again.", "error")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('manage_assets'))



# =======================================================
#                EMPLOYEE: READ ONLY ACCESS
# =======================================================

@app.route('/view_assets')
def view_assets():
    if session.get('role') != 'employee':
        return render_template("unauthorized.html")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM assets")
    assets = cursor.fetchall()

    cursor.close()
    conn.close()
    return render_template("employee_assets.html", assets=assets)


@app.route('/search_assets_employee')
def search_assets_employee():
    if session.get('role') != 'employee':
        return render_template("unauthorized.html")

    query = request.args.get('q', '')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    like = f"%{query}%"
    cursor.execute("""
        SELECT * FROM assets
        WHERE name LIKE %s OR asset_type LIKE %s
    """, (like, like))
    assets = cursor.fetchall()

    cursor.close()
    conn.close()
    return render_template("employee_assets.html", assets=assets, search_query=query)




# =======================================================
#                 ACCESS CONTROL HELPERS
# =======================================================
from functools import wraps

def login_required(f):
    """Ensure user is logged in before accessing a route."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return wrapper


def role_required(required_role):
    """Restrict access to users with the required role."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if 'role' not in session:
                flash("Access denied. Please log in.", "danger")
                return redirect(url_for('login'))
            if session['role'] != required_role:
                flash("Unauthorized access.", "danger")
                return render_template("unauthorized.html")
            return f(*args, **kwargs)
        return wrapper
    return decorator

# =======================================================
#                ADMIN: LICENSE MANAGEMENT
# =======================================================cd

@app.route('/admin/compliance_scan')
@login_required
@role_required('admin')
def admin_compliance_scan():
    try:
        result = run_compliance_scan()
        report = result["violations"]
        timestamp = result["timestamp"]

        if len(report) == 0:
            flash("Compliance scan completed: no violations found.", "success")
        else:
            flash(f"Compliance scan completed: {len(report)} violation(s) found.", "danger")

        return render_template('compliance_report.html', report=report, timestamp=timestamp)
    except Exception as e:
        app.logger.error("Compliance scan error: %s", e)
        flash("Error running compliance scan. Check server logs.", "danger")
        return redirect(url_for('admin_dashboard'))
    
@app.route('/manage_licenses')
@login_required
@role_required('admin')
def manage_licenses():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM licenses ORDER BY created_at DESC")
    licenses = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('manage_licenses.html', licenses=licenses)

@app.route('/add_license', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def add_license():
    if request.method == 'POST':
        software_name = request.form['software_name']
        license_key = request.form['license_key']
        license_type = request.form['license_type']
        total_seats = request.form['total_seats']
        expiry_date = request.form['expiry_date'] or None
        vendor_name = request.form['vendor_name']

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO licenses (software_name, license_key, license_type, total_seats, expiry_date, vendor_name)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (software_name, license_key, license_type, total_seats, expiry_date, vendor_name))
        conn.commit()
        cursor.close()
        conn.close()

        flash("License added successfully!", "success")
        return redirect(url_for('manage_licenses'))

    return render_template('add_license.html')


@app.route('/admin/licenses/edit/<int:license_id>', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def edit_license(license_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch the license to edit
    cursor.execute("SELECT * FROM licenses WHERE license_id = %s", (license_id,))
    license_row = cursor.fetchone()

    if not license_row:
        flash("License not found.", "danger")
        return redirect(url_for('manage_licenses'))

    if request.method == 'POST':
        software_name = request.form['software_name'].strip()
        license_key = request.form['license_key'].strip()
        license_type = request.form['license_type'].strip()
        total_seats = request.form['total_seats']
        expiry_date = request.form['expiry_date']
        vendor_name = request.form['vendor_name']

        cursor.execute("""
            UPDATE licenses
            SET software_name=%s, license_key=%s, license_type=%s,
                total_seats=%s, expiry_date=%s, vendor_name=%s
            WHERE license_id=%s
        """, (software_name, license_key, license_type, total_seats,
              expiry_date, vendor_name, license_id))

        conn.commit()
        cursor.close()
        conn.close()

        flash("License updated successfully!", "success")
        return redirect(url_for('manage_licenses'))

    cursor.close()
    conn.close()

    return render_template("edit_license.html", license=license_row)


@app.route('/delete_license/<int:license_id>')
@login_required
@role_required('admin')
def delete_license(license_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM licenses WHERE license_id=%s", (license_id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash("License deleted successfully!", "success")
    return redirect(url_for('manage_licenses'))

@app.route('/admin/check_expiry')
@login_required
@role_required('admin')
def admin_check_expiry():
    created = run_expiry_check(days=30)

    if not created:
        flash("No licenses expiring within 30 days.", "success")
    else:
        flash(f"{len(created)} license(s) are expiring soon!", "warning")

    return redirect(url_for('admin_dashboard'))

@app.route('/admin/notifications')
@login_required
@role_required('admin')
def admin_notifications():
    notifications = fetch_unread_notifications()
    return render_template("notifications.html", notifications=notifications)


@app.route('/admin/notifications/read/<int:notification_id>')
@login_required
@role_required('admin')
def read_notification(notification_id):
    mark_notification_read(notification_id)
    return redirect(url_for('admin_notifications'))



# =======================================================
#                           MAIN
# =======================================================

if __name__ == '__main__':
    app.run(debug=True)
