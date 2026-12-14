"""Task Tracker API: простий REST-сервіс з метриками Prometheus."""
import asyncio
import time

from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel
from prometheus_client import (CONTENT_TYPE_LATEST, Counter, Gauge, Histogram,
                               generate_latest)

app = FastAPI(title="Task Tracker API")

# ---------- Метрики ----------
# Counter: тільки зростає. Рахуємо запити за методом, шляхом і статусом.
REQUESTS = Counter("http_requests_total", "Кількість HTTP-запитів",
                   ["method", "path", "status"])
# Histogram: розподіл тривалості запитів, з нього рахуємо p95 у Prometheus.
LATENCY = Histogram("http_request_duration_seconds", "Тривалість обробки запиту, с",
                    ["method", "path"],
                    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5))
# Gauge: значення, що росте і падає.
IN_PROGRESS = Gauge("http_requests_in_progress", "Запити, що обробляються зараз")
TASKS_CREATED = Counter("tasks_created_total", "Створено завдань (бізнес-метрика)")
TASKS_ACTIVE = Gauge("tasks_active", "Завдання зі статусом, відмінним від done")

# ---------- Дані (в пам'яті) ----------
TASKS: dict[int, dict] = {}
_next_id = 1


class TaskIn(BaseModel):
    title: str


class StatusIn(BaseModel):
    status: str  # todo | in_progress | done


def _refresh_active():
    TASKS_ACTIVE.set(sum(1 for t in TASKS.values() if t["status"] != "done"))


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)
    IN_PROGRESS.inc()
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        route = request.scope.get("route")
        path = route.path if route else "unmatched"  # шаблон шляху, а не реальний URL
        LATENCY.labels(request.method, path).observe(time.perf_counter() - start)
        REQUESTS.labels(request.method, path, str(status)).inc()
        IN_PROGRESS.dec()


@app.get("/health")
def health():
    return {"status": "ok", "version": "1.1.0"}


@app.get("/tasks")
def list_tasks():
    return list(TASKS.values())


@app.post("/tasks", status_code=201)
def create_task(body: TaskIn):
    global _next_id
    task = {"id": _next_id, "title": body.title, "status": "todo"}
    TASKS[_next_id] = task
    _next_id += 1
    TASKS_CREATED.inc()
    _refresh_active()
    return task


@app.patch("/tasks/{task_id}")
def update_status(task_id: int, body: StatusIn):
    if body.status not in ("todo", "in_progress", "done"):
        raise HTTPException(422, "Невірний статус")
    if task_id not in TASKS:
        raise HTTPException(404, "Завдання не знайдено")
    TASKS[task_id]["status"] = body.status
    _refresh_active()
    return TASKS[task_id]


# --- Демо-ендпоінти для перевірки алертів ---
@app.get("/debug/error")
def debug_error():
    raise HTTPException(500, "Штучна помилка для демонстрації алерта")


@app.get("/debug/slow")
async def debug_slow(seconds: float = 1.0):
    await asyncio.sleep(min(seconds, 10))
    return {"slept": seconds}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
