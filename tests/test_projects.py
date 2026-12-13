"""Exercise the browser forms against a private schema in a real PostgreSQL database."""

from html.parser import HTMLParser
import re
import secrets
from uuid import uuid4

import psycopg
import pytest

from tracker import create_app


class HiddenToken(HTMLParser):
    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "input" and attributes.get("name") == "form_token":
            self.value = attributes["value"]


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


def admin_client(app):
    """Exercise the real login and CSRF flow in each new browser session."""
    if not hasattr(app, "test_password"):
        app.test_password = secrets.token_urlsafe(24)
        result = app.test_cli_runner().invoke(
            args=["create-user", "tester", "--role", "admin"],
            input=f"{app.test_password}\n{app.test_password}\n",
        )
        assert result.exit_code == 0
    client = app.test_client()
    parser = HiddenToken()
    parser.feed(client.get("/login").get_data(as_text=True))
    response = client.post("/login", data={"username": "tester", "password": app.test_password,
                                           "form_token": parser.value})
    assert response.status_code == 303
    return client


def test_project_epic_workflow_persists_across_sessions(app):
    client = admin_client(app)
    csrf = token(client)
    response = client.post("/projects/new", data={"name": " Ders takibi ", "form_token": csrf})
    assert response.status_code == 303
    project = response.location
    assert client.post(project + "/edit", data={"name": "Takip sistemi", "form_token": csrf}).status_code == 303
    for name, priority in [("Raporlar", "low"), ("Üye <kayıt>", "high")]:
        response = client.post(project + "/epics/new", data={"name": name, "priority": priority, "form_token": csrf})
        assert response.status_code == 303
    assert app.test_cli_runner().invoke(args=["init-db"]).exit_code == 0
    html = admin_client(app).get(project).get_data(as_text=True)
    assert "Takip sistemi" in html and "Yüksek öncelik" in html
    assert html.index("Üye &lt;kayıt&gt;") < html.index("Raporlar")
    assert "2 aktif epic" in client.get("/projects/").get_data(as_text=True)
    response = client.post(project + "/epics/1/edit", data={"name": "Rapor", "priority": "medium", "form_token": csrf})
    assert response.status_code == 303
    assert "Orta öncelik" in client.get(project).get_data(as_text=True)


def test_other_projects_and_archived_records_cannot_be_modified_by_nested_forms(app):
    client = admin_client(app)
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
    client = admin_client(app)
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
    client = admin_client(app)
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
    assert "Kayıt &lt;listede&gt; görünür." in admin_client(app).get(path).get_data(as_text=True)
    assert client.get(path + "/1/edit").status_code == 200
    assert post(path + "/1/edit", name="Kayıt ekle", acceptance_criteria="Kayıt kalıcıdır.").status_code == 303
    assert "Kayıt ekle" in client.get(path, query_string={"q": "kalıcı"}).get_data(as_text=True)
    assert "Kayıt ekle" not in client.get(path, query_string={"q": "%"}).get_data(as_text=True)
    assert "Kayıt ekle" not in client.get(other).get_data(as_text=True)
    assert post(other + "/1/edit", name="Yanlış", acceptance_criteria="Başka epic").status_code == 404


def test_archiving_the_parent_keeps_requirements_readable_and_blocks_writes(app):
    client = admin_client(app)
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
    client = admin_client(app)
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
    page = admin_client(app).get(path)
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
    client = admin_client(app)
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
    client = admin_client(app)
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
    html = admin_client(app).get(project).get_data(as_text=True)
    assert "2 gereksinim" in html and "Planlandı" in html
    html = client.get(plan).get_data(as_text=True)
    assert 'value="1" checked' in html and 'value="2" checked' in html
    assert post(plan, version="1", name="Sprint 1", state="active", requirement_id="2").status_code == 303
    assert post(plan, version="1", name="Eski plan", state="completed").status_code == 409
    html = admin_client(app).get(plan).get_data(as_text=True)
    assert 'value="2" checked' in html and 'value="1" checked' not in html
    assert 'value="active" selected' in html and "Eski plan" not in html
    assert post(plan, version="2", name="Sprint 1", state="completed").status_code == 303
    html = client.get(project).get_data(as_text=True)
    assert "0 gereksinim" in html and "Tamamlandı" in html


def test_sprint_scopes_and_archived_membership(app):
    client = admin_client(app)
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
    client = admin_client(app)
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


def current_run_form(client, path, sprint, *outcomes):
    """Submit only the version and ordered steps presented in the run form."""
    html = client.get(path + "?sprint_id=" + sprint).get_data(as_text=True)
    fields = re.findall(r'name="(result_\d+)"', html)
    assert len(fields) == len(outcomes)
    return {
        "case_version": re.search(r'name="case_version" value="(\d+)"', html).group(1),
        "submission_id": re.search(r'name="submission_id" value="([^"]+)"', html).group(1),
        "sprint_id": sprint,
        **dict(zip(fields, outcomes)),
    }


def test_manual_run_history_retry_and_sprint_status(run_setup):
    client, post, project, requirements, cases = run_setup
    path = cases + "/1/runs"
    assert path in client.get(cases).get_data(as_text=True)
    assert "Test bekliyor" in client.get(requirements).get_data(as_text=True)
    assert "Sonuç seç" in client.get(path).get_data(as_text=True)
    data = dict(submission_id=str(uuid4()), sprint_id="1", result_1="passed", result_2="failed")
    saved = post(path, **data)
    assert saved.status_code == 303 and saved.location == path + "?sprint_id=1#run-1"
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


def test_sprint_navigation_and_recording_stay_in_selected_sprint(run_setup):
    client, post, project, _, cases = run_setup
    plan = project + "/sprints/2"
    query = "?sprint_id=2"
    path = cases + "/1/runs"
    assert f'href="{cases}{query}"' in client.get(plan).get_data(as_text=True)
    page = client.get(cases + query).get_data(as_text=True)
    for target in (plan, path + query, cases + "/new" + query, cases + "/1/copy" + query):
        assert f'href="{target}"' in page
    assert 'value="2" selected' in client.get(path + query).get_data(as_text=True)
    assert 'value="1" selected' in client.get(path + "?sprint_id=1").get_data(as_text=True)
    data = dict(submission_id=str(uuid4()), sprint_id="2", result_1="passed", result_2="passed")
    saved = post(path + query, **data)
    assert saved.location == path + query + "#run-1"
    page = client.get(saved.location).get_data(as_text=True)
    assert 'value="2" selected' in page and f'href="{cases}{query}#case-1"' in page
    assert "Doğrulandı" in client.get(plan).get_data(as_text=True)
    assert "Test bekliyor" in client.get(project + "/sprints/1").get_data(as_text=True)
    assert post(path, **{**data, "sprint_id": "1"}).status_code == 409


