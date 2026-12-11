#!/usr/bin/env python3
"""SSO checks against a real Keycloak (FT-AUTH-04, FT-ORG-05; docs/keycloak-integration.md §5).

Runs inside the `api-sso` container of tests/server/sso/compose.sso.yaml (started by run_sso.sh):
the API there runs with AUTH_PROVIDER=oidc against the test Keycloak `kc-sso`. Logins use the
same Authorization Code + PKCE (S256) flow as the web app's keycloak-js: open the Keycloak login
page for client seisra-web, submit the form, exchange the code for tokens.
Passwords come from the environment and are never printed. Exit code 0 = every check passed."""
import base64
import hashlib
import html
import os
import re
import secrets
import sys
import time
import uuid
from urllib.parse import parse_qs, urlencode, urlparse

import requests

API = "http://localhost:8003/api/v1"
KC = "http://kc-sso:8080"
ISSUER = f"{KC}/realms/seisra"
MAIL = "http://mail-sso:8025"
REDIRECT = "http://web-sso.test/"
TEST_PASSWORD = os.environ["SSO_TEST_PASSWORD"]
RESULTS = []


def check(name, condition, detail=""):
    RESULTS.append((name, bool(condition)))
    print(("PASS " if condition else "FAIL ") + name + (f"  ({detail})" if detail and not condition else ""), flush=True)
    return condition


def info(text):
    print("INFO " + text, flush=True)


def wait(url, what, seconds=300):
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            if requests.get(url, timeout=5).status_code == 200:
                return True
        except requests.RequestException:
            pass
        time.sleep(3)
    raise SystemExit(f"{what} not ready after {seconds} s: {url}")


def sso_login(username, password):
    """Browser-like Authorization Code + PKCE login. Returns (access_token or None, note)."""
    s = requests.Session()
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(16)
    page = s.get(f"{ISSUER}/protocol/openid-connect/auth?" + urlencode({
        "client_id": "seisra-web", "redirect_uri": REDIRECT, "response_type": "code", "scope": "openid",
        "state": state, "code_challenge": challenge, "code_challenge_method": "S256"}), timeout=15)
    form = re.search(r'<form[^>]*id="kc-form-login"[^>]*action="([^"]+)"', page.text)
    if page.status_code != 200 or not form:
        return None, f"no Keycloak login form (HTTP {page.status_code})"
    sent = s.post(html.unescape(form.group(1)), data={"username": username, "password": password},
                  allow_redirects=False, timeout=15)
    location = sent.headers.get("Location", "")
    if sent.status_code not in (302, 303) or not location.startswith(REDIRECT):
        return None, f"login refused (HTTP {sent.status_code})"
    query = parse_qs(urlparse(location).query)
    if query.get("state", [None])[0] != state or "code" not in query:
        return None, "no code in redirect"
    token = s.post(f"{ISSUER}/protocol/openid-connect/token", data={
        "grant_type": "authorization_code", "client_id": "seisra-web", "code": query["code"][0],
        "redirect_uri": REDIRECT, "code_verifier": verifier}, timeout=15)
    if token.status_code != 200:
        return None, f"token exchange HTTP {token.status_code}"
    return token.json()["access_token"], "ok"


