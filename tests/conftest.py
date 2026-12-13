"""Private PostgreSQL schema for each integration test."""

import os
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import psycopg
import pytest
from dotenv import dotenv_values
from psycopg import sql
from psycopg.conninfo import make_conninfo

from tracker import create_app


@pytest.fixture
def app():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        local = dotenv_values(Path(__file__).resolve().parents[1] / ".env").get("DATABASE_URL")
        if not local:
            pytest.skip("Start the local Compose database or set TEST_DATABASE_URL.")
        address = urlsplit(local)
        if (address.hostname, address.port, address.path) != ("127.0.0.1", 55432, "/tracker"):
            pytest.skip("Use TEST_DATABASE_URL for a dedicated test database.")
        url = local
    schema = f"test_tracker_{uuid4().hex}"
    with psycopg.connect(url, autocommit=True, connect_timeout=5) as admin:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            app = create_app({"TESTING": True, "SECRET_KEY": "test-only",
                              "DATABASE_URL": make_conninfo(url, options=f"-c search_path={schema}")})
            assert app.test_cli_runner().invoke(args=["init-db"]).exit_code == 0
            yield app
        finally:
            admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