def test_ambiguous_sprint_requires_explicit_selection(run_setup):
    client, post, _, _, cases = run_setup
    path = cases + "/1/runs"
    assert "Sprint seçin" in client.get(path).get_data(as_text=True)
    data = dict(submission_id=str(uuid4()), result_1="passed", result_2="passed")
    assert post(path, **data).status_code == 422
    assert post(path, sprint_id=["1", "2"], **data).status_code == 422
    assert "Henüz sonuç kaydedilmedi." in client.get(path).get_data(as_text=True)
    assert client.get(path + "?sprint_id=1&sprint_id=2").status_code == 400


def test_explicit_sprint_and_outside_override_single_active_default(run_setup):
    client, post, project, _, cases = run_setup
    path = cases + "/1/runs"
    assert post(project + "/sprints/2", name="Sprint 2", state="planned",
                version="1", requirement_id="1").status_code == 303
    assert 'value="1" selected' in client.get(path).get_data(as_text=True)
    assert 'value="2" selected' in client.get(path + "?sprint_id=2").get_data(as_text=True)
    data = dict(submission_id=str(uuid4()), sprint_id="", result_1="passed", result_2="passed")
    saved = post(path + "?sprint_id=2", **data)
    assert saved.location == path + "?sprint_id=#run-1"
    page = client.get(saved.location).get_data(as_text=True)
    assert 'value="" selected>Sprint dışında' in page
    assert f'href="{cases}?sprint_id=#case-1"' in page
    for sprint in ("1", "2"):
        assert "Test bekliyor" in client.get(project + "/sprints/" + sprint).get_data(as_text=True)


def test_removed_membership_never_falls_back_to_another_sprint(run_setup):
    client, post, project, _, cases = run_setup
    path = cases + "/1/runs"
    query = "?sprint_id=2"
    assert client.get(path + query).status_code == 200
    assert post(project + "/sprints/2", version="1", state="active", name="Sprint 2").status_code == 303
    assert client.get(cases + query).status_code == 409
    assert client.get(path + query).status_code == 409
    data = dict(submission_id=str(uuid4()), sprint_id="2", result_1="failed", result_2="passed")
    assert post(path + query, **data).status_code == 409
    assert post(path, **data).status_code == 422
    assert "Henüz sonuç kaydedilmedi." in client.get(path).get_data(as_text=True)


def test_latest_result_and_history_are_scoped_across_screens(run_setup):
    client, post, project, requirements, cases = run_setup
    path = cases + "/1/runs"

    def record(sprint, second_step):
        response = post(path, sprint_id=sprint, submission_id=str(uuid4()),
                        result_1="passed", result_2=second_step)
        assert response.status_code == 303

    def check(sprint, state, outcome, run_ids):
        query = "" if sprint is None else "?sprint_id=" + sprint
        if sprint:
            plan = client.get(project + "/sprints/" + sprint).get_data(as_text=True)
            assert re.search(rf'<strong data-requirement-status="1"[^>]*>{state}</strong>', plan)
        listing = client.get(requirements + query).get_data(as_text=True)
        scenarios = client.get(cases + query).get_data(as_text=True)
        history = client.get(path + query).get_data(as_text=True)
        for page in (listing, scenarios):
            assert re.search(rf'<span class="pill"[^>]*>{state}</span>', page)
        for page in (scenarios, history):
            assert f"Son sonuç · <strong>{outcome}</strong>" in page
        assert history.count('<article class="case-card"') == len(run_ids)
        for run_id in run_ids:
            assert f'id="run-{run_id}"' in history

    record("1", "passed")
    check("2", "Test bekliyor", "Çalıştırılmadı", [])
    check("", "Test bekliyor", "Çalıştırılmadı", [])
    record("2", "failed")
    record("", "not_run")
    check("1", "Doğrulandı", "Geçti", [1])
    check("2", "Başarısız", "Kaldı", [2])
    check("", "Test bekliyor", "Çalıştırılmadı", [3])
    check(None, "Test bekliyor", "Çalıştırılmadı", [1, 2, 3])
    record("2", "passed")
    check("2", "Doğrulandı", "Geçti", [2, 4])
    check(None, "Doğrulandı", "Geçti", [1, 2, 3, 4])
    check("", "Test bekliyor", "Çalıştırılmadı", [3])


def test_passes_in_different_sprints_do_not_verify_either_sprint(run_setup):
    client, post, project, requirements, cases = run_setup
    post(cases + "/new", name="Ek kontrol", action="Kontrol", expected_result="Tamam")
    post(cases + "/1/runs", sprint_id="1", submission_id=str(uuid4()), result_1="passed", result_2="passed")
    post(cases + "/2/runs", sprint_id="2", submission_id=str(uuid4()), result_3="passed")
    assert "Doğrulandı" in client.get(requirements).get_data(as_text=True)
    for sprint in ("1", "2"):
        assert "Test bekliyor" in client.get(project + "/sprints/" + sprint).get_data(as_text=True)
        page = client.get(cases + "?sprint_id=" + sprint).get_data(as_text=True)
        assert "Test bekliyor" in page and "Doğrulandı" not in page
        assert page.count("Son sonuç · <strong>Geçti</strong>") == 1
        assert page.count("Son sonuç · <strong>Çalıştırılmadı</strong>") == 1
    post(cases + "/2/runs", sprint_id="1", submission_id=str(uuid4()), result_3="passed")
    assert "Doğrulandı" in client.get(project + "/sprints/1").get_data(as_text=True)
    assert "Test bekliyor" in client.get(project + "/sprints/2").get_data(as_text=True)


