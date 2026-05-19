"""SQLite wrapper for ProjectTeam MCP server.

WAL mode for concurrent readers + one writer across multiple Claude Code sessions.
"""
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Optional


SCHEMA_PATH = Path(__file__).parent / "schema.sql"


class Database:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path, isolation_level=None, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.executescript(SCHEMA_PATH.read_text())
        self._migrate_sessions_table_if_needed()
        self._migrate_resource_locks_if_needed()

    def _migrate_sessions_table_if_needed(self):
        """Idempotent: adds team_id/program_id columns to sessions if missing."""
        cols = {r["name"] for r in self._conn.execute("PRAGMA table_info(sessions)").fetchall()}
        if "team_id" not in cols:
            self._conn.execute("ALTER TABLE sessions ADD COLUMN team_id TEXT")
        if "program_id" not in cols:
            self._conn.execute("ALTER TABLE sessions ADD COLUMN program_id TEXT")

    def _migrate_resource_locks_if_needed(self):
        """Recreate resource_locks with (program_id, kind, key) PK if old (kind, key) PK is in place."""
        cols = {r["name"] for r in self._conn.execute("PRAGMA table_info(resource_locks)").fetchall()}
        if "program_id" not in cols:
            # SQLite can't easily ALTER a PK. Recreate.
            # Existing rows get program_id='' (global sentinel).
            self._conn.executescript("""
                CREATE TABLE resource_locks_new (
                  program_id TEXT NOT NULL DEFAULT '',
                  kind TEXT NOT NULL,
                  key TEXT NOT NULL,
                  holder_session TEXT NOT NULL,
                  acquired_at INTEGER NOT NULL,
                  PRIMARY KEY (program_id, kind, key)
                );
                INSERT INTO resource_locks_new(program_id, kind, key, holder_session, acquired_at)
                  SELECT '', kind, key, holder_session, acquired_at FROM resource_locks;
                DROP TABLE resource_locks;
                ALTER TABLE resource_locks_new RENAME TO resource_locks;
            """)

    def register_session(self, repo_path: str, branch: Optional[str], phase: str,
                         session_id: Optional[str] = None,
                         team_id: Optional[str] = None,
                         program_id: Optional[str] = None) -> str:
        sid = session_id or str(time.time_ns())
        now = int(time.time())
        self._conn.execute(
            "INSERT INTO sessions(session_id, repo_path, branch, phase, status, "
            "started_at, last_heartbeat, team_id, program_id) "
            "VALUES (?, ?, ?, ?, 'active', ?, ?, ?, ?)",
            (sid, repo_path, branch, phase, now, now, team_id, program_id),
        )
        return sid

    def heartbeat(self, session_id: str, phase: Optional[str] = None,
                  status: Optional[str] = None) -> None:
        now = int(time.time())
        if phase and status:
            self._conn.execute(
                "UPDATE sessions SET last_heartbeat=?, phase=?, status=? WHERE session_id=?",
                (now, phase, status, session_id),
            )
        elif phase:
            self._conn.execute(
                "UPDATE sessions SET last_heartbeat=?, phase=? WHERE session_id=?",
                (now, phase, session_id),
            )
        else:
            self._conn.execute(
                "UPDATE sessions SET last_heartbeat=? WHERE session_id=?",
                (now, session_id),
            )

    def unregister_session(self, session_id: str) -> None:
        self._conn.execute("DELETE FROM resource_locks WHERE holder_session=?", (session_id,))
        self._conn.execute("DELETE FROM sessions WHERE session_id=?", (session_id,))

    def list_active_sessions(self, repo_path: str, max_stale_seconds: int = 60) -> list[dict]:
        cutoff = int(time.time()) - max_stale_seconds
        rows = self._conn.execute(
            "SELECT * FROM sessions WHERE repo_path=? AND last_heartbeat>=? ORDER BY started_at",
            (repo_path, cutoff),
        ).fetchall()
        return [dict(r) for r in rows]

    def list_sessions_by_program(self, program_id: str,
                                 max_stale_seconds: int = 60) -> list[dict]:
        cutoff = int(time.time()) - max_stale_seconds
        rows = self._conn.execute(
            "SELECT * FROM sessions WHERE program_id=? AND last_heartbeat>=? "
            "ORDER BY started_at",
            (program_id, cutoff),
        ).fetchall()
        return [dict(r) for r in rows]

    def claim_resource(self, session_id: str, kind: str, key: str,
                       program_id: Optional[str] = None) -> dict:
        # None means "global" scope; represented as '' in DB to allow PK enforcement.
        pid = program_id if program_id is not None else ""
        try:
            self._conn.execute(
                "INSERT INTO resource_locks(program_id, kind, key, holder_session, acquired_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (pid, kind, key, session_id, int(time.time())),
            )
            return {"ok": True}
        except sqlite3.IntegrityError:
            row = self._conn.execute(
                "SELECT holder_session FROM resource_locks "
                "WHERE program_id=? AND kind=? AND key=?",
                (pid, kind, key),
            ).fetchone()
            return {"ok": False, "held_by": row["holder_session"]}

    def release_resource(self, session_id: str, kind: str, key: str,
                         program_id: Optional[str] = None) -> None:
        # None means "global" scope; represented as '' in DB to allow PK enforcement.
        pid = program_id if program_id is not None else ""
        self._conn.execute(
            "DELETE FROM resource_locks "
            "WHERE program_id=? AND kind=? AND key=? AND holder_session=?",
            (pid, kind, key, session_id),
        )

    def send_message(self, from_session: str, to_session: str, body: str) -> int:
        cur = self._conn.execute(
            "INSERT INTO messages(from_session, to_session, body, sent_at) VALUES (?, ?, ?, ?)",
            (from_session, to_session, body, int(time.time())),
        )
        return cur.lastrowid

    def read_messages(self, session_id: str) -> list[dict]:
        rows = self._conn.execute(
            "SELECT id, from_session, body, sent_at FROM messages "
            "WHERE to_session=? AND read_at IS NULL ORDER BY id",
            (session_id,),
        ).fetchall()
        now = int(time.time())
        for r in rows:
            self._conn.execute("UPDATE messages SET read_at=? WHERE id=?", (now, r["id"]))
        return [dict(r) for r in rows]

    def _set_heartbeat_for_test(self, session_id: str, ts: float) -> None:
        self._conn.execute(
            "UPDATE sessions SET last_heartbeat=? WHERE session_id=?", (int(ts), session_id)
        )

    # --- Programs ---

    def create_program(self, name: str, goal: str = "") -> str:
        existing = self._conn.execute(
            "SELECT program_id FROM programs WHERE name=?", (name,)
        ).fetchone()
        if existing:
            return existing["program_id"]
        pid = uuid.uuid4().hex[:12]
        self._conn.execute(
            "INSERT INTO programs(program_id, name, goal, created_at, status) "
            "VALUES (?, ?, ?, ?, 'active')",
            (pid, name, goal, int(time.time())),
        )
        return pid

    def list_programs(self, status: Optional[str] = None) -> list[dict]:
        if status:
            rows = self._conn.execute(
                "SELECT * FROM programs WHERE status=? ORDER BY created_at", (status,)
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM programs ORDER BY created_at"
            ).fetchall()
        return [dict(r) for r in rows]

    def set_program_status(self, program_id: str, status: str) -> None:
        self._conn.execute(
            "UPDATE programs SET status=? WHERE program_id=?", (status, program_id)
        )

    # --- Teams ---

    def create_team(self, program_id: str, name: str, charter: str = "",
                    repo_path: Optional[str] = None) -> str:
        tid = uuid.uuid4().hex[:12]
        self._conn.execute(
            "INSERT INTO teams(team_id, program_id, name, charter, repo_path, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, 'inactive', ?)",
            (tid, program_id, name, charter, repo_path, int(time.time())),
        )
        return tid

    def list_teams(self, program_id: str) -> list[dict]:
        rows = self._conn.execute(
            "SELECT * FROM teams WHERE program_id=? ORDER BY created_at",
            (program_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def update_team_repo(self, team_id: str, repo_path: str) -> None:
        self._conn.execute(
            "UPDATE teams SET repo_path=? WHERE team_id=?", (repo_path, team_id)
        )

    def set_team_status(self, team_id: str, status: str) -> None:
        self._conn.execute(
            "UPDATE teams SET status=? WHERE team_id=?", (status, team_id)
        )

    # --- Dependencies ---

    def declare_dependency(self, program_id: str, from_team_id: str, to_team_id: str,
                           capability_key: str, description: str = "") -> int:
        # Cycle detection: walk FORWARD from to_team_id (what does `to` wait on?).
        # The new edge says from waits on to. A cycle exists iff to already
        # transitively waits on from. So follow `from_team_id=current` → `to_team_id`.
        visited = {to_team_id}
        queue = [to_team_id]
        while queue:
            current = queue.pop(0)
            rows = self._conn.execute(
                "SELECT to_team_id FROM team_dependencies "
                "WHERE from_team_id=? AND status='pending'",
                (current,),
            ).fetchall()
            for r in rows:
                t = r["to_team_id"]
                if t == from_team_id:
                    raise ValueError(
                        f"Would create dependency cycle: {from_team_id} -> {to_team_id} "
                        f"-> ... -> {from_team_id}"
                    )
                if t not in visited:
                    visited.add(t)
                    queue.append(t)
        cur = self._conn.execute(
            "INSERT INTO team_dependencies(program_id, from_team_id, to_team_id, "
            "capability_key, description, status, declared_at) "
            "VALUES (?, ?, ?, ?, ?, 'pending', ?)",
            (program_id, from_team_id, to_team_id, capability_key, description, int(time.time())),
        )
        return cur.lastrowid

    def list_pending_dependencies(self, team_id: str) -> list[dict]:
        """Deps this team is WAITING ON (this team is the consumer)."""
        rows = self._conn.execute(
            "SELECT * FROM team_dependencies WHERE from_team_id=? AND status='pending' "
            "ORDER BY declared_at",
            (team_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def list_outgoing_dependencies(self, team_id: str,
                                   status: Optional[str] = None) -> list[dict]:
        """Deps this team OWES (this team is the provider). Used by /team-deps to render
        'other teams waiting on us.'"""
        sql = "SELECT * FROM team_dependencies WHERE to_team_id=?"
        params = [team_id]
        if status:
            sql += " AND status=?"
            params.append(status)
        sql += " ORDER BY declared_at"
        rows = self._conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def satisfy_dependency(self, team_id: str, capability_key: str,
                           evidence: str = "") -> int:
        """Mark any pending dependency with this team as provider and this capability as satisfied."""
        rows = self._conn.execute(
            "SELECT dep_id FROM team_dependencies "
            "WHERE to_team_id=? AND capability_key=? AND status='pending'",
            (team_id, capability_key),
        ).fetchall()
        if not rows:
            raise ValueError(f"No pending dependency where team {team_id} provides {capability_key}")
        now = int(time.time())
        for r in rows:
            self._conn.execute(
                "UPDATE team_dependencies SET status='satisfied', satisfied_at=?, evidence=? "
                "WHERE dep_id=?",
                (now, evidence, r["dep_id"]),
            )
        return len(rows)

    # --- Contracts ---

    def propose_contract(self, program_id: str, owner_team_id: str, name: str,
                         file_path: str) -> str:
        cid = uuid.uuid4().hex[:12]
        now = int(time.time())
        self._conn.execute(
            "INSERT INTO contracts(contract_id, program_id, name, owner_team_id, "
            "file_path, version, status, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, 1, 'draft', ?, ?)",
            (cid, program_id, name, owner_team_id, file_path, now, now),
        )
        return cid

    def subscribe_contract(self, team_id: str, contract_id: str) -> None:
        self._conn.execute(
            "INSERT OR IGNORE INTO contract_subscribers(contract_id, team_id, accepted_version) "
            "VALUES (?, ?, NULL)",
            (contract_id, team_id),
        )

    def accept_contract(self, team_id: str, contract_id: str, version: int) -> None:
        self._conn.execute(
            "UPDATE contract_subscribers SET accepted_version=? "
            "WHERE contract_id=? AND team_id=?",
            (version, contract_id, team_id),
        )

    def bump_contract_version(self, contract_id: str) -> int:
        row = self._conn.execute(
            "SELECT version FROM contracts WHERE contract_id=?", (contract_id,)
        ).fetchone()
        new_version = row["version"] + 1
        self._conn.execute(
            "UPDATE contracts SET version=?, status='proposed', updated_at=? "
            "WHERE contract_id=?",
            (new_version, int(time.time()), contract_id),
        )
        return new_version

    def list_contracts(self, program_id: str, team_id: Optional[str] = None,
                       status: Optional[str] = None) -> list[dict]:
        sql = "SELECT * FROM contracts WHERE program_id=?"
        params = [program_id]
        if team_id:
            sql += " AND owner_team_id=?"
            params.append(team_id)
        if status:
            sql += " AND status=?"
            params.append(status)
        sql += " ORDER BY created_at"
        rows = self._conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def list_contract_subscribers(self, contract_id: str) -> list[dict]:
        rows = self._conn.execute(
            "SELECT * FROM contract_subscribers WHERE contract_id=?", (contract_id,)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_team_board(self, program_id: str, max_stale_seconds: int = 60) -> dict:
        cutoff = int(time.time()) - max_stale_seconds
        teams = self._conn.execute(
            "SELECT * FROM teams WHERE program_id=? ORDER BY created_at",
            (program_id,),
        ).fetchall()
        result = []
        for t in teams:
            sess = self._conn.execute(
                "SELECT phase FROM sessions WHERE team_id=? AND last_heartbeat>=? "
                "ORDER BY last_heartbeat DESC LIMIT 1",
                (t["team_id"], cutoff),
            ).fetchone()
            result.append({
                "team_id": t["team_id"],
                "name": t["name"],
                "charter": t["charter"],
                "status": t["status"],
                "repo_path": t["repo_path"],
                "current_phase": sess["phase"] if sess else None,
            })
        return {"teams": result}
