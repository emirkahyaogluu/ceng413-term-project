CREATE TABLE IF NOT EXISTS projects (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name varchar(120) NOT NULL CHECK (btrim(name) <> ''),
    description text NOT NULL DEFAULT '' CHECK (char_length(description) <= 2000),
    archived boolean NOT NULL DEFAULT false
);

CREATE TABLE IF NOT EXISTS epics (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    project_id integer NOT NULL REFERENCES projects(id),
    name varchar(120) NOT NULL CHECK (btrim(name) <> ''),
    description text NOT NULL DEFAULT '' CHECK (char_length(description) <= 2000),
    priority varchar(10) NOT NULL CHECK (priority IN ('high', 'medium', 'low')),
    archived boolean NOT NULL DEFAULT false
);
CREATE INDEX IF NOT EXISTS epics_project_idx ON epics(project_id);

CREATE TABLE IF NOT EXISTS requirements (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    epic_id integer NOT NULL REFERENCES epics(id),
    name varchar(120) NOT NULL CHECK (btrim(name) <> ''),
    acceptance_criteria text NOT NULL CHECK (
        btrim(acceptance_criteria) <> '' AND char_length(acceptance_criteria) <= 2000
    )
);
CREATE INDEX IF NOT EXISTS requirements_epic_idx ON requirements(epic_id);

CREATE TABLE IF NOT EXISTS test_cases (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    requirement_id integer NOT NULL REFERENCES requirements(id),
    name varchar(120) NOT NULL CHECK (btrim(name) <> '')
);
CREATE INDEX IF NOT EXISTS test_cases_requirement_idx ON test_cases(requirement_id);

CREATE TABLE IF NOT EXISTS test_steps (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    case_id integer NOT NULL REFERENCES test_cases(id),
    position integer NOT NULL CHECK (position > 0),
    action varchar(1000) NOT NULL CHECK (btrim(action) <> ''),
    expected_result varchar(1000) NOT NULL CHECK (btrim(expected_result) <> '')
);

CREATE TABLE IF NOT EXISTS sprints (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    project_id integer NOT NULL REFERENCES projects(id),
    name varchar(120) NOT NULL CHECK (btrim(name) <> ''),
    state text NOT NULL DEFAULT 'planned' CHECK (state IN ('planned', 'active', 'completed')),
    version integer NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS sprints_project_idx ON sprints(project_id);

CREATE TABLE IF NOT EXISTS sprint_requirements (
    sprint_id integer NOT NULL REFERENCES sprints(id),
    requirement_id integer NOT NULL REFERENCES requirements(id),
    PRIMARY KEY (sprint_id, requirement_id)
);

CREATE TABLE IF NOT EXISTS test_runs (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    case_id integer NOT NULL REFERENCES test_cases(id),
    sprint_id integer REFERENCES sprints(id),
    submission_id uuid NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    outcome text NOT NULL CHECK (outcome IN ('passed', 'failed', 'not_run')),
    UNIQUE (case_id, submission_id)
);
CREATE INDEX IF NOT EXISTS test_runs_case_idx ON test_runs(case_id, id DESC);

-- Existing cases, steps, runs and unversioned sprint snapshots all start at version 1.
ALTER TABLE test_cases ADD COLUMN IF NOT EXISTS archived boolean NOT NULL DEFAULT false,
                       ADD COLUMN IF NOT EXISTS version integer NOT NULL DEFAULT 1;
ALTER TABLE test_steps ADD COLUMN IF NOT EXISTS case_version integer NOT NULL DEFAULT 1;
CREATE UNIQUE INDEX IF NOT EXISTS test_steps_version_position_idx
    ON test_steps(case_id, case_version, position);
ALTER TABLE test_steps DROP CONSTRAINT IF EXISTS test_steps_case_id_position_key;
ALTER TABLE test_runs ADD COLUMN IF NOT EXISTS case_version integer NOT NULL DEFAULT 1,
                      ADD COLUMN IF NOT EXISTS case_name varchar(120);
UPDATE test_runs r SET case_name = c.name FROM test_cases c
WHERE r.case_id = c.id AND r.case_name IS NULL;
ALTER TABLE test_runs ALTER COLUMN case_name SET NOT NULL;

CREATE TABLE IF NOT EXISTS step_results (
    run_id integer NOT NULL REFERENCES test_runs(id),
    step_id integer NOT NULL REFERENCES test_steps(id),
    outcome text NOT NULL CHECK (outcome IN ('passed', 'failed', 'not_run')),
    PRIMARY KEY (run_id, step_id)
);

-- One immutable row per requirement, including those with no cases at closure.
CREATE TABLE IF NOT EXISTS sprint_snapshots (
    sprint_id integer NOT NULL,
    requirement_id integer NOT NULL,
    name text NOT NULL,
    acceptance_criteria text NOT NULL,
    epic_name text NOT NULL,
    cases jsonb NOT NULL,
    PRIMARY KEY (sprint_id, requirement_id),
    FOREIGN KEY (sprint_id, requirement_id) REFERENCES sprint_requirements(sprint_id, requirement_id)
);

-- Accounts are provisioned only from the server CLI. No seeded credentials.
CREATE TABLE IF NOT EXISTS app_users (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username varchar(64) NOT NULL UNIQUE,
    password_hash text NOT NULL,
    role text NOT NULL CHECK (role IN ('admin', 'user'))
);

CREATE TABLE IF NOT EXISTS auth_sessions (
    token_hash bytea PRIMARY KEY,
    user_id integer NOT NULL REFERENCES app_users(id) ON DELETE CASCADE,
    expires_at timestamptz NOT NULL
);
CREATE INDEX IF NOT EXISTS auth_sessions_expiry_idx ON auth_sessions(expires_at);

CREATE TABLE IF NOT EXISTS login_attempts (
    bucket bytea PRIMARY KEY,
    attempts integer NOT NULL,
    expires_at timestamptz NOT NULL
);
CREATE INDEX IF NOT EXISTS login_attempts_expiry_idx ON login_attempts(expires_at);
