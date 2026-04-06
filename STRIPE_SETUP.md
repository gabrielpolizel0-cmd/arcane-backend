# 💳 ARCANE — Guia de Integração Stripe

## Passo a passo completo para receber pagamentos

---

## 1. Criar conta no Stripe

1. Acesse https://stripe.com
2. Clique em "Start now" e crie sua conta
3. **IMPORTANTE**: Para testes, use o modo TEST (toggle no topo do dashboard)

---

## 2. Pegar suas chaves de API

1. No Stripe Dashboard, vá em **Developers → API Keys**
   (URL: https://dashboard.stripe.com/test/apikeys)
2. Copie:
   - **Publishable key** (começa com `pk_test_...`)
   - **Secret key** (começa com `sk_test_...`)

---

## 3. Criar os produtos (planos)

1. Vá em **Product Catalog → Add Product**
   (URL: https://dashboard.stripe.com/test/products/create)

2. **Produto 1 - Starter:**
   - Nome: `Arcane Starter`
   - Descrição: `3 usuários, 500 gerações/mês`
   - Preço: `R$ 97,00` → Recurring → Monthly
   - Clique "Save product"
   - **Copie o Price ID** (aparece na página do produto, começa com `price_...`)

3. **Produto 2 - Business:**
   - Nome: `Arcane Business`
   - Descrição: `15 usuários, gerações ilimitadas`
   - Preço: `R$ 297,00` → Recurring → Monthly
   - Clique "Save product"
   - **Copie o Price ID**

---

## 4. Configurar o backend

### 4.1 Adicionar campos Stripe ao User model

No arquivo `app/models/user.py`, adicione estas 2 linhas depois do campo `role`:

```python
# Stripe
stripe_customer_id = db.Column(db.String(255), nullable=True, index=True)
stripe_subscription_id = db.Column(db.String(255), nullable=True)
```

### 4.2 Copiar o arquivo de rotas

Copie o arquivo `stripe_routes.py` para `app/routes/stripe_routes.py`

### 4.3 Registrar o blueprint

No arquivo `app/__init__.py`, adicione junto com os outros blueprints:

```python
from app.routes.stripe_routes import stripe_bp
app.register_blueprint(stripe_bp, url_prefix="/api/stripe")
```

### 4.4 Instalar a biblioteca do Stripe

```bash
pip install stripe
```

### 4.5 Configurar o .env

Adicione ao seu `.env`:

```
STRIPE_SECRET_KEY=sk_test_SUA_CHAVE
STRIPE_PUBLISHABLE_KEY=pk_test_SUA_CHAVE
STRIPE_PRICE_STARTER=price_SEU_PRICE_ID_STARTER
STRIPE_PRICE_BUSINESS=price_SEU_PRICE_ID_BUSINESS
STRIPE_WEBHOOK_SECRET=whsec_SEU_WEBHOOK_SECRET
FRONTEND_URL=https://arcane-workspace.vercel.app
```

### 4.6 Recriar banco de dados

```bash
python -c "from app import create_app, db; app = create_app(); app.app_context().push(); db.create_all()"
```

---

## 5. Configurar Webhook (quando o backend estiver no ar)

1. No Stripe Dashboard → **Developers → Webhooks**
2. Clique "Add endpoint"
3. URL: `https://seu-backend.railway.app/api/stripe/webhook`
4. Selecione os eventos:
   - `checkout.session.completed`
   - `customer.subscription.updated`
   - `customer.subscription.deleted`
5. Clique "Add endpoint"
6. Copie o **Signing secret** (começa com `whsec_...`)
7. Coloque no `.env` como `STRIPE_WEBHOOK_SECRET`

---

## 6. Endpoints da API Stripe

```
POST /api/stripe/create-checkout    → Cria sessão de pagamento
     Body: { "plan": "starter" }
     Retorna: { "checkout_url": "https://checkout.stripe.com/..." }

POST /api/stripe/customer-portal    → Abre portal de gerenciamento
     Retorna: { "portal_url": "https://billing.stripe.com/..." }

GET  /api/stripe/subscription-status → Status da assinatura
     Retorna: { "plan": "starter", "has_subscription": true, ... }

POST /api/stripe/webhook            → Recebe eventos do Stripe (automático)
```

---

## 7. Como funciona o fluxo de pagamento

```
Usuário clica "Assinar" no frontend
        ↓
Frontend chama POST /api/stripe/create-checkout
        ↓
Backend cria sessão no Stripe e retorna URL
        ↓
Usuário é redirecionado para checkout.stripe.com
        ↓
Usuário paga com cartão (Stripe cuida de tudo)
        ↓
Stripe redireciona de volta pro seu site (?payment=success)
        ↓
Stripe envia webhook pro seu backend
        ↓
Backend atualiza o plano do usuário no banco
        ↓
Usuário agora tem acesso ao plano pago! ✅
```

---

## 8. Testando pagamentos

O Stripe tem cartões de teste:

- **Pagamento aprovado**: `4242 4242 4242 4242`
- **Pagamento recusado**: `4000 0000 0000 0002`
- **Requer autenticação**: `4000 0025 0000 3155`

Data de validade: qualquer data futura
CVC: qualquer 3 dígitos
CEP: qualquer 5 dígitos

---

## 9. Quando for pra produção

1. No Stripe Dashboard, desative o modo TEST
2. Troque as chaves de `sk_test_` para `sk_live_`
3. Troque as chaves de `pk_test_` para `pk_live_`
4. Recrie os produtos com preços reais
5. Atualize os Price IDs no .env
6. Configure webhook com URL de produção
