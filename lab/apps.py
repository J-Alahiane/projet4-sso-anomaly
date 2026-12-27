"""The two lab applications. Both log in through Keycloak and write one line per requested page.

Run one with: python lab/apps.py app_hr
"""
import json
import sys
import threading
import time
from urllib.parse import urlencode, urlsplit

from authlib.integrations.flask_client import OAuth
from flask import Flask, jsonify, redirect, render_template_string, request, session, url_for

from config import APPS, DATA, KEYCLOAK, REALM, load_secrets
from synth import STAFF, all_resources, allowed_resources, pseudo

PAGE = """<!doctype html><html lang="en"><title>{{ title }}</title><style>
body{font:16px system-ui;margin:0;background:#f4f6f8;color:#17212b}header{background:{{ color }};color:#fff;padding:16px 32px}
main{max-width:860px;margin:24px auto;background:#fff;padding:24px 32px;border-radius:8px}a{color:#0b5cad}
header a{color:#fff;float:right}li{margin:6px 0}.no{color:#a4161a}</style>
<header>{% if user %}<a href="/logout">Log out</a>{% endif %}<strong>Atlas Advisory Group</strong> · {{ name }}</header>
<main><h1 {% if denied %}class="no"{% endif %}>{{ title }}</h1>
{% if user %}<p>Signed in as <strong>{{ user }}</strong>, {{ role }}, {{ department }}</p>{% endif %}
{% if links %}<p>Pages you may open:</p><ul>{% for link in links %}<li><a href="{{ link }}">{{ link }}</a></li>{% endfor %}</ul>
<p><a href="{{ other }}">Open {{ other_name }}</a> (no second password)</p>{% elif user %}<p><a href="/">Back to the list</a></p>{% endif %}
</main></html>"""


def rights(claims):
    """Role, department and assigned clients come only from the ID token signed by Keycloak."""
    role = next((r for r in claims["roles"] if any(r in roles for roles in STAFF.values())), None)
    groups = [g.split("/")[1:] for g in claims["groups"]]
    department = next((g[1] for g in groups if g[0] == "departments"), None)
    clients = sorted(g[1] for g in groups if g[0] == "clients")
    allowed = allowed_resources(department, role, clients) if role and department else []
    return role, department, allowed


def create_app(name):
    app = Flask(name)
    secrets = load_secrets()
    app.secret_key = secrets["cookies"] + name
    # cookies ignore the port, so the two applications need different cookie names
    app.config.update(SESSION_COOKIE_NAME=f"{name}_session", SESSION_COOKIE_SAMESITE="Lax")
    keycloak = OAuth(app).register(
        "keycloak", client_id=name, client_secret=secrets[name],
        server_metadata_url=f"{KEYCLOAK}/realms/{REALM}/.well-known/openid-configuration",
        client_kwargs={"scope": "openid profile", "code_challenge_method": "S256"})
    known = {path for application, path in all_resources() if application == name}
    other = next(a for a in APPS if a != name)
    log_path, lock = DATA / "logs" / f"{name}.jsonl", threading.Lock()
    log_path.parent.mkdir(parents=True, exist_ok=True)

    def show(title, status=200, **values):
        color = "#0b5cad" if name == "app_hr" else "#14745f"
        return render_template_string(PAGE, name=name, title=title, color=color, denied=status == 403, **values), status

    @app.get("/login")
    def login():
        target = request.args.get("next", "/")
        session["next"] = target if target in known else "/"  # never redirect to another site
        return keycloak.authorize_redirect(url_for("callback", _external=True))

    @app.get("/callback")
    def callback():
        target = session.get("next", "/")
        keycloak.fetch_jwk_set(force=True)  # Keycloak may have changed its signing keys since the last login
        token = keycloak.authorize_access_token()  # checks state, nonce and signature
        claims = token["userinfo"]
        session.clear()
        session.update(user=claims["preferred_username"], sid=claims["sid"], roles=claims.get("roles", []),
                       groups=claims.get("groups", []), id_token=token["id_token"])
        return redirect(target)

    @app.get("/logout")
    def logout():
        hint = session.get("id_token")
        session.clear()
        if not hint:
            return redirect("/bye")
        query = urlencode({"id_token_hint": hint, "post_logout_redirect_uri": f"{APPS[name]}/bye"})
        return redirect(f"{KEYCLOAK}/realms/{REALM}/protocol/openid-connect/logout?{query}")

    @app.get("/bye")
    def bye():
        return show("You are logged out")

    @app.get("/whoami")
    def whoami():  # used by the replay to know which Keycloak session it is driving
        return jsonify(user=session.get("user"), sid=session.get("sid"))

    @app.get("/")
    @app.get("/<path:page>")
    def page(page=""):
        asked, path = time.time(), "/" + page
        if path != "/" and path not in known:
            return show("Page not found", 404)
        if "sid" not in session:
            return redirect(url_for("login", next=path))
        role, department, allowed = rights(session)
        person = {"user": session["user"], "role": role, "department": department}
        if path == "/":
            return show("Welcome", links=[p for a, p in allowed if a == name], other=APPS[other], other_name=other, **person)
        status = 200 if (name, path) in allowed else 403
        line = json.dumps({"time": asked, "app": name, "user": pseudo(session["user"]),
                           "session_key": pseudo(session["sid"]), "resource": path, "action": "view", "status": status})
        with lock, log_path.open("a", encoding="utf-8") as log:
            log.write(line + "\n")
        return show(path if status == 200 else "Access refused (403)", status, **person)

    return app


if __name__ == "__main__":
    from waitress import serve
    chosen = sys.argv[1]
    print(f"{chosen} on {APPS[chosen]}", flush=True)
    serve(create_app(chosen), host="127.0.0.1", port=urlsplit(APPS[chosen]).port, threads=16)
