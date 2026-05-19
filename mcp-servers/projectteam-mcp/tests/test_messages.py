from db import Database


def test_send_and_read(tmp_path):
    db = Database(tmp_path / "t.db")
    db.register_session(session_id="s1", repo_path="/r", branch=None, phase="plan")
    db.register_session(session_id="s2", repo_path="/r", branch=None, phase="plan")
    db.send_message("s1", "s2", "hello")
    msgs = db.read_messages("s2")
    assert len(msgs) == 1
    assert msgs[0]["body"] == "hello"
    assert msgs[0]["from_session"] == "s1"


def test_read_marks_messages_read(tmp_path):
    db = Database(tmp_path / "t.db")
    db.register_session(session_id="s1", repo_path="/r", branch=None, phase="plan")
    db.register_session(session_id="s2", repo_path="/r", branch=None, phase="plan")
    db.send_message("s1", "s2", "hello")
    db.read_messages("s2")
    assert db.read_messages("s2") == []
