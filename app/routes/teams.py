from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.user import User
from app.models.team import Team

teams_bp = Blueprint("teams", __name__)


@teams_bp.route("/", methods=["GET"])
@jwt_required()
def get_team():
    """Retornar dados do time do usuário."""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.team:
        return jsonify({"error": "Você não pertence a nenhum time"}), 404
    
    members = [m.to_dict() for m in user.team.members.all()]
    
    return jsonify({
        "team": user.team.to_dict(),
        "members": members,
    })


@teams_bp.route("/invite", methods=["POST"])
@jwt_required()
def invite_member():
    """Convidar membro para o time."""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.team:
        return jsonify({"error": "Você não pertence a nenhum time"}), 404
    
    if user.role not in ("owner", "admin"):
        return jsonify({"error": "Apenas owners e admins podem convidar"}), 403
    
    team = user.team
    if team.members.count() >= team.max_members:
        return jsonify({
            "error": "Limite de membros atingido",
            "max_members": team.max_members,
            "message": "Faça upgrade do plano para adicionar mais membros.",
        }), 403
    
    data = request.get_json()
    email = data.get("email", "").strip().lower()
    
    if not email:
        return jsonify({"error": "E-mail é obrigatório"}), 400
    
    # Verificar se já é membro
    existing = User.query.filter_by(email=email).first()
    if existing and existing.team_id == team.id:
        return jsonify({"error": "Usuário já é membro do time"}), 409
    
    if existing:
        # Usuário existe → adicionar ao time
        existing.team_id = team.id
        existing.role = "member"
        existing.plan = team.plan
        db.session.commit()
        return jsonify({
            "message": f"{existing.name} adicionado ao time!",
            "member": existing.to_dict(),
        })
    
    # Usuário não existe → retornar info para enviar convite por e-mail
    return jsonify({
        "message": "Usuário não encontrado. Envie um convite por e-mail.",
        "invite_email": email,
        "team": team.to_dict(),
    }), 202


@teams_bp.route("/members/<int:member_id>", methods=["DELETE"])
@jwt_required()
def remove_member(member_id):
    """Remover membro do time."""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.team:
        return jsonify({"error": "Você não pertence a nenhum time"}), 404
    
    if user.role not in ("owner", "admin"):
        return jsonify({"error": "Sem permissão"}), 403
    
    member = User.query.get(member_id)
    if not member or member.team_id != user.team_id:
        return jsonify({"error": "Membro não encontrado"}), 404
    
    if member.role == "owner":
        return jsonify({"error": "Não é possível remover o owner"}), 403
    
    member.team_id = None
    member.role = "member"
    db.session.commit()
    
    return jsonify({"message": f"{member.name} removido do time"})


@teams_bp.route("/update", methods=["PUT"])
@jwt_required()
def update_team():
    """Atualizar dados do time."""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if not user.team or user.role != "owner":
        return jsonify({"error": "Apenas o owner pode editar o time"}), 403
    
    data = request.get_json()
    team = user.team
    
    if "name" in data:
        team.name = data["name"].strip()
    
    db.session.commit()
    return jsonify({"team": team.to_dict(), "message": "Time atualizado!"})
