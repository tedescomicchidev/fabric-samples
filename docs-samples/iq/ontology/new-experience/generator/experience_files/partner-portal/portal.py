#!/usr/bin/env python3
"""T&T partner portal: a minimal website that embeds the Power BI report "{{ux_partner_report}}" for logistics
partners, each seeing only its own shipments (Power BI Embedded, "embed for your customers" / app owns data).

How it works (tutorial part 8.7):
1. A partner signs in to this site (demo sign-in: pick a partner and type the demo passcode).
2. The server gets an Entra token for its service principal (client credentials) and asks Power BI for an embed
   token with an effective identity: username = the partner ID, role = {{ux_role}}. The role's filter
   [partner_id] = USERNAME() keeps every other partner's rows out of the token.
3. The page embeds the report with the Power BI JavaScript client. Partners need no Power BI licence.

Standard library only (Python 3.9+): no pip install needed. Configuration comes from environment variables or a .env
file next to this script (see .env.example). The client secret is never logged or sent to the browser.

Run:  python portal.py      then open http://127.0.0.1:8000

This is a demo. For production use your own sign-in (for example Microsoft Entra External ID), HTTPS, a secret store
such as Azure Key Vault or a managed identity, and a hosting service such as Azure App Service.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import html
import json
import os
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
REQUIRED = ["TENANT_ID", "CLIENT_ID", "CLIENT_SECRET", "WORKSPACE_ID", "REPORT_ID", "DATASET_ID", "DEMO_PASSCODE"]


def load_env(path=os.path.join(HERE, ".env")):
    """Read KEY=VALUE lines of a .env file into os.environ (existing variables win)."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env()
CFG = {k: os.environ.get(k, "") for k in REQUIRED}
ROLE = os.environ.get("RLS_ROLE", "{{ux_role}}")
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))
AUTHORITY = os.environ.get("AUTHORITY_HOST", "https://login.microsoftonline.com").rstrip("/")
POWERBI_API = os.environ.get("POWERBI_API", "https://api.powerbi.com").rstrip("/")
SESSION_SECRET = (os.environ.get("SESSION_SECRET") or secrets.token_hex(32)).encode("utf-8")
SESSION_HOURS = 8

with open(os.path.join(HERE, "partners.json"), encoding="utf-8") as fh:
    PARTNERS = {p["partner_id"]: p["name"] for p in json.load(fh)}


# ----------------------------------------------------------------------------- Power BI

_aad = {"token": None, "expires": 0.0}
_aad_lock = threading.Lock()


def _post(url, data, headers):
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def _get(url, headers):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def aad_token():
    """Entra token of the service principal for the Power BI REST API (cached until shortly before it expires)."""
    with _aad_lock:
        if _aad["token"] and _aad["expires"] - 300 > time.time():
            return _aad["token"]
        body = urllib.parse.urlencode({
            "grant_type": "client_credentials", "client_id": CFG["CLIENT_ID"],
            "client_secret": CFG["CLIENT_SECRET"], "scope": "https://analysis.windows.net/powerbi/api/.default",
        }).encode("utf-8")
        res = _post(f"{AUTHORITY}/{CFG['TENANT_ID']}/oauth2/v2.0/token", body,
                    {"Content-Type": "application/x-www-form-urlencoded"})
        _aad["token"], _aad["expires"] = res["access_token"], time.time() + int(res.get("expires_in", 3600))
        return _aad["token"]


def embed_config(partner_id):
    """Embed URL and an embed token limited to one partner's rows (effective identity + RLS role)."""
    auth = {"Authorization": "Bearer " + aad_token(), "Content-Type": "application/json"}
    report = _get(f"{POWERBI_API}/v1.0/myorg/groups/{CFG['WORKSPACE_ID']}/reports/{CFG['REPORT_ID']}", auth)
    body = {
        "datasets": [{"id": CFG["DATASET_ID"]}],
        "reports": [{"id": CFG["REPORT_ID"], "allowEdit": False}],
        "identities": [{"username": partner_id, "roles": [ROLE], "datasets": [CFG["DATASET_ID"]]}],
    }
    token = _post(f"{POWERBI_API}/v1.0/myorg/GenerateToken", json.dumps(body).encode("utf-8"), auth)
    return {"reportId": report["id"], "embedUrl": report["embedUrl"], "token": token["token"],
            "expiration": token["expiration"]}


# ----------------------------------------------------------------------------- sessions (signed cookie)