def test_requirement_scope_preserves_navigation_search_and_membership(run_setup):
    client, post, project, requirements, cases = run_setup
    post(requirements + "/new", name="Ek kayıt", acceptance_criteria="Görünür")
    query = "?sprint_id=2"
    assert "Ek kayıt" in client.get(requirements).get_data(as_text=True)
    listing = client.get(requirements + query).get_data(as_text=True)
    assert "Ek kayıt" not in listing and f'href="{cases}{query}"' in listing
    assert f'href="{requirements}{query}#req-1"' in client.get(cases + query).get_data(as_text=True)
    search = client.get(requirements + query + "&q=Ekle").get_data(as_text=True)
    assert 'name="sprint_id" value="2"' in search
    assert f'href="{requirements}{query}">Temizle' in search
    edit = requirements + "/1/edit" + query
    assert post(edit, name="Ekle", acceptance_criteria="Görünür").location == requirements + query + "#req-1"
    other = post("/projects/new", name="Başka proje").location
    post(other + "/sprints/new", name="Diğer", state="active")
    assert client.get(requirements + "?sprint_id=3").status_code == 409
    assert client.get(requirements + "?sprint_id=1&sprint_id=2").status_code == 400


def test_board_selects_active_sprint_and_rejects_foreign_scope(run_setup):
    client, post, project, _, _ = run_setup
    board = project + "/sprints/board"
    post(project + "/sprints/new", name="Gelecek", state="planned")
    assert client.get(board).location == board + "?sprint_id=2"
    page = client.get(board + "?sprint_id=1").get_data(as_text=True)
    assert 'value="1" selected' in page and 'data-sprint="1"' in page
    assert 'value="3"' in page
    other = post("/projects/new", name="Diğer proje").location
    post(other + "/sprints/new", name="Diğer sprint", state="active")
    assert client.get(board + "?sprint_id=4").status_code == 409
    assert client.get(board + "?sprint_id=1&sprint_id=2").status_code == 400
    assert client.get(board + "?sprint_id=").status_code == 400
    assert client.get(project + "/sprints/board?sprint_id=9999").status_code == 409


def test_board_handles_missing_sprints_and_empty_plan(app):
    client = admin_client(app)
    csrf = token(client)
    project = client.post("/projects/new", data={"form_token": csrf, "name": "Boş proje"}).location
    board = project + "/sprints/board"
    page = client.get(board).get_data(as_text=True)
    assert "Henüz sprint yok" in page and project + "/sprints/new" in page
    client.post(project + "/sprints/new", data={"form_token": csrf, "name": "Plan", "state": "planned"})
    assert client.get(board).location == board + "?sprint_id=1"
    page = client.get(board, follow_redirects=True).get_data(as_text=True)
    assert "Bu sprinte henüz gereksinim eklenmedi." in page
    assert 'max="100" value="0"' in page and "0 / 0 gereksinim" in page


def test_board_groups_requirements_and_uses_latest_scoped_cases(run_setup):
    client, post, project, requirements, cases = run_setup
    for name in ("Başarısız kayıt", "Testi olmayan", "Eksik adım", "Sprint dışında kalan"):
        post(requirements + "/new", name=name, acceptance_criteria="Kaydedilir.")
    post(project + "/sprints/1", version="1", name="Sprint 1", state="active",
         requirement_id=["1", "2", "3", "4"])
    for req_id in (2, 4):
        post(requirements + f"/{req_id}/tests/new", name="Deneme", action="Kaydet", expected_result="Tamam")
    post(cases + "/new", name="Ek kontrol", action="Aç", expected_result="Görünür")

    def record(req, case, sprint, **outcomes):
        saved = post(requirements + f"/{req}/tests/{case}/runs", sprint_id=sprint,
                     submission_id=str(uuid4()), **outcomes)
        assert saved.status_code == 303

    record(1, 1, "1", result_1="passed", result_2="failed")
    record(1, 1, "1", result_1="passed", result_2="passed")
    record(1, 4, "1", result_5="passed")
    record(2, 2, "1", result_3="failed")
    record(4, 3, "1", result_4="not_run")
    record(1, 1, "2", result_1="failed", result_2="passed")
    record(1, 1, "", result_1="not_run", result_2="passed")

    url = project + "/sprints/board?sprint_id="
    page = client.get(url + "1").get_data(as_text=True)
    assert 'max="100" value="25"' in page and "1 / 4 gereksinim" in page
    assert "Sprint dışında kalan" not in page
    pending, failed, verified = page.split('<section class="board-column ')[1:]
    assert 'id="req-3"' in pending and 'id="req-4"' in pending
    assert "Henüz test senaryosu yok" in pending and "Çalıştırılmadı" in pending
    assert 'id="req-2"' in failed and "Kaldı" in failed
    assert 'id="req-1"' in verified and verified.count(">Geçti</strong>") == 2
    assert "Kaldı" not in verified and "Çalıştırılmadı" not in verified
    other = client.get(url + "2").get_data(as_text=True)
    assert "0 / 1 gereksinim" in other and "Kaldı" in other
    assert 'id="req-2"' not in other
    record(1, 4, "1", result_5="failed")
    assert "0 / 4 gereksinim" in client.get(url + "1").get_data(as_text=True)


def test_board_shortcuts_preserve_sprint_and_read_only_history(run_setup):
    client, post, project, requirements, cases = run_setup
    query = "?sprint_id=2"
    board = project + "/sprints/board" + query
    path = cases + "/1/runs"
    post(path, submission_id=str(uuid4()), sprint_id="2", result_1="passed", result_2="passed")
    for page in (project, project + "/sprints/2", requirements + query, cases + query, path + query):
        assert f'href="{board}"' in client.get(page).get_data(as_text=True)
    post(project + "/archive")
    page = client.get(board).get_data(as_text=True)
    assert "Arşivde" in page and 'max="100" value="100"' in page
    for link in (requirements + query + "#req-1", cases + query, path + query):
        assert f'href="{link}"' in page
        assert client.get(link).status_code == 200
    assert "Test sonucunu kaydet" not in client.get(path + query).get_data(as_text=True)


def test_completed_sprint_keeps_original_cases_results_and_criteria(run_setup):
    client, post, project, requirements, cases = run_setup
    plan = project + "/sprints/1"
    board = project + "/sprints/board?sprint_id=1"
    query = "?sprint_id=1"
    path = cases + "/1/runs"
    for outcome in ("failed", "passed"):
        assert post(path, sprint_id="1", submission_id=str(uuid4()), result_1="passed",
                    result_2=outcome).status_code == 303
    assert post(plan, version="1", name="Sprint 1", state="completed", requirement_id="1").status_code == 303
    assert post(requirements + "/1/edit?sprint_id=2", name="Farklı ad",
                acceptance_criteria="Yeni kriter").status_code == 303
    assert post(cases + "/1/copy?sprint_id=2", name="Yeni senaryo", action="Ek işlem",
                expected_result="Başarı").status_code == 303
    for scope in ("2", ""):
        assert post(path, **current_run_form(client, path, scope, "failed", "passed")).status_code == 303

    assert "Başarısız" in client.get(project + "/sprints/2").get_data(as_text=True)
    assert "Yeni senaryo" in client.get(cases + "?sprint_id=2").get_data(as_text=True)
    for url in (plan, board, requirements + query, cases + query):
        page = client.get(url).get_data(as_text=True)
        assert "Doğrulandı" in page and "Ekle" in page
        assert "Farklı ad" not in page and "Yeni senaryo" not in page
    assert "1 / 1 gereksinim" in client.get(board).get_data(as_text=True)
    assert 'value="100"' in client.get(board).get_data(as_text=True)
    assert "Listede görünür." in client.get(requirements + query + "&q=Ekle").get_data(as_text=True)
    assert "Listede görünür." in client.get(cases + query).get_data(as_text=True)
    history = client.get(path + query).get_data(as_text=True)
    assert history.count('<article class="case-card"') == 2
    assert 'id="run-1"' in history and 'id="run-2"' in history
    assert "Son sonuç · <strong>Geçti</strong>" in history
    assert client.get(cases + "/2/runs" + query).status_code == 409


def test_completed_sprint_rejects_stale_forms_and_direct_writes(run_setup):
    client, post, project, requirements, cases = run_setup
    plan = project + "/sprints/1"
    query = "?sprint_id=1"
    path = cases + "/1/runs"
    assert "Test sonucunu kaydet" in client.get(path + query).get_data(as_text=True)
    assert post(plan, version="1", name="Sprint 1", state="completed", requirement_id="1").status_code == 303
    assert "Değişiklikleri kaydet" not in client.get(plan).get_data(as_text=True)
    assert "Test senaryosu ekle" not in client.get(cases + query).get_data(as_text=True)
    assert "Test sonucunu kaydet" not in client.get(path + query).get_data(as_text=True)
    assert '<option value="1"' not in client.get(path).get_data(as_text=True)
    assert '<option value="2" selected' in client.get(path).get_data(as_text=True)
    for state in ("active", "completed"):
        assert post(plan, version="2", name="Farklı", state=state).status_code == 409
    for url in (path, path + query, path + "?sprint_id=2"):
        assert post(url, sprint_id="1", submission_id=str(uuid4()),
                    result_1="passed", result_2="passed").status_code == 409
    for action in ("/new", "/1/copy"):
        assert post(cases + action + query, name="Yeni", action="Yap", expected_result="Tamam").status_code == 409
    assert post(requirements + "/1/edit" + query, name="Başka", acceptance_criteria="Yeni").status_code == 409
    assert "Henüz sonuç kaydedilmedi." in client.get(path).get_data(as_text=True)
    assert "Test bekliyor" in client.get(plan).get_data(as_text=True)


def test_completed_sprint_keeps_failed_unrun_and_empty_requirements(run_setup):
    client, post, project, requirements, cases = run_setup
    for name in ("Senaryosuz", "Çalıştırılmamış"):
        post(requirements + "/new", name=name, acceptance_criteria="Görünür")
    post(requirements + "/3/tests/new", name="Kontrol", action="Aç", expected_result="Tamam")
    post(cases + "/1/runs", sprint_id="1", submission_id=str(uuid4()), result_1="failed", result_2="passed")
    plan = project + "/sprints/1"
    assert post(plan, version="1", name="Bitti", state="completed", requirement_id=["1", "2", "3"]).status_code == 303
    post(requirements + "/2/tests/new", name="Sonradan eklenen", action="Yap", expected_result="Tamam")
    post(cases + "/1/runs", sprint_id="2", submission_id=str(uuid4()), result_1="passed", result_2="passed")
    page = client.get(plan).get_data(as_text=True)
    assert page.count("Test bekliyor") == 2 and page.count("Başarısız") == 1
    board = client.get(project + "/sprints/board?sprint_id=1").get_data(as_text=True)
    assert "0 / 3 gereksinim" in board and "Sonradan eklenen" not in board
    assert "Henüz test senaryosu yok" in board and "Çalıştırılmadı" in board and "Kaldı" in board


def test_init_db_backfills_legacy_sprint_only_once(app, run_setup):
    client, post, project, _, cases = run_setup
    post(cases + "/1/runs", sprint_id="1", submission_id=str(uuid4()), result_1="passed", result_2="passed")
    # Simulate a sprint completed before snapshot support in the isolated test schema.
    with psycopg.connect(app.config["DATABASE_URL"]) as conn:
        conn.execute("UPDATE sprints SET state = 'completed' WHERE id = 1")
    runner = app.test_cli_runner()
    assert runner.invoke(args=["init-db"]).exit_code == 0
    post(cases + "/new", name="Sonraki", action="Aç", expected_result="Tamam")
    assert runner.invoke(args=["init-db"]).exit_code == 0
    assert "Doğrulandı" in client.get(project + "/sprints/1").get_data(as_text=True)
    assert "Sonraki" not in client.get(cases + "?sprint_id=1").get_data(as_text=True)
    assert "Sonraki" in client.get(cases).get_data(as_text=True)


def test_live_status_board_and_history_agree_after_closure(run_setup):
    client, post, project, requirements, cases = run_setup
    plan = project + "/sprints/1"
    path = cases + "/1/runs"
    for sprint, outcome in (("1", "passed"), ("2", "failed"), ("", "not_run")):
        assert post(path, sprint_id=sprint, submission_id=str(uuid4()),
                    result_1="passed", result_2=outcome).status_code == 303
    assert post(plan, version="1", name="Sprint 1", state="completed", requirement_id="1").status_code == 303
    assert post(cases + "/new?sprint_id=2", name="Yeni kontrol", action="Aç",
                expected_result="Hazır").status_code == 303
    assert client.get(requirements + "?sprint_id=2&format=statuses").json == {"statuses": {"1": "Başarısız"}}
    assert post(requirements + "/1/edit?sprint_id=2", name="Yeni ad", acceptance_criteria="Yeni").status_code == 303

    for url, state in ((plan + "?format=statuses", "Doğrulandı"),
                       (requirements + "?sprint_id=1&q=Ekle&format=statuses", "Doğrulandı"),
                       (requirements + "?sprint_id=2&format=statuses", "Test bekliyor"),
                       (requirements + "?sprint_id=&format=statuses", "Test bekliyor"),
                       (requirements + "?format=statuses", "Test bekliyor")):
        assert client.get(url).json == {"statuses": {"1": state}}
    assert client.get(requirements + "?sprint_id=2&q=Ekle&format=statuses").json == {"statuses": {}}
    board = client.get(project + "/sprints/board?sprint_id=1").get_data(as_text=True)
    assert "1 / 1 gereksinim" in board and "Yeni kontrol" not in board
    assert "board.js" in board and "live_status.js" not in board
    assert "live_status.js" in client.get(plan).get_data(as_text=True)
    history = client.get(path + "?sprint_id=1").get_data(as_text=True)
    assert 'id="run-1"' in history and 'id="run-2"' not in history


def test_changed_submission_preserves_target_and_respects_later_closure(run_setup):
    client, post, project, _, cases = run_setup
    path = cases + "/1/runs?sprint_id=1"
    data = dict(submission_id=str(uuid4()), sprint_id="1", result_1="passed", result_2="passed")
    assert post(path, **data).status_code == 303
    data.update(sprint_id="2", result_2="failed")
    conflict = post(path, **data)
    assert conflict.status_code == 409
    html = conflict.get_data(as_text=True)
    assert "Yeni sonuç olarak kaydet" in html and 'value="2" selected' in html
    assert 'id="run-1"' not in html
    data["submission_id"] = re.search(r'name="submission_id" value="([^"]+)"', html).group(1)
    saved = post(path, **data)
    assert saved.status_code == 303 and saved.location.startswith(cases + "/1/runs?sprint_id=2#run-")
    assert post(path, **data).location == saved.location

    conflict = post(path, **{**data, "result_2": "passed"})
    assert conflict.status_code == 409
    data["submission_id"] = re.search(r'name="submission_id" value="([^"]+)"',
                                      conflict.get_data(as_text=True)).group(1)
    plan = project + "/sprints/2"
    assert post(plan, version="1", name="Sprint 2", state="completed", requirement_id="1").status_code == 303
    assert post(path, **{**data, "result_2": "passed"}).status_code == 409
    assert client.get(plan + "?format=statuses").json == {"statuses": {"1": "Başarısız"}}
    assert client.get(cases + "/1/runs").get_data(as_text=True).count('<article class="case-card"') == 2


def test_startup_from_previous_schema_restores_readiness_and_preserves_runs(app, run_setup):
    client, post, project, _, cases = run_setup
    path = cases + "/1/runs"
    assert post(path, submission_id=str(uuid4()), sprint_id="1",
                result_1="passed", result_2="passed").status_code == 303
    # Emulate the previous nine-table installation in this test's temporary schema.
    with psycopg.connect(app.config["DATABASE_URL"]) as conn:
        conn.execute("ALTER TABLE sprint_snapshots RENAME TO unused_snapshots")
        conn.execute("UPDATE sprints SET state = 'completed' WHERE id = 1")
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 503
    for _ in range(2):
        assert app.test_cli_runner().invoke(args=["init-db"]).exit_code == 0
        assert client.get("/readyz").status_code == 200
        assert client.get(project + "/sprints/1?format=statuses").json == {"statuses": {"1": "Doğrulandı"}}
    with psycopg.connect(app.config["DATABASE_URL"]) as conn:
        assert conn.execute("SELECT count(*) FROM sprint_snapshots").fetchone() == (1,)
        assert conn.execute("SELECT count(*) FROM test_runs").fetchone() == (1,)
        assert conn.execute("SELECT count(*) FROM step_results").fetchone() == (2,)


def test_dashboard_empty_project_and_scope_isolation(run_setup):
    client, post, project, _, _ = run_setup
    other = post("/projects/new", name="Boş proje").location
    url = other + "/dashboard"
    response = client.get(url)
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "0 / 0 gereksinim" in page and "Henüz sprint yok" in page
    assert "Bu kapsamda henüz test çalıştırması kaydedilmedi." in page
    assert "Sprint 1" not in page and "Sprint 2" not in page
    assert client.get(url + "?sprint_id=1").status_code == 409
    assert client.get(project + "/dashboard?sprint_id=1&sprint_id=2").status_code == 400
    assert client.get("/projects/999/dashboard").status_code == 404
    post(other + "/sprints/new", name="Yeni plan", state="planned")
    assert 'value="0"' in client.get(url + "?sprint_id=3").get_data(as_text=True)


def test_dashboard_counts_each_requirement_once_and_keeps_sprint_scope(run_setup):
    client, post, project, requirements, cases = run_setup
    dashboard = project + "/dashboard"
    path = cases + "/1/runs"
    post(requirements + "/new", name="Senaryosuz kayıt", acceptance_criteria="Kabul")
    for sprint, outcome in (("1", "failed"), ("1", "passed"), ("2", "failed"), ("", "not_run")):
        assert post(path, sprint_id=sprint, submission_id=str(uuid4()),
                    result_1="passed", result_2=outcome).status_code == 303
    assert f'href="{dashboard}"' in client.get(project).get_data(as_text=True)
    assert f'href="{dashboard}?sprint_id=1"' in client.get(project + "/sprints/board?sprint_id=1").get_data(as_text=True)
    general = client.get(dashboard).get_data(as_text=True)
    assert "0 / 2 gereksinim" in general and "Senaryosuz kayıt" in general
    assert "4 çalıştırma" in general and "1 gereksinimde senaryo var" in general
    one = client.get(dashboard + "?sprint_id=1").get_data(as_text=True)
    assert "1 / 1 gereksinim" in one and "2 çalıştırma" in one
    assert "1 geçti · 0 kaldı" in one and "Senaryosuz kayıt" not in one
    assert 'value="100"' in one and 'value="0"' in one
    two = client.get(dashboard + "?sprint_id=2").get_data(as_text=True)
    assert "0 geçti · 1 kaldı" in two and f'href="{cases}?sprint_id=2"' in two
    outside = client.get(dashboard + "?sprint_id=").get_data(as_text=True)
    assert "1 çalıştırma" in outside and "1 senaryo bekliyor" in outside
    assert "0 / 2 gereksinim" in outside


