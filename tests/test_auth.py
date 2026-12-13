"""Verify the public endpoints, account provisioning and protected project routes."""

import re
import secrets

import psycopg
import pytest
from werkzeug.security import check_password_hash


def csrf(client, path="/login"):
    page = client.get(path)
    assert page.status_code == 200
    return re.search(r'name="form_token" value="([^"]+)"', page.get_data(as_text=True)).group(1)


def provision(app, username, password, role="user"):
    return app.test_cli_runner().invoke(
        args=["create-user", username, "--role", role], input=f"{password}\n{password}\n",
    )


@pytest.fixture
def credentials(app):
    password = secrets.token_urlsafe(24)
    assert provision(app, "member", password).exit_code == 0
    return {"username": "member", "password": password}


def login(client, credentials, path="/login"):
    return client.post(path, data={**credentials, "form_token": csrf(client)})


def test_anonymous_visitors_cannot_read_or_change_projects(app):
    client = app.test_client()
    assert client.get("/login").status_code == 200
    assert client.get("/healthz").status_code == client.get("/readyz").status_code == 200
    assert client.get("/register").status_code == client.post("/register").status_code == 404
    for path in ("", "new", "1", "1/dashboard", "1/sprints/board", "1/sprints/1",
                 "1/epics/1/requirements", "1/epics/1/requirements/1/tests",
                 "1/epics/1/requirements/1/tests/1/runs"):
        response = client.get("/projects/" + path)
        assert response.status_code == 303 and response.location.startswith("/login")
    assert client.get("/projects/1/sprints/1?format=statuses").status_code == 401
    assert client.post("/projects/new", data={"name": "Forbidden", "form_token": csrf(client)}).status_code == 303
    with psycopg.connect(app.config["DATABASE_URL"]) as db:
        assert db.execute("SELECT count(*) FROM projects").fetchone() == (0,)
        assert db.execute("SELECT count(*) FROM app_users").fetchone() == (0,)


def test_credentials_only_from_cli_and_salted_hashes(app, credentials):
    password = credentials["password"]
    assert provision(app, "MEMBER", password, "admin").exit_code != 0
    assert provision(app, "weak", "short").exit_code != 0
    assert provision(app, "manager", password, "admin").exit_code == 0
    assert app.test_cli_runner().invoke(args=["init-db"]).exit_code == 0
    with psycopg.connect(app.config["DATABASE_URL"]) as db:
        rows = db.execute("SELECT role, password_hash FROM app_users ORDER BY id").fetchall()
    assert [role for role, _ in rows] == ["user", "admin"]
    assert rows[0][1] != rows[1][1]
    assert all(password not in digest and check_password_hash(digest, password) for _, digest in rows)


def test_login_rotates_csrf_and_logout_revokes_cookie(app, credentials):
    client = app.test_client()
    old = csrf(client)
    assert client.post("/login", data=credentials).status_code == 400
    assert client.post("/login", data={**credentials, "form_token": old + "x"}).status_code == 400
    response = client.post("/login", data={**credentials, "form_token": old}, base_url="https://localhost")
    assert response.status_code == 303
    cookie_header = response.headers["Set-Cookie"]
    assert all(flag in cookie_header for flag in ("HttpOnly", "Secure", "SameSite=Lax"))
    key = app.config["SESSION_COOKIE_NAME"]
    saved_cookie = client.get_cookie(key).value
    token = csrf(client, "/projects/")
    assert token != old
    assert client.get("/projects/").headers["Cache-Control"] == "no-store"
    assert client.get("/logout").status_code == 405
    assert client.post("/logout", data={"form_token": old}).status_code == 400
    assert client.post("/logout", data={"form_token": token}).location == "/login"
    assert client.get_cookie(key) is None
    client.set_cookie(key, saved_cookie)
    assert client.get("/projects/").location.startswith("/login")
    with psycopg.connect(app.config["DATABASE_URL"]) as db:
        assert db.execute("SELECT count(*) FROM auth_sessions").fetchone() == (0,)


