"""ProjectTeam MCP server. Stdio transport, SQLite backing store.

Exposes 26 tools for cross-session coordination:
  register_session, heartbeat, unregister_session, list_active_sessions,
  list_sessions_by_program, claim_resource, release_resource,
  send_message, read_messages,
  create_program, list_programs, archive_program,
  create_team, list_teams, update_team_repo, set_team_status,
  get_team_board,
  declare_dependency, satisfy_dependency, list_pending_dependencies,
  list_outgoing_dependencies,
  propose_contract, subscribe_contract, accept_contract,
  bump_contract_version, list_contracts.
"""
import os
from pathlib import Path
from typing import Optional
from mcp.server.fastmcp import FastMCP
from db import Database


DB_PATH = Path(os.environ.get("PROJECTTEAM_DB", Path.home() / ".claude" / "projectteam.db"))

mcp = FastMCP("projectteam-mcp")
db = Database(DB_PATH)


@mcp.tool()
def register_session(repo_path: str, branch: Optional[str], phase: str,
                     team_id: Optional[str] = None, program_id: Optional[str] = None) -> dict:
    """Announce a new orchestrator session. Optionally link to a team and program."""
    sid = db.register_session(
        repo_path=repo_path, branch=branch, phase=phase,
        team_id=team_id, program_id=program_id,
    )
    return {"session_id": sid}


@mcp.tool()
def list_sessions_by_program(program_id: str, max_stale_seconds: int = 60) -> dict:
    """Return active sessions for a program across all repos."""
    return {"sessions": db.list_sessions_by_program(program_id, max_stale_seconds)}


@mcp.tool()
def heartbeat(session_id: str, phase: Optional[str] = None, status: Optional[str] = None) -> dict:
    """Update session liveness. Call every 30s and on phase transitions."""
    db.heartbeat(session_id, phase=phase, status=status)
    return {"ok": True}


@mcp.tool()
def unregister_session(session_id: str) -> dict:
    """Clean exit. Releases all locks held by this session."""
    db.unregister_session(session_id)
    return {"ok": True}


@mcp.tool()
def list_active_sessions(repo_path: str, max_stale_seconds: int = 60) -> dict:
    """Return active sessions for a repo (heartbeat within max_stale_seconds)."""
    return {"sessions": db.list_active_sessions(repo_path, max_stale_seconds)}


@mcp.tool()
def claim_resource(session_id: str, kind: str, key: str,
                   program_id: Optional[str] = None) -> dict:
    """Lock a named resource, optionally program-scoped."""
    return db.claim_resource(session_id, kind, key, program_id=program_id)


@mcp.tool()
def release_resource(session_id: str, kind: str, key: str,
                     program_id: Optional[str] = None) -> dict:
    """Release a lock. No-op if caller doesn't hold it."""
    db.release_resource(session_id, kind, key, program_id=program_id)
    return {"ok": True}


@mcp.tool()
def send_message(from_session: str, to_session: str, body: str) -> dict:
    """Send async message from one orchestrator to another."""
    return {"message_id": db.send_message(from_session, to_session, body)}


@mcp.tool()
def read_messages(session_id: str) -> dict:
    """Pull unread messages for this session. Marks them read."""
    return {"messages": db.read_messages(session_id)}


@mcp.tool()
def create_program(name: str, goal: str = "") -> dict:
    """Create a program (idempotent on name)."""
    return {"program_id": db.create_program(name=name, goal=goal)}


@mcp.tool()
def list_programs(status: Optional[str] = None) -> dict:
    """List programs, optionally filtered by status."""
    return {"programs": db.list_programs(status=status)}


@mcp.tool()
def archive_program(program_id: str) -> dict:
    """Set program status to 'archived'."""
    db.set_program_status(program_id, "archived")
    return {"ok": True}


@mcp.tool()
def create_team(program_id: str, name: str, charter: str = "",
                repo_path: Optional[str] = None) -> dict:
    """Create a team in a program. Unique on (program_id, name)."""
    return {"team_id": db.create_team(
        program_id=program_id, name=name, charter=charter, repo_path=repo_path
    )}


@mcp.tool()
def list_teams(program_id: str) -> dict:
    """List teams in a program."""
    return {"teams": db.list_teams(program_id=program_id)}


@mcp.tool()
def update_team_repo(team_id: str, repo_path: str) -> dict:
    """Set the team's repo path after the team chooses one."""
    db.update_team_repo(team_id, repo_path)
    return {"ok": True}


@mcp.tool()
def set_team_status(team_id: str, status: str) -> dict:
    """Update team lifecycle: inactive | active | blocked | complete."""
    db.set_team_status(team_id, status)
    return {"ok": True}


@mcp.tool()
def get_team_board(program_id: str, max_stale_seconds: int = 60) -> dict:
    """Aggregate view of all teams in a program: status, current phase, repo."""
    return db.get_team_board(program_id, max_stale_seconds)


@mcp.tool()
def declare_dependency(program_id: str, from_team_id: str, to_team_id: str,
                       capability_key: str, description: str = "") -> dict:
    """Declare that from_team needs capability_key from to_team. Rejects cycles."""
    try:
        dep_id = db.declare_dependency(
            program_id=program_id, from_team_id=from_team_id,
            to_team_id=to_team_id, capability_key=capability_key,
            description=description,
        )
        return {"dep_id": dep_id}
    except ValueError as e:
        return {"error": str(e)}


@mcp.tool()
def satisfy_dependency(team_id: str, capability_key: str,
                       evidence: str = "") -> dict:
    """Mark a dependency as satisfied. Only the provider team can call this."""
    try:
        count = db.satisfy_dependency(team_id, capability_key, evidence)
        return {"satisfied_count": count}
    except ValueError as e:
        return {"error": str(e)}


@mcp.tool()
def list_pending_dependencies(team_id: str) -> dict:
    """List capabilities this team is waiting for (this team is the consumer)."""
    return {"pending": db.list_pending_dependencies(team_id)}


@mcp.tool()
def list_outgoing_dependencies(team_id: str, status: Optional[str] = None) -> dict:
    """List capabilities this team owes (this team is the provider)."""
    return {"outgoing": db.list_outgoing_dependencies(team_id, status=status)}


@mcp.tool()
def propose_contract(program_id: str, owner_team_id: str, name: str,
                     file_path: str) -> dict:
    """Register a new contract owned by a team."""
    return {"contract_id": db.propose_contract(
        program_id=program_id, owner_team_id=owner_team_id,
        name=name, file_path=file_path,
    )}


@mcp.tool()
def subscribe_contract(team_id: str, contract_id: str) -> dict:
    """Subscribe a team to a contract."""
    db.subscribe_contract(team_id, contract_id)
    return {"ok": True}


@mcp.tool()
def accept_contract(team_id: str, contract_id: str, version: int) -> dict:
    """Subscriber accepts a specific version of a contract."""
    db.accept_contract(team_id, contract_id, version)
    return {"ok": True}


@mcp.tool()
def bump_contract_version(contract_id: str) -> dict:
    """Owner bumps a contract to a new version. Resets subscriber acceptances."""
    return {"new_version": db.bump_contract_version(contract_id)}


@mcp.tool()
def list_contracts(program_id: str, team_id: Optional[str] = None,
                   status: Optional[str] = None) -> dict:
    """List contracts in a program, optionally filtered by owner or status."""
    return {"contracts": db.list_contracts(program_id, team_id, status)}


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
