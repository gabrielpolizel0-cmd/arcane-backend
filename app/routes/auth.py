import re
from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity,
)
from app import db, limiter
from app.models.user import User
from app.models.team import Team

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
@limiter.limit("5 per minute")
def register():
    """Registrar novo usuário + criar time."""
    data = request.get_json()
    
    # Validações
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    team_name = data.get("team_name", "").strip()
    
    if not all([name, email, password]):
        return jsonify({"error": "Nome, e-mail e senha são obrigatórios"}), 400
    
    if len(password) < 6:
        return jsonify({"error": "Senha deve ter pelo menos 6 caracteres"}), 400
    
    if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        return jsonify({"error": "E-mail inválido"}), 400
    
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "E-mail já cadastrado"}), 409
    
    # Criar time (se fornecido)
    team = None
    if team_name:
        slug = re.sub(r"[^a-z0-9]+", "-", team_name.lower()).strip("-")
        # Garantir slug único
        base_slug = slug
        counter = 1
        while Team.query.filter_by(slug=slug).first():
            slug = f"{base_slug}-{counter}"
            counter += 1
        
        team = Team(name=team_name, slug=slug, plan="starter")
        db.session.add(team)
        db.session.flush()  # Gerar ID
    
    # Criar usuário
    user = User(
        name=name,
        email=email,
        plan="starter",
        team_id=team.id if team else None,
        role="owner" if team else "member",
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    
    # Gerar tokens
    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))
    
    return jsonify({
        "message": "Conta criada com sucesso!",
        "user": user.to_dict(),
        "team": team.to_dict() if team else None,
        "access_token": access_token,
        "refresh_token": refresh_token,
    }), 201


@auth_bp.route("/login", methods=["POST"])
@limiter.limit("10 per minute")
def login():
    """Login com e-mail e senha."""
    data = request.get_json()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    
    if not all([email, password]):
        return jsonify({"error": "E-mail e senha são obrigatórios"}), 400
    
    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "E-mail ou senha incorretos"}), 401
    
    if not user.is_active:
        return jsonify({"error": "Conta desativada"}), 403
    
    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))
    
    return jsonify({
        "user": user.to_dict(),
        "team": user.team.to_dict() if user.team else None,
        "access_token": access_token,
        "refresh_token": refresh_token,
    })


@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    """Renovar access token."""
    user_id = get_jwt_identity()
    access_token = create_access_token(identity=str(user.id))
    return jsonify({"access_token": access_token})


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    """Retornar dados do usuário logado."""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "Usuário não encontrado"}), 404
    
    return jsonify({
        "user": user.to_dict(),
        "team": user.team.to_dict() if user.team else None,
    })


@auth_bp.route("/update", methods=["PUT"])
@jwt_required()
def update_profile():
    """Atualizar perfil do usuário."""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "Usuário não encontrado"}), 404
    
    data = request.get_json()
    
    if "name" in data:
        user.name = data["name"].strip()
    
    if "password" in data and len(data["password"]) >= 6:
        user.set_password(data["password"])
    
    db.session.commit()
    return jsonify({"user": user.to_dict(), "message": "Perfil atualizado!"})
