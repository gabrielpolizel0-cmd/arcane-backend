"""
ARCANE — Integração Stripe para Assinaturas
=============================================

Este módulo adiciona ao seu backend Flask:
- Checkout de assinatura (Stripe Checkout)
- Webhooks para confirmar pagamentos
- Portal do cliente (gerenciar assinatura)
- Cancelamento de plano

SETUP:
1. Crie conta em https://stripe.com
2. Pegue suas chaves em Dashboard → Developers → API Keys
3. Crie os produtos/preços no Stripe (instruções abaixo)
4. Configure as variáveis no .env
5. Adicione este blueprint ao seu app Flask

CRIANDO PRODUTOS NO STRIPE:
1. Vá em https://dashboard.stripe.com/products
2. Clique "Add product"
3. Crie 2 produtos:

   Produto 1:
   - Nome: "Arcane Starter"
   - Preço: R$ 97,00 / mês (Recurring)
   - Copie o Price ID (começa com price_...)

   Produto 2:
   - Nome: "Arcane Business"
   - Preço: R$ 297,00 / mês (Recurring)
   - Copie o Price ID (começa com price_...)

4. Coloque os Price IDs no .env:
   STRIPE_PRICE_STARTER=price_xxxxx
   STRIPE_PRICE_BUSINESS=price_xxxxx
"""

import os
import stripe
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.user import User
from app.models.team import Team

stripe_bp = Blueprint("stripe", __name__)


def init_stripe():
    """Inicializa o Stripe com a chave secreta."""
    stripe.api_key = os.getenv("STRIPE_SECRET_KEY", "")


# ─── Mapeamento Plano → Price ID ───
def get_price_id(plan):
    prices = {
        "starter": os.getenv("STRIPE_PRICE_STARTER", ""),
        "business": os.getenv("STRIPE_PRICE_BUSINESS", ""),
    }
    return prices.get(plan)


def get_plan_by_price(price_id):
    starter = os.getenv("STRIPE_PRICE_STARTER", "")
    business = os.getenv("STRIPE_PRICE_BUSINESS", "")
    if price_id == starter:
        return "starter"
    elif price_id == business:
        return "business"
    return "starter"


# ═══════════════════════════════════════════
# 1. CRIAR SESSÃO DE CHECKOUT
# ═══════════════════════════════════════════
@stripe_bp.route("/create-checkout", methods=["POST"])
@jwt_required()
def create_checkout():
    """
    Cria uma sessão de checkout do Stripe.
    O frontend redireciona o usuário para a URL retornada.

    Body: { "plan": "starter" ou "business" }
    Retorna: { "checkout_url": "https://checkout.stripe.com/..." }
    """
    init_stripe()
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    data = request.get_json()
    plan = data.get("plan", "starter").lower()

    price_id = get_price_id(plan)
    if not price_id:
        return jsonify({"error": "Plano inválido"}), 400

    # URL do seu frontend
    frontend_url = os.getenv("FRONTEND_URL", "https://arcane-workspace.vercel.app")

    try:
        # Criar ou reutilizar customer no Stripe
        if user.stripe_customer_id:
            customer_id = user.stripe_customer_id
        else:
            customer = stripe.Customer.create(
                email=user.email,
                name=user.name,
                metadata={"user_id": str(user.id)},
            )
            customer_id = customer.id
            user.stripe_customer_id = customer_id
            db.session.commit()

        # Criar sessão de checkout
        session = stripe.checkout.Session.create(
            customer=customer_id,
            payment_method_types=["card"],
            mode="subscription",
            line_items=[{"price": price_id, "quantity": 1}],
            success_url=f"{frontend_url}?payment=success&plan={plan}",
            cancel_url=f"{frontend_url}?payment=cancelled",
            metadata={
                "user_id": str(user.id),
                "plan": plan,
            },
        )

        return jsonify({"checkout_url": session.url})

    except stripe.error.StripeError as e:
        return jsonify({"error": str(e)}), 500


# ═══════════════════════════════════════════
# 2. WEBHOOK DO STRIPE
# ═══════════════════════════════════════════
@stripe_bp.route("/webhook", methods=["POST"])
def stripe_webhook():
    """
    Recebe eventos do Stripe (pagamento confirmado, cancelado, etc).
    Configure no Stripe Dashboard → Developers → Webhooks:
    - URL: https://seu-backend.com/api/stripe/webhook
    - Eventos: checkout.session.completed, customer.subscription.updated,
               customer.subscription.deleted
    """
    init_stripe()
    payload = request.get_data(as_text=True)
    sig_header = request.headers.get("Stripe-Signature")
    endpoint_secret = os.getenv("STRIPE_WEBHOOK_SECRET", "")

    try:
        if endpoint_secret:
            event = stripe.Webhook.construct_event(
                payload, sig_header, endpoint_secret
            )
        else:
            # Modo dev sem webhook secret
            import json
            event = json.loads(payload)
    except (ValueError, stripe.error.SignatureVerificationError) as e:
        return jsonify({"error": str(e)}), 400

    event_type = event.get("type", "")
    data = event.get("data", {}).get("object", {})

    # ─── Checkout completado (pagamento aprovado!) ───
    if event_type == "checkout.session.completed":
        handle_checkout_completed(data)

    # ─── Assinatura atualizada ───
    elif event_type == "customer.subscription.updated":
        handle_subscription_updated(data)

    # ─── Assinatura cancelada ───
    elif event_type == "customer.subscription.deleted":
        handle_subscription_deleted(data)

    return jsonify({"status": "ok"})