def test_dashboard_uses_frozen_cases_and_names_after_sprint_closes(run_setup):
    client, post, project, requirements, cases = run_setup
    post(cases + "/1/runs", sprint_id="1", submission_id=str(uuid4()), result_1="passed", result_2="failed")
    post(project + "/sprints/1", version="1", name="Kapanış", state="completed", requirement_id="1")
    post(requirements + "/1/edit?sprint_id=2", name="Yeni ad", acceptance_criteria="Yeni")
    post(cases + "/new?sprint_id=2", name="Başka senaryo", action="Aç", expected_result="Açık")
    path = cases + "/1/runs"
    assert post(path, **current_run_form(client, path, "2", "passed", "passed")).status_code == 303
    post(project + "/archive")
    page = client.get(project + "/dashboard?sprint_id=1").get_data(as_text=True)
    assert "Arşivdeki proje" in page and "Sprint kapanışında" in page
    assert "Ekle" in page and "Yeni ad" not in page
    assert "0 geçti · 1 kaldı" in page and "0 senaryo bekliyor" in page
    active = client.get(project + "/dashboard?sprint_id=2").get_data(as_text=True)
    assert "1 geçti · 0 kaldı" in active and "1 senaryo bekliyor" in active


def test_dashboard_activity_uses_istanbul_days_and_zero_fills_gaps(app, run_setup):
    client, post, project, _, cases = run_setup
    for _ in range(3):
        post(cases + "/1/runs", sprint_id="1", submission_id=str(uuid4()), result_1="passed", result_2="passed")
    with psycopg.connect(app.config["DATABASE_URL"]) as conn:
        conn.execute("""UPDATE test_runs SET recorded_at = CASE id
            WHEN 1 THEN TIMESTAMPTZ '2026-12-01 20:59:00+00'
            WHEN 2 THEN TIMESTAMPTZ '2026-12-01 21:00:00+00'
            ELSE TIMESTAMPTZ '2026-12-08 10:00:00+00' END""")
    page = client.get(project + "/dashboard?sprint_id=1").get_data(as_text=True)
    assert "02.12.2026 – 08.12.2026" in page and "2 çalıştırma" in page
    assert "02.12.2026 · 1 çalıştırma" in page and "03.12.2026 · 0 çalıştırma" in page
    assert page.count('role="listitem"') == 7


def test_edit_case_keeps_id_history_and_restarts_current_results(run_setup):
    client, post, project, requirements, cases = run_setup
    path = cases + "/1/runs"
    edit = cases + "/1/edit?sprint_id=2"
    assert post(path, sprint_id="2", submission_id=str(uuid4()), result_1="passed", result_2="passed").status_code == 303
    assert f'href="{edit}"' in client.get(cases + "?sprint_id=2").get_data(as_text=True)
    form = client.get(edit).get_data(as_text=True)
    assert 'value="Oluştur"' in form and "Liste</textarea>" in form
    assert 'name="version" value="1"' in form and "/1/archive?sprint_id=2" in form
    original = dict(version="1", name="Oluştur", action=["Aç", "Kaydet"], expected_result=["Form", "Liste"])
    assert post(edit, **{**original, "expected_result": ["Form"]}).status_code == 422
    assert post(edit, **original).status_code == 303
    assert "Doğrulandı" in client.get(requirements).get_data(as_text=True)
    saved = post(edit, version="1", name="Güncel kayıt", action="Onayla", expected_result="Bitti")
    assert saved.location == cases + "?sprint_id=2#case-1"
    html = client.get(saved.location).get_data(as_text=True)
    assert "TC-1 · Sürüm 2" in html and "Onayla" in html and "Kaydet</p>" not in html
    assert "Test bekliyor" in html and "Test bekliyor" in client.get(requirements).get_data(as_text=True)
    assert client.get(project + "/sprints/2?format=statuses").json == {"statuses": {"1": "Test bekliyor"}}
    draft = client.get(cases + "/1/copy").get_data(as_text=True)
    assert "Onayla</textarea>" in draft and "Kaydet</textarea>" not in draft
    history = client.get(path + "?sprint_id=2").get_data(as_text=True)
    assert "Son sonuç · <strong>Çalıştırılmadı</strong>" in history
    assert "Oluştur · Sürüm 1" in history and "Beklenen sonuç · Liste" in history
    assert 'name="result_3"' in history and 'name="result_1"' not in history
    data = dict(case_version="2", sprint_id="2", submission_id=str(uuid4()), result_3="failed")
    saved = post(path, **data)
    assert saved.status_code == 303 and post(path, **data).location == saved.location
    html = client.get(saved.location).get_data(as_text=True)
    assert "Son sonuç · <strong>Kaldı</strong>" in html
    assert re.findall(r'id="run-(\d+)"', html) == ["2", "1"]
    assert "Başarısız" in client.get(requirements).get_data(as_text=True)


def test_case_rename_preserves_out_of_sprint_history(run_setup):
    client, post, _, _, cases = run_setup
    path = cases + "/1/runs?sprint_id="
    assert post(path, sprint_id="", submission_id=str(uuid4()), result_1="passed", result_2="passed").status_code == 303
    saved = post(cases + "/1/edit?sprint_id=", version="1", name="Yeni ad",
                 action=["Aç", "Kaydet"], expected_result=["Form", "Liste"])
    assert saved.location == cases + "?sprint_id=#case-1"
    history = client.get(path).get_data(as_text=True)
    assert "Yeni ad · Sürüm 2" in history and "Son sonuç · <strong>Çalıştırılmadı</strong>" in history
    assert "Oluştur · Sürüm 1" in history and "Kaydet · <strong>Geçti</strong>" in history
    assert 'id="run-1"' not in client.get(cases + "/1/runs?sprint_id=2").get_data(as_text=True)


def test_case_archive_excludes_current_results_but_retains_history(run_setup):
    client, post, project, requirements, cases = run_setup
    path = cases + "/1/runs"
    post(path, sprint_id="1", submission_id=str(uuid4()), result_1="passed", result_2="failed")
    post(cases + "/new", name="İkinci kontrol", action="Gör", expected_result="Tamam")
    post(cases + "/2/runs", sprint_id="1", submission_id=str(uuid4()), result_3="passed")
    assert "Başarısız" in client.get(requirements).get_data(as_text=True)
    saved = post(cases + "/1/archive?sprint_id=1", version="1")
    assert saved.location == cases + "?sprint_id=1#archived-cases"
    html = client.get(saved.location).get_data(as_text=True)
    assert "Arşivlenen senaryolar (1)" in html and "/1/edit" not in html and "/1/copy" not in html
    assert "Doğrulandı" in client.get(requirements).get_data(as_text=True)
    board = client.get(project + "/sprints/board?sprint_id=1").get_data(as_text=True)
    assert "1 / 1 gereksinim" in board and "Oluştur" not in board
    report = client.get(project + "/dashboard?sprint_id=1").get_data(as_text=True)
    assert "1 geçti · 0 kaldı" in report and "2 çalıştırma" in report
    history = client.get(path + "?sprint_id=1").get_data(as_text=True)
    assert "Test sonucunu kaydet" not in history and "Kaydet · <strong>Kaldı</strong>" in history
    assert post(path, sprint_id="1", submission_id=str(uuid4()), result_1="passed", result_2="passed").status_code == 409
    assert post(cases + "/1/archive", version="1").status_code == 409
    for action in ("edit", "copy"):
        assert client.get(cases + "/1/" + action).status_code == 409
        assert post(cases + "/1/" + action, version="1").status_code == 409
    assert post(cases + "/2/archive", version="1").status_code == 303
    assert "Test bekliyor" in client.get(requirements).get_data(as_text=True)


