import asyncio
import sqlite3
import time
from datetime import timedelta
from types import SimpleNamespace

from starlette.testclient import TestClient
from test_grove import authorization, public_key, settings, signing_key, upload

from grove.main import create_app
from grove.statistics import INTERVAL, StatisticsWorker
from grove.store import BlobStore


def wait_for_summary(app):
    for _ in range(200):
        if app.state.statistics.snapshot is not None:
            return
        time.sleep(0.01)
    raise AssertionError("No background summary")


def advance_hour(app, client):
    worker = app.state.statistics
    worker.snapshot = worker.snapshot._replace(
        collected=worker.snapshot.collected - timedelta(hours=1)
    )
    return client.portal.call(worker.refresh)


def test_empty_statistics_and_homepage(tmp_path):
    app = create_app(settings(tmp_path))
    with TestClient(app) as client:
        wait_for_summary(app)
        home = client.get("/", headers={"Accept": "text/html"})
        assert 'href="statistics">Statistics</a>' in home.text
        page = client.get("/statistics")
        assert page.status_code == 200
        assert page.headers["content-type"].startswith("text/html")
        assert page.headers["cache-control"] == "no-store"
        assert "Stored objects" in page.text and "<dd>0</dd>" in page.text
        assert "Total storage" in page.text and "0.00 <small>MB" in page.text
        assert "UTC</time>" in page.text


def test_statistics_count_shared_bytes_once(tmp_path):
    app = create_app(settings(tmp_path))
    alice, bob = signing_key(), signing_key()
    with TestClient(app) as client:
        wait_for_summary(app)
        body = b"x" * 750_000
        digest, result = upload(client, alice, body)
        assert result.status_code == 201
        assert upload(client, bob, body)[1].status_code == 200
        assert upload(client, alice, b"y" * 500_000)[1].status_code == 201
        assert "<dd>0</dd>" in client.get("/statistics").text
        advance_hour(app, client)
        first = client.get("/statistics")
        assert "<dd>2</dd>" in first.text and "1.25 <small>MB" in first.text
        summary = app.state.store.read_summary()
        assert summary.uploaders == 2
        assert summary.uploads_day == 2
        assert summary.size_counts == (0, 0, 2, 0, 0)
        assert summary.largest_bytes == 875_000
        assert summary.top_five_bytes == 1_250_000
        assert "70.0%" in first.text and "100.0%" in first.text
        for secret in (digest, public_key(alice), public_key(bob)):
            assert secret not in first.text
        for key in (alice, bob):
            result = client.delete(
                f"/{digest}",
                headers={
                    "Authorization": authorization(key, "delete", blob_hash=digest)
                },
            )
            assert result.status_code == 204
        assert client.get("/statistics").text == first.text
        advance_hour(app, client)
        updated = client.get("/statistics")
        assert app.state.statistics.snapshot.uploads_day == 2
        assert app.state.statistics.snapshot.uploaders == 1
        assert "<dd>1</dd>" in updated.text and "0.50 <small>MB" in updated.text


def test_refresh_failure_keeps_last_summary(tmp_path, monkeypatch):
    app = create_app(settings(tmp_path))
    with TestClient(app) as client:
        wait_for_summary(app)
        assert upload(client, signing_key(), b"small")[1].status_code == 201
        advance_hour(app, client)
        store = app.state.store
        saved = store.read_summary()
        assert saved.count == 1

        def unavailable():
            raise sqlite3.OperationalError("synthetic failure")

        monkeypatch.setattr(store, "collect_summary", unavailable)
        assert advance_hour(app, client) == 3600
        page = client.get("/statistics").text
        assert "&lt;0.01 <small>MB" in page and "overdue" in page
        assert store.read_summary() == saved


def test_page_never_collects_while_waiting_for_first_summary(tmp_path, monkeypatch):
    app = create_app(settings(tmp_path))
    calls = []

    def unavailable():
        calls.append(1)
        raise sqlite3.OperationalError("synthetic failure")

    monkeypatch.setattr(app.state.store, "collect_summary", unavailable)
    with TestClient(app) as client:
        for _ in range(3):
            page = client.get("/statistics")
            assert "Awaiting the first" in page.text
            assert "<dd>0</dd>" not in page.text
    assert calls == [1]


