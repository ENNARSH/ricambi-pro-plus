"""JSON API handlers for RicambiPro Plus."""

import base64
import csv
from datetime import datetime
import json
import os
import secrets

import autodoc_source
from db import get_connection, hash_password

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOADS_DIR = os.path.join(BASE_DIR, "static", "uploads")
EXPORTS_DIR = os.path.join(BASE_DIR, "exports")
os.makedirs(UPLOADS_DIR, exist_ok=True)
os.makedirs(EXPORTS_DIR, exist_ok=True)

# Built-in local Infocar-style lookup catalog for plates/homologation/standard entry
INFOCAR_CATALOG = {
    "AB123CD": {"manufacturer": "FIAT", "model": "PANDA (312)", "year": 2019, "fuel": "Benzina", "displacement": "1242", "kw": "51", "engine_code": "169A4000", "homologation_code": "OEFIPANDA19"},
    "FG412KL": {"manufacturer": "FIAT", "model": "500X (334)", "year": 2018, "fuel": "Diesel", "displacement": "1598", "kw": "88", "engine_code": "55260384", "homologation_code": "OEFI500X18"},
    "EY893MN": {"manufacturer": "VOLKSWAGEN", "model": "GOLF VII (5G1)", "year": 2016, "fuel": "Diesel", "displacement": "1598", "kw": "81", "engine_code": "CXXB", "homologation_code": "OEVWG716"},
    "GA105TR": {"manufacturer": "JEEP", "model": "RENEGADE (BU)", "year": 2020, "fuel": "Benzina", "displacement": "999", "kw": "88", "engine_code": "55282151", "homologation_code": "OEJP2020"},
}


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _today():
    return datetime.now().strftime("%Y-%m-%d")


def _gen_rp_code(conn):
    row = conn.execute("SELECT MAX(id) AS mx FROM products").fetchone()
    nxt = (row["mx"] or 0) + 100427
    return f"RP-{nxt}"


