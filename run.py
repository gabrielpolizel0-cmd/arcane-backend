"""
ARCANE - Workspace Inteligente para Empresas
=============================================
Entry point da aplicação.

Para rodar em desenvolvimento:
    python run.py

Para rodar em produção:
    gunicorn -c gunicorn.conf.py run:app
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    print("\n🔮 ARCANE API rodando!")
    print("   → http://localhost:5000")
    print("   → Health: http://localhost:5000/api/health")
    print("   → Docs:   Veja STRUCTURE.md\n")
    app.run(host="0.0.0.0", port=5000, debug=True)
