from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from config import Config

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'info'
bcrypt = Bcrypt()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    bcrypt.init_app(app)

    # Кастомный фильтр для преобразования переносов строк в <br>
    @app.template_filter('nl2br')
    def nl2br_filter(value):
        """Преобразует переносы строк в HTML теги <br>"""
        if value is None:
            return ''
        return value.replace('\n', '<br>\n')

    from app.routes.main import main
    from app.routes.auth import auth
    from app.routes.club import club_bp

    app.register_blueprint(main)
    app.register_blueprint(auth)
    app.register_blueprint(club_bp)

    return app