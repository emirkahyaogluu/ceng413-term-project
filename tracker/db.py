"""PostgreSQL access and the explicit schema setup command."""

import os
from pathlib import Path

import click
import psycopg
from flask import abort, current_app
from flask.cli import with_appcontext
from psycopg.rows import dict_row
from werkzeug.exceptions import ServiceUnavailable
from werkzeug.security import generate_password_hash

from tracker.i18n import tr
from tracker.results import snapshot_sprint

PASSWORD_METHOD = "pbkdf2:sha256:1000000"


def _initial_admin(conn):
    """Provision once during init-db, never through an HTTP request."""
    password = os.environ.get("TRACKFLOW_INITIAL_ADMIN_PASSWORD")
    if password is None:
        return None
    if not 15 <= len(password) <= 128 or not password.strip():
        return "İlk yönetici atlandı. Şifre 15–128 karakter olmalı ve boş olmamalı."
    # Serialize the existence check and insert across replicas and CLI writers.
    conn.execute("LOCK TABLE app_users IN SHARE ROW EXCLUSIVE MODE")
    if conn.execute("SELECT 1 FROM app_users WHERE role = 'admin' LIMIT 1").fetchone():
        return "Mevcut yönetici korundu. Yeni hesap açılmadı."
    if conn.execute("SELECT 1 FROM app_users WHERE username = 'admin'").fetchone():
        return "admin kullanıcı adı kullanımda. Mevcut rol korundu."
    digest = generate_password_hash(password, method=PASSWORD_METHOD)
    conn.execute("INSERT INTO app_users (username, password_hash, role) VALUES ('admin', %s, 'admin')",
                 (digest,))
    return "İlk TrackFlow yöneticisi oluşturuldu."


def connect():
    url = current_app.config["DATABASE_URL"]
    if not url:
        raise ServiceUnavailable(tr("Veritabanı bağlantısı tanımlanmamış."))
    return psycopg.connect(
        url, connect_timeout=current_app.config["DATABASE_CONNECT_TIMEOUT"],
        row_factory=dict_row,
    )


def project_row(conn, project_id, *, for_write=False):
    query = "SELECT id, name, description, archived FROM projects WHERE id = %s"
    if for_write:
        query += " FOR UPDATE"
    project = conn.execute(query, (project_id,)).fetchone()
    if project is None:
        abort(404)
    if for_write and project["archived"]:
        abort(409, tr("Arşivdeki projeyi değiştiremezsin."))
    return project


@click.command("init-db")
@with_appcontext
def init_db():
    """Initialize or upgrade the tracker schema while preserving test history."""
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    try:
        with connect() as conn:
            conn.execute(schema)
            # Older installations only have the state visible at migration time.
            missing = conn.execute(
                """SELECT DISTINCT s.id FROM sprints s JOIN sprint_requirements sr ON sr.sprint_id = s.id
                   LEFT JOIN sprint_snapshots snap USING (sprint_id, requirement_id)
                   WHERE s.state = 'completed' AND snap.sprint_id IS NULL"""
            ).fetchall()
            for row in missing:
                snapshot_sprint(conn, row["id"])
            outcome = _initial_admin(conn)
    except (psycopg.Error, ServiceUnavailable):
        raise click.ClickException("Veritabanı hazırlanamadı. DATABASE_URL ve veritabanı bağlantısını kontrol edin.") from None
    if outcome:
        click.echo(outcome)
    click.echo("TrackFlow tabloları hazır.")
