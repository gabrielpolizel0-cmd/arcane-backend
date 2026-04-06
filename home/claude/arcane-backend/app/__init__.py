import os
from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from app.config import config_by_name

# ─── Extensões (inicializadas sem app) ───
db = SQLAlchemy()
jwt = JWTManager()
migrate = Migrate()
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per minute"],
    storage_uri="memory://",
)


def create_app(config_name=None):
    """Factory da aplicação Flask."""
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")
    
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])
    
    # ─── Inicializar extensões ───
    db.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)
    limiter.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # ─── Registrar blueprints ───
    from app.routes.auth import auth_bp
    from app.routes.ai import ai_bp
    from app.routes.teams import teams_bp
    from app.routes.billing import billing_bp
    from app.routes.stripe_routes import stripe_bp
    
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(ai_bp, url_prefix="/api/ai")
    app.register_blueprint(teams_bp, url_prefix="/api/teams")
    app.register_blueprint(billing_bp, url_prefix="/api/billing")
    app.register_blueprint(stripe_bp, url_prefix="/api/stripe")
    
    # ─── Health check ───
    @app.route("/api/health")
    def health():
        return {"status": "ok", "service": "arcane-api"}
    
    # ─── Criar tabelas em dev ───
    with app.app_context():
        from app.models import user, team, usage  # noqa: F401
        db.create_all()
    
    return app
