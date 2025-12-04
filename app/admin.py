from flask import Blueprint, render_template, redirect, url_for, session, request, abort
from app import db
from app.models import User, AppSetting

admin_bp = Blueprint('admin', __name__)

def require_login():
    if not session.get('user_id'):
        return False
    return True

def require_admin():
    return session.get('role') == 'admin'

@admin_bp.route('/')
def dashboard():
    if not require_login():
        return redirect(url_for('auth.login'))
    return render_template('admin/dashboard.html')

@admin_bp.route('/users')
def users():
    if not require_login():
        return redirect(url_for('auth.login'))
    if not require_admin():
        abort(403)
    data = User.query.all()
    return render_template('admin/users.html', users=data)

@admin_bp.route('/settings', methods=['GET', 'POST'])
def settings():
    if not require_login():
        return redirect(url_for('auth.login'))
    if not require_admin():
        abort(403)
    s = AppSetting.query.get(1)
    if request.method == 'POST':
        name = request.form.get('app_name', '').strip()
        logo = request.form.get('logo_path', '').strip()
        if s is None:
            s = AppSetting(id=1, app_name=name or '应用', logo_path=logo)
            db.session.add(s)
        else:
            s.app_name = name or s.app_name
            s.logo_path = logo
        db.session.commit()
        return redirect(url_for('admin.settings'))
    if s is None:
        s = AppSetting(id=1, app_name='政企智能舆情分析报告生成智能体应用系统')
        db.session.add(s)
        db.session.commit()
    return render_template('admin/settings.html', setting=s)
