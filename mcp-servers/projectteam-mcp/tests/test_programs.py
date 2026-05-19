import pytest
from db import Database


@pytest.fixture
def db(tmp_path):
    return Database(tmp_path / "t.db")


def test_create_program_returns_id(db):
    pid = db.create_program(name="crm-saas", goal="Build a CRM")
    assert pid


def test_create_program_idempotent_on_name(db):
    p1 = db.create_program(name="x", goal="g")
    p2 = db.create_program(name="x", goal="g2")
    assert p1 == p2


def test_list_programs_filters_status(db):
    db.create_program(name="active1", goal="g")
    p2 = db.create_program(name="archived1", goal="g")
    db.set_program_status(p2, "archived")
    assert len(db.list_programs(status="active")) == 1
    assert len(db.list_programs(status="archived")) == 1
    assert len(db.list_programs()) == 2
