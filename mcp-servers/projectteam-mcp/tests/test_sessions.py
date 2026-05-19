import time
import pytest
from db import Database


@pytest.fixture
def db(tmp_path):
    return Database(tmp_path / "test.db")


def test_register_returns_session_id(db):
    sid = db.register_session(repo_path="/r", branch="pt/1", phase="plan")
    assert sid


def test_list_active_filters_by_repo(db):
    db.register_session(repo_path="/r1", branch="b1", phase="plan")
    db.register_session(repo_path="/r2", branch="b2", phase="plan")
    rows = db.list_active_sessions("/r1")
    assert len(rows) == 1
    assert rows[0]["repo_path"] == "/r1"


def test_heartbeat_updates_phase_and_timestamp(db):
    sid = db.register_session(repo_path="/r", branch=None, phase="plan")
    time.sleep(0.01)
    db.heartbeat(sid, phase="impl", status="active")
    [row] = db.list_active_sessions("/r")
    assert row["phase"] == "impl"


def test_unregister_removes_session(db):
    sid = db.register_session(repo_path="/r", branch=None, phase="plan")
    db.unregister_session(sid)
    assert db.list_active_sessions("/r") == []


def test_stale_sessions_excluded(db):
    sid = db.register_session(repo_path="/r", branch=None, phase="plan")
    db._set_heartbeat_for_test(sid, time.time() - 120)
    assert db.list_active_sessions("/r", max_stale_seconds=60) == []
