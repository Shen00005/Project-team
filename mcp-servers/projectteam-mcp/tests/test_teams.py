import pytest
from db import Database


@pytest.fixture
def db(tmp_path):
    d = Database(tmp_path / "t.db")
    d.program_id = d.create_program(name="p1", goal="g")
    return d


def test_create_team_returns_id(db):
    tid = db.create_team(program_id=db.program_id, name="api", charter="own APIs")
    assert tid


def test_create_team_unique_per_program(db):
    db.create_team(program_id=db.program_id, name="api", charter="c")
    with pytest.raises(Exception):
        db.create_team(program_id=db.program_id, name="api", charter="c")


def test_list_teams_by_program(db):
    db.create_team(program_id=db.program_id, name="api", charter="c")
    db.create_team(program_id=db.program_id, name="web", charter="c")
    teams = db.list_teams(program_id=db.program_id)
    assert {t["name"] for t in teams} == {"api", "web"}


def test_update_team_repo(db):
    tid = db.create_team(program_id=db.program_id, name="api", charter="c")
    db.update_team_repo(tid, "/r/api")
    [t] = db.list_teams(program_id=db.program_id)
    assert t["repo_path"] == "/r/api"


def test_set_team_status(db):
    tid = db.create_team(program_id=db.program_id, name="api", charter="c")
    db.set_team_status(tid, "active")
    [t] = db.list_teams(program_id=db.program_id)
    assert t["status"] == "active"
