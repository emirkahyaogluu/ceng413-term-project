"""Exercise the browser forms against a private schema in a real PostgreSQL database."""

from html.parser import HTMLParser
import os
import re
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import psycopg
import pytest
from dotenv import dotenv_values
from psycopg import sql
from psycopg.conninfo import make_conninfo

from tracker import create_app


class HiddenToken(HTMLParser):
    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "input" and attributes.get("name") == "form_token":
            self.value = attributes["value"]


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


def token(client):
    page = client.get("/projects/new")
    assert page.status_code == 200
    parser = HiddenToken()
    parser.feed(page.get_data(as_text=True))
    return parser.value


def test_home_opens_project_list_in_a_browser():
    client = create_app({"TESTING": True}).test_client()
    response = client.get("/", headers={"Accept": "text/html,application/xhtml+xml"})
    assert response.location == "/projects/"


def test_readiness_requires_the_initialized_schema(app):
    client = app.test_client()
    assert client.get("/readyz").status_code == 200
    with psycopg.connect(app.config["DATABASE_URL"]) as conn:
        conn.execute("ALTER TABLE step_results RENAME TO missing_step_results")
    assert client.get("/readyz").status_code == 503
    assert client.get("/healthz").status_code == 200


def test_project_epic_workflow_persists_across_sessions(app):
    client = app.test_client()
    csrf = token(client)
    response = client.post("/projects/new", data={"name": " Ders takibi ", "form_token": csrf})
    assert response.status_code == 303
    project = response.location
    assert client.post(project + "/edit", data={"name": "Takip sistemi", "form_token": csrf}).status_code == 303
    for name, priority in [("Raporlar", "low"), ("Üye <kayıt>", "high")]:
        response = client.post(project + "/epics/new", data={"name": name, "priority": priority, "form_token": csrf})
        assert response.status_code == 303
    assert app.test_cli_runner().invoke(args=["init-db"]).exit_code == 0
    html = app.test_client().get(project).get_data(as_text=True)
    assert "Takip sistemi" in html and "Yüksek öncelik" in html
    assert html.index("Üye &lt;kayıt&gt;") < html.index("Raporlar")
    assert "2 aktif epic" in client.get("/projects/").get_data(as_text=True)
    response = client.post(project + "/epics/1/edit", data={"name": "Rapor", "priority": "medium", "form_token": csrf})
    assert response.status_code == 303
    assert "Orta öncelik" in client.get(project).get_data(as_text=True)


def test_other_projects_and_archived_records_cannot_be_modified_by_nested_forms(app):
    client = app.test_client()
    csrf = token(client)
    def post(path, **fields):
        return client.post(path, data={"form_token": csrf, **fields})
    first = post("/projects/new", name="Bir").location
    other = post("/projects/new", name="İki").location
    assert post(first + "/epics/new", name="İlk epic", priority="medium").status_code == 303
    assert post(other + "/epics/1/archive").status_code == 404
    assert post(other + "/epics/1/edit", name="Yanlış", priority="low").status_code == 404
    assert "İlk epic" not in client.get(other).get_data(as_text=True)
    assert post(first + "/epics/1/archive").status_code == 303
    assert "İlk epic" not in client.get(first).get_data(as_text=True)
    assert "İlk epic" in client.get(first + "?view=archived").get_data(as_text=True)
    assert post(first + "/epics/1/edit", name="Kapalı", priority="low").status_code == 409
    assert post(first + "/archive").status_code == 303
    assert "Bir" in client.get("/projects/?view=archived").get_data(as_text=True)
    assert post(first + "/epics/new", name="Geç", priority="low").status_code == 409
    assert post(first + "/edit", name="Geç").status_code == 409


def test_invalid_forms_do_not_create_records(app):
    client = app.test_client()
    csrf = token(client)
    assert client.post("/projects/new", data={"name": "Eksik"}).status_code == 400
    assert client.post("/projects/new", data={"name": "  ", "form_token": csrf}).status_code == 422
    assert client.post("/projects/new", data={"name": "a" * 121, "form_token": csrf}).status_code == 422
    project = client.post("/projects/new", data={"name": "Doğru", "form_token": csrf}).location
    response = client.post(project + "/epics/new", data={"name": "Sakla", "priority": "other", "form_token": csrf})
    assert response.status_code == 422
    assert "Sakla" in response.get_data(as_text=True) and "öncelik seç" in response.get_data(as_text=True)
    assert "Bu projede aktif epic yok" in client.get(project).get_data(as_text=True)


