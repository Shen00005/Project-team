import pytest
from db import Database


@pytest.fixture
def db(tmp_path):
    d = Database(tmp_path / "t.db")
    d.pid = d.create_program(name="p", goal="g")
    d.api = d.create_team(program_id=d.pid, name="api", charter="c")
    d.web = d.create_team(program_id=d.pid, name="web", charter="c")
    return d


def test_propose_contract_returns_id(db):
    cid = db.propose_contract(
        program_id=db.pid, owner_team_id=db.api,
        name="orders-api", file_path=".projectteam/contracts/p/orders-api.md"
    )
    assert cid


def test_subscribe_creates_subscriber_row(db):
    cid = db.propose_contract(program_id=db.pid, owner_team_id=db.api,
                              name="orders-api", file_path="x.md")
    db.subscribe_contract(team_id=db.web, contract_id=cid)
    subs = db.list_contract_subscribers(contract_id=cid)
    assert any(s["team_id"] == db.web for s in subs)


def test_accept_contract_records_version(db):
    cid = db.propose_contract(program_id=db.pid, owner_team_id=db.api,
                              name="orders-api", file_path="x.md")
    db.subscribe_contract(team_id=db.web, contract_id=cid)
    db.accept_contract(team_id=db.web, contract_id=cid, version=1)
    subs = db.list_contract_subscribers(contract_id=cid)
    web_sub = next(s for s in subs if s["team_id"] == db.web)
    assert web_sub["accepted_version"] == 1


def test_bump_version_resets_acceptance(db):
    cid = db.propose_contract(program_id=db.pid, owner_team_id=db.api,
                              name="orders-api", file_path="x.md")
    db.subscribe_contract(team_id=db.web, contract_id=cid)
    db.accept_contract(team_id=db.web, contract_id=cid, version=1)
    new_version = db.bump_contract_version(contract_id=cid)
    assert new_version == 2
    subs = db.list_contract_subscribers(contract_id=cid)
    web_sub = next(s for s in subs if s["team_id"] == db.web)
    # accepted_version stays at 1; current version is 2 → out of date
    assert web_sub["accepted_version"] == 1