def test_restart_reuses_fresh_summary_and_honours_original_deadline(
    tmp_path, monkeypatch
):
    config = settings(tmp_path)
    store = BlobStore(config.data_dir, config.public_url)
    store.initialize()
    saved = store.collect_summary()
    now = saved.collected.timestamp() + 1200
    monkeypatch.setattr("grove.statistics.time", SimpleNamespace(time=lambda: now))
    worker = StatisticsWorker(store)
    assert asyncio.run(worker.refresh()) == 2400
    assert worker.snapshot == saved
    now += 2400
    monkeypatch.setattr(
        "grove.store.time", SimpleNamespace(time=lambda: now, monotonic=time.monotonic)
    )
    restarted = StatisticsWorker(store)
    assert INTERVAL == 3600
    assert 3590 < asyncio.run(restarted.refresh()) <= INTERVAL
    assert restarted.snapshot == store.read_summary()


def test_background_collection_without_visitors(tmp_path, monkeypatch):
    config = settings(tmp_path)
    store = BlobStore(config.data_dir, config.public_url)
    store.initialize()
    worker = StatisticsWorker(store)
    calls = []
    original = store.collect_summary

    def collect():
        calls.append(1)
        return original()

    async def wake_after_hour(stop, timeout):
        await stop
        assert 3590 < timeout <= 3600
        if len(calls) == 2:
            worker.stopping.set()
        else:
            worker.snapshot = worker.snapshot._replace(
                collected=worker.snapshot.collected - timedelta(hours=1)
            )

    monkeypatch.setattr(store, "collect_summary", collect)
    monkeypatch.setattr(asyncio, "wait_for", wake_after_hour)
    monkeypatch.setattr(worker.stopping, "wait", lambda: asyncio.sleep(0))
    asyncio.run(worker.run())
    assert calls == [1, 1]


def test_size_thresholds_concentration_and_day_boundary(tmp_path, monkeypatch):
    store = BlobStore(tmp_path, "https://grove.example")
    store.initialize()
    now = int(time.time())
    monkeypatch.setattr(
        "grove.store.time", SimpleNamespace(time=lambda: now, monotonic=time.monotonic)
    )
    sizes = [0, 9999, 10000, 100000, 1000000, 10000000]
    with store._connect() as db:
        for i, size in enumerate(sizes):
            uploaded = now - 86400 + i
            db.execute(
                "INSERT INTO blob VALUES (?,?,?,?)",
                (str(i), size, "text/plain", uploaded),
            )
            db.execute(
                "INSERT INTO blob_owner VALUES (?,?,?)", (str(i), str(i), uploaded)
            )
        db.execute("INSERT INTO blob VALUES ('7',1,'text/plain',?)", (now,))
        db.execute("INSERT INTO blob_owner VALUES ('7','0',?)", (now,))
    summary = store.collect_summary()
    assert summary.size_counts == (3, 1, 1, 1, 1)
    assert summary.uploaders == 6
    assert summary.uploads_day == 6
    assert summary.largest_bytes == 10000000
    assert summary.top_five_bytes == sum(sizes)
    assert summary.growth_week is None
    assert store.read_summary() == summary


def test_upgrade_and_weekly_change(tmp_path, monkeypatch):
    store = BlobStore(tmp_path, "https://grove.example")
    now = int(time.time())
    week = 7 * 86400
    with sqlite3.connect(store.database_path) as db:
        db.execute("""CREATE TABLE storage_summary (
            id INTEGER PRIMARY KEY, object_count INTEGER NOT NULL,
            total_bytes INTEGER NOT NULL, collected_at INTEGER NOT NULL)""")
        db.execute("INSERT INTO storage_summary VALUES (1,1,500,?)", (now - week,))
    store.initialize()
    assert store.read_summary() is None
    monkeypatch.setattr(
        "grove.store.time", SimpleNamespace(time=lambda: now, monotonic=time.monotonic)
    )
    assert store.collect_summary().growth_week == -500
    with store._connect() as db:
        db.execute("INSERT INTO blob VALUES ('blob',1000,'text/plain',?)", (now,))
        db.execute("INSERT INTO blob_owner VALUES ('blob','key',?)", (now,))
    assert store.collect_summary().growth_week == 500
    now += 3601
    assert store.collect_summary().growth_week is None
    with store._connect() as db:
        db.execute("DELETE FROM blob")
    assert store.collect_summary().uploads_day == 1
    now += 2 * 86400
    assert store.collect_summary().uploads_day == 0
    with store._connect() as db:
        assert db.execute("SELECT COUNT(*) FROM removed_uploads").fetchone()[0] == 0
        assert (
            db.execute("SELECT MIN(collected_at) FROM storage_history").fetchone()[0]
            >= now - 8 * 86400
        )