def test_normal_user_can_work_but_not_administer_or_archive(app, credentials):
    client = app.test_client()
    assert login(client, {**credentials, "role": "admin"}).status_code == 303
    form = {"form_token": csrf(client, "/projects/")}
    assert "Yeni proje" not in client.get("/projects/").get_data(as_text=True)
    assert client.get("/projects/new").status_code == 403
    for suffix in ("new", "1/edit", "1/archive", "1/epics/1/archive", "1/epics/1/requirements/1/tests/1/archive"):
        assert client.post("/projects/" + suffix, data=form).status_code == 403
    with psycopg.connect(app.config["DATABASE_URL"]) as db:
        db.execute("INSERT INTO projects (name) VALUES ('Ortak')")
    assert "Projeyi düzenle" not in client.get("/projects/1").get_data(as_text=True)
    assert client.post("/projects/1/epics/new", data={**form, "name": "İş", "priority": "low"}).status_code == 303
    assert "arşivle" not in client.get("/projects/1/epics/1/edit").get_data(as_text=True)
    assert client.get("/projects/1/dashboard").status_code == 200


def test_server_expiry_and_current_roles_are_enforced(app, credentials):
    client = app.test_client()
    assert login(client, credentials).status_code == 303
    with psycopg.connect(app.config["DATABASE_URL"]) as db:
        db.execute("UPDATE app_users SET role='admin'")
    assert client.get("/projects/new").status_code == 200
    with psycopg.connect(app.config["DATABASE_URL"]) as db:
        db.execute("UPDATE auth_sessions SET expires_at=now()-interval '1 minute'")
    assert client.get("/projects/new").location.startswith("/login")
    assert client.get("/projects/1/sprints/1?format=statuses").status_code == 401


def test_login_returns_only_to_local_project_pages(app, credentials):
    client = app.test_client()
    target = "/projects/1/sprints/board?sprint_id=2"
    assert login(client, credentials, client.get(target).location).location == target
    for destination in ("https://example.org", "//example.org", "/logout"):
        assert login(app.test_client(), credentials, "/login?next=" + destination).location == "/projects/"


def test_login_limit_shared_across_sessions_and_resets_after_window(app, credentials):
    bad = {**credentials, "username": "MEMBER", "password": secrets.token_urlsafe(20)}
    for _ in range(5):
        failed = login(app.test_client(), bad)
        assert failed.status_code == 401 and bad["password"] not in failed.get_data(as_text=True)
    missing = login(app.test_client(), {**bad, "username": "unknown"})
    assert missing.status_code == 401 and "Kullanıcı adı veya şifre hatalı." in missing.get_data(as_text=True)
    assert "Kullanıcı adı veya şifre hatalı." in failed.get_data(as_text=True)
    assert login(app.test_client(), credentials).status_code == 429
    with psycopg.connect(app.config["DATABASE_URL"]) as db:
        db.execute("UPDATE login_attempts SET expires_at=now()-interval '1 second'")
    assert login(app.test_client(), credentials).status_code == 303


def test_address_limit_applies_across_usernames(app, credentials):
    client = app.test_client()
    assert login(client, {**credentials, "username": "other"}).status_code == 401
    with psycopg.connect(app.config["DATABASE_URL"]) as db:
        db.execute("UPDATE login_attempts SET attempts=30")
    assert login(client, credentials).status_code == 429
    assert client.get("/healthz").status_code == client.get("/readyz").status_code == 200


def test_readiness_includes_auth_tables_without_requiring_login(app):
    client = app.test_client()
    with psycopg.connect(app.config["DATABASE_URL"]) as db:
        db.execute("ALTER TABLE login_attempts RENAME TO old_attempts")
    assert client.get("/readyz").status_code == 503
    assert client.get("/healthz").status_code == 200
    assert app.test_cli_runner().invoke(args=["init-db"]).exit_code == 0
    assert client.get("/readyz").status_code == 200
