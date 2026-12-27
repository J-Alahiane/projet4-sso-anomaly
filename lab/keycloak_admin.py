"""Create the company in Keycloak (realm, clients, roles, groups, users) and read its events."""
import time

import numpy as np
import requests

from config import APPS, KEYCLOAK, REALM, SEED, load_secrets, user_password
from synth import CLIENTS, STAFF, make_users

EVENT_TYPES = ["LOGIN", "LOGIN_ERROR", "LOGOUT"]


class Admin:
    """Small client of the Keycloak Admin REST API; it renews its short-lived token when needed."""

    def __init__(self):
        self.http, self.expires = requests.Session(), 0

    def call(self, method, path, **options):
        if time.time() > self.expires:
            answer = self.http.post(f"{KEYCLOAK}/realms/master/protocol/openid-connect/token", timeout=30, data={
                "grant_type": "password", "client_id": "admin-cli", "username": "admin",
                "password": load_secrets()["admin"]})
            answer.raise_for_status()
            token = answer.json()
            self.http.headers["Authorization"] = "Bearer " + token["access_token"]
            self.expires = time.time() + token["expires_in"] - 15
        answer = self.http.request(method, f"{KEYCLOAK}/admin/realms{path}", timeout=60, **options)
        answer.raise_for_status()
        return answer.json() if answer.content else None

    def realm(self, method, path="", **options):
        return self.call(method, f"/{REALM}{path}", **options)


def group_paths(department, clients):
    return [f"/departments/{department}"] + [f"/clients/{c}" for c in clients]


def realm_definition():
    secrets = load_secrets()

    def claim(name, mapper, **config):
        return {"name": name, "protocol": "openid-connect", "protocolMapper": mapper,
                "config": {"claim.name": name, "id.token.claim": "true", "access.token.claim": "false",
                           "userinfo.token.claim": "false", "jsonType.label": "String", **config}}

    mappers = [claim("roles", "oidc-usermodel-realm-role-mapper", multivalued="true"),
               claim("groups", "oidc-group-membership-mapper", **{"full.path": "true"})]
    return {
        "realm": REALM, "enabled": True, "displayName": "Atlas Advisory Group (lab)",
        # shortcut: weak hashing so 80 scripted users can log in quickly, never reuse outside this local lab
        "passwordPolicy": "hashAlgorithm(pbkdf2-sha256) and hashIterations(1000)",
        "eventsEnabled": True, "eventsExpiration": 30 * 86400, "enabledEventTypes": EVENT_TYPES,
        "roles": {"realm": [{"name": role} for roles in STAFF.values() for role in roles]},
        "groups": [{"name": "departments", "subGroups": [{"name": d} for d in STAFF]},
                   {"name": "clients", "subGroups": [{"name": c} for c in CLIENTS]}],
        "clients": [{"clientId": name, "secret": secrets[name], "publicClient": False, "standardFlowEnabled": True,
                     "directAccessGrantsEnabled": False, "redirectUris": [f"{url}/callback"],
                     "attributes": {"post.logout.redirect.uris": f"{url}/bye", "pkce.code.challenge.method": "S256"},
                     "protocolMappers": mappers} for name, url in APPS.items()],
        "users": [{"username": u["user"], "enabled": True, "firstName": u["user"], "lastName": u["role"],
                   "email": f"{u['user']}@atlas.example", "emailVerified": True,
                   "credentials": [{"type": "password", "value": user_password(u["user"])}],
                   "realmRoles": [u["role"]], "groups": group_paths(u["department"], u["clients"])}
                  for u in make_users(np.random.default_rng(SEED))],
    }


def reset_realm(admin):
    """Start from the initial company: rights changed by an earlier replay and old events disappear."""
    if any(r["realm"] == REALM for r in admin.call("GET", "")):
        admin.realm("DELETE")
    admin.call("POST", "", json=realm_definition())


def change_rights(admin, username, old_role, role, department, clients):
    """A new client or a promotion, done by the administrator while the lab runs."""
    user = admin.realm("GET", "/users", params={"username": username, "exact": "true"})[0]["id"]
    if role != old_role:
        admin.realm("DELETE", f"/users/{user}/role-mappings/realm", json=[admin.realm("GET", f"/roles/{old_role}")])
        admin.realm("POST", f"/users/{user}/role-mappings/realm", json=[admin.realm("GET", f"/roles/{role}")])
    present = {g["path"] for g in admin.realm("GET", f"/users/{user}/groups")}
    for path in set(group_paths(department, clients)) - present:
        group = admin.realm("GET", f"/group-by-path{path}")["id"]
        admin.realm("PUT", f"/users/{user}/groups/{group}")


def fetch_events(admin):
    events, page = [], 1000
    while True:
        batch = admin.realm("GET", "/events", params={"first": len(events), "max": page})
        events += batch
        if len(batch) < page:
            return events


if __name__ == "__main__":
    connection = Admin()
    reset_realm(connection)
    users = connection.realm("GET", "/users/count")
    assert users == 80, users
    print(f"OK: realm {REALM}, {users} users, clients {', '.join(APPS)}")
