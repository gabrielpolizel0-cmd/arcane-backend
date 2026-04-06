from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import limiter
from app.models.user import User
from app.services.ai_service import generate_with_ai, TOOL_PROMPTS
from app.services.usage_service import record_usage, check_usage_limit
from app.utils.decorators import usage_limit_check

ai_bp = Blueprint("ai", __name__)


@ai_bp.route("/generate", methods=["POST"])
@jwt_required()
@limiter.limit("30 per minute")
@usage_limit_check
def generate():
    """
    Endpoint principal — gerar conteúdo com IA.
    
    Body:
    {
        "tool": "contrato",         # ID da ferramenta
        "input": "texto do usuário" # Conteúdo para processar
    }
    """
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    data = request.get_json()
    
    tool_id = data.get("tool", "").strip()
    user_input = data.get("input", "").strip()
    
    # Validações
    if not tool_id:
        return jsonify({"error": "Campo 'tool' é obrigatório"}), 400
    
    if tool_id not in TOOL_PROMPTS:
        return jsonify({
            "error": f"Ferramenta '{tool_id}' não existe",
            "available_tools": list(TOOL_PROMPTS.keys()),
        }), 400
    
    if not user_input:
        return jsonify({"error": "Campo 'input' é obrigatório"}), 400
    
    if len(user_input) > 15000:
        return jsonify({"error": "Texto muito longo (máx: 15.000 caracteres)"}), 400
    
    # Gerar com IA
    try:
        result = generate_with_ai(tool_id, user_input)
    except Exception as e:
        return jsonify({"error": f"Erro ao gerar: {str(e)}"}), 500
    
    # Registrar uso
    usage = record_usage(
        user_id=user.id,
        team_id=user.team_id,
        module=result["module"],
        tool=result["tool"],
        input_text=user_input,
        output_text=result["output"],
        input_tokens=result["input_tokens"],
        output_tokens=result["output_tokens"],
    )
    
    # Verificar uso atualizado
    plan = user.team.plan if user.team else user.plan
    usage_info = check_usage_limit(user.id, plan, user.team_id)
    
    return jsonify({
        "output": result["output"],
        "usage_id": usage.id,
        "tokens": {
            "input": result["input_tokens"],
            "output": result["output_tokens"],
        },
        "usage": usage_info,
    })


@ai_bp.route("/tools", methods=["GET"])
@jwt_required()
def list_tools():
    """Listar todas as ferramentas disponíveis."""
    tools = {
        "docs": {
            "name": "Automação de Documentos",
            "tools": ["contrato", "proposta", "relatorio", "email_corp"],
        },
        "data": {
            "name": "Análise de Dados",
            "tools": ["analise", "dashboard_text", "sql", "previsao"],
        },
        "produtividade": {
            "name": "Hub de Produtividade",
            "tools": ["ata", "resumo_reuniao", "onboarding", "knowledge"],
        },
        "conteudo": {
            "name": "Geração de Conteúdo",
            "tools": ["post_social", "blog", "email_mkt", "descricao"],
        },
    }
    return jsonify({"modules": tools})
