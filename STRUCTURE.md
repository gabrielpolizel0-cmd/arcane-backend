# ========================================
# ARCANE - Workspace Inteligente para Empresas
# Backend Flask API
# ========================================

# ESTRUTURA DO PROJETO:
# arcane-backend/
# ├── .env                    ← variáveis de ambiente (NÃO commitar)
# ├── .env.example            ← template do .env
# ├── requirements.txt        ← dependências
# ├── run.py                  ← entry point
# ├── gunicorn.conf.py        ← config de produção
# ├── Dockerfile              ← container para deploy
# ├── docker-compose.yml      ← orquestração local
# ├── app/
# │   ├── __init__.py         ← factory da app Flask
# │   ├── config.py           ← configurações por ambiente
# │   ├── models/
# │   │   ├── __init__.py
# │   │   ├── user.py         ← modelo de usuário
# │   │   ├── team.py         ← modelo de time/empresa
# │   │   └── usage.py        ← modelo de uso/histórico
# │   ├── routes/
# │   │   ├── __init__.py
# │   │   ├── auth.py         ← registro, login, refresh token
# │   │   ├── ai.py           ← geração com IA (core do produto)
# │   │   ├── teams.py        ← gestão de times
# │   │   └── billing.py      ← planos e uso
# │   ├── services/
# │   │   ├── __init__.py
# │   │   ├── ai_service.py   ← integração com API Anthropic
# │   │   └── usage_service.py← controle de limites
# │   └── utils/
# │       ├── __init__.py
# │       └── decorators.py   ← rate limit, plan check
# └── tests/
#     └── test_api.py         ← testes básicos
