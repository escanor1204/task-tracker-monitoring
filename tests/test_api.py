import pytest
from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def clean():
    main.TASKS.clear()
    main._next_id = 1


def test_health():
    assert client.get("/health").json() == {"status": "ok", "version": "1.1.0"}


def test_create_and_list():
    r = client.post("/tasks", json={"title": "Написати курсову"})
    assert r.status_code == 201
    assert r.json()["status"] == "todo"
    assert len(client.get("/tasks").json()) == 1


def test_update_status_and_404():
    client.post("/tasks", json={"title": "x"})
    assert client.patch("/tasks/1", json={"status": "done"}).json()["status"] == "done"
    assert client.patch("/tasks/99", json={"status": "done"}).status_code == 404
    assert client.patch("/tasks/1", json={"status": "bad"}).status_code == 422


def test_metrics_exposed():
    client.post("/tasks", json={"title": "m"})
    body = client.get("/metrics").text
    assert "http_requests_total" in body
    assert "tasks_created_total" in body
    assert "http_request_duration_seconds_bucket" in body
    assert 'path="/tasks"' in body
