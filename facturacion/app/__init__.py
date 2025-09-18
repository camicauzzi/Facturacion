import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from dotenv import load_dotenv

# Extensiones
db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

def create_app():
    # Cargar variables de entorno
    load_dotenv()

    app = Flask(__name__)

    # Configuración básica
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-me")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///app.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Inicializar extensiones
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Configuración de login
    from .models import User
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    login_manager.login_view = "auth.login"

    # Registrar blueprints
    from .blueprints.auth import bp as auth_bp
    from .blueprints.clientes import bp as clientes_bp
    from .blueprints.productos import bp as productos_bp
    from .blueprints.facturas import bp as facturas_bp
    from .blueprints.reportes import bp as reportes_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(clientes_bp, url_prefix="/clientes")
    app.register_blueprint(productos_bp, url_prefix="/productos")
    app.register_blueprint(facturas_bp, url_prefix="/facturas")
    app.register_blueprint(reportes_bp, url_prefix="/reportes")

    # Crear tablas si no existen
    with app.app_context():
        db.create_all()

    return app