def test_closed_sprints_show_exact_revision_even_after_archive(run_setup):
    client, post, project, _, cases = run_setup
    path = cases + "/1/runs"
    post(path, sprint_id="1", submission_id=str(uuid4()), result_1="passed", result_2="passed")
    post(project + "/sprints/1", version="1", name="İlk", state="completed", requirement_id="1")
    assert post(cases + "/1/edit", version="1", name="Yeni sürüm", action="İncele", expected_result="Güncel").status_code == 303
    post(path, case_version="2", sprint_id="2", submission_id=str(uuid4()), result_3="failed")
    post(project + "/sprints/2", version="1", name="Son", state="completed", requirement_id="1")
    assert post(cases + "/1/archive", version="2").status_code == 303
    for number, name, step, outcome, hidden in [
        (1, "Oluştur", "Kaydet", "Geçti", "İncele"), (2, "Yeni sürüm", "İncele", "Kaldı", "Kaydet")
    ]:
        query = f"?sprint_id={number}"
        page = client.get(cases + query).get_data(as_text=True)
        assert name in page and step in page and hidden not in page
        assert "Düzenle" not in page and "Arşivlenen senaryolar" not in page
        history = client.get(path + query).get_data(as_text=True)
        assert f"{name} · Sürüm {number}" in history and f"Son sonuç · <strong>{outcome}</strong>" in history
        assert hidden not in history and "Test sonucunu kaydet" not in history
        assert name in client.get(project + "/sprints/board" + query).get_data(as_text=True)


def test_case_mutations_reject_stale_wrong_scope_and_closed_parents(run_setup):
    client, post, project, requirements, cases = run_setup
    edit = cases + "/1/edit"
    archive = cases + "/1/archive"
    data = dict(version="1", name="Yeni", action="Kontrol", expected_result="Tamam")
    assert client.post(edit, data=data).status_code == 400
    assert client.post(archive, data={"version": "1"}).status_code == 400
    assert client.get(archive).status_code == 405
    post(requirements + "/new", name="Başka", acceptance_criteria="Görünür")
    for action in ("edit", "archive"):
        assert post(requirements + "/2/tests/1/" + action, **data).status_code == 404
    post(project + "/sprints/1", version="1", name="Son", state="completed", requirement_id="1")
    assert post(edit + "?sprint_id=1", **data).status_code == 409
    assert post(archive + "?sprint_id=1", version="1").status_code == 409
    assert post(edit, **data).status_code == 303
    assert post(edit, **data).status_code == 409
    assert post(archive, version="1").status_code == 409
    assert post(cases + "/1/runs", case_version="1", sprint_id="2", submission_id=str(uuid4()),
                result_1="passed", result_2="passed").status_code == 409
    post(project + "/epics/1/archive")
    assert post(edit, **{**data, "version": "2"}).status_code == 409
    assert post(archive, version="2").status_code == 409
    assert "Yeni" in client.get(cases).get_data(as_text=True)


def test_case_version_migration_preserves_legacy_runs_and_snapshots(app, run_setup):
    client, post, project, _, cases = run_setup
    path = cases + "/1/runs"
    post(path, sprint_id="1", submission_id=str(uuid4()), result_1="passed", result_2="passed")
    post(project + "/sprints/1", version="1", name="İlk", state="completed", requirement_id="1")
    # Recreate the pre-versioning constraints in this test's private schema only.
    with psycopg.connect(app.config["DATABASE_URL"]) as conn:
        assert conn.execute("SELECT current_schema()").fetchone()[0].startswith("test_tracker_")
        conn.execute("UPDATE sprint_snapshots SET cases = cases #- '{0,version}'")
        conn.execute("ALTER TABLE test_runs DROP COLUMN case_name, DROP COLUMN case_version")
        conn.execute("ALTER TABLE test_steps DROP COLUMN case_version, ADD UNIQUE (case_id, position)")
        conn.execute("ALTER TABLE test_cases DROP COLUMN version, DROP COLUMN archived")
    assert client.get("/readyz").status_code == 503
    runner = app.test_cli_runner()
    assert runner.invoke(args=["init-db"]).exit_code == 0
    assert client.get("/readyz").status_code == 200
    assert post(cases + "/1/edit", version="1", name="Yeni ad", action="Yeni işlem",
                expected_result="Yeni beklenti").status_code == 303
    assert runner.invoke(args=["init-db"]).exit_code == 0
    old = client.get(cases + "?sprint_id=1").get_data(as_text=True)
    assert "TC-1 · Sürüm 1" in old and "Kaydet" in old and "Yeni işlem" not in old
    history = client.get(path).get_data(as_text=True)
    assert "Oluştur · Sürüm 1" in history and "Beklenen sonuç · Liste" in history
    assert 'id="run-1"' in history and "Yeni ad · Sürüm 2" in history


