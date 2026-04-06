from datetime import datetime, timezone
from sqlalchemy import func, extract
from app import db
from app.models.usage import Usage
from flask import current_app


def get_monthly_usage(user_id: int, team_id: int = None) -> int:
    """Retorna o total de gerações no mês atual."""
    now = datetime.now(timezone.utc)
    
    query = db.session.query(func.count(Usage.id)).filter(
        extract("year", Usage.created_at) == now.year,
        extract("month", Usage.created_at) == now.month,
    )
    
    # Se tem time, conta uso do time inteiro
    if team_id:
        query = query.filter(Usage.team_id == team_id)
    else:
        query = query.filter(Usage.user_id == user_id)
    
    return query.scalar() or 0


def check_usage_limit(user_id: int, plan: str, team_id: int = None) -> dict:
    """
    Verifica se o usuário/time ainda pode gerar.
    
    Retorna:
        {
            "allowed": bool,
            "current": int,
            "limit": int,
            "remaining": int,
        }
    """
    limit = current_app.config["PLAN_LIMITS"].get(plan, 0)
    current = get_monthly_usage(user_id, team_id)
    remaining = max(0, limit - current)
    
    return {
        "allowed": current < limit,
        "current": current,
        "limit": limit,
        "remaining": remaining,
    }


def record_usage(user_id: int, team_id: int, module: str, tool: str,
                 input_text: str, output_text: str,
                 input_tokens: int = 0, output_tokens: int = 0) -> Usage:
    """Registra um uso no banco de dados."""
    usage = Usage(
        user_id=user_id,
        team_id=team_id,
        module=module,
        tool=tool,
        input_text=input_text,
        output_text=output_text,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )
    db.session.add(usage)
    db.session.commit()
    return usage


def get_usage_stats(user_id: int = None, team_id: int = None) -> dict:
    """Retorna estatísticas de uso para o dashboard."""
    now = datetime.now(timezone.utc)
    
    base_query = db.session.query(Usage)
    if team_id:
        base_query = base_query.filter(Usage.team_id == team_id)
    elif user_id:
        base_query = base_query.filter(Usage.user_id == user_id)
    
    # Uso mensal
    monthly = base_query.filter(
        extract("year", Usage.created_at) == now.year,
        extract("month", Usage.created_at) == now.month,
    )
    
    # Por módulo
    by_module = db.session.query(
        Usage.module, func.count(Usage.id)
    ).filter(
        extract("year", Usage.created_at) == now.year,
        extract("month", Usage.created_at) == now.month,
    )
    if team_id:
        by_module = by_module.filter(Usage.team_id == team_id)
    elif user_id:
        by_module = by_module.filter(Usage.user_id == user_id)
    by_module = by_module.group_by(Usage.module).all()
    
    # Tokens totais do mês
    tokens = db.session.query(
        func.sum(Usage.input_tokens),
        func.sum(Usage.output_tokens),
    )
    if team_id:
        tokens = tokens.filter(Usage.team_id == team_id)
    elif user_id:
        tokens = tokens.filter(Usage.user_id == user_id)
    tokens = tokens.filter(
        extract("year", Usage.created_at) == now.year,
        extract("month", Usage.created_at) == now.month,
    ).first()
    
    return {
        "monthly_generations": monthly.count(),
        "by_module": {m: c for m, c in by_module},
        "total_input_tokens": tokens[0] or 0,
        "total_output_tokens": tokens[1] or 0,
    }