def api(method, path, token=None, body=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    r = requests.request(method, API + path, json=body, headers=headers, timeout=60)
    try:
        return r.status_code, r.json()
    except ValueError:
        return r.status_code, {}


class Admin:
    """Keycloak Admin REST API as the bootstrap admin (test stack only)."""

    def __init__(self):
        token = requests.post(f"{KC}/realms/master/protocol/openid-connect/token", data={
            "grant_type": "password", "client_id": "admin-cli", "username": "admin",
            "password": os.environ["SSO_BOOTSTRAP_PASSWORD"]}, timeout=15)
        token.raise_for_status()
        self.token = token.json()["access_token"]
        self.h = {"Authorization": f"Bearer {self.token}"}
        self.base = f"{KC}/admin/realms/seisra"

    def call(self, method, path, **kw):
        r = requests.request(method, self.base + path, headers=self.h, timeout=15, **kw)
        r.raise_for_status()
        return r.json() if r.content else None

    def user(self, username):
        found = self.call("GET", "/users", params={"username": username, "exact": "true"})
        return found[0] if found else None

    def roles(self, user_id):
        client = self.call("GET", "/clients", params={"clientId": "seisra-api"})[0]["id"]
        return sorted(r["name"] for r in self.call("GET", f"/users/{user_id}/role-mappings/clients/{client}"))

    def groups(self, user_id):
        return [g["path"] for g in self.call("GET", f"/users/{user_id}/groups")]

    def set_password(self, user_id, password):
        """What the member does through the activation email: set a password and the profile names."""
        self.call("PUT", f"/users/{user_id}/reset-password", json={"type": "password", "value": password, "temporary": False})
        self.call("PUT", f"/users/{user_id}", json={"requiredActions": [], "emailVerified": True,
                                                    "firstName": "Uji", "lastName": "SSO"})


def main():
    wait(f"{ISSUER}/.well-known/openid-configuration", "Keycloak")
    wait("http://localhost:8003/", "API")
    admin = Admin()
    # the test realm has no SMTP; point it at Mailpit so invite emails can be checked
    admin.call("PUT", "", json={"smtpServer": {"host": "mail-sso", "port": "1025", "from": "noreply@seisra.test",
                                              "fromDisplayName": "Seisra"}})
    status, cfg = api("GET", "/auth/config")
    check("FT-AUTH-04 API runs in SSO mode (/auth/config provider oidc)",
          status == 200 and (cfg.get("data") or cfg).get("provider") == "oidc", status)

    # FT-AUTH-04: login through the Keycloak page, then the app knows role and organization
    expected = {"kc_superadmin": ("superadmin", None), "kc_org_admin": ("org_admin", "bmkg-demo"),
                "kc_operator": ("operator", "bmkg-demo"), "kc_viewer": ("viewer", "bmkg-demo")}
    tokens = {}
    for username, (role, org) in expected.items():
        token, note = sso_login(username, TEST_PASSWORD)
        tokens[username] = token
        if not check(f"FT-AUTH-04 {username} logs in on the Keycloak page (Authorization Code + PKCE)", token, note):
            continue
        status, body = api("GET", "/user/me", token)
        me = body.get("data") or {}
        got_org = (me.get("org") or {}).get("slug")
        check(f"FT-AUTH-04 {username} opens Seisra as {role}" + (f" of {org}" if org else ""),
              status == 200 and me.get("role") == role and (org is None or got_org == org),
              f"HTTP {status}, role {me.get('role')}, org {got_org}")
    token, note = sso_login("kc_viewer", TEST_PASSWORD + "x")
    check("FT-AUTH-04 wrong password is refused by Keycloak", token is None, note)

    viewer = tokens.get("kc_viewer")
    if viewer:
        status, _ = api("POST", "/pipeline/apply", viewer, {"mode": "default"})
        check("FT-AUTH-04 SSO viewer cannot change the pipeline (403)", status == 403, status)
    status, _ = api("GET", "/user/me", admin.token)
    check("FT-AUTH-04 token from another realm/client is refused (401)", status == 401, status)

    # FT-ORG-05: the org admin manages members; Keycloak follows
    org_admin = tokens.get("kc_org_admin")
    if not org_admin:
        check("FT-ORG-05 org admin token available", False, "kc_org_admin could not log in")
    else:
        email = f"sso-{uuid.uuid4().hex[:8]}@seisra.test"
        status, body = api("POST", "/org/invites", org_admin, {"email_or_username": email, "role": "operator"})
        member = body.get("data") or {}
        check("FT-ORG-05 invite creates the account (HTTP 200)", status == 200 and member.get("_id"), f"HTTP {status} {body.get('code')}")
        kc_user = admin.user(email)
        check("FT-ORG-05 invited user exists in Keycloak", kc_user is not None)
        if kc_user:
            uid = kc_user["id"]
            check("FT-ORG-05 invited user is in group /orgs/bmkg-demo with role operator",
                  "/orgs/bmkg-demo" in admin.groups(uid) and admin.roles(uid) == ["operator"],
                  f"{admin.groups(uid)} {admin.roles(uid)}")
            mails = requests.get(f"{MAIL}/api/v1/search", params={"query": f"to:{email}"}, timeout=15).json()
            check("FT-ORG-05 activation email sent (Keycloak -> SMTP)", mails.get("messages_count", 0) >= 1,
                  mails.get("messages_count"))
            # the new member sets a password (done by email link in production) and logs in
            password = "Sso1" + secrets.token_hex(8)
            admin.set_password(uid, password)
            token, note = sso_login(email, password)
            status, body = api("GET", "/user/me", token) if token else (0, {})
            check("FT-ORG-05 invited member logs in as operator",
                  status == 200 and (body.get("data") or {}).get("role") == "operator", note)
            status, _ = api("PUT", f"/org/members/{member['_id']}", org_admin, {"role": "viewer"})
            check("FT-ORG-05 role change in Seisra applies in Keycloak", status == 200 and admin.roles(uid) == ["viewer"],
                  f"HTTP {status} {admin.roles(uid)}")
            token, note = sso_login(email, password)
            status, body = api("GET", "/user/me", token) if token else (0, {})
            check("FT-ORG-05 next login carries the new role (viewer)",
                  status == 200 and (body.get("data") or {}).get("role") == "viewer", note)
            status, _ = api("PUT", f"/org/members/{member['_id']}", org_admin, {"is_active": False})
            kc_user = admin.user(email)
            check("FT-ORG-05 deactivating in Seisra disables the Keycloak user",
                  status == 200 and kc_user and kc_user.get("enabled") is False, f"HTTP {status}")
            token, note = sso_login(email, password)
            check("FT-ORG-05 deactivated member can no longer log in", token is None, note)

    # FT-AUTH-05 against the real Keycloak: an account without a Seisra role is refused
    name = f"sso-norole-{uuid.uuid4().hex[:6]}"
    admin.call("POST", "/users", json={"username": name, "email": f"{name}@seisra.test", "enabled": True,
                                      "emailVerified": True, "firstName": "No", "lastName": "Role"})
    uid = admin.user(name)["id"]
    group = admin.call("GET", "/group-by-path/orgs/bmkg-demo")
    admin.call("PUT", f"/users/{uid}/groups/{group['id']}")
    password = "Sso1" + secrets.token_hex(8)
    admin.set_password(uid, password)
    token, note = sso_login(name, password)
    status, body = api("GET", "/user/me", token) if token else (0, {})
    check("FT-AUTH-05 Keycloak account without a Seisra role is refused (403 NO_ROLE)",
          status == 403 and body.get("code") == "NO_ROLE", f"HTTP {status} {body.get('code')} {note}")

    failed = [n for n, ok in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(failed)} passed, {len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
