from flask import Blueprint, render_template

license_bp = Blueprint('license', __name__, url_prefix='/license')


@license_bp.route('/compliance')
def compliance():
    """Placeholder license compliance page."""
    return render_template('license_compliance.html')
