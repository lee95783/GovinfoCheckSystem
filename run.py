from app import create_app, db
from app.models import User, AppSetting

app = create_app()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        if AppSetting.query.get(1) is None:
            s = AppSetting(id=1, app_name='政企智能舆情分析报告生成智能体应用系统')
            db.session.add(s)
            db.session.commit()
        if not User.query.filter_by(username='admin').first():
            u = User(username='admin', role='admin')
            u.set_password('Admin@123')
            db.session.add(u)
            db.session.commit()
    app.run(host='0.0.0.0', port=5000)
