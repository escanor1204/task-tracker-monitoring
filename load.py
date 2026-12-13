"""Генератор навантаження для демонстрації метрик. Запуск: python load.py [normal|errors|slow]"""
import json, sys, time, urllib.request

BASE = "http://localhost:8000"
mode = sys.argv[1] if len(sys.argv) > 1 else "normal"


def call(path, method="GET", data=None):
    req = urllib.request.Request(BASE + path, method=method,
                                 data=json.dumps(data).encode() if data else None,
                                 headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=15).read()
    except Exception:
        pass


i = 0
while True:
    i += 1
    if mode == "errors":
        call("/debug/error")
    elif mode == "slow":
        call("/debug/slow?seconds=1")
    else:
        call("/tasks", "POST", {"title": f"Task {i}"})
        call("/tasks")
        call(f"/tasks/{i}", "PATCH", {"status": "done"} if i % 2 else {"status": "in_progress"})
    time.sleep(0.2)
