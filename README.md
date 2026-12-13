# Task Tracker + Prometheus + Grafana (CI/CD)

Стек: Python (FastAPI), Prometheus, Grafana, Docker Compose, GitHub Actions, Docker Hub.

## Запуск локально
    docker compose up -d --build
- API: http://localhost:8000/docs  · метрики: http://localhost:8000/metrics
- Prometheus: http://localhost:9090  (Status → Targets, Alerts)
- Grafana: http://localhost:3000 (admin/admin) → дашборд «Task Tracker API»

## Тести
    pip install -r requirements-dev.txt && pytest -v

## Навантаження / демонстрація алертів
    python load.py normal    # звичайний трафік
    python load.py errors    # спрацює HighErrorRate
    python load.py slow      # спрацює HighLatencyP95
Зупинка API для ApiDown: `docker compose stop api`.

## CI/CD (.github/workflows/ci-cd.yml)
push у main → pytest → збірка і push образу в Docker Hub → deploy на self-hosted runner.
Secrets у GitHub: DOCKERHUB_USERNAME, DOCKERHUB_TOKEN.

## Підтримка
- Логи: `docker compose logs -f api`
- Оновити вручну: `docker compose pull && docker compose up -d`
- Перезавантажити правила: `docker compose restart prometheus`
