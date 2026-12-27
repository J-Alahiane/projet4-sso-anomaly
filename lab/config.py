"""Shared settings of the Phase 2 lab. Everything listens on 127.0.0.1 only."""
import hashlib
import hmac
import json
import pathlib
import secrets as random_secrets
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

DATA = ROOT / "data" / "lab"          # git-ignored, like all generated data
KEYCLOAK = "http://127.0.0.1:8080"
REALM = "atlas"
APPS = {"app_hr": "http://127.0.0.1:5001", "app_docs": "http://127.0.0.1:5002"}
SEED, RUNS = 2, 30                    # another seed than Phase 1, so the lab is not a copy of its data


def load_secrets():
    """Test credentials of the local lab, generated once on this computer and never committed."""
    path = DATA / "secrets.json"
    if not path.exists():
        DATA.mkdir(parents=True, exist_ok=True)
        names = ("admin", "app_hr", "app_docs", "cookies", "users")
        path.write_text(json.dumps({name: random_secrets.token_urlsafe(24) for name in names}), encoding="utf-8")
    return json.loads(path.read_text(encoding="utf-8"))


def user_password(username):
    return hmac.new(load_secrets()["users"].encode(), username.encode(), hashlib.sha256).hexdigest()[:20]
