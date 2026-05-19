import pytest
from db import Database


@pytest.fixture
def db(tmp_path):
    d = Database(tmp_path / "t.db")
    d.pid = d.create_program(name="p", goal="g")
    d.api = d.create_team(program_id=d.pid, name="api", charter="c")
    d.web = d.create_team(program_id=d.pid, name="web", charter="c")
    return d


def test_declare_dependency_returns_id(db):
    dep = db.declare_dependency(
        program_id=db.pid, from_team_id=db.web, to_team_id=db.api,
        capability_key="orders-v1", description="orders endpoint"
    )
    assert dep > 0


def test_list_pending_for_blocked_team(db):
    db.declare_dependency(program_id=db.pid, from_team_id=db.web,
                          to_team_id=db.api, capability_key="orders-v1",
                          description="d")
    deps = db.list_pending_dependencies(team_id=db.web)
    assert len(deps) == 1
    assert deps[0]["capability_key"] == "orders-v1"


def test_satisfy_dependency_clears_pending(db):
    db.declare_dependency(program_id=db.pid, from_team_id=db.web,
                          to_team_id=db.api, capability_key="orders-v1",
                          description="d")
    db.satisfy_dependency(team_id=db.api, capability_key="orders-v1",
                          evidence="commit abc123")
    assert db.list_pending_dependencies(team_id=db.web) == []


def test_only_provider_team_can_satisfy(db):
    db.declare_dependency(program_id=db.pid, from_team_id=db.web,
                          to_team_id=db.api, capability_key="orders-v1",
                          description="d")
    with pytest.raises(Exception):
        # web is the consumer, not the provider — should not be able to mark satisfied
        db.satisfy_dependency(team_id=db.web, capability_key="orders-v1",
                              evidence="cheating")


def test_cycle_detection_blocks_two_node_cycle(db):
    # api depends on web, then web on api → cycle
    db.declare_dependency(program_id=db.pid, from_team_id=db.api,
                          to_team_id=db.web, capability_key="x", description="d")
    with pytest.raises(Exception):
        db.declare_dependency(program_id=db.pid, from_team_id=db.web,
                              to_team_id=db.api, capability_key="y", description="d")


def test_cycle_detection_blocks_three_node_chain(db):
    # api→web (api waits on web), web→billing (web waits on billing),
    # then billing→api would close the loop.
    billing = db.create_team(program_id=db.pid, name="billing", charter="c")
    db.declare_dependency(program_id=db.pid, from_team_id=db.api,
                          to_team_id=db.web, capability_key="x", description="d")
    db.declare_dependency(program_id=db.pid, from_team_id=db.web,
                          to_team_id=billing, capability_key="y", description="d")
    with pytest.raises(Exception):
        db.declare_dependency(program_id=db.pid, from_team_id=billing,
                              to_team_id=db.api, capability_key="z", description="d")


def test_list_outgoing_dependencies(db):
    # api is the provider for one dep
    db.declare_dependency(program_id=db.pid, from_team_id=db.web,
                          to_team_id=db.api, capability_key="orders-v1",
                          description="d")
    outgoing = db.list_outgoing_dependencies(team_id=db.api)
    assert len(outgoing) == 1
    assert outgoing[0]["capability_key"] == "orders-v1"
