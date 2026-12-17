import asyncio
import sqlite3
import time
from datetime import timedelta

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


def test_restart_reuses_fresh_summary_and_honours_original_deadline(tmp_path):
    config = settings(tmp_path)
    store = BlobStore(config.data_dir, config.public_url)
    store.initialize()
    saved = store.collect_summary()
    with store._connect() as db:
        db.execute("UPDATE storage_summary SET collected_at = collected_at - 1200")
    worker = StatisticsWorker(store)
    delay = asyncio.run(worker.refresh())
    assert 2390 < delay <= 2400
    assert worker.snapshot.collected == saved.collected - timedelta(seconds=1200)
    with store._connect() as db:
        db.execute("UPDATE storage_summary SET collected_at = collected_at - 2400")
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