def test_requirements_follow_the_epic_and_keep_their_acceptance_criteria(app):
    client = app.test_client()
    csrf = token(client)

    def post(path, **fields):
        return client.post(path, data={"form_token": csrf, **fields})

    project = post("/projects/new", name="Takip").location
    post(project + "/epics/new", name="Gereksinim yönetimi", priority="high")
    post(project + "/epics/new", name="Sprintler", priority="low")
    path = project + "/epics/1/requirements"
    other = project + "/epics/2/requirements"
    assert path in client.get(project).get_data(as_text=True)
    assert client.get(path + "/new").status_code == 200
    assert client.post(path + "/new", data={"name": "Eksik"}).status_code == 400
    assert post(path + "/new", name="Eksik", acceptance_criteria="  ").status_code == 422
    saved = post(path + "/new", name="Bir kayıt oluştur", acceptance_criteria="Kayıt <listede> görünür.")
    assert saved.status_code == 303 and saved.location == path + "#req-1"
    assert "Kayıt &lt;listede&gt; görünür." in app.test_client().get(path).get_data(as_text=True)
    assert client.get(path + "/1/edit").status_code == 200
    assert post(path + "/1/edit", name="Kayıt ekle", acceptance_criteria="Kayıt kalıcıdır.").status_code == 303
    assert "Kayıt ekle" in client.get(path, query_string={"q": "kalıcı"}).get_data(as_text=True)
    assert "Kayıt ekle" not in client.get(path, query_string={"q": "%"}).get_data(as_text=True)
    assert "Kayıt ekle" not in client.get(other).get_data(as_text=True)
    assert post(other + "/1/edit", name="Yanlış", acceptance_criteria="Başka epic").status_code == 404


def test_archiving_the_parent_keeps_requirements_readable_and_blocks_writes(app):
    client = app.test_client()
    csrf = token(client)
    def post(path, **fields):
        return client.post(path, data={"form_token": csrf, **fields})
    project = post("/projects/new", name="Ders").location
    post(project + "/epics/new", name="Kayıt", priority="medium")
    post(project + "/epics/new", name="Diğer", priority="low")
    path = project + "/epics/1/requirements"
    data = {"name": "Arşiv testi", "acceptance_criteria": "Kayıt hâlâ okunur."}
    assert post(path + "/new", **data).status_code == 303
    assert post(project + "/epics/1/archive").status_code == 303
    assert "Kayıt hâlâ okunur." in client.get(path).get_data(as_text=True)
    assert post(path + "/1/edit", **data).status_code == 409
    assert post(path + "/new", **data).status_code == 409
    assert post(project + "/archive").status_code == 303
    assert post(project + "/epics/2/requirements/new", **data).status_code == 409


def test_case_steps_persist_in_order_and_can_be_copied(app):
    client = app.test_client()
    csrf = token(client)
    def post(path, **data):
        return client.post(path, data={"form_token": csrf, **data})
    project = post("/projects/new", name="Ders").location
    post(project + "/epics/new", name="Kayıt yönetimi", priority="high")
    requirements = project + "/epics/1/requirements"
    post(requirements + "/new", name="Kaydet", acceptance_criteria="Listede görünür.")
    path = requirements + "/1/tests"
    assert path in client.get(requirements).get_data(as_text=True)
    data = {"name": "Kayıt kontrolü", "action": ["Formu aç", "Kaydet"],
            "expected_result": ["Form açılır", "Yeni <kayıt> görünür"]}
    assert post(path + "/new", **data).location == path + "#case-1"
    page = app.test_client().get(path)
    html = page.get_data(as_text=True)
    assert page.status_code == 200 and "TC-1" in html and "Yeni &lt;kayıt&gt; görünür" in html
    assert html.index("Formu aç") < html.index("Kaydet</p>")
    draft = client.get(path + "/1/copy")
    assert draft.status_code == 200 and "Yeni &lt;kayıt&gt; görünür" in draft.get_data(as_text=True)
    assert "TC-2" not in client.get(path).get_data(as_text=True)
    assert post(path + "/1/copy", **{**data, "name": "İkinci senaryo"}).location == path + "#case-2"
    html = client.get(path).get_data(as_text=True)
    assert "Kayıt kontrolü" in html and "İkinci senaryo" in html and html.count("Yeni &lt;kayıt&gt; görünür") == 2


