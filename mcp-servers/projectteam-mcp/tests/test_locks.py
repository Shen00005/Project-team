import pytest
from db import Database


@pytest.fixture
def db(tmp_path):
    d = Database(tmp_path / "t.db")
    d.register_session(session_id="s1", repo_path="/r", branch=None, phase="plan")
    d.register_session(session_id="s2", repo_path="/r", branch=None, phase="plan")
    return d


def test_claim_succeeds_for_free_resource(db):
    result = db.claim_resource("s1", "branch", "main")
    assert result == {"ok": True}


def test_claim_fails_when_held(db):
    db.claim_resource("s1", "branch", "main")
    result = db.claim_resource("s2", "branch", "main")
    assert result == {"ok": False, "held_by": "s1"}


def test_release_allows_reclaim(db):
    db.claim_resource("s1", "branch", "main")
    db.release_resource("s1", "branch", "main")
    assert db.claim_resource("s2", "branch", "main") == {"ok": True}


def test_release_by_non_holder_is_noop(db):
    db.claim_resource("s1", "branch", "main")
    db.release_resource("s2", "branch", "main")
    assert db.claim_resource("s2", "branch", "main") == {"ok": False, "held_by": "s1"}
