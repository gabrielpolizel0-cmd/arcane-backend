# 🔮 ARCANE — Workspace Inteligente para Empresas

Plataforma SaaS de produtividade empresarial com IA (Claude/Anthropic).

## Módulos

| Módulo | Ferramentas |
|--------|-------------|
| **◆ Documentos** | Contratos, Propostas, Relatórios, E-mails corporativos |
| **◈ Dados** | Análise de dados, Insights, Queries SQL, Previsões |
| **◇ Produtividade** | Atas, Resumos de reunião, Onboarding, Base de conhecimento |
| **◉ Conteúdo** | Posts sociais, Blog SEO, E-mail marketing, Descrições de produto |

## Setup Rápido (Desenvolvimento)

```bash
# 1. Clonar e entrar na pasta
cd arcane-backend

# 2. Criar ambiente virtual
python -m venv venv
source venv/bin/activate   # Linux/Mac
# venv\Scripts\activate    # Windows

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Configurar variáveis de ambiente
cp .env.example .env
# Editar .env e colocar sua ANTHROPIC_API_KEY

# 5. Rodar
python run.py
```

A API estará em `http://localhost:5000`.

## Setup com Docker (Produção)

```bash
# 1. Configurar .env
cp .env.example .env
# Editar .env

# 2. Subir tudo (API + PostgreSQL)
docker-compose up -d

# A API estará em http://localhost:5000
```

## Endpoints da API

### Auth
```
POST /api/auth/register    → Criar conta + time
POST /api/auth/login       → Login
POST /api/auth/refresh     → Renovar token
GET  /api/auth/me          → Dados do usuário
PUT  /api/auth/update      → Atualizar perfil
```

### IA (Core)
```
POST /api/ai/generate      → Gerar conteúdo com IA
GET  /api/ai/tools         → Listar ferramentas
```

### Times
```
GET    /api/teams/                    → Dados do time
POST   /api/teams/invite             → Convidar membro
DELETE /api/teams/members/<id>       → Remover membro
PUT    /api/teams/update             → Atualizar time
```

### Billing
```
GET  /api/billing/usage     → Uso atual do mês
GET  /api/billing/history   → Histórico de gerações
GET  /api/billing/plans     → Listar planos (público)
POST /api/billing/upgrade   → Fazer upgrade
```

## Exemplo de Uso

```bash
# Registrar
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name":"João","email":"joao@empresa.com","password":"123456","team_name":"Minha Empresa"}'

# Gerar contrato
curl -X POST http://localhost:5000/api/ai/generate \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer SEU_TOKEN" \
  -d '{"tool":"contrato","input":"Contrato de prestação de serviços de desenvolvimento de software entre empresa X e empresa Y, valor R$ 50.000"}'
```

## Testes

```bash
pip install pytest
python -m pytest tests/ -v
```

## Deploy

### Railway (recomendado para começar)
1. Criar conta em [railway.app](https://railway.app)
2. Conectar repositório GitHub
3. Adicionar PostgreSQL como serviço
4. Configurar variáveis de ambiente
5. Deploy automático!

### Render
1. Criar conta em [render.com](https://render.com)
2. New Web Service → conectar repo
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `gunicorn -c gunicorn.conf.py run:app`

## Próximos Passos

- [ ] Integrar Stripe/Mercado Pago para pagamentos
- [ ] Sistema de convites por e-mail (SendGrid/Resend)
- [ ] Upload de arquivos (PDF, XLSX) para análise
- [ ] Dashboard com gráficos de uso
- [ ] API pública para plano Business
- [ ] Webhooks para integrações
- [ ] Customização de prompts por empresa