def test_case_validation_scope_and_archived_ancestors(app):
    client = app.test_client()
    csrf = token(client)
    def post(path, **data):
        return client.post(path, data={"form_token": csrf, **data})
    project = post("/projects/new", name="Bir").location
    other_project = post("/projects/new", name="İki").location
    post(project + "/epics/new", name="Kayıt", priority="medium")
    requirements = project + "/epics/1/requirements"
    for title in ("Oluştur", "Ara"):
        post(requirements + "/new", name=title, acceptance_criteria="Kontrol")
    path = requirements + "/1/tests"
    other = requirements + "/2/tests"
    data = {"name": "Senaryo", "action": ["Formu aç"], "expected_result": ["Form görünür"]}
    assert client.post(path + "/new", data=data).status_code == 400
    assert post(path + "/new", **{**data, "action": ["Formu aç", "Kaydet"]}).status_code == 422
    assert post(path + "/new", name="Boş").status_code == 422
    assert "TC-" not in client.get(path).get_data(as_text=True)
    assert post(path + "/new", **data).status_code == 303
    assert "TC-1" not in client.get(other).get_data(as_text=True)
    assert client.get(path.replace(project, other_project, 1)).status_code == 404
    assert post(other + "/1/copy", **data).status_code == 404
    post(project + "/epics/1/archive")
    assert client.get(path).status_code == 200 and "TC-1" in client.get(path).get_data(as_text=True)
    assert post(path + "/new", **data).status_code == 409
    assert post(path + "/1/copy", **data).status_code == 409


def test_sprint_plan_create_edit_and_stale_changes(app):
    client = app.test_client()
    csrf = token(client)

    def post(path, **fields):
        return client.post(path, data={"form_token": csrf, **fields})

    project = post("/projects/new", name="Ders").location
    post(project + "/epics/new", name="Kayıt", priority="high")
    for title in ("Yeni gereksinim", "Arama"):
        post(project + "/epics/1/requirements/new", name=title, acceptance_criteria="Listede görünür.")
    new = project + "/sprints/new"
    plan = project + "/sprints/1"
    assert new in client.get(project).get_data(as_text=True)
    assert "REQ-2" in client.get(new).get_data(as_text=True)
    assert client.post(new, data={"name": "Eksik"}).status_code == 400
    assert post(new, name=" ", state="planned").status_code == 422
    assert post(new, name="Sprint 1", state="unknown").status_code == 422
    assert post(new, name="Sprint 1", state="planned", requirement_id=["1", "2"]).location == project + "#sprint-1"
    html = app.test_client().get(project).get_data(as_text=True)
    assert "2 gereksinim" in html and "Planlandı" in html
    html = client.get(plan).get_data(as_text=True)
    assert 'value="1" checked' in html and 'value="2" checked' in html
    assert post(plan, version="1", name="Sprint 1", state="active", requirement_id="2").status_code == 303
    assert post(plan, version="1", name="Eski plan", state="completed").status_code == 409
    html = app.test_client().get(plan).get_data(as_text=True)
    assert 'value="2" checked' in html and 'value="1" checked' not in html
    assert 'value="active" selected' in html and "Eski plan" not in html
    assert post(plan, version="2", name="Sprint 1", state="completed").status_code == 303
    html = client.get(project).get_data(as_text=True)
    assert "0 gereksinim" in html and "Tamamlandı" in html


def test_sprint_scopes_and_archived_membership(app):
    client = app.test_client()
    csrf = token(client)

    def post(path, **fields):
        return client.post(path, data={"form_token": csrf, **fields})

    project = post("/projects/new", name="Ders").location
    other = post("/projects/new", name="Diğer proje").location
    for number, path in enumerate((project, other), start=1):
        post(path + "/epics/new", name="Epic", priority="medium")
        post(path + f"/epics/{number}/requirements/new", name="Gereksinim", acceptance_criteria="Kaydedilir.")
    new = project + "/sprints/new"
    plan = project + "/sprints/1"
    data = {"name": "Sprint 1", "state": "planned", "requirement_id": "1"}
    assert post(new, **{**data, "requirement_id": ["1", "2"]}).status_code == 422
    assert "Henüz sprint yok." in client.get(project).get_data(as_text=True)
    assert post(new, **data).status_code == 303
    assert client.get(other + "/sprints/1").status_code == 404
    assert post(other + "/sprints/1", version="1", **data).status_code == 404
    post(project + "/epics/1/archive")
    assert post(new, **data).status_code == 422
    assert post(plan, version="1", **data).status_code == 303
    post(project + "/archive")
    assert "REQ-1" in client.get(plan).get_data(as_text=True)
    assert client.get(new).status_code == 409
    assert post(plan, version="2", **data).status_code == 409


