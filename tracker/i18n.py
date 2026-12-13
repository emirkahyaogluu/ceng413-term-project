"""Request-local interface language. Stored project content is never translated."""

from urllib.parse import urlencode

from flask import g, has_request_context, redirect, request, url_for

from tracker.translations import ENGLISH

COOKIE = "trackflow_lang"
LANGUAGES = ("tr", "en")


SINGULAR = {
    "gereksinim": "requirement",
    "gereksinim doğrulandı": "requirement verified",
    "gereksinimde senaryo var": "requirement with test cases",
    "senaryo bekliyor": "test case pending",
    "çalıştırma": "run",
    "aktif epic": "active epic",
}


def tr(text, count=None):
    if has_request_context() and g.get("lang") == "en":
        if count == 1 and text in SINGULAR:
            return SINGULAR[text]
        if text == "Gereksinim" and count is not None and count != 1:
            return "Requirements"
        return ENGLISH.get(text, text)
    return text


def percent(value):
    return f"{value}%" if g.lang == "en" else f"%{value}"


def language_link(lang):
    args = request.args.to_dict(flat=False)
    args["lang"] = [lang]
    return "?" + urlencode(args, doseq=True)


def init_app(app):
    app.jinja_env.globals.update(tr=tr, percent=percent, language_link=language_link)

    @app.before_request
    def choose_language():
        g.lang = "en" if request.cookies.get(COOKIE) == "en" else "tr"
        choice = request.args.get("lang")
        if (request.method != "GET" or choice not in LANGUAGES
                or not {"auth", "projects"}.intersection(request.blueprints)):
            return None

        # Keep the current route, search and sprint scope without a return URL.
        path = url_for(request.endpoint, **request.view_args)
        args = request.args.to_dict(flat=False)
        args.pop("lang")
        response = redirect(path + ("?" + urlencode(args, doseq=True) if args else ""), code=303)
        response.set_cookie(COOKIE, choice, max_age=365 * 24 * 60 * 60, httponly=True,
                            secure=app.session_interface.get_cookie_secure(app), samesite="Lax")
        return response

    @app.after_request
    def language_header(response):
        if response.mimetype == "text/html" and "lang" in g:
            response.headers["Content-Language"] = g.lang
            response.vary.add("Cookie")
        return response
