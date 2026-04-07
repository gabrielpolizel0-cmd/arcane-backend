import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Configuração base."""
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-troque-em-producao")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # JWT
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "jwt-dev-secret")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        seconds=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES", 3600))
    )
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(
        seconds=int(os.getenv("JWT_REFRESH_TOKEN_EXPIRES", 2592000))
    )
    
    # Anthropic
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    ANTHROPIC_MODEL = "claude-sonnet-4-20250514"
    ANTHROPIC_MAX_TOKENS = 2048
    
    # Limites por plano (gerações/mês)
    PLAN_LIMITS = {
        "free": int(os.getenv("PLAN_FREE_LIMIT", 5)),
        "starter": int(os.getenv("PLAN_STARTER_LIMIT", 150)),
        "business": int(os.getenv("PLAN_BUSINESS_LIMIT", 500)),
        "unlimited": int(os.getenv("PLAN_UNLIMITED_LIMIT", 999999)),
    }
    
    # Preços (centavos BRL) - usado para referência
    PLAN_PRICES = {
        "free": 0,
        "starter": 9700,       # R$ 97
        "business": 29700,     # R$ 297
        "unlimited": 89700,    # R$ 897
    }


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "sqlite:///arcane_dev.db"
    )


class ProductionConfig(Config):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")
    
    # Em produção, forçar HTTPS
    JWT_COOKIE_SECURE = True


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///arcane_test.db"


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}