@pytest.fixture
def run_setup(app):
    client = app.test_client()
    csrf = token(client)

    def post(url, **data):
        return client.post(url, data={"form_token": csrf, **data})

    project = post("/projects/new", name="Tracker").location
    post(project + "/epics/new", name="Yönetim", priority="high")
    requirements = project + "/epics/1/requirements"
    post(requirements + "/new", name="Ekle", acceptance_criteria="Listede görünür.")
    cases = requirements + "/1/tests"
    post(cases + "/new", name="Oluştur", action=["Aç", "Kaydet"], expected_result=["Form", "Liste"])
    for name in ("Sprint 1", "Sprint 2"):
        post(project + "/sprints/new", name=name, state="active", requirement_id="1")
    return client, post, project, requirements, cases


def test_manual_run_history_retry_and_sprint_status(run_setup):
    client, post, project, requirements, cases = run_setup
    path = cases + "/1/runs"
    assert path in client.get(cases).get_data(as_text=True)
    assert "Test bekliyor" in client.get(requirements).get_data(as_text=True)
    assert "Sonuç seç" in client.get(path).get_data(as_text=True)
    data = dict(submission_id=str(uuid4()), sprint_id="1", result_1="passed", result_2="failed")
    saved = post(path, **data)
    assert saved.status_code == 303 and saved.location == path + "#run-1"
    assert post(path, **data).location == saved.location
    page = client.get(path).get_data(as_text=True)
    assert page.count('<article class="case-card"') == 1
    assert 'id="run-1"' in page and "Kaldı" in page and "Sprint 1" in page
    assert "Başarısız" in client.get(requirements).get_data(as_text=True)
    assert "Başarısız" in client.get(project + "/sprints/1").get_data(as_text=True)
    assert "Test bekliyor" in client.get(project + "/sprints/2").get_data(as_text=True)
    for outcome, expected in (("not_run", "Test bekliyor"), ("passed", "Doğrulandı")):
        data.update(submission_id=str(uuid4()), result_2=outcome)
        assert post(path, **data).status_code == 303
        assert expected in client.get(requirements).get_data(as_text=True)
        assert expected in client.get(project + "/sprints/1").get_data(as_text=True)
    page = client.get(path).get_data(as_text=True)
    assert "Aç · <strong>Geçti</strong>" in page and "Kaydet · <strong>Kaldı</strong>" in page
    assert page.count('<article class="case-card"') == 3
    post(cases + "/new", name="Ek kontrol", action="Kontrol et", expected_result="Doğru")
    assert "Test bekliyor" in client.get(requirements).get_data(as_text=True)
    data.update(submission_id=str(uuid4()), result_1="failed")
    post(path, **data)
    assert "Başarısız" in client.get(requirements).get_data(as_text=True)


def test_run_rejects_incomplete_results_and_unrelated_sprint(run_setup):
    client, post, project, requirements, cases = run_setup
    path = cases + "/1/runs"
    data = dict(submission_id=str(uuid4()), sprint_id="1", result_1="passed", result_2="passed")
    assert post(path, **{**data, "result_2": ""}).status_code == 422
    other = post("/projects/new", name="Başka proje").location
    post(other + "/sprints/new", name="Diğer sprint", state="active")
    assert post(path, **{**data, "sprint_id": "3"}).status_code == 422
    assert client.get(path.replace(project, other, 1)).status_code == 404
    assert "Henüz sonuç kaydedilmedi." in client.get(path).get_data(as_text=True)
    assert post(path, **{**data, "sprint_id": ""}).status_code == 303
    assert "Doğrulandı" in client.get(requirements).get_data(as_text=True)
    assert "Test bekliyor" in client.get(project + "/sprints/1").get_data(as_text=True)
    post(project + "/epics/1/archive")
    assert "Test sonucunu kaydet" not in client.get(path).get_data(as_text=True)
    assert post(path, **data).status_code == 409


def test_reused_form_detects_changed_steps_and_sprint(run_setup):
    client, post, project, requirements, cases = run_setup
    path = cases + "/1/runs"
    data = dict(submission_id=str(uuid4()), sprint_id="1", result_1="failed", result_2="passed")
    saved = post(path, **data)
    assert saved.status_code == 303
    assert post(path, **data).location == saved.location
    assert post(path, **{**data, "sprint_id": "2"}).status_code == 409
    data.update(result_2="failed")
    conflict = post(path, **data)
    assert conflict.status_code == 409
    html = conflict.get_data(as_text=True)
    assert "Yeni sonuç olarak kaydet" in html
    assert html.count('value="failed" selected') == 2
    assert html.count('<article class="case-card"') == 1
    data["submission_id"] = re.search(r'name="submission_id" value="([^"]+)"', html).group(1)
    assert post(path, **data).status_code == 303
    assert client.get(path).get_data(as_text=True).count('<article class="case-card"') == 2


