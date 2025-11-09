from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import check_password_hash
from functools import wraps
from db_config import get_db_connection
import bcrypt

app = Flask(__name__)
app.secret_key = 'supersecretkey'  # 🔒 Change for production

# ============================================
# Helper Decorators
# ============================================

def login_required(f):
    """Ensure the user is logged in before accessing routes."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return wrapper


def role_required(required_role):
    """Ensure the user has the required role to access route."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if 'role' not in session:
                flash("Access denied. Please log in.", "danger")
                return redirect(url_for('login'))
            if session['role'] != required_role:
                flash("Unauthorized access.", "danger")
                return redirect(url_for('unauthorized'))
            return f(*args, **kwargs)
        return wrapper
    return decorator


# ============================================
# Routes – Authentication
# ============================================

@app.route('/')
def home():
    """Redirect based on user role or show login page."""
    if 'role' in session:
        if session['role'] == 'admin':
            return redirect(url_for('admin_dashboard'))
        elif session['role'] == 'employee':
            return redirect(url_for('employee_dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handle login form, verify bcrypt password, create session."""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        cursor.close()
        db.close()

        if user and bcrypt.checkpw(password.encode('utf-8'), user['password_hash'].encode('utf-8')):
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            session['role'] = user['role']

            flash(f"Welcome, {user['username']}!", "success")
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('employee_dashboard'))
        else:
            flash("Invalid username or password", "danger")

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    """Log user out and clear session."""
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('login'))


# ============================================
# Role-Based Dashboards
# ============================================

@app.route('/admin_dashboard')
@login_required
@role_required('admin')
def admin_dashboard():
    """Admin-only dashboard."""
    return render_template('admin_dashboard.html', username=session.get('username'))


@app.route('/employee_dashboard')
@login_required
@role_required('employee')
def employee_dashboard():
    """Employee-only dashboard."""
    return render_template('employee_dashboard.html', username=session.get('username'))


@app.route('/unauthorized')
def unauthorized():
    """Display when access denied due to role."""
    return render_template('unauthorized.html')


# ============================================
# Asset Management – Update Asset (Admin)
# ============================================

@app.route('/update_asset/<int:asset_id>', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def update_asset(asset_id):
    """Update existing asset details (Admin only)."""
    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    # Fetch asset details
    cursor.execute("SELECT * FROM assets WHERE asset_id = %s", (asset_id,))
    asset = cursor.fetchone()

    if not asset:
        flash("Asset not found.", "danger")
        cursor.close()
        db.close()
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        asset_name = request.form['asset_name']
        asset_type = request.form['asset_type']
        assigned_to = request.form['assigned_to']
        status = request.form['status']
        cost = request.form['cost']

        # Update query
        cursor.execute("""
            UPDATE assets 
            SET asset_name = %s, asset_type = %s, assigned_to = %s, status = %s, cost = %s
            WHERE asset_id = %s
        """, (asset_name, asset_type, assigned_to, status, cost, asset_id))
        db.commit()

        # Add entry to audit_logs
        cursor.execute("""
            INSERT INTO audit_logs (user_id, asset_id, action, details)
            VALUES (%s, %s, %s, %s)
        """, (session['user_id'], asset_id, 'Update', f"Asset '{asset_name}' updated by {session['username']}"))
        db.commit()

        cursor.close()
        db.close()
        flash("✅ Asset details updated successfully!", "success")
        return redirect(url_for('admin_dashboard'))

    cursor.close()
    db.close()
    return render_template('update_asset.html', asset=asset)


# ============================================
# Asset Management – Search Assets
# ============================================

@app.route('/search_assets', methods=['GET'])
@login_required
def search_assets():
    """Search assets by ID, type, or owner."""
    query = request.args.get('q', '').strip()
    results = []

    if query:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM assets
            WHERE CAST(asset_id AS CHAR) LIKE %s OR asset_type LIKE %s OR assigned_to LIKE %s
        """, (f"%{query}%", f"%{query}%", f"%{query}%"))
        results = cursor.fetchall()

        # Log search to audit_logs
        cursor.execute("""
            INSERT INTO audit_logs (user_id, action, details)
            VALUES (%s, %s, %s)
        """, (session['user_id'], 'Search', f"Search query '{query}' by {session['username']}"))
        conn.commit()

        cursor.close()
        conn.close()

    return render_template('search_assets.html', query=query, results=results)


# ============================================
# Run the App
# ============================================

if __name__ == '__main__':
    app.run(debug=True)
