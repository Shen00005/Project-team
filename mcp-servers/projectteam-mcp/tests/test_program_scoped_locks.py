import pytest
from db import Database


@pytest.fixture
def db(tmp_path):
    d = Database(tmp_path / "t.db")
    d.p1 = d.create_program(name="p1", goal="g")
    d.p2 = d.create_program(name="p2", goal="g")
    d.t1 = d.create_team(program_id=d.p1, name="api", charter="c")
    d.t2 = d.create_team(program_id=d.p2, name="api", charter="c")
    d.s1 = d.register_session("/r1", None, "plan", team_id=d.t1, program_id=d.p1)
    d.s2 = d.register_session("/r2", None, "plan", team_id=d.t2, program_id=d.p2)
    return d


def test_lock_main_in_two_programs_does_not_collide(db):
    assert db.claim_resource(db.s1, "branch", "main", program_id=db.p1) == {"ok": True}
    assert db.claim_resource(db.s2, "branch", "main", program_id=db.p2) == {"ok": True}


def test_lock_main_in_same_program_collides(db):
    db.claim_resource(db.s1, "branch", "main", program_id=db.p1)
    s3 = db.register_session("/r1", None, "plan", team_id=db.t1, program_id=db.p1)
    res = db.claim_resource(s3, "branch", "main", program_id=db.p1)
    assert res["ok"] is False
    assert res["held_by"] == db.s1
