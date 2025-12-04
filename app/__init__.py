import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()

def create_app():
    base_dir = os.path.dirname(os.path.dirname(__file__))
    app = Flask(__name__, static_folder=os.path.join(base_dir, 'static'), template_folder=os.path.join(base_dir, 'templates'))
    app.config.from_object('app.config.Config')
    db.init_app(app)
    migrate.init_app(app, db, directory=os.path.join(base_dir, 'migrations'))
    from app.routes import bp
    app.register_blueprint(bp)
    from app.auth import auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')
    from app.admin import admin_bp
    app.register_blueprint(admin_bp, url_prefix='/admin')
    from app.api import api_bp
    app.register_blueprint(api_bp)
    return app
