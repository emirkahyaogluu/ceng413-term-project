import secrets

from werkzeug.security import check_password_hash

from tracker.db import connect


def initialize(app):
    result = app.test_cli_runner().invoke(args=["init-db"])
    assert result.exit_code == 0, result.output
    return result.output


def accounts(app):
    with app.app_context(), connect() as conn:
        return conn.execute("SELECT username, role, password_hash FROM app_users").fetchall()


def test_first_admin(app, monkeypatch):
    assert accounts(app) == []
    password = secrets.token_urlsafe(24)
    monkeypatch.setenv("TRACKFLOW_INITIAL_ADMIN_PASSWORD", password)
    assert password not in initialize(app)
    user, = accounts(app)
    assert user["username"] == user["role"] == "admin"
    assert check_password_hash(user["password_hash"], password)
    monkeypatch.setenv("TRACKFLOW_INITIAL_ADMIN_PASSWORD", secrets.token_urlsafe(24))
    initialize(app)
    assert accounts(app) == [user]
    client = app.test_client()
    client.get("/login")
    with client.session_transaction() as session:
        token = session["form_token"]
    response = client.post("/login", data={"username": "admin", "password": password, "form_token": token})
    assert response.status_code == 303
    assert client.get("/projects/").status_code == 200


def test_reject_invalid_secret(app, monkeypatch):
    for value in ("", "short", " " * 20, "x" * 129):
        monkeypatch.setenv("TRACKFLOW_INITIAL_ADMIN_PASSWORD", value)
        initialize(app)
        assert accounts(app) == []


def test_existing_accounts_are_preserved(app, monkeypatch):
    monkeypatch.setenv("TRACKFLOW_INITIAL_ADMIN_PASSWORD", secrets.token_urlsafe(24))
    for name, role in (("admin", "user"), ("owner", "admin")):
        with app.app_context(), connect() as conn:
            conn.execute("DELETE FROM app_users")
            conn.execute("INSERT INTO app_users (username, role, password_hash) VALUES (%s, %s, %s)",
                         (name, role, "test-only"))
        before = accounts(app)
        initialize(app)
        assert accounts(app) == before
