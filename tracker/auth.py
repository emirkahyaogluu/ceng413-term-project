"""Username/password authentication and revocable PostgreSQL-backed sessions."""

import hashlib
import hmac
import re
import secrets

import click
import psycopg
from flask import Blueprint, abort, current_app, g, redirect, render_template, request, session, url_for
from flask.cli import with_appcontext
from flask.sessions import SecureCookieSessionInterface
from werkzeug.exceptions import ServiceUnavailable
from werkzeug.security import check_password_hash, generate_password_hash

from tracker.i18n import tr
from tracker.db import PASSWORD_METHOD, connect

bp = Blueprint("auth", __name__)
ADMIN_ONLY = {"projects.project_form", "projects.archive_project",
              "projects.archive_epic", "projects.cases.archive"}


class TrackerCookies(SecureCookieSessionInterface):
    def get_cookie_secure(self, app):
        # Only direct loopback development may use a plain HTTP cookie.
        return (app.config["SESSION_COOKIE_SECURE"] or request.is_secure
                or request.remote_addr not in {"127.0.0.1", "::1"})


@click.command("create-user")
@click.argument("username")
@click.option("--role", type=click.Choice(["admin", "user"]), default="user", show_default=True)
@with_appcontext
def create_user(username, role):
    """Create a TrackFlow account. Passwords are never command-line arguments."""
    username = username.strip().casefold()
    if not re.fullmatch(r"[\w.-]{3,64}", username):
        raise click.ClickException("Kullanıcı adı 3–64 harf, rakam, nokta, alt çizgi veya tire içermeli.")
    password = click.prompt("Şifre", hide_input=True, confirmation_prompt="Şifreyi tekrarla")
    if not 15 <= len(password) <= 128 or not password.strip():
        raise click.ClickException("Şifre 15–128 karakter olmalı ve yalnızca boşluklardan oluşmamalı.")
    digest = generate_password_hash(password, method=PASSWORD_METHOD)
    try:
        with connect() as conn:
            conn.execute("INSERT INTO app_users (username, password_hash, role) VALUES (%s, %s, %s)",
                         (username, digest, role))
    except psycopg.errors.UniqueViolation:
        raise click.ClickException("Bu kullanıcı adı zaten kayıtlı.") from None
    except (psycopg.Error, ServiceUnavailable):
        raise click.ClickException("Hesap oluşturulamadı. Veritabanını ve init-db kurulumunu kontrol edin.") from None
    click.echo("TrackFlow hesabı oluşturuldu.")


def check_form_token():
    if not current_app.secret_key:
        raise ServiceUnavailable()
    if request.method == "POST":
        expected = session.get("form_token")
        submitted = request.form.getlist("form_token")
        if not expected or len(submitted) != 1 or not hmac.compare_digest(expected.encode(), submitted[0].encode()):
            abort(400, tr("Formun süresi dolmuş. Sayfayı yenileyip tekrar dene."))
    elif "form_token" not in session:
        session["form_token"] = secrets.token_urlsafe(32)


def session_hash():
    return hashlib.sha256(session["sid"].encode()).digest()


def current_user():
    if "sid" not in session:
        return None
    with connect() as conn:
        user = conn.execute(
            """SELECT u.id, u.username, u.role FROM auth_sessions s
               JOIN app_users u ON u.id = s.user_id
               WHERE s.token_hash = %s AND s.expires_at > now()""", (session_hash(),)
        ).fetchone()
    if user is None:
        session.clear()
    return user


def require_user():
    """Runs on the projects blueprint, including nested sprint, case and run routes."""
    g.user = current_user()
    if not g.user:
        if request.args.get("format") == "statuses":
            return {"error": tr("Giriş yapmalısın.")}, 401
        target = request.full_path.rstrip("?") if request.method == "GET" else None
        return redirect(url_for("auth.login", next=target), code=303)
    check_form_token()
    if request.endpoint in ADMIN_ONLY and g.user["role"] != "admin":
        abort(403, tr("Bu işlem için yönetici yetkisi gerekiyor."))


@bp.after_app_request
def protect_response(response):
    if "projects" in request.blueprints or request.blueprint == "auth":
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
    return response


def count_attempt(conn, bucket, limit):
    # Atomic counters are shared by all workers. Refused requests don't extend the window.
    row = conn.execute(
        """INSERT INTO login_attempts (bucket, attempts, expires_at)
           VALUES (%s, 1, now() + interval '15 minutes')
           ON CONFLICT (bucket) DO UPDATE SET attempts = login_attempts.attempts + 1
           WHERE login_attempts.attempts < %s
           RETURNING attempts""", (bucket, limit)
    ).fetchone()
    return row is not None


def authenticate(username, password):
    def bucket(value):
        return hmac.digest(current_app.secret_key.encode(), value.encode(), "sha256")

    address = bucket("ip:" + (request.remote_addr or "unknown"))
    account = bucket("user:" + username)
    with connect() as conn:
        conn.execute("DELETE FROM login_attempts WHERE expires_at <= now()")
        if not count_attempt(conn, address, 30) or not count_attempt(conn, account, 5):
            return 429
        user = conn.execute(
            "SELECT id, password_hash FROM app_users WHERE username = %s", (username,)
        ).fetchone()
        if not user:
            # Spend the password hashing cost for unknown accounts as well.
            generate_password_hash(secrets.token_urlsafe(32), method=PASSWORD_METHOD)
            return 401
        if not check_password_hash(user["password_hash"], password):
            return 401
        conn.execute("DELETE FROM login_attempts WHERE bucket = %s", (account,))
        conn.execute("UPDATE login_attempts SET attempts = attempts - 1 WHERE bucket = %s", (address,))
        conn.execute("DELETE FROM auth_sessions WHERE expires_at <= now()")
        session.clear()
        session.permanent = True
        session["sid"] = secrets.token_urlsafe(32)
        session["form_token"] = secrets.token_urlsafe(32)
        conn.execute(
            """INSERT INTO auth_sessions (token_hash, user_id, expires_at)
               VALUES (%s, %s, now() + %s)""",
            (session_hash(), user["id"], current_app.permanent_session_lifetime),
        )
    return 200


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("projects.index"), code=303)
    check_form_token()
    status, username = 200, ""
    if request.method == "POST":
        username = request.form.get("username", "").strip().casefold()
        password = request.form.get("password", "")
        if not re.fullmatch(r"[\w.-]{3,64}", username) or not 1 <= len(password) <= 128:
            status = 401
        else:
            status = authenticate(username, password)
        if status == 200:
            target = request.args.get("next", "")
            if not target.startswith("/projects/") or "\\" in target or not target.isprintable():
                target = url_for("projects.index")
            return redirect(target, code=303)
    return render_template("login.html", form_token=session["form_token"], username=username[:64],
                           status=status), status


@bp.post("/logout")
def logout():
    check_form_token()
    if "sid" in session:
        with connect() as conn:
            conn.execute("DELETE FROM auth_sessions WHERE token_hash = %s", (session_hash(),))
    session.clear()
    return redirect(url_for("auth.login"), code=303)


@bp.errorhandler(psycopg.Error)
@bp.errorhandler(ServiceUnavailable)
def unavailable(error):
    return tr("Giriş hizmeti şu anda kullanılamıyor."), 503
