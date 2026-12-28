"""Opt-in local HTTP measurement. Run with pytest -s load_check.py."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from math import ceil
from socket import socket
from statistics import median
from threading import Thread
from time import perf_counter, sleep
import os
import httpx
import uvicorn
from test_workflow import isolated, account, app
from evaluate import generate_fixture, load_samples
from models import Report


def test_populated_search(isolated, tmp_path):
    users = [account(name).get("/api/me").json()["id"] for name in ("Alpha", "Beta")]
    rows = load_samples(generate_fixture(tmp_path))
    with isolated.begin() as db:
        for r in rows:
            db.add(
                Report(
                    org_id=2,
                    author=users[int(r.kind == "lost")],
                    title=r.title,
                    category=r.category,
                    kind=r.kind,
                    description=r.description,
                    location=r.location,
                    day=r.day,
                    colour=r.colour,
                    features=r.features,
                    photo=r.photo,
                    visibility="public",
                    secret="hidden",
                )
            )
    with closing(socket()) as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(
            uvicorn.Config(app, log_level="error", access_log=False, lifespan="off")
        )
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = perf_counter() + 10
            while not server.started:
                assert thread.is_alive() and perf_counter() < deadline
                sleep(0.02)
            url = f"http://127.0.0.1:{sock.getsockname()[1]}"
            paths = [
                "/api/public?limit=24",
                "/api/public?offset=24&limit=24",
                "/api/public?kind=found&limit=24",
                "/api/public?category=wallet&limit=24",
            ]
            with httpx.Client(base_url=url, trust_env=False, timeout=10) as client:

                def read(index):
                    start = perf_counter()
                    try:
                        response = client.get(paths[index % 4])
                        response.raise_for_status()
                        data = response.json()
                        good = len(data) == (16 if index % 4 == 3 else 24) and all(
                            "secret" not in r and "photo" not in r for r in data
                        )
                    except (httpx.HTTPError, ValueError):
                        good = False
                    return good, 1000 * (perf_counter() - start)

                with ThreadPoolExecutor(8) as pool:
                    assert all(ok for ok, _ in pool.map(read, range(16)))
                    start = perf_counter()
                    results = list(pool.map(read, range(800)))
                    elapsed = perf_counter() - start
                times = sorted(t for _, t in results)
                errors = sum(not ok for ok, _ in results)
                print(
                    "PostgreSQL" if os.getenv("TEST_DATABASE_URL") else "SQLite",
                    dict(
                        requests=len(results),
                        workers=8,
                        seconds=elapsed,
                        rps=len(results) / elapsed,
                        errors=errors,
                        median_ms=median(times),
                        p95_ms=times[ceil(0.95 * len(times)) - 1],
                        p99_ms=times[ceil(0.99 * len(times)) - 1],
                    ),
                )
                assert errors == 0
        finally:
            server.should_exit = True
            thread.join(10)
            assert not thread.is_alive()
