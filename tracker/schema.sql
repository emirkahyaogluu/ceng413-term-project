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
    expected_result varchar(1000) NOT NULL CHECK (btrim(expected_result) <> ''),
    UNIQUE (case_id, position)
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
