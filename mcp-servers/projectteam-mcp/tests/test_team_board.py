import pytest
from db import Database


@pytest.fixture
def db(tmp_path):
    d = Database(tmp_path / "t.db")
    d.pid = d.create_program(name="p", goal="g")
    d.tid1 = d.create_team(program_id=d.pid, name="api", charter="c1")
    d.tid2 = d.create_team(program_id=d.pid, name="web", charter="c2")
    return d


def test_team_board_lists_teams_with_status(db):
    db.set_team_status(db.tid1, "active")
    board = db.get_team_board(program_id=db.pid)
    assert len(board["teams"]) == 2
    api = next(t for t in board["teams"] if t["name"] == "api")
    assert api["status"] == "active"


def test_team_board_includes_current_phase(db):
    db.set_team_status(db.tid1, "active")
    db.register_session(repo_path="/r", branch=None, phase="impl",
                        team_id=db.tid1, program_id=db.pid)
    board = db.get_team_board(program_id=db.pid)
    api = next(t for t in board["teams"] if t["name"] == "api")
    assert api["current_phase"] == "impl"


def test_team_board_phase_none_when_no_active_session(db):
    board = db.get_team_board(program_id=db.pid)
    web = next(t for t in board["teams"] if t["name"] == "web")
    assert web["current_phase"] is None