def test_live_status_keeps_sprint_and_search_scope(run_setup):
    client, post, project, requirements, cases = run_setup
    board = project + "/sprints/1"
    for path in (requirements, board):
        html = client.get(path).get_data(as_text=True)
        assert 'data-requirement-status="1"' in html and "live_status.js" in html
        assert client.get(path + "?format=statuses").json == {"statuses": {"1": "Test bekliyor"}}
    post(cases + "/1/runs", submission_id=str(uuid4()), sprint_id="1", result_1="passed", result_2="failed")
    for path in (requirements, board):
        assert client.get(path + "?format=statuses").json == {"statuses": {"1": "Başarısız"}}
    assert client.get(requirements + "?q=nothing&format=statuses").json == {"statuses": {}}
    assert client.get(project + "/sprints/2?format=statuses").json == {"statuses": {"1": "Test bekliyor"}}
    assert client.get(project + "/sprints/99?format=statuses").status_code == 404


@pytest.mark.parametrize("sprint_id, other_id", [(1, 2), (2, 1)])
def test_run_from_sprint_board_stays_with_that_sprint(run_setup, sprint_id, other_id):
    client, post, project, requirements, cases = run_setup
    board = project + f"/sprints/{sprint_id}"
    query = f"?sprint_id={sprint_id}"
    case_list = client.get(cases + query).get_data(as_text=True)
    record = cases + "/1/runs" + query
    assert f'href="{cases}{query}"' in client.get(board).get_data(as_text=True)
    assert f'href="{record}"' in case_list
    form = client.get(record).get_data(as_text=True)
    assert f'value="{sprint_id}" selected' in form
    assert f'href="{cases}{query}#case-1"' in form
    data = {"submission_id": str(uuid4()), "sprint_id": str(sprint_id), "result_1": "passed", "result_2": "passed"}
    assert post(record, **data).location == record + "#run-1"
    assert "Doğrulandı" in client.get(board).get_data(as_text=True)
    assert "Test bekliyor" in client.get(project + f"/sprints/{other_id}").get_data(as_text=True)


def test_sprint_default_can_be_overridden_and_case_creation_keeps_context(run_setup):
    client, post, project, requirements, cases = run_setup
    base = cases + "/1/runs"
    record = base + "?sprint_id=1"
    data = {"submission_id": str(uuid4()), "sprint_id": "2", "result_1": "passed", "result_2": "passed"}
    error = post(record, **{**data, "result_2": ""})
    assert error.status_code == 422 and 'value="2" selected' in error.get_data(as_text=True)
    assert post(record, **data).status_code == 303
    assert "Doğrulandı" in client.get(project + "/sprints/2").get_data(as_text=True)
    assert "Test bekliyor" in client.get(project + "/sprints/1").get_data(as_text=True)
    outside = post(record, **{**data, "submission_id": str(uuid4()), "sprint_id": "", "result_1": "failed"})
    assert outside.status_code == 303
    assert "Başarısız" in client.get(requirements).get_data(as_text=True)
    assert "Test bekliyor" in client.get(project + "/sprints/1").get_data(as_text=True)
    assert "Doğrulandı" in client.get(project + "/sprints/2").get_data(as_text=True)
    assert client.get(base + "?sprint_id=999").status_code == 404

    html = client.get(cases + "?sprint_id=1").get_data(as_text=True)
    for path in ("/new", "/1/copy"):
        form_url = cases + path + "?sprint_id=1"
        assert f'href="{form_url}"' in html
        assert f'href="{cases}?sprint_id=1"' in client.get(form_url).get_data(as_text=True)
        created = post(form_url, name="Yeni senaryo", action="Kaydet", expected_result="Listede görünür")
        assert created.status_code == 303 and created.location.startswith(cases + "?sprint_id=1#case-")

    post(project + "/sprints/2", version="1", name="Sprint 2", state="planned", requirement_id="1")
    assert 'value="1" selected' in client.get(base).get_data(as_text=True)
    assert 'value="2" selected' in client.get(base + "?sprint_id=2").get_data(as_text=True)