@pytest.mark.parametrize("name, criteria", [("Kaydı ekle", "Listede görünür."), ("Ekle", "Kalıcı olmalı.")])
def test_requirement_change_requires_fresh_results_in_each_scope(run_setup, name, criteria):
    client, post, project, requirements, cases = run_setup
    path = cases + "/1/runs"
    for scope in ("1", "2", ""):
        assert post(path, sprint_id=scope, submission_id=str(uuid4()),
                    result_1="passed", result_2="passed").status_code == 303
    stale = current_run_form(client, path, "1", "passed", "passed")
    assert "Doğrulandı" in client.get(requirements).get_data(as_text=True)
    edit = requirements + "/1/edit?sprint_id=1"
    assert "yeniden test" in client.get(edit).get_data(as_text=True)
    assert post(edit, name=name, acceptance_criteria=criteria).location == requirements + "?sprint_id=1#req-1"
    assert post(path, **stale).status_code == 409
    assert post(cases + "/1/archive", version="1").status_code == 409
    for query in ("", "&sprint_id=1", "&sprint_id=2", "&sprint_id="):
        assert client.get(requirements + "?format=statuses" + query).json == {"statuses": {"1": "Test bekliyor"}}
    history = client.get(path).get_data(as_text=True)
    assert "Oluştur · Sürüm 2" in history and history.count("Oluştur · Sürüm 1") == 3
    assert "Son sonuç · <strong>Çalıştırılmadı</strong>" in history
    board = client.get(project + "/sprints/board?sprint_id=1").get_data(as_text=True)
    assert "0 / 1 gereksinim" in board and "Çalıştırılmadı" in board
    dashboard = client.get(project + "/dashboard?sprint_id=1").get_data(as_text=True)
    assert "1 senaryo bekliyor" in dashboard and "1 çalıştırma" in dashboard
    fresh = current_run_form(client, path, "1", "passed", "passed")
    assert fresh["case_version"] == "2" and post(path, **fresh).status_code == 303
    assert client.get(project + "/sprints/1?format=statuses").json == {"statuses": {"1": "Doğrulandı"}}
    assert client.get(project + "/sprints/2?format=statuses").json == {"statuses": {"1": "Test bekliyor"}}
    assert "Test bekliyor" in client.get(cases + "?sprint_id=").get_data(as_text=True)


def test_unchanged_or_invalid_requirement_does_not_reset_results(run_setup):
    client, post, _, requirements, cases = run_setup
    edit = requirements + "/1/edit"
    path = cases + "/1/runs"
    assert post(edit, name="Ekle", acceptance_criteria="İlk\nİkinci").status_code == 303
    assert post(path, **current_run_form(client, path, "", "passed", "passed")).status_code == 303
    assert post(edit, name="Başka", acceptance_criteria=" ").status_code == 422
    assert post(edit, name=" Ekle ", acceptance_criteria="  İlk\r\nİkinci  ").status_code == 303
    page = client.get(cases).get_data(as_text=True)
    assert "TC-1 · Sürüm 2" in page and "Doğrulandı" in page


def test_requirement_revision_copies_only_current_steps_of_its_active_cases(run_setup):
    client, post, _, requirements, cases = run_setup
    assert post(cases + "/1/edit", version="1", name="Yeni", action="Tıkla", expected_result="Açıldı").status_code == 303
    for name in ("İkinci", "Eski"):
        assert post(cases + "/new", name=name, action="Kontrol", expected_result="Tamam").status_code == 303
    assert post(cases + "/3/archive", version="1").status_code == 303
    post(requirements + "/new", name="Bağımsız", acceptance_criteria="Korunur")
    other = requirements + "/2/tests"
    post(other + "/new", name="Başka", action="Seç", expected_result="Seçildi")
    for path in (cases + "/1/runs", cases + "/2/runs", other + "/4/runs"):
        assert post(path, **current_run_form(client, path, "", "passed")).status_code == 303
    assert post(requirements + "/1/edit", name="Yeni ad", acceptance_criteria="Yeni kriter").status_code == 303
    page = client.get(cases).get_data(as_text=True)
    assert "TC-1 · Sürüm 3" in page and "TC-2 · Sürüm 2" in page and "TC-3 · Sürüm 1" in page
    assert "Tıkla" in page and "Açıldı" in page and "Kaydet</p>" not in page
    assert page.count("Son sonuç · <strong>Çalıştırılmadı</strong>") == 2
    assert client.get(requirements + "?format=statuses").json == {"statuses": {"1": "Test bekliyor", "2": "Doğrulandı"}}
    for case, state in ((1, "Test bekliyor"), (2, "Doğrulandı")):
        path = cases + f"/{case}/runs"
        assert post(path, **current_run_form(client, path, "", "passed")).status_code == 303
        assert state in client.get(cases + "?sprint_id=").get_data(as_text=True)


def test_language_is_per_browser_and_keeps_login_destination(app):
    client = app.test_client()
    page = client.get("/login?next=%2Fprojects%2F1&lang=en", follow_redirects=True)
    assert page.request.args.to_dict(flat=False) == {"next": ["/projects/1"]}
    assert page.headers["Content-Language"] == "en"
    assert "Sign in" in page.get_data(as_text=True)
    assert client.get("/login?lang=xx").headers["Content-Language"] == "en"
    assert app.test_client().get("/login").headers["Content-Language"] == "tr"
    client.set_cookie("trackflow_lang", "unknown")
    assert "Giriş yap" in client.get("/login").get_data(as_text=True)


def test_language_keeps_sprint_filters_content_and_results(run_setup):
    client, post, project, requirements, cases = run_setup
    page = client.get(requirements + "?q=Ekle&sprint_id=1&lang=en", follow_redirects=True)
    assert page.request.args.to_dict(flat=False) == {"q": ["Ekle"], "sprint_id": ["1"]}
    html = page.get_data(as_text=True)
    assert 'lang="en"' in html and "Requirements" in html and "Listede görünür." in html
    board = project + "/sprints/board?sprint_id=1"
    for path, text in [(board, "Pending"), (cases, "Add test case"),
                       (project + "/dashboard?sprint_id=1", "Test coverage"),
                       (requirements + "/new", "New requirement"), (cases + "/new", "New test case")]:
        result = client.get(path)
        assert result.status_code == 200 and text in result.get_data(as_text=True)
    run = cases + "/1/runs"
    assert post(run, **current_run_form(client, run, "1", "passed", "failed")).status_code == 303
    html = client.get(board).get_data(as_text=True)
    assert "Failed" in html and "0%" in html and "Yönetim" in html
    assert "Kaydet" in client.get(run).get_data(as_text=True)
    assert "Başarısız" in client.get(board + "&lang=tr", follow_redirects=True).get_data(as_text=True)
    assert "Kaldı" in client.get(run).get_data(as_text=True)

    client.get(project + "?lang=en", follow_redirects=True)
    error = post("/projects/new", name="")
    assert "Enter a name between 1 and 120 characters." in error.get_data(as_text=True)
    created = post("/projects/new", name="Projeler")
    assert "<h1>Projeler</h1>" in client.get(created.location).get_data(as_text=True)
