from flask import Blueprint, render_template, request, redirect, url_for, session
from app import db
from app.models import User, AppSetting

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(username=username, active=True).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['role'] = user.role
            return redirect(url_for('admin.dashboard'))
        setting = AppSetting.query.get(1)
        return render_template('auth/login.html', error='用户名或密码错误', setting=setting)
    setting = AppSetting.query.get(1)
    return render_template('auth/login.html', setting=setting)

@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))
