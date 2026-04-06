"""
Testes básicos da API Arcane.

Rodar: python -m pytest tests/ -v
"""
import json
import pytest
from app import create_app, db


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_headers(client):
    """Registrar usuário e retornar headers com token."""
    response = client.post("/api/auth/register", json={
        "name": "Test User",
        "email": "test@arcane.com",
        "password": "123456",
        "team_name": "Test Team",
    })
    data = json.loads(response.data)
    token = data["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ─── Auth Tests ───

def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert json.loads(r.data)["status"] == "ok"


def test_register(client):
    r = client.post("/api/auth/register", json={
        "name": "João",
        "email": "joao@empresa.com",
        "password": "123456",
        "team_name": "Minha Empresa",
    })
    assert r.status_code == 201
    data = json.loads(r.data)
    assert data["user"]["name"] == "João"
    assert data["team"]["name"] == "Minha Empresa"
    assert "access_token" in data


def test_register_duplicate_email(client):
    client.post("/api/auth/register", json={
        "name": "A", "email": "dup@test.com", "password": "123456",
    })
    r = client.post("/api/auth/register", json={
        "name": "B", "email": "dup@test.com", "password": "123456",
    })
    assert r.status_code == 409


def test_login(client):
    client.post("/api/auth/register", json={
        "name": "Login Test", "email": "login@test.com", "password": "mypass123",
    })
    r = client.post("/api/auth/login", json={
        "email": "login@test.com", "password": "mypass123",
    })
    assert r.status_code == 200
    assert "access_token" in json.loads(r.data)


def test_login_wrong_password(client):
    client.post("/api/auth/register", json={
        "name": "X", "email": "wrong@test.com", "password": "correct",
    })
    r = client.post("/api/auth/login", json={
        "email": "wrong@test.com", "password": "incorrect",
    })
    assert r.status_code == 401


def test_me(client, auth_headers):
    r = client.get("/api/auth/me", headers=auth_headers)
    assert r.status_code == 200
    data = json.loads(r.data)
    assert data["user"]["email"] == "test@arcane.com"


# ─── Tools Tests ───

def test_list_tools(client, auth_headers):
    r = client.get("/api/ai/tools", headers=auth_headers)
    assert r.status_code == 200
    data = json.loads(r.data)
    assert "docs" in data["modules"]
    assert "data" in data["modules"]


def test_generate_no_auth(client):
    r = client.post("/api/ai/generate", json={
        "tool": "contrato", "input": "teste",
    })
    assert r.status_code == 401


# ─── Billing Tests ───

def test_list_plans(client):
    r = client.get("/api/billing/plans")
    assert r.status_code == 200
    data = json.loads(r.data)
    assert len(data["plans"]) == 3


def test_usage(client, auth_headers):
    r = client.get("/api/billing/usage", headers=auth_headers)
    assert r.status_code == 200
    data = json.loads(r.data)
    assert data["plan"] == "starter"
    assert data["usage"]["current"] == 0


def test_history_empty(client, auth_headers):
    r = client.get("/api/billing/history", headers=auth_headers)
    assert r.status_code == 200
    data = json.loads(r.data)
    assert data["history"] == []


# ─── Team Tests ───

def test_get_team(client, auth_headers):
    r = client.get("/api/teams/", headers=auth_headers)
    assert r.status_code == 200
    data = json.loads(r.data)
    assert data["team"]["name"] == "Test Team"
