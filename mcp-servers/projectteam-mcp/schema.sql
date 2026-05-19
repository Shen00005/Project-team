CREATE TABLE IF NOT EXISTS sessions (
  session_id TEXT PRIMARY KEY,
  repo_path TEXT NOT NULL,
  branch TEXT,
  phase TEXT NOT NULL,
  status TEXT,
  started_at INTEGER NOT NULL,
  last_heartbeat INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_repo ON sessions(repo_path);

-- Program-scoped resource locks (since v0.2). v0.1 had (kind, key) as PK;
-- v0.2 makes it (program_id, kind, key) so two programs can both lock 'main'
-- on different repos. An empty-string program_id ('') is treated as "global" —
-- preserves v0.1.0 behavior. The actual schema migration is performed at runtime
-- by Database._migrate_resource_locks_if_needed() since SQLite cannot
-- ALTER a primary key in place.
CREATE TABLE IF NOT EXISTS resource_locks (
  program_id TEXT NOT NULL DEFAULT '',
  kind TEXT NOT NULL,
  key TEXT NOT NULL,
  holder_session TEXT NOT NULL,
  acquired_at INTEGER NOT NULL,
  PRIMARY KEY (program_id, kind, key)
);

CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  from_session TEXT NOT NULL,
  to_session TEXT NOT NULL,
  body TEXT NOT NULL,
  sent_at INTEGER NOT NULL,
  read_at INTEGER
);
CREATE INDEX IF NOT EXISTS idx_msg_inbox ON messages(to_session, read_at);

CREATE TABLE IF NOT EXISTS programs (
  program_id TEXT PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  goal TEXT,
  created_at INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'active'
);
CREATE INDEX IF NOT EXISTS idx_programs_status ON programs(status);

CREATE TABLE IF NOT EXISTS teams (
  team_id TEXT PRIMARY KEY,
  program_id TEXT NOT NULL,
  name TEXT NOT NULL,
  charter TEXT,
  repo_path TEXT,
  status TEXT NOT NULL DEFAULT 'inactive',
  created_at INTEGER NOT NULL,
  UNIQUE(program_id, name),
  FOREIGN KEY(program_id) REFERENCES programs(program_id)
);
CREATE INDEX IF NOT EXISTS idx_teams_program ON teams(program_id, status);

CREATE TABLE IF NOT EXISTS team_dependencies (
  dep_id INTEGER PRIMARY KEY AUTOINCREMENT,
  program_id TEXT NOT NULL,
  from_team_id TEXT NOT NULL,
  to_team_id TEXT NOT NULL,
  capability_key TEXT NOT NULL,
  description TEXT,
  status TEXT NOT NULL DEFAULT 'pending',
  declared_at INTEGER NOT NULL,
  satisfied_at INTEGER,
  evidence TEXT,
  FOREIGN KEY(program_id) REFERENCES programs(program_id),
  FOREIGN KEY(from_team_id) REFERENCES teams(team_id),
  FOREIGN KEY(to_team_id) REFERENCES teams(team_id)
);
CREATE INDEX IF NOT EXISTS idx_deps_blocking ON team_dependencies(from_team_id, status);
CREATE INDEX IF NOT EXISTS idx_deps_owned ON team_dependencies(to_team_id, capability_key);

CREATE TABLE IF NOT EXISTS contracts (
  contract_id TEXT PRIMARY KEY,
  program_id TEXT NOT NULL,
  name TEXT NOT NULL,
  owner_team_id TEXT NOT NULL,
  file_path TEXT NOT NULL,
  version INTEGER NOT NULL DEFAULT 1,
  status TEXT NOT NULL DEFAULT 'draft',
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  UNIQUE(program_id, name, version),
  FOREIGN KEY(program_id) REFERENCES programs(program_id),
  FOREIGN KEY(owner_team_id) REFERENCES teams(team_id)
);
CREATE INDEX IF NOT EXISTS idx_contracts_program ON contracts(program_id, status);

CREATE TABLE IF NOT EXISTS contract_subscribers (
  contract_id TEXT NOT NULL,
  team_id TEXT NOT NULL,
  accepted_version INTEGER,
  PRIMARY KEY (contract_id, team_id),
  FOREIGN KEY(contract_id) REFERENCES contracts(contract_id),
  FOREIGN KEY(team_id) REFERENCES teams(team_id)
);
