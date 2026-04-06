from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt_identity
from app.models.user import User
from app.services.usage_service import check_usage_limit


def plan_required(*allowed_plans):
    """Decorator que verifica se o usuário tem o plano necessário."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user_id = get_jwt_identity()
            user = User.query.get(user_id)
            if not user:
                return jsonify({"error": "Usuário não encontrado"}), 404
            
            plan = user.team.plan if user.team else user.plan
            if plan not in allowed_plans:
                return jsonify({
                    "error": "Plano insuficiente",
                    "required": list(allowed_plans),
                    "current": plan,
                }), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def usage_limit_check(f):
    """Decorator que verifica se o usuário ainda tem gerações disponíveis."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        if not user:
            return jsonify({"error": "Usuário não encontrado"}), 404
        
        plan = user.team.plan if user.team else user.plan
        team_id = user.team_id
        
        usage_info = check_usage_limit(user_id, plan, team_id)
        if not usage_info["allowed"]:
            return jsonify({
                "error": "Limite de gerações atingido",
                "usage": usage_info,
                "message": "Faça upgrade do seu plano para continuar gerando.",
            }), 429
        
        return f(*args, **kwargs)
    return decorated_function
