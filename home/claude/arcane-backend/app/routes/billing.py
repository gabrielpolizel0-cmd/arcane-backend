from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.user import User
from app.models.usage import Usage
from app.services.usage_service import check_usage_limit, get_usage_stats

billing_bp = Blueprint("billing", __name__)


@billing_bp.route("/usage", methods=["GET"])
@jwt_required()
def get_usage():
    """Retornar uso atual do mês."""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    plan = user.team.plan if user.team else user.plan
    team_id = user.team_id
    
    usage_info = check_usage_limit(user.id, plan, team_id)
    stats = get_usage_stats(user_id=user.id, team_id=team_id)
    
    return jsonify({
        "plan": plan,
        "usage": usage_info,
        "stats": stats,
    })


@billing_bp.route("/history", methods=["GET"])
@jwt_required()
def get_history():
    """Retornar histórico de gerações."""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    module_filter = request.args.get("module")
    
    per_page = min(per_page, 50)  # Máximo 50 por página
    
    query = Usage.query
    
    # Se tem time, mostra uso do time inteiro
    if user.team_id:
        query = query.filter(Usage.team_id == user.team_id)
    else:
        query = query.filter(Usage.user_id == user.id)
    
    # Filtro por módulo
    if module_filter:
        query = query.filter(Usage.module == module_filter)
    
    # Ordenar por mais recente
    query = query.order_by(Usage.created_at.desc())
    
    # Paginar
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        "history": [u.to_dict() for u in pagination.items],
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
            "has_next": pagination.has_next,
            "has_prev": pagination.has_prev,
        },
    })


@billing_bp.route("/plans", methods=["GET"])
def list_plans():
    """Listar planos disponíveis (público)."""
    plans = [
        {
            "id": "starter",
            "name": "Starter",
            "price_brl": 97,
            "max_users": 3,
            "monthly_generations": 500,
            "features": [
                "3 usuários",
                "500 gerações/mês",
                "4 módulos completos",
                "Suporte por e-mail",
            ],
        },
        {
            "id": "business",
            "name": "Business",
            "price_brl": 297,
            "max_users": 15,
            "monthly_generations": -1,  # ilimitado
            "features": [
                "15 usuários",
                "Gerações ilimitadas",
                "4 módulos + API access",
                "Suporte prioritário",
                "Histórico completo",
            ],
            "recommended": True,
        },
        {
            "id": "enterprise",
            "name": "Enterprise",
            "price_brl": None,  # sob consulta
            "max_users": -1,    # ilimitado
            "monthly_generations": -1,
            "features": [
                "Usuários ilimitados",
                "Gerações ilimitadas",
                "IA personalizada com dados da empresa",
                "SLA dedicado",
                "Integração customizada",
                "Treinamento da equipe",
            ],
        },
    ]
    return jsonify({"plans": plans})


@billing_bp.route("/upgrade", methods=["POST"])
@jwt_required()
def upgrade_plan():
    """
    Iniciar upgrade de plano.
    Em produção, aqui você integra com Stripe/Mercado Pago.
    Por enquanto, faz upgrade direto (para testes).
    """
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    data = request.get_json()
    
    new_plan = data.get("plan", "").strip().lower()
    
    if new_plan not in ("starter", "business", "enterprise"):
        return jsonify({"error": "Plano inválido"}), 400
    
    # Verificar se é owner do time
    if user.team:
        if user.role != "owner":
            return jsonify({"error": "Apenas o owner pode alterar o plano"}), 403
        
        team = user.team
        team.plan = new_plan
        
        # Atualizar limites de membros
        member_limits = {"starter": 3, "business": 15, "enterprise": 999}
        team.max_members = member_limits.get(new_plan, 3)
        
        # Atualizar plano de todos os membros
        for member in team.members.all():
            member.plan = new_plan
    else:
        user.plan = new_plan
    
    db.session.commit()
    
    return jsonify({
        "message": f"Plano atualizado para {new_plan}!",
        "plan": new_plan,
        # Em produção, retornar URL de pagamento:
        # "checkout_url": "https://checkout.stripe.com/..."
    })