def handle_checkout_completed(session):
    """Quando o pagamento é aprovado."""
    customer_id = session.get("customer")
    subscription_id = session.get("subscription")
    metadata = session.get("metadata", {})
    plan = metadata.get("plan", "starter")
    user_id = metadata.get("user_id")

    if user_id:
        user = User.query.get(int(user_id))
    else:
        user = User.query.filter_by(stripe_customer_id=customer_id).first()

    if not user:
        return

    # Atualizar usuário
    user.stripe_customer_id = customer_id
    user.stripe_subscription_id = subscription_id
    user.plan = plan

    # Atualizar time se existir
    if user.team:
        user.team.plan = plan
        member_limits = {"starter": 3, "business": 15, "enterprise": 999}
        user.team.max_members = member_limits.get(plan, 3)
        for member in user.team.members.all():
            member.plan = plan

    db.session.commit()
    print(f"✅ Pagamento aprovado! User {user.email} → Plano {plan}")


def handle_subscription_updated(subscription):
    """Quando a assinatura é alterada (upgrade/downgrade)."""
    customer_id = subscription.get("customer")
    status = subscription.get("status")
    price_id = subscription["items"]["data"][0]["price"]["id"]
    plan = get_plan_by_price(price_id)

    user = User.query.filter_by(stripe_customer_id=customer_id).first()
    if not user:
        return

    if status == "active":
        user.plan = plan
        if user.team:
            user.team.plan = plan
        db.session.commit()
        print(f"🔄 Assinatura atualizada! User {user.email} → {plan}")


def handle_subscription_deleted(subscription):
    """Quando a assinatura é cancelada."""
    customer_id = subscription.get("customer")

    user = User.query.filter_by(stripe_customer_id=customer_id).first()
    if not user:
        return

    user.plan = "free"
    user.stripe_subscription_id = None
    if user.team:
        user.team.plan = "free"
    db.session.commit()
    print(f"❌ Assinatura cancelada! User {user.email}")


# ═══════════════════════════════════════════
# 3. PORTAL DO CLIENTE
# ═══════════════════════════════════════════
@stripe_bp.route("/customer-portal", methods=["POST"])
@jwt_required()
def customer_portal():
    """
    Abre o portal do Stripe onde o cliente pode:
    - Ver faturas
    - Trocar forma de pagamento
    - Cancelar assinatura
    - Fazer upgrade/downgrade

    Retorna: { "portal_url": "https://billing.stripe.com/..." }
    """
    init_stripe()
    user_id = get_jwt_identity()
    user = User.query.get(user_id)

    if not user.stripe_customer_id:
        return jsonify({"error": "Você não tem uma assinatura ativa"}), 400

    frontend_url = os.getenv("FRONTEND_URL", "https://arcane-workspace.vercel.app")

    try:
        session = stripe.billing_portal.Session.create(
            customer=user.stripe_customer_id,
            return_url=f"{frontend_url}?portal=returned",
        )
        return jsonify({"portal_url": session.url})
    except stripe.error.StripeError as e:
        return jsonify({"error": str(e)}), 500


# ═══════════════════════════════════════════
# 4. STATUS DA ASSINATURA
# ═══════════════════════════════════════════
@stripe_bp.route("/subscription-status", methods=["GET"])
@jwt_required()
def subscription_status():
    """Retorna o status da assinatura do usuário."""
    init_stripe()
    user_id = get_jwt_identity()
    user = User.query.get(user_id)

    result = {
        "plan": user.plan,
        "has_subscription": bool(user.stripe_subscription_id),
        "stripe_customer_id": user.stripe_customer_id,
    }

    # Buscar detalhes da assinatura no Stripe
    if user.stripe_subscription_id:
        try:
            sub = stripe.Subscription.retrieve(user.stripe_subscription_id)
            result["subscription"] = {
                "status": sub.status,
                "current_period_end": sub.current_period_end,
                "cancel_at_period_end": sub.cancel_at_period_end,
            }
        except stripe.error.StripeError:
            pass

    return jsonify(result)
