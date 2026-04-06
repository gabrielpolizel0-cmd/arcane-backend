"""Configuração do Gunicorn para produção."""

bind = "0.0.0.0:5000"
workers = 4
worker_class = "sync"
timeout = 120          # Gerações com IA podem demorar
keepalive = 5
max_requests = 1000
max_requests_jitter = 50

# Logging
accesslog = "-"
errorlog = "-"
loglevel = "info"

# Segurança
limit_request_line = 8190
limit_request_fields = 100