def handle_api(method: str, path: str, query: dict, body: dict, user: dict):
    conn = get_connection()
    try:
        # ---- Dashboard / Settings ----
        if path == "/api/settings/absence" and method == "POST":
            val = "1" if body.get("enabled") else "0"
            msg = str(body.get("message", ""))
            conn.execute("INSERT OR REPLACE INTO app_settings (key, value) VALUES ('absence_mode', ?)", (val,))
            conn.execute("INSERT OR REPLACE INTO app_settings (key, value) VALUES ('absence_message', ?)", (msg,))
            conn.commit()
            return 200, {"ok": True, "absence_mode": val}

        # ---- Products ----
        if path == "/api/products" and method == "GET":
            q = (query.get("keyword", [""])[0] or "").strip()
            plate = (query.get("plate", [""])[0] or "").strip()
            online = (query.get("online", [""])[0] or "").strip()
            trash = (query.get("trash", ["0"])[0] == "1")
            sql = "SELECT * FROM products WHERE is_deleted = ?"
            params = [1 if trash else 0]
            if q:
                sql += " AND (title LIKE ? OR ricambipro_code LIKE ? OR internal_code LIKE ? OR oe_code LIKE ? OR part_code LIKE ?)"
                like = f"%{q}%"
                params.extend([like, like, like, like, like])
            if plate:
                sql += " AND plate LIKE ?"
                params.append(f"%{plate}%")
            if online in ("0", "1"):
                sql += " AND online = ?"
                params.append(int(online))
            sql += " ORDER BY id DESC"
            rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
            return 200, {"ok": True, "items": rows}

        if path == "/api/products" and method == "POST":
            if not user.get("is_admin") and not user.get("perm_products_edit"):
                return 403, {"ok": False, "error": "Permesso negato per modifica ricambi."}
            title = (body.get("title") or "").strip()
            proto = (body.get("prototype_name") or "").strip()
            if not title and proto:
                title = f"{proto} {body.get('manufacturer', '')} {body.get('model', '')} {body.get('year', '')}".strip()
            if not title:
                return 400, {"ok": False, "error": "Titolo o nome ricambio obbligatorio."}
            rp_code = (body.get("ricambipro_code") or "").strip() or _gen_rp_code(conn)
            now = _now()
            photo_path = _maybe_save_photo(body.get("photo_base64"), body.get("photo_ext", "png"))
            cur = conn.execute(
                """INSERT INTO products (
                   vehicle_id, ricambipro_code, internal_code, part_code, oe_code, alt_code,
                   other_code, manufacturer_code, title, prototype_name, tipologia,
                   manufacturer, model, year, displacement, fuel, plate, vin,
                   engine_codes, engine_code_p5, km, kw, cdr_code, is_new,
                   quantity, price, shipping_italy, location, warehouse_location,
                   notes, internal_notes, online, photo_path, created_by, created_at, updated_at
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    body.get("vehicle_id") or None,
                    rp_code,
                    body.get("internal_code", ""),
                    body.get("part_code", ""),
                    body.get("oe_code", ""),
                    body.get("alt_code", ""),
                    body.get("other_code", ""),
                    body.get("manufacturer_code", ""),
                    title,
                    proto,
                    body.get("tipologia", "Ins. ricambio standard"),
                    body.get("manufacturer", ""),
                    body.get("model", ""),
                    int(body["year"]) if str(body.get("year", "")).isdigit() else None,
                    body.get("displacement", ""),
                    body.get("fuel", ""),
                    (body.get("plate") or "").upper(),
                    body.get("vin", ""),
                    body.get("engine_codes", ""),
                    body.get("engine_code_p5", ""),
                    int(body["km"]) if str(body.get("km", "")).isdigit() else 0,
                    body.get("kw", ""),
                    body.get("cdr_code", ""),
                    1 if body.get("is_new") else 0,
                    int(body.get("quantity") or 1),
                    float(body.get("price") or 0.0),
                    float(body.get("shipping_italy") or 12.0),
                    body.get("location", ""),
                    body.get("warehouse_location", ""),
                    body.get("notes", ""),
                    body.get("internal_notes", ""),
                    1 if str(body.get("online", "1")) in ("1", "true", "True", "Si") else 0,
                    photo_path,
                    user["username"],
                    now,
                    now,
                ),
            )
            pid = cur.lastrowid
            if body.get("location"):
                conn.execute(
                    """INSERT INTO warehouse_movements (product_id, product_code, product_title, action_type, to_location, quantity_delta, response_msg, operator, created_at)
                       VALUES (?, ?, ?, 'Immagazzinamento massivo', ?, ?, ?, ?, ?)""",
                    (pid, rp_code, title, body["location"], int(body.get("quantity") or 1), f"Caricato in {body['location']}", user["username"], now),
                )
            conn.commit()
            return 201, {"ok": True, "id": pid, "ricambipro_code": rp_code}

        if path.startswith("/api/products/") and method == "PUT":
            if not user.get("is_admin") and not user.get("perm_products_edit"):
                return 403, {"ok": False, "error": "Permesso negato."}
            pid = int(path.split("/")[-1])
            existing = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
            if not existing:
                return 404, {"ok": False, "error": "Prodotto non trovato."}
            photo_path = existing["photo_path"]
            if body.get("photo_base64"):
                photo_path = _maybe_save_photo(body.get("photo_base64"), body.get("photo_ext", "png"))
            now = _now()
            conn.execute(
                """UPDATE products SET
                   title=?, internal_code=?, part_code=?, oe_code=?, alt_code=?, other_code=?,
                   manufacturer_code=?, manufacturer=?, model=?, year=?, displacement=?, fuel=?,
                   plate=?, vin=?, engine_codes=?, engine_code_p5=?, km=?, kw=?, cdr_code=?,
                   is_new=?, quantity=?, price=?, shipping_italy=?, location=?, warehouse_location=?,
                   notes=?, internal_notes=?, online=?, photo_path=?, updated_at=?
                   WHERE id=?""",
                (
                    body.get("title", existing["title"]),
                    body.get("internal_code", existing["internal_code"]),
                    body.get("part_code", existing["part_code"]),
                    body.get("oe_code", existing["oe_code"]),
                    body.get("alt_code", existing["alt_code"]),
                    body.get("other_code", existing["other_code"]),
                    body.get("manufacturer_code", existing["manufacturer_code"]),
                    body.get("manufacturer", existing["manufacturer"]),
                    body.get("model", existing["model"]),
                    int(body["year"]) if str(body.get("year", "")).isdigit() else existing["year"],
                    body.get("displacement", existing["displacement"]),
                    body.get("fuel", existing["fuel"]),
                    (body.get("plate", existing["plate"]) or "").upper(),
                    body.get("vin", existing["vin"]),
                    body.get("engine_codes", existing["engine_codes"]),
                    body.get("engine_code_p5", existing["engine_code_p5"]),
                    int(body["km"]) if str(body.get("km", "")).isdigit() else existing["km"],
                    body.get("kw", existing["kw"]),
                    body.get("cdr_code", existing["cdr_code"]),
                    1 if str(body.get("is_new", existing["is_new"])) in ("1", "true", "True", "Si") else 0,
                    int(body.get("quantity", existing["quantity"])),
                    float(body.get("price", existing["price"])),
                    float(body.get("shipping_italy", existing["shipping_italy"])),
                    body.get("location", existing["location"]),
                    body.get("warehouse_location", existing["warehouse_location"]),
                    body.get("notes", existing["notes"]),
                    body.get("internal_notes", existing["internal_notes"]),
                    1 if str(body.get("online", existing["online"])) in ("1", "true", "True", "Si") else 0,
                    photo_path,
                    now,
                    pid,
                ),
            )
            delta = body.get("add_movement")
            if delta and str(delta).lstrip("-").isdigit() and int(delta) != 0:
                d_int = int(delta)
                conn.execute("UPDATE products SET quantity = MAX(0, quantity + ?) WHERE id = ?", (d_int, pid))
                conn.execute(
                    """INSERT INTO warehouse_movements (product_id, product_code, product_title, action_type, to_location, quantity_delta, response_msg, operator, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (pid, existing["ricambipro_code"], existing["title"], "Movimento manuale" if d_int > 0 else "Scarico manuale", existing["location"], d_int, f"Variazione quantità {d_int:+d}", user["username"], now),
                )
            conn.commit()
            return 200, {"ok": True}

        if path.startswith("/api/products/") and method == "DELETE":
            if not user.get("is_admin") and not user.get("perm_products_edit"):
                return 403, {"ok": False, "error": "Permesso negato."}
            pid = int(path.split("/")[-1])
            permanent = query.get("permanent", ["0"])[0] == "1"
            if permanent:
                conn.execute("DELETE FROM products WHERE id = ?", (pid,))
            else:
                conn.execute(
                    "UPDATE products SET is_deleted = 1, online = 0, deleted_at = ? WHERE id = ?",
                    (_now(), pid),
                )
            conn.commit()
            return 200, {"ok": True}

        if path.startswith("/api/products/") and path.endswith("/restore") and method == "POST":
            pid = int(path.split("/")[-2])
            conn.execute("UPDATE products SET is_deleted = 0, deleted_at = NULL WHERE id = ?", (pid,))
            conn.commit()
            return 200, {"ok": True}

        # ---- Vehicles / Infocar ----
        if path == "/api/vehicles/decode_vin" and method == "POST":
            vin = (body.get("vin") or "").strip()
            result = autodoc_source.decode_vin(vin, conn)
            return (200, result) if result.get("ok") else (200, result)

        if path == "/api/autodoc/links" and method == "GET":
            q = (query.get("q", [""])[0] or "").strip()
            return 200, autodoc_source.autodoc_links(q)

        if path == "/api/vehicles/lookup" and method == "POST":
            plate = (body.get("plate") or "").strip().upper()
            hom = (body.get("homologation_code") or "").strip().upper()
            vin = (body.get("vin") or "").strip().upper()
            # 1) Catalogo Infocar locale (simulazione)
            if plate and plate in INFOCAR_CATALOG:
                return 200, {"ok": True, "source": "Infocar Locale", "vehicle": {"plate": plate, **INFOCAR_CATALOG[plate]}}
            if hom:
                for pl, info in INFOCAR_CATALOG.items():
                    if info["homologation_code"] == hom:
                        return 200, {"ok": True, "source": "Infocar Locale", "vehicle": {"plate": pl, **info}}
            # 2) VIN reale via NHTSA vPIC (gratuita)
            if vin and len(vin) >= 6:
                dec = autodoc_source.decode_vin(vin, conn)
                if dec.get("ok"):
                    veh = {
                        "plate": plate or "N/D",
                        "manufacturer": dec.get("manufacturer", ""),
                        "model": dec.get("model", ""),
                        "year": dec.get("year"),
                        "fuel": dec.get("fuel", ""),
                        "displacement": dec.get("displacement", ""),
                        "kw": "",
                        "engine_code": dec.get("engine_code", ""),
                        "vin": vin,
                        "homologation_code": hom,
                    }
                    return 200, {"ok": True, "source": "NHTSA vPIC (VIN reale)", "vehicle": veh, "decode": dec}
            # 3) Cache locale targa->veicolo (veicoli già inseriti in magazzino)
            if plate:
                cached = autodoc_source.lookup_plate_cached(conn, plate)
                if cached:
                    return 200, {"ok": True, "source": "Cache locale targa", "vehicle": cached}
            return 200, {
                "ok": True,
                "source": "Inserimento manuale",
                "vehicle": {
                    "plate": plate or "NUOVA",
                    "manufacturer": body.get("manufacturer", "FIAT"),
                    "model": body.get("model", "Modello generico"),
                    "year": int(body.get("year") or 2020),
                    "fuel": body.get("fuel", "Diesel"),
                    "displacement": body.get("displacement", "1600"),
                    "kw": body.get("kw", "88"),
                    "engine_code": body.get("engine_code", ""),
                    "homologation_code": hom,
                },
            }

        if path == "/api/vehicles" and method == "POST":
            now = _now()
            cur = conn.execute(
                """INSERT INTO vehicles (plate, manufacturer, model, year, fuel, displacement, kw, engine_code, vin, homologation_code, km, cdr_code, selected_count, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    (body.get("plate") or "N/D").upper(),
                    (body.get("manufacturer") or "").upper(),
                    body.get("model", ""),
                    int(body["year"]) if str(body.get("year", "")).isdigit() else 2020,
                    body.get("fuel", ""),
                    body.get("displacement", ""),
                    body.get("kw", ""),
                    body.get("engine_code", ""),
                    body.get("vin", ""),
                    body.get("homologation_code", ""),
                    int(body.get("km") or 0),
                    body.get("cdr_code", ""),
                    int(body.get("selected_count") or 0),
                    now[:16],
                ),
            )
            conn.commit()
            return 201, {"ok": True, "id": cur.lastrowid}

        if path.startswith("/api/vehicles/") and path.endswith("/parts") and method == "POST":
            vid = int(path.split("/")[-2])
            veh = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
            if not veh:
                return 404, {"ok": False, "error": "Veicolo non trovato."}
            parts = body.get("parts") or []
            created = []
            now = _now()
            for item in parts:
                pname = (item.get("name") or "").strip()
                if not pname:
                    continue
                rp_code = _gen_rp_code(conn)
                title = f"{pname} {veh['manufacturer']} {veh['model']} {veh['year'] or ''}".strip()
                cur = conn.execute(
                    """INSERT INTO products (vehicle_id, ricambipro_code, title, prototype_name, tipologia, manufacturer, model, year, displacement, fuel, plate, vin, engine_codes, km, kw, cdr_code, quantity, price, location, online, created_by, created_at, updated_at)
                       VALUES (?, ?, ?, ?, 'Inserisci con Infocar', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, 1, ?, ?, ?)""",
                    (
                        vid, rp_code, title, pname, veh["manufacturer"], veh["model"], veh["year"],
                        veh["displacement"], veh["fuel"], veh["plate"], veh["vin"], veh["engine_code"],
                        veh["km"], veh["kw"], veh["cdr_code"], float(item.get("price") or 80.0),
                        item.get("location", "A1-S01"), user["username"], now, now,
                    ),
                )
                created.append({"id": cur.lastrowid, "ricambipro_code": rp_code, "title": title})
            conn.execute("UPDATE vehicles SET selected_count = selected_count + ? WHERE id = ?", (len(created), vid))
            conn.commit()
            return 201, {"ok": True, "created": created}

        if path.startswith("/api/vehicles/") and method == "DELETE":
            vid = int(path.split("/")[-1])
            conn.execute("DELETE FROM vehicles WHERE id = ?", (vid,))
            conn.commit()
            return 200, {"ok": True}

        # ---- Warehouse Locations & Movements ----
        if path == "/api/locations" and method == "POST":
            name = (body.get("name") or "").strip()
            if not name:
                return 400, {"ok": False, "error": "Nome ubicazione obbligatorio."}
            conn.execute(
                "INSERT INTO locations (name, capacity, notes, created_at) VALUES (?, ?, ?, ?)",
                (name, int(body.get("capacity") or 50), body.get("notes", ""), _now()),
            )
            conn.commit()
            return 201, {"ok": True}

        if path.startswith("/api/locations/") and method == "PUT":
            lid = int(path.split("/")[-1])
            conn.execute(
                "UPDATE locations SET name = ?, capacity = ?, notes = ? WHERE id = ?",
                (body.get("name", ""), int(body.get("capacity") or 50), body.get("notes", ""), lid),
            )
            conn.commit()
            return 200, {"ok": True}

        if path.startswith("/api/locations/") and method == "DELETE":
            lid = int(path.split("/")[-1])
            conn.execute("DELETE FROM locations WHERE id = ?", (lid,))
            conn.commit()
            return 200, {"ok": True}

        if path == "/api/warehouse/move" and method == "POST":
            code = (body.get("code") or "").strip()
            action = (body.get("action") or "Cambia ubicazione").strip()
            target_loc = (body.get("location") or "").strip()
            prod = conn.execute(
                "SELECT * FROM products WHERE (ricambipro_code = ? OR internal_code = ? OR part_code = ?) AND is_deleted = 0",
                (code, code, code),
            ).fetchone()
            now = _now()
            if not prod:
                return 404, {"ok": False, "error": f"Ricambio '{code}' non trovato in magazzino."}
            old_loc = prod["location"]
            q_delta = 0
            if action in ("Immagazzinamento massivo", "Cambia ubicazione"):
                if not target_loc:
                    return 400, {"ok": False, "error": "Specifica la nuova ubicazione."}
                conn.execute("UPDATE products SET location = ?, updated_at = ? WHERE id = ?", (target_loc, now, prod["id"]))
                msg = f"Spostato da '{old_loc or '-'}' a '{target_loc}'"
            elif action in ("Scarica ricambio", "Scarica ricambio manuale"):
                q_delta = -1
                new_q = max(0, prod["quantity"] - 1)
                conn.execute("UPDATE products SET quantity = ?, online = CASE WHEN ? = 0 THEN 0 ELSE online END, updated_at = ? WHERE id = ?", (new_q, new_q, now, prod["id"]))
                msg = f"Scaricato 1 pz (giacenza residua: {new_q})"
            elif action == "Imballa":
                msg = f"Ricambio {prod['ricambipro_code']} contrassegnato come imballato"
            else:
                msg = f"Azione '{action}' registrata"

            conn.execute(
                """INSERT INTO warehouse_movements (product_id, product_code, product_title, action_type, from_location, to_location, quantity_delta, response_msg, operator, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (prod["id"], prod["ricambipro_code"], prod["title"], action, old_loc, target_loc or old_loc, q_delta, msg, user["username"], now),
            )
            conn.commit()
            return 200, {"ok": True, "product_code": prod["ricambipro_code"], "title": prod["title"], "message": msg}

        # ---- Orders & Returns ----
        if path == "/api/orders" and method == "POST":
            now = _now()
            num = (body.get("order_number") or "").strip() or f"RP-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            cur = conn.execute(
                """INSERT INTO orders (order_number, platform, platform_type, ebay_account, order_date, buyer_name, buyer_email, buyer_phone, billing_address, shipping_address, country, payment_method, total, status, courier, tracking, internal_notes, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    num,
                    body.get("platform", "RicambiPro"),
                    int(body.get("platform_type") or 1),
                    body.get("ebay_account", ""),
                    now[:16],
                    body.get("buyer_name", "Cliente Locale"),
                    body.get("buyer_email", ""),
                    body.get("buyer_phone", ""),
                    body.get("billing_address", ""),
                    body.get("shipping_address", ""),
                    body.get("country", "Italia"),
                    body.get("payment_method", "PayPal"),
                    float(body.get("total") or 0.0),
                    body.get("status", "Da spedire"),
                    body.get("courier", ""),
                    body.get("tracking", ""),
                    body.get("internal_notes", ""),
                    now,
                ),
            )
            oid = cur.lastrowid
            if body.get("item_title"):
                conn.execute(
                    "INSERT INTO order_items (order_id, product_code, title, quantity, unit_price) VALUES (?, ?, ?, ?, ?)",
                    (oid, body.get("product_code", ""), body["item_title"], int(body.get("quantity") or 1), float(body.get("total") or 0.0)),
                )
            conn.commit()
            return 201, {"ok": True, "id": oid, "order_number": num}

        if path.startswith("/api/orders/") and method == "PUT":
            oid = int(path.split("/")[-1])
            existing = conn.execute("SELECT * FROM orders WHERE id = ?", (oid,)).fetchone()
            if not existing:
                return 404, {"ok": False, "error": "Ordine non trovato."}
            conn.execute(
                """UPDATE orders SET status = ?, courier = ?, tracking = ?, internal_notes = ?,
                   is_return = ?, return_status = ? WHERE id = ?""",
                (
                    body.get("status", existing["status"]),
                    body.get("courier", existing["courier"]),
                    body.get("tracking", existing["tracking"]),
                    body.get("internal_notes", existing["internal_notes"]),
                    int(body.get("is_return", existing["is_return"])),
                    body.get("return_status", existing["return_status"]),
                    oid,
                ),
            )
            conn.commit()
            return 200, {"ok": True}

        if path.startswith("/api/orders/") and path.endswith("/relist") and method == "POST":
            oid = int(path.split("/")[-2])
            items = conn.execute("SELECT * FROM order_items WHERE order_id = ?", (oid,)).fetchall()
            for it in items:
                if it["product_id"]:
                    conn.execute("UPDATE products SET online = 1, is_deleted = 0, quantity = MAX(1, quantity) WHERE id = ?", (it["product_id"],))
            conn.execute("UPDATE orders SET return_status = 'Rimesso in vendita' WHERE id = ?", (oid,))
            conn.commit()
            return 200, {"ok": True}

        # ---- Users / Operators ----
        if path == "/api/users" and method == "POST":
            if not user.get("is_admin"):
                return 403, {"ok": False, "error": "Solo gli Admin possono creare utenti."}
            uname = (body.get("username") or "").strip()
            pwd = body.get("password") or ""
            if not uname or len(pwd) < 8:
                return 400, {"ok": False, "error": "Username obbligatorio e password minimo 8 caratteri."}
            is_admin = 1 if body.get("role") == "Admin" else 0
            conn.execute(
                """INSERT INTO users (username, password_hash, role, is_admin, is_active,
                   perm_products, perm_products_edit, perm_products_prices,
                   perm_documents, perm_documents_edit, perm_documents_prices, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    uname,
                    hash_password(pwd),
                    "Admin" if is_admin else "Dipendente",
                    is_admin,
                    1 if body.get("is_active", True) else 0,
                    1 if (is_admin or body.get("perm_products", True)) else 0,
                    1 if (is_admin or body.get("perm_products_edit", False)) else 0,
                    1 if (is_admin or body.get("perm_products_prices", False)) else 0,
                    1 if (is_admin or body.get("perm_documents", True)) else 0,
                    1 if (is_admin or body.get("perm_documents_edit", False)) else 0,
                    1 if (is_admin or body.get("perm_documents_prices", False)) else 0,
                    _now(),
                ),
            )
            conn.commit()
            return 201, {"ok": True}

        if path.startswith("/api/users/") and method == "PUT":
            if not user.get("is_admin"):
                return 403, {"ok": False, "error": "Solo gli Admin possono modificare utenti."}
            uid = int(path.split("/")[-1])
            existing = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
            if not existing:
                return 404, {"ok": False, "error": "Utente non trovato."}
            is_admin = 1 if body.get("role", existing["role"]) == "Admin" else 0
            pwd_hash = hash_password(body["password"]) if body.get("password") else existing["password_hash"]
            conn.execute(
                """UPDATE users SET role=?, is_admin=?, is_active=?, password_hash=?,
                   perm_products=?, perm_products_edit=?, perm_products_prices=?,
                   perm_documents=?, perm_documents_edit=?, perm_documents_prices=?
                   WHERE id=?""",
                (
                    "Admin" if is_admin else "Dipendente",
                    is_admin,
                    1 if body.get("is_active", existing["is_active"]) else 0,
                    pwd_hash,
                    1 if (is_admin or body.get("perm_products", existing["perm_products"])) else 0,
                    1 if (is_admin or body.get("perm_products_edit", existing["perm_products_edit"])) else 0,
                    1 if (is_admin or body.get("perm_products_prices", existing["perm_products_prices"])) else 0,
                    1 if (is_admin or body.get("perm_documents", existing["perm_documents"])) else 0,
                    1 if (is_admin or body.get("perm_documents_edit", existing["perm_documents_edit"])) else 0,
                    1 if (is_admin or body.get("perm_documents_prices", existing["perm_documents_prices"])) else 0,
                    uid,
                ),
            )
            conn.commit()
            return 200, {"ok": True}

        # ---- Settings: Couriers, Shipping, Aliases, SEO, Channels, Billing ----
        if path == "/api/couriers" and method == "POST":
            conn.execute(
                "INSERT INTO couriers (name, email, tracking_url) VALUES (?, ?, ?)",
                (body.get("name", "").strip(), body.get("email", "").strip(), body.get("tracking_url", "").strip()),
            )
            conn.commit()
            return 201, {"ok": True}

        if path.startswith("/api/couriers/") and method == "DELETE":
            cid = int(path.split("/")[-1])
            conn.execute("DELETE FROM couriers WHERE id = ?", (cid,))
            conn.commit()
            return 200, {"ok": True}

        if path == "/api/shipping/groups" and method == "POST":
            conn.execute(
                """INSERT INTO shipping_groups (name, carton, prototypes, rate_italy, rate_france, rate_germany, rate_spain)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    body.get("name", ""),
                    body.get("carton", "Nessun cartone"),
                    body.get("prototypes", ""),
                    float(body.get("rate_italy") or 10),
                    float(body.get("rate_france") or 20),
                    float(body.get("rate_germany") or 20),
                    float(body.get("rate_spain") or 24),
                ),
            )
            conn.commit()
            return 201, {"ok": True}

        if path.startswith("/api/shipping/groups/") and method == "DELETE":
            gid = int(path.split("/")[-1])
            conn.execute("DELETE FROM shipping_groups WHERE id = ?", (gid,))
            conn.commit()
            return 200, {"ok": True}

        if path == "/api/shipping/prototypes" and method == "POST":
            conn.execute(
                """INSERT OR REPLACE INTO shipping_prototypes (prototype_name, rate_italy, rate_france, rate_germany, rate_spain)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    body.get("prototype_name", ""),
                    float(body.get("rate_italy") or 12),
                    float(body.get("rate_france") or 25),
                    float(body.get("rate_germany") or 22),
                    float(body.get("rate_spain") or 26),
                ),
            )
            conn.commit()
            return 201, {"ok": True}

        if path.startswith("/api/shipping/prototypes/") and method == "DELETE":
            spid = int(path.split("/")[-1])
            conn.execute("DELETE FROM shipping_prototypes WHERE id = ?", (spid,))
            conn.commit()
            return 200, {"ok": True}

        if path == "/api/aliases" and method == "POST":
            conn.execute(
                "INSERT INTO part_aliases (original_name, custom_name) VALUES (?, ?)",
                (body.get("original_name", "").strip(), body.get("custom_name", "").strip()),
            )
            conn.commit()
            return 201, {"ok": True}

        if path.startswith("/api/aliases/") and method == "DELETE":
            aid = int(path.split("/")[-1])
            conn.execute("DELETE FROM part_aliases WHERE id = ?", (aid,))
            conn.commit()
            return 200, {"ok": True}

        if path == "/api/seo" and method == "POST":
            conn.execute(
                "INSERT OR REPLACE INTO seo_templates (category, title_template, description_template) VALUES (?, ?, ?)",
                (body.get("category", ""), body.get("title_template", ""), body.get("description_template", "")),
            )
            conn.commit()
            return 200, {"ok": True}

        if path == "/api/channels" and method == "POST":
            ch = body.get("channel", "")
            conn.execute(
                "INSERT OR REPLACE INTO channel_configs (channel, status, account_name, config_json, updated_at) VALUES (?, ?, ?, ?, ?)",
                (ch, body.get("status", "Collegato"), body.get("account_name", ""), json.dumps(body.get("config", {})), _now()),
            )
            conn.commit()
            return 200, {"ok": True}

        if path == "/api/payments" and method == "POST":
            for k in ("payment_paypal_email", "payment_sdd_iban"):
                if k in body:
                    conn.execute("INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)", (k, str(body[k])))
            conn.commit()
            return 200, {"ok": True}

        if path == "/api/billing/pay" and method == "POST":
            bid = int(body.get("id"))
            conn.execute("UPDATE billing_invoices SET status = 'Pagata', attachment_note = ? WHERE id = ?", (body.get("note", "Ricevuta allegata"), bid))
            conn.commit()
            return 200, {"ok": True}

        # ---- Exports ----
        if path == "/api/exports" and method == "POST":
            only_offline = bool(body.get("offline_only"))
            sql = "SELECT * FROM products WHERE is_deleted = 0"
            if only_offline:
                sql += " AND online = 0"
            rows = conn.execute(sql).fetchall()
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            fname = f"export_ricambi_{'offline_' if only_offline else ''}{ts}.csv"
            fpath = os.path.join(EXPORTS_DIR, fname)
            with open(fpath, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow(["Codice", "Cod.Interno", "Titolo", "Marca", "Modello", "Anno", "Targa", "OE", "Quantita", "Prezzo", "Ubicazione", "Online"])
                for r in rows:
                    writer.writerow([r["ricambipro_code"], r["internal_code"], r["title"], r["manufacturer"], r["model"], r["year"], r["plate"], r["oe_code"], r["quantity"], r["price"], r["location"], "Si" if r["online"] else "No"])
            now = _now()
            conn.execute(
                "INSERT INTO exports (name, file_path, requested_at, completed_at, row_count) VALUES (?, ?, ?, ?, ?)",
                (fname, f"/exports/{fname}", now, now, len(rows)),
            )
            conn.commit()
            return 201, {"ok": True, "filename": fname, "rows": len(rows)}

        if path.startswith("/api/exports/") and method == "DELETE":
            eid = int(path.split("/")[-1])
            row = conn.execute("SELECT * FROM exports WHERE id = ?", (eid,)).fetchone()
            if row:
                fp = os.path.join(BASE_DIR, row["file_path"].lstrip("/"))
                if os.path.exists(fp):
                    os.remove(fp)
                conn.execute("DELETE FROM exports WHERE id = ?", (eid,))
                conn.commit()
            return 200, {"ok": True}

        return 404, {"ok": False, "error": "Endpoint non trovato."}
    except Exception as exc:
        return 500, {"ok": False, "error": str(exc)}
    finally:
        conn.close()


def _maybe_save_photo(b64_data: str | None, ext: str = "png") -> str:
    if not b64_data:
        return ""
    if "," in b64_data:
        b64_data = b64_data.split(",", 1)[1]
    safe_ext = "".join(c for c in ext.lower() if c.isalnum()) or "png"
    fname = f"part_{secrets.token_hex(8)}.{safe_ext}"
    fpath = os.path.join(UPLOADS_DIR, fname)
    with open(fpath, "wb") as f:
        f.write(base64.b64decode(b64_data))
    return f"/static/uploads/{fname}"