def sign(value):
    mac = hmac.new(SESSION_SECRET, value.encode("utf-8"), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(mac).decode("ascii").rstrip("=")


def make_session(partner_id):
    value = f"{partner_id}|{int(time.time()) + SESSION_HOURS * 3600}"
    return f"{value}|{sign(value)}"


def read_session(raw):
    try:
        partner_id, expires, mac = raw.split("|")
    except (AttributeError, ValueError):
        return None
    if not hmac.compare_digest(mac, sign(f"{partner_id}|{expires}")) or int(expires) < time.time():
        return None
    return partner_id if partner_id in PARTNERS else None


# ----------------------------------------------------------------------------- web

def page(name, **values):
    with open(os.path.join(HERE, "static", name), encoding="utf-8") as fh:
        text = fh.read()
    for k, v in values.items():
        text = text.replace("%" + k + "%", v)
    return text


class Handler(BaseHTTPRequestHandler):
    server_version = "TTPartnerPortal/1.0"

    def log_message(self, fmt, *args):  # one line per request, no headers or bodies
        print(f"{self.address_string()} {self.command} {self.path.split('?')[0]} {args[1] if len(args) > 1 else ''}")

    def _send(self, status, body, ctype="text/html; charset=utf-8", headers=None):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _redirect(self, location, cookie=None):
        headers = {"Location": location}
        if cookie is not None:
            headers["Set-Cookie"] = cookie
        self._send(303, "", headers=headers)

    def _partner(self):
        jar = cookies.SimpleCookie(self.headers.get("Cookie", ""))
        return read_session(jar["tt_partner"].value) if "tt_partner" in jar else None

    def _login_page(self, error=""):
        options = "".join(f'<option value="{html.escape(pid)}">{html.escape(name)} ({html.escape(pid)})</option>'
                          for pid, name in sorted(PARTNERS.items()))
        self._send(200 if not error else 401, page("login.html", OPTIONS=options,
                                                   ERROR=f'<p class="error">{html.escape(error)}</p>' if error else ""))

    def do_GET(self):
        path = self.path.split("?")[0]
        partner = self._partner()
        if path == "/":
            return self._redirect("/portal") if partner else self._login_page()
        if path == "/logout":
            return self._redirect("/", "tt_partner=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")
        if path == "/portal":
            if not partner:
                return self._redirect("/")
            return self._send(200, page("portal.html", PARTNER_NAME=html.escape(PARTNERS[partner]),
                                        PARTNER_ID=html.escape(partner)))
        if path == "/api/embed":
            if not partner:
                return self._send(401, json.dumps({"error": "Sign in first."}), "application/json")
            try:
                return self._send(200, json.dumps(embed_config(partner)), "application/json")
            except urllib.error.HTTPError as e:
                detail = e.read().decode("utf-8", "replace")[:500]
                print(f"Power BI or Entra returned HTTP {e.code} for {e.url.split('?')[0]}: {detail}")
                return self._send(502, json.dumps({"error": f"Power BI returned HTTP {e.code}. See the server log."}),
                                  "application/json")
            except (urllib.error.URLError, KeyError, ValueError) as e:
                print(f"Embed failed: {type(e).__name__}: {e}")
                return self._send(502, json.dumps({"error": "Embedding failed. See the server log."}),
                                  "application/json")
        if path == "/health":
            return self._send(200, "ok", "text/plain")
        return self._send(404, "Not found", "text/plain")

    def do_POST(self):
        if self.path.split("?")[0] != "/login":
            return self._send(404, "Not found", "text/plain")
        length = min(int(self.headers.get("Content-Length", "0") or 0), 4096)
        form = urllib.parse.parse_qs(self.rfile.read(length).decode("utf-8"))
        partner = (form.get("partner") or [""])[0]
        passcode = (form.get("passcode") or [""])[0]
        if partner not in PARTNERS or not hmac.compare_digest(passcode.encode("utf-8"),
                                                              CFG["DEMO_PASSCODE"].encode("utf-8")):
            return self._login_page("Unknown partner or wrong passcode.")
        cookie = f"tt_partner={make_session(partner)}; Path=/; Max-Age={SESSION_HOURS * 3600}; HttpOnly; SameSite=Lax"
        return self._redirect("/portal", cookie)


def main():
    missing = [k for k in REQUIRED if not CFG[k]]
    if missing:
        raise SystemExit(f"Missing settings: {', '.join(missing)}. Copy .env.example to .env and fill it in.")
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"T&T partner portal on http://{HOST}:{PORT}  (partners: {', '.join(sorted(PARTNERS))}; Ctrl+C stops it)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
