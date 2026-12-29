#!/usr/bin/env python3
"""Local HTTP server for RicambiPro Plus (RPM PLUS)."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
import sys
from urllib.parse import parse_qs, urlparse

from api_handlers import handle_api
from auth import SESSION_COOKIE, authenticate_user, destroy_session, get_session_user
from db import init_db
from pages_admin import (
    render_channels,
    render_couriers,
    render_loaded_unloaded,
    render_part_aliases,
    render_payments,
    render_seo_templates,
    render_shipping_groups,
    render_shipping_prototypes,
    render_users,
)
from pages_inventory import (
    render_daily_print,
    render_exports,
    render_infocar_add,
    render_locations,
    render_product_edit,
    render_product_lists,
    render_product_search,
    render_quick_load,
    render_trash,
    render_warehouse_camera,
)
from pages_layout import render_dashboard, render_login, render_updates_info
from pages_sales import (
    render_billing,
    render_global_sales,
    render_order_detail,
    render_orders_list,
    render_orders_to_ship,
    render_returns,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HOST = os.environ.get("RP_HOST", "127.0.0.1")
PORT = int(os.environ.get("RP_PORT", "8090"))


class RicambiProHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):
        sys.stderr.write(f"[RPM-PLUS] {self.address_string()} - {format % args}\n")

    def _send_html(self, status: int, html_body: str, extra_headers: list[tuple[str, str]] | None = None):
        data = html_body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        if extra_headers:
            for k, v in extra_headers:
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, status: int, obj: dict):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _redirect(self, location: str, extra_headers: list[tuple[str, str]] | None = None):
        self.send_response(302)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        if extra_headers:
            for k, v in extra_headers:
                self.send_header(k, v)
        self.end_headers()

    def _serve_static(self, rel_path: str):
        safe_rel = os.path.normpath(rel_path).lstrip("/\\")
        if ".." in safe_rel.split(os.sep):
            self._send_html(403, "Forbidden")
            return
        full_path = os.path.join(BASE_DIR, safe_rel)
        if not os.path.isfile(full_path):
            self._send_html(404, "Not Found")
            return
        ctype, _ = mimetypes.guess_type(full_path)
        with open(full_path, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_body_bytes(self) -> bytes:
        length = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(length) if length > 0 else b""

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path.startswith("/static/") or path.startswith("/exports/"):
            self._serve_static(path.lstrip("/"))
            return

        if path == "/login":
            self._send_html(200, render_login())
            return

        m_mod = query.get("m", [""])[0]
        v_mode = query.get("v", [""])[0]
        action = query.get("action", [""])[0]

        if m_mod == "index" and v_mode == "login" and action == "logout":
            destroy_session(self.headers)
            self._redirect("/login", [("Set-Cookie", f"{SESSION_COOKIE}=; Path=/; Max-Age=0")])
            return

        user = get_session_user(self.headers)
        if not user:
            if path.startswith("/api/"):
                self._send_json(401, {"ok": False, "error": "Non autenticato"})
            else:
                self._redirect("/login")
            return

        if path.startswith("/api/"):
            status, res = handle_api("GET", path, query, {}, user)
            self._send_json(status, res)
            return

        if path in ("/", "/pannello", "/pannello/", "/pannello/index.php"):
            html_out = _route_panel(m_mod, v_mode, action, query, user)
            self._send_html(200, html_out)
            return

        self._send_html(404, "Pagina non trovata")

    def do_POST(self):
        self._handle_write("POST")

    def do_PUT(self):
        self._handle_write("PUT")

    def do_DELETE(self):
        self._handle_write("DELETE")

    def _handle_write(self, method: str):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        raw = self._read_body_bytes()

        if path == "/login" and method == "POST":
            form = parse_qs(raw.decode("utf-8", errors="replace"))
            username = form.get("username", [""])[0]
            password = form.get("password", [""])[0]
            token, err = authenticate_user(username, password)
            if err:
                self._send_html(401, render_login(err))
                return
            self._redirect(
                "/pannello/index.php",
                [("Set-Cookie", f"{SESSION_COOKIE}={token}; Path=/; HttpOnly; SameSite=Lax")],
            )
            return

        user = get_session_user(self.headers)
        if not user:
            self._send_json(401, {"ok": False, "error": "Non autenticato"})
            return

        if path.startswith("/api/"):
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
            except Exception:
                body = {}
            status, res = handle_api(method, path, query, body, user)
            self._send_json(status, res)
            return

        self._send_json(404, {"ok": False, "error": "Not found"})


def _route_panel(m: str, v: str, action: str, query: dict, user: dict) -> str:
    if not m or (m == "index" and not v):
        return render_dashboard(user, query)

    # Inserimento & Prodotti
    if m == "products" and v == "add":
        return render_infocar_add(user, query)
    if m == "warehouse" and v == "quickLoadNew":
        return render_quick_load(user)
    if m == "products" and v == "search":
        return render_product_search(user, query)
    if m == "products" and v == "edit":
        pid = int(query.get("id", ["0"])[0] or 0)
        return render_product_edit(user, pid)
    if m == "products" and v == "trash":
        return render_trash(user, query)
    if m == "products" and v in ("list", "list_new"):
        return render_product_lists(user, v, query)
    if m == "products" and v in ("loaded", "unloading"):
        return render_loaded_unloaded(user, v, query)
    if m == "products" and v == "prototypes" and action == "alias":
        return render_part_aliases(user)

    # Magazzino & Export
    if m == "warehouses" and v == "locations" and action in ("camera", "scan"):
        return render_warehouse_camera(user)
    if m == "warehouses" and v == "locations":
        return render_locations(user)
    if m == "warehouse" and v == "print":
        return render_daily_print(user, query)
    if m == "exports" and v == "list":
        return render_exports(user)

    # Vendite, Ordini, Resi, Fatture
    if m == "reports" and v == "index":
        return render_global_sales(user, query)
    if (m == "ebay" and v == "documents") or (m == "documents" and v == "list"):
        return render_orders_list(user, m, query)
    if m == "documents" and v == "ship":
        return render_orders_to_ship(user)
    if (m == "documents" and v == "edit") or (m == "ebay" and v == "viewDocument"):
        oid = int(query.get("d", ["0"])[0] or 0)
        return render_order_detail(user, oid, is_ebay=(m == "ebay"))
    if m == "documents" and v in ("returns", "returned"):
        return render_returns(user, v)
    if m == "billing" and v == "list":
        return render_billing(user)

    # Canali di vendita
    if m == "ebay" and v == "list":
        return render_channels(user, "ebay")
    if m == "subito" and v == "delegations":
        return render_channels(user, "subito")
    if m == "tools" and v == "ovoko":
        return render_channels(user, "ovoko")
    if m == "alibaba" and v == "delegations":
        return render_channels(user, "alibaba")

    # Operatori & Impostazioni
    if m == "users" and v == "identities":
        return render_users(user)
    if m == "payments" and v == "methods":
        return render_payments(user)
    if m == "shipping" and v == "couriers":
        return render_couriers(user)
    if m == "shipping" and v == "groups":
        return render_shipping_groups(user)
    if m == "shipping" and v == "prototypes":
        return render_shipping_prototypes(user)
    if m == "tools" and v == "seo":
        return render_seo_templates(user)
    if m == "updates" and v == "index":
        return render_updates_info(user, query.get("page", ["impostazioni_iniziali"])[0])

    return render_dashboard(user, query)


def main():
    init_db()
    server = ThreadingHTTPServer((HOST, PORT), RicambiProHandler)
    print(f"RicambiPro Plus (Locale) avviato su http://{HOST}:{PORT}/pannello/index.php", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nArresto server...")
        server.server_close()


if __name__ == "__main__":
    main()
