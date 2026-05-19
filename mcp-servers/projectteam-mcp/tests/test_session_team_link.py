import pytest
from db import Database


@pytest.fixture
def db(tmp_path):
    d = Database(tmp_path / "t.db")
    d.pid = d.create_program(name="p1", goal="g")
    d.tid1 = d.create_team(program_id=d.pid, name="api", charter="c")
    d.tid2 = d.create_team(program_id=d.pid, name="web", charter="c")
    return d


def test_register_session_with_team_and_program(db):
    sid = db.register_session(
        repo_path="/r", branch=None, phase="plan",
        team_id=db.tid1, program_id=db.pid,
    )
    [row] = db.list_active_sessions(repo_path="/r")
    assert row["team_id"] == db.tid1
    assert row["program_id"] == db.pid


def test_list_sessions_by_program(db):
    db.register_session(repo_path="/r1", branch=None, phase="plan",
                        team_id=db.tid1, program_id=db.pid)
    db.register_session(repo_path="/r2", branch=None, phase="plan",
                        team_id=db.tid2, program_id=db.pid)
    rows = db.list_sessions_by_program(program_id=db.pid)
    assert len(rows) == 2
    assert {r["team_id"] for r in rows} == {db.tid1, db.tid2}


def test_list_sessions_by_program_skips_other_programs(db):
    pid2 = db.create_program(name="p2", goal="g")
    tid_other = db.create_team(program_id=pid2, name="api", charter="c")
    db.register_session(repo_path="/r1", branch=None, phase="plan",
                        team_id=db.tid1, program_id=db.pid)
    db.register_session(repo_path="/r2", branch=None, phase="plan",
                        team_id=tid_other, program_id=pid2)
    rows = db.list_sessions_by_program(program_id=db.pid)
    assert len(rows) == 1
