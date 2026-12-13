from unittest.mock import MagicMock, patch

import psycopg
import pytest

from tracker import create_app


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "DATABASE_URL": ""})
    return app.test_client()


def test_application_reads_database_url_from_environment(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/tracker")

    app = create_app()

    assert app.config["DATABASE_URL"] == "postgresql://localhost/tracker"


def test_home_identifies_the_application(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json["name"] == "Requirements, Sprints and Tests Tracker"
    assert response.json["links"] == {"health": "/healthz", "ready": "/readyz"}


def test_liveness_does_not_open_a_database_connection(client):
    with patch("tracker.routes.psycopg.connect") as connect:
        response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json == {"status": "ok"}
    connect.assert_not_called()


def test_readiness_without_configuration_does_not_claim_success(client):
    with patch("tracker.routes.psycopg.connect") as connect:
        response = client.get("/readyz")

    assert response.status_code == 503
    assert response.json == {"status": "not_ready", "database": "not_configured"}
    connect.assert_not_called()


def test_readiness_requires_signing_key():
    app = create_app({"TESTING": True, "DATABASE_URL": "postgresql://localhost/tracker", "SECRET_KEY": ""})
    with patch("tracker.routes.psycopg.connect") as connect:
        assert app.test_client().get("/readyz").status_code == 503
        assert app.test_client().get("/healthz").status_code == 200
        connect.assert_not_called()


def test_readiness_runs_a_query_and_closes_the_connection():
    database_url = "postgresql://localhost/tracker"
    app = create_app({"TESTING": True, "DATABASE_URL": database_url, "SECRET_KEY": "test"})
    connection = MagicMock()
    cursor = connection.__enter__.return_value.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = (1,)

    with patch("tracker.routes.psycopg.connect", return_value=connection) as connect:
        response = app.test_client().get("/readyz")

    assert response.status_code == 200
    assert response.json == {"status": "ok", "database": "connected"}
    connect.assert_called_once_with(database_url, connect_timeout=3)
    cursor.execute.assert_called_once()
    connection.__exit__.assert_called_once()


@pytest.mark.parametrize("error_type", [psycopg.OperationalError, psycopg.ProgrammingError])
def test_database_errors_do_not_expose_connection_details(error_type, caplog):
    private_detail = "sensitive-connection-detail"
    app = create_app({"TESTING": True, "DATABASE_URL": "postgresql://localhost/tracker", "SECRET_KEY": "test"})

    with patch("tracker.routes.psycopg.connect", side_effect=error_type(private_detail)):
        response = app.test_client().get("/readyz")

    assert response.status_code == 503
    assert response.json == {"status": "not_ready", "database": "unavailable"}
    assert private_detail not in response.get_data(as_text=True)
    assert private_detail not in caplog.text


def test_unexpected_query_result_does_not_claim_readiness():
    app = create_app({"TESTING": True, "DATABASE_URL": "postgresql://localhost/tracker", "SECRET_KEY": "test"})
    connection = MagicMock()
    cursor = connection.__enter__.return_value.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = None

    with patch("tracker.routes.psycopg.connect", return_value=connection):
        response = app.test_client().get("/readyz")

    assert response.status_code == 503
    assert response.json["database"] == "unavailable"


def test_malformed_database_url_returns_a_safe_error():
    app = create_app({"TESTING": True, "DATABASE_URL": "invalid connection configuration", "SECRET_KEY": "test"})

    response = app.test_client().get("/readyz")

    assert response.status_code == 503
    assert response.json == {"status": "not_ready", "database": "unavailable"}
