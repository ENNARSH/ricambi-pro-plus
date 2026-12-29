"""Database layer and schema/seed management for RicambiPro Plus (local)."""

import hashlib
import os
import secrets
import sqlite3
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ricambipro.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(password: str, salt: str | None = None) -> str:
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, hex_hash = stored.split("$", 1)
    except ValueError:
        return False
    return hash_password(password, salt) == stored


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'Dipendente',
    is_admin INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    perm_products INTEGER NOT NULL DEFAULT 1,
    perm_products_edit INTEGER NOT NULL DEFAULT 1,
    perm_products_prices INTEGER NOT NULL DEFAULT 1,
    perm_documents INTEGER NOT NULL DEFAULT 1,
    perm_documents_edit INTEGER NOT NULL DEFAULT 1,
    perm_documents_prices INTEGER NOT NULL DEFAULT 1,
    last_login TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS locations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    capacity INTEGER NOT NULL DEFAULT 50,
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS vehicles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plate TEXT NOT NULL,
    manufacturer TEXT NOT NULL,
    model TEXT NOT NULL,
    year INTEGER,
    fuel TEXT DEFAULT '',
    displacement TEXT DEFAULT '',
    kw TEXT DEFAULT '',
    engine_code TEXT DEFAULT '',
    vin TEXT DEFAULT '',
    homologation_code TEXT DEFAULT '',
    km INTEGER DEFAULT 0,
    cdr_code TEXT DEFAULT '',
    selected_count INTEGER DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_id INTEGER,
    ricambipro_code TEXT UNIQUE NOT NULL,
    internal_code TEXT DEFAULT '',
    part_code TEXT DEFAULT '',
    oe_code TEXT DEFAULT '',
    alt_code TEXT DEFAULT '',
    other_code TEXT DEFAULT '',
    manufacturer_code TEXT DEFAULT '',
    title TEXT NOT NULL,
    prototype_name TEXT DEFAULT '',
    tipologia TEXT DEFAULT 'Ins. ricambio standard',
    manufacturer TEXT DEFAULT '',
    model TEXT DEFAULT '',
    year INTEGER,
    displacement TEXT DEFAULT '',
    fuel TEXT DEFAULT '',
    plate TEXT DEFAULT '',
    vin TEXT DEFAULT '',
    engine_codes TEXT DEFAULT '',
    engine_code_p5 TEXT DEFAULT '',
    km INTEGER DEFAULT 0,
    kw TEXT DEFAULT '',
    cdr_code TEXT DEFAULT '',
    is_new INTEGER NOT NULL DEFAULT 0,
    quantity INTEGER NOT NULL DEFAULT 1,
    price REAL NOT NULL DEFAULT 0.0,
    shipping_italy REAL NOT NULL DEFAULT 12.0,
    location TEXT DEFAULT '',
    warehouse_location TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    internal_notes TEXT DEFAULT '',
    online INTEGER NOT NULL DEFAULT 1,
    photo_path TEXT DEFAULT '',
    is_deleted INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    created_by TEXT DEFAULT 'gennaro.liguori',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS warehouse_movements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER,
    product_code TEXT NOT NULL,
    product_title TEXT DEFAULT '',
    action_type TEXT NOT NULL,
    from_location TEXT DEFAULT '',
    to_location TEXT DEFAULT '',
    quantity_delta INTEGER DEFAULT 0,
    response_msg TEXT NOT NULL,
    operator TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_number TEXT UNIQUE NOT NULL,
    platform TEXT NOT NULL,
    platform_type INTEGER NOT NULL DEFAULT 1,
    ebay_account TEXT DEFAULT '',
    order_date TEXT NOT NULL,
    buyer_name TEXT NOT NULL,
    buyer_email TEXT DEFAULT '',
    buyer_phone TEXT DEFAULT '',
    billing_address TEXT DEFAULT '',
    shipping_address TEXT DEFAULT '',
    fiscal_code TEXT DEFAULT '',
    vat_number TEXT DEFAULT '',
    sdi_code TEXT DEFAULT '',
    pec TEXT DEFAULT '',
    country TEXT DEFAULT 'Italia',
    payment_method TEXT DEFAULT 'PayPal',
    total REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL DEFAULT 'Da spedire',
    courier TEXT DEFAULT '',
    tracking TEXT DEFAULT '',
    internal_notes TEXT DEFAULT '',
    is_return INTEGER NOT NULL DEFAULT 0,
    return_status TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    product_id INTEGER,
    product_code TEXT DEFAULT '',
    title TEXT NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1,
    unit_price REAL NOT NULL DEFAULT 0.0,
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS billing_invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    issue_date TEXT NOT NULL,
    invoice_number TEXT UNIQUE NOT NULL,
    description TEXT NOT NULL,
    due_date TEXT NOT NULL,
    total REAL NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL DEFAULT 'Inviata',
    attachment_note TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS couriers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    email TEXT DEFAULT '',
    tracking_url TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS shipping_groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    carton TEXT DEFAULT 'Nessun cartone',
    prototypes TEXT DEFAULT '',
    rate_italy REAL DEFAULT 10.0,
    rate_france REAL DEFAULT 22.0,
    rate_germany REAL DEFAULT 20.0,
    rate_spain REAL DEFAULT 24.0
);

CREATE TABLE IF NOT EXISTS shipping_prototypes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prototype_name TEXT UNIQUE NOT NULL,
    rate_italy REAL DEFAULT 12.0,
    rate_france REAL DEFAULT 25.0,
    rate_germany REAL DEFAULT 22.0,
    rate_spain REAL DEFAULT 26.0
);

CREATE TABLE IF NOT EXISTS part_aliases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    original_name TEXT NOT NULL,
    custom_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS seo_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT UNIQUE NOT NULL,
    title_template TEXT NOT NULL,
    description_template TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS channel_configs (
    channel TEXT PRIMARY KEY,
    status TEXT NOT NULL DEFAULT 'Non collegato',
    account_name TEXT DEFAULT '',
    config_json TEXT DEFAULT '{}',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS exports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    requested_at TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    row_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS vin_decodes (
    vin TEXT PRIMARY KEY,
    payload TEXT NOT NULL,
    fetched_at TEXT NOT NULL
);
"""


def init_db():
    conn = get_connection()
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
        _seed_if_empty(conn)
    finally:
        conn.close()


def _seed_if_empty(conn: sqlite3.Connection):
    now = datetime.now()
    now_str = now.strftime("%Y-%m-%d %H:%M:%S")
    today_str = now.strftime("%Y-%m-%d")

    # 1. Users
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        conn.execute(
            """INSERT INTO users (username, password_hash, role, is_admin, is_active,
               perm_products, perm_products_edit, perm_products_prices,
               perm_documents, perm_documents_edit, perm_documents_prices, last_login, created_at)
               VALUES (?, ?, 'Admin', 1, 1, 1, 1, 1, 1, 1, 1, ?, ?)""",
            ("gennaro.liguori", hash_password("ennarsh123"), now_str, now_str),
        )
        conn.execute(
            """INSERT INTO users (username, password_hash, role, is_admin, is_active,
               perm_products, perm_products_edit, perm_products_prices,
               perm_documents, perm_documents_edit, perm_documents_prices, last_login, created_at)
               VALUES (?, ?, 'Dipendente', 0, 1, 1, 1, 0, 1, 0, 0, ?, ?)""",
            ("operatore.magazzino", hash_password("magazzino123"), now_str, now_str),
        )

    # 2. App Settings
    settings = {
        "company_name": "Ecosystem Ricambi S.r.l.",
        "absence_mode": "0",
        "absence_message": "",
        "ebay_seller_level": "Sopra lo standard",
        "payment_paypal_email": "pagamenti@ecosystemricambi.it",
        "payment_sdd_iban": "IT60X0542811101000000123456",
    }
    for k, v in settings.items():
        conn.execute("INSERT OR IGNORE INTO app_settings (key, value) VALUES (?, ?)", (k, v))

    # 3. Locations
    if conn.execute("SELECT COUNT(*) FROM locations").fetchone()[0] == 0:
        locs = [
            ("A1-S01", 60, "Lamierati e paraurti"),
            ("A1-S02", 80, "Fanaleria anteriore e posteriore"),
            ("B2-S01", 100, "Motori, cambi e turbine"),
            ("B2-S02", 120, "Centraline, alternatori, motorini"),
            ("C3-S01", 90, "Interni, airbag, volanti"),
            ("D1-EXT", 40, "Ponte e meccanica pesante"),
        ]
        for name, cap, notes in locs:
            conn.execute(
                "INSERT INTO locations (name, capacity, notes, created_at) VALUES (?, ?, ?, ?)",
                (name, cap, notes, now_str),
            )

    # 4. Vehicles
    if conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 0:
        vehicles = [
            ("FG412KL", "FIAT", "500X (334)", 2018, "Diesel", "1598", "88", "55260384", "ZFA3340000P123456", "OEFI500X18", 74200, "CDR-2026-001", 14, (now - timedelta(days=5)).strftime("%Y-%m-%d %H:%M")),
            ("EY893MN", "VOLKSWAGEN", "GOLF VII (5G1)", 2016, "Diesel", "1598", "81", "CXXB", "WVWZZZAUZGP098765", "OEVWG716", 112500, "CDR-2026-002", 22, (now - timedelta(days=3)).strftime("%Y-%m-%d %H:%M")),
            ("GA105TR", "JEEP", "RENEGADE (BU)", 2020, "Benzina", "999", "88", "55282151", "1C4BU0000LP654321", "OEJP2020", 43100, "CDR-2026-003", 9, (now - timedelta(days=1)).strftime("%Y-%m-%d %H:%M")),
        ]
        for v in vehicles:
            conn.execute(
                """INSERT INTO vehicles (plate, manufacturer, model, year, fuel, displacement, kw,
                   engine_code, vin, homologation_code, km, cdr_code, selected_count, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                v,
            )

    # 5. Products
    if conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        products = [
            (1, "RP-100421", "INT-001", "FR-500X-DX", "51951478", "519514780", "Faro Proiettore Anteriore Destro FIAT 500X 2018", "Faro anteriore destro", "Ins. con allestimento", "FIAT", "500X (334)", 2018, "1598", "Diesel", "FG412KL", "ZFA3340000P123456", "55260384", "55260384", 74200, "88", "CDR-2026-001", 0, 1, 185.00, 14.0, "A1-S02", "Scaffale Fari", "Originale Magneti Marelli, attacchi integri", "", 1, 0, None, "gennaro.liguori", f"{today_str} 09:15:00"),
            (1, "RP-100422", "INT-002", "PA-500X-ANT", "735601234", "", "Paraurti Anteriore FIAT 500X 2018 Grigio", "Paraurti anteriore", "Ins. ricambio standard", "FIAT", "500X (334)", 2018, "1598", "Diesel", "FG412KL", "ZFA3340000P123456", "55260384", "55260384", 74200, "88", "CDR-2026-001", 0, 1, 210.00, 28.0, "A1-S01", "Scaffale Paraurti", "Piccolo graffio lato sx", "", 1, 0, None, "gennaro.liguori", f"{today_str} 09:40:00"),
            (2, "RP-100423", "INT-003", "TUR-GOLF7", "04L253016H", "04L253016HX", "Turbina Turbocompressore VW GOLF VII 1.6 TDI CXXB", "Turbina", "Ins. da codice", "VOLKSWAGEN", "GOLF VII (5G1)", 2016, "1598", "Diesel", "EY893MN", "WVWZZZAUZGP098765", "CXXB", "CXXB", 112500, "81", "CDR-2026-002", 0, 1, 320.00, 15.0, "B2-S01", "Zona Motori", "Testata al banco, zero gioco girante", "", 1, 0, None, "gennaro.liguori", (now - timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S")),
            (2, "RP-100424", "INT-004", "ALT-GOLF7", "03L903023F", "", "Alternatore Bosch 140A VW GOLF VII 1.6 TDI", "Alternatore", "Ins. ricambio standard", "VOLKSWAGEN", "GOLF VII (5G1)", 2016, "1598", "Diesel", "EY893MN", "WVWZZZAUZGP098765", "CXXB", "CXXB", 112500, "81", "CDR-2026-002", 0, 2, 95.00, 12.0, "B2-S02", "Scaffale Elettrico", "Funzionante 100%", "", 1, 0, None, "operatore.magazzino", (now - timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S")),
            (3, "RP-100425", "INT-005", "AIR-REN-VOL", "735654321", "", "Kit Airbag Volante + Cruscotto JEEP RENEGADE 2020", "Kit airbag", "Ins. ricambi da auto completa", "JEEP", "RENEGADE (BU)", 2020, "999", "Benzina", "GA105TR", "1C4BU0000LP654321", "55282151", "55282151", 43100, "88", "CDR-2026-003", 0, 1, 590.00, 25.0, "C3-S01", "Armadio Airbag", "Completo di centralina", "", 0, 0, None, "gennaro.liguori", (now - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")),
            (3, "RP-100426", "INT-006", "SPEC-REN-SX", "735611999", "", "Specchietto Retrovisore Sinistro Elettrico JEEP RENEGADE", "Specchietto sinistro", "Ins. ricambio standard", "JEEP", "RENEGADE (BU)", 2020, "999", "Benzina", "GA105TR", "1C4BU0000LP654321", "55282151", "55282151", 43100, "88", "CDR-2026-003", 0, 1, 110.00, 10.0, "A1-S02", "Scaffale Specchi", "7 pin richiudibile", "", 1, 0, None, "operatore.magazzino", (now - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")),
            (2, "RP-100410", "INT-007", "POMPA-ABS-G7", "5Q0614517BP", "", "Centralina Pompa ABS VW GOLF VII 2016", "Pompa ABS", "Ins. da codice", "VOLKSWAGEN", "GOLF VII (5G1)", 2016, "1598", "Diesel", "EY893MN", "", "CXXB", "CXXB", 112500, "81", "CDR-2026-002", 0, 1, 145.00, 12.0, "B2-S02", "Scaffale Elettrico", "Scaricato per reso/test", "", 0, 1, (now - timedelta(days=3)).strftime("%Y-%m-%d %H:%M:%S"), "gennaro.liguori", (now - timedelta(days=10)).strftime("%Y-%m-%d %H:%M:%S")),
        ]
        for p in products:
            conn.execute(
                """INSERT INTO products (
                   vehicle_id, ricambipro_code, internal_code, part_code, oe_code, alt_code,
                   title, prototype_name, tipologia, manufacturer, model, year, displacement, fuel,
                   plate, vin, engine_codes, engine_code_p5, km, kw, cdr_code, is_new, quantity,
                   price, shipping_italy, location, warehouse_location, notes, internal_notes,
                   online, is_deleted, deleted_at, created_by, created_at, updated_at
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*p, p[-1]),
            )

    # 6. Warehouse movements
    if conn.execute("SELECT COUNT(*) FROM warehouse_movements").fetchone()[0] == 0:
        conn.execute(
            """INSERT INTO warehouse_movements (product_id, product_code, product_title, action_type, from_location, to_location, quantity_delta, response_msg, operator, created_at)
               VALUES (1, 'RP-100421', 'Faro Proiettore Anteriore Destro FIAT 500X 2018', 'Immagazzinamento massivo', '', 'A1-S02', 1, 'Assegnato a ubicazione A1-S02', 'gennaro.liguori', ?)""",
            (now_str,),
        )

    # 7. Orders & Items
    if conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0:
        orders = [
            ("EB-2026-8841", "Gest-eBay", 1, "ecosystem_ricambi_usati", f"{today_str} 10:12", "Marco Bellini", "marco.bellini@example.it", "+39 333 1122334", "Via Roma 45, 20121 Milano (MI)", "Via Roma 45, 20121 Milano (MI)", "BLLMCR85A01F205X", "", "", "", "Italia", "PayPal", 199.00, "Da spedire", "", "", "Cliente chiede imballo doppio", 0, "", now_str),
            ("RP-2026-3109", "RicambiPro", 1, "", (now - timedelta(days=1)).strftime("%Y-%m-%d 16:45"), "Autofficina Rossi Snc", "info@officinarossi.it", "+39 081 5544332", "Via Nazionale 120, 80143 Napoli (NA)", "Via Nazionale 120, 80143 Napoli (NA)", "", "07482910631", "M5UXCR1", "officinarossi@pec.it", "Italia", "Bonifico / Carta", 335.00, "Da spedire", "GLS", "", "Richiesta fattura elettronica", 0, "", now_str),
            ("OV-2026-5520", "Ovoko", 5, "", (now - timedelta(days=2)).strftime("%Y-%m-%d 11:20"), "Lukas Weber", "l.weber@example.de", "+49 171 9988776", "Hauptstrasse 12, 80331 München", "Hauptstrasse 12, 80331 München", "", "", "", "", "Germania", "Ovoko Pay", 120.00, "Spedito", "DHL", "DHL994817263DE", "", 0, "", now_str),
            ("SB-2026-1092", "Subito.it", 7, "", (now - timedelta(days=4)).strftime("%Y-%m-%d 09:05"), "Luca Esposito", "luca.esp@example.it", "+39 347 7788990", "Corso Umberto 88, 03043 Cassino (FR)", "Corso Umberto 88, 03043 Cassino (FR)", "", "", "", "", "Italia", "TuttoSubito", 107.00, "In attesa", "Bartolini", "", "Ritiro previsto domani", 0, "", now_str),
            ("EB-2026-8790", "Gest-eBay", 4, "ecosystem_cassino", (now - timedelta(days=6)).strftime("%Y-%m-%d 14:30"), "Giulia Conti", "giulia.conti@example.it", "+39 320 4455667", "Via Verdi 9, 10124 Torino (TO)", "Via Verdi 9, 10124 Torino (TO)", "", "", "", "", "Italia", "PayPal", 157.00, "Reso richiesto", "SDA", "SDA11223344", "Cliente segnala codice errato", 1, "In attesa di rientro", now_str),
        ]
        for o in orders:
            cur = conn.execute(
                """INSERT INTO orders (
                   order_number, platform, platform_type, ebay_account, order_date,
                   buyer_name, buyer_email, buyer_phone, billing_address, shipping_address,
                   fiscal_code, vat_number, sdi_code, pec, country, payment_method,
                   total, status, courier, tracking, internal_notes, is_return, return_status, created_at
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                o,
            )
            oid = cur.lastrowid
            if o[0] == "EB-2026-8841":
                conn.execute("INSERT INTO order_items (order_id, product_id, product_code, title, quantity, unit_price) VALUES (?, 1, 'RP-100421', 'Faro Proiettore Anteriore Destro FIAT 500X 2018', 1, 185.00)", (oid,))
            elif o[0] == "RP-2026-3109":
                conn.execute("INSERT INTO order_items (order_id, product_id, product_code, title, quantity, unit_price) VALUES (?, 3, 'RP-100423', 'Turbina Turbocompressore VW GOLF VII 1.6 TDI CXXB', 1, 320.00)", (oid,))
            elif o[0] == "OV-2026-5520":
                conn.execute("INSERT INTO order_items (order_id, product_id, product_code, title, quantity, unit_price) VALUES (?, 4, 'RP-100424', 'Alternatore Bosch 140A VW GOLF VII 1.6 TDI', 1, 95.00)", (oid,))
            elif o[0] == "SB-2026-1092":
                conn.execute("INSERT INTO order_items (order_id, product_id, product_code, title, quantity, unit_price) VALUES (?, 6, 'RP-100426', 'Specchietto Retrovisore Sinistro Elettrico JEEP RENEGADE', 1, 110.00)", (oid,))
            elif o[0] == "EB-2026-8790":
                conn.execute("INSERT INTO order_items (order_id, product_id, product_code, title, quantity, unit_price) VALUES (?, 7, 'RP-100410', 'Centralina Pompa ABS VW GOLF VII 2016', 1, 145.00)", (oid,))

    # 8. Billing invoices
    if conn.execute("SELECT COUNT(*) FROM billing_invoices").fetchone()[0] == 0:
        conn.execute("INSERT INTO billing_invoices (issue_date, invoice_number, description, due_date, total, status) VALUES ('2026-12-01', 'FT-2026-1201', 'Canone mensile RPM PLUS + Commissioni rete RicambiPro', '2026-12-15', 149.00, 'Pagata')")
        conn.execute("INSERT INTO billing_invoices (issue_date, invoice_number, description, due_date, total, status) VALUES ('2026-12-20', 'FT-2026-1245', 'Riepilogo commissioni vendite dicembre 2026', '2027-01-05', 84.50, 'Inviata')")

    # 9. Couriers
    if conn.execute("SELECT COUNT(*) FROM couriers").fetchone()[0] == 0:
        couriers = [
            ("GLS", "supporto@gls-italy.com", "https://www.gls-italy.com/it/servizi-per-destinatari/ricerca-spedizione?match="),
            ("Bartolini (BRT)", "assistenza@brt.it", "https://vas.brt.it/vas/sped_numspe_par.htm?Ession="),
            ("SDA", "info@sda.it", "https://www.sda.it/wps/portal/Servizi_online/dettaglio-spedizione?locale=it&tracing.letteraVettura="),
            ("DHL", "italy.cs@dhl.com", "https://www.dhl.com/it-it/home/tracking.html?tracking-id="),
            ("Poste Italiane", "assistenza@posteitaliane.it", "https://www.poste.it/cerca/index.html#/risultati-spedizioni/"),
            ("UPS", "help@ups.com", "https://www.ups.com/track?tracknum="),
            ("TNT", "customercare@tnt.it", "https://www.tnt.it/tracking/Tracking.do"),
        ]
        for c in couriers:
            conn.execute("INSERT INTO couriers (name, email, tracking_url) VALUES (?, ?, ?)", c)

    # 10. Shipping groups & prototypes
    if conn.execute("SELECT COUNT(*) FROM shipping_groups").fetchone()[0] == 0:
        conn.execute("INSERT INTO shipping_groups (name, carton, prototypes, rate_italy, rate_france, rate_germany, rate_spain) VALUES ('Piccoli ricambi / Elettronica', 'Cartone S (30x20x15)', 'Centralina, Alternatore, Specchietto', 10.0, 20.0, 18.0, 22.0)")
        conn.execute("INSERT INTO shipping_groups (name, carton, prototypes, rate_italy, rate_france, rate_germany, rate_spain) VALUES ('Fanaleria e Paraurti', 'Cartone L (120x45x40)', 'Faro anteriore, Paraurti anteriore', 18.0, 35.0, 32.0, 38.0)")
        conn.execute("INSERT INTO shipping_groups (name, carton, prototypes, rate_italy, rate_france, rate_germany, rate_spain) VALUES ('Motori e Cambi (Bancale)', 'Bancale EPAL', 'Motore completo, Cambio manuale, Turbina', 65.0, 120.0, 110.0, 130.0)")

    if conn.execute("SELECT COUNT(*) FROM shipping_prototypes").fetchone()[0] == 0:
        conn.execute("INSERT INTO shipping_prototypes (prototype_name, rate_italy, rate_france, rate_germany, rate_spain) VALUES ('Faro anteriore destro', 14.0, 26.0, 24.0, 28.0)")
        conn.execute("INSERT INTO shipping_prototypes (prototype_name, rate_italy, rate_france, rate_germany, rate_spain) VALUES ('Turbina', 15.0, 28.0, 25.0, 30.0)")

    # 11. Part aliases
    if conn.execute("SELECT COUNT(*) FROM part_aliases").fetchone()[0] == 0:
        conn.execute("INSERT INTO part_aliases (original_name, custom_name) VALUES ('Faro anteriore destro', 'Proiettore Ant. DX')")
        conn.execute("INSERT INTO part_aliases (original_name, custom_name) VALUES ('Turbina', 'Turbocompressore')")

    # 12. SEO templates
    if conn.execute("SELECT COUNT(*) FROM seo_templates").fetchone()[0] == 0:
        cats = [
            ("Motore", "{NOME_RICAMBIO} {MARCA} {MODELLO} {CILINDRATA} {ALIMENTAZIONE} Cod. {CODICE_MOTORE} {CODICE_OE}", "Ricambio usato testato: {NOME_RICAMBIO} per {MARCA} {MODELLO} ({ANNO}). Codice motore: {CODICE_MOTORE}. Codice OE: {CODICE_OE}. Chilometri: {KM}. {NOTE}"),
            ("Cambio e Trasmissioni", "{NOME_RICAMBIO} {MARCA} {MODELLO} {ANNO} Cod. {CODICE_RICAMBIO}", "Cambio / trasmissione originale per {MARCA} {MODELLO}. Codice OE: {CODICE_OE}. {NOTE}"),
            ("Parte Anteriore Frontale", "{NOME_RICAMBIO} {MARCA} {MODELLO} {ANNO} Orig. {CODICE_OE}", "{NOME_RICAMBIO} originale per {MARCA} {MODELLO} anno {ANNO}. Verificare codice OE {CODICE_OE} prima dell'acquisto. {NOTE}"),
            ("Carrozzeria DX/SX", "{NOME_RICAMBIO} {MARCA} {MODELLO} {ANNO}", "{NOME_RICAMBIO} in buone condizioni per {MARCA} {MODELLO} ({ANNO}). {NOTE}"),
            ("Interni & Airbag", "{NOME_RICAMBIO} {MARCA} {MODELLO} {ANNO} {CODICE_OE}", "{NOME_RICAMBIO} per {MARCA} {MODELLO}. Codice originale: {CODICE_OE}. {NOTE}"),
        ]
        for c in cats:
            conn.execute("INSERT INTO seo_templates (category, title_template, description_template) VALUES (?, ?, ?)", c)

    # 13. Channel configs
    if conn.execute("SELECT COUNT(*) FROM channel_configs").fetchone()[0] == 0:
        channels = [
            ("ebay", "Collegato (Locale)", "ecosystem_ricambi_usati", '{"accounts": ["ecosystem_ricambi_usati", "ecosystem_cassino"], "oauth": "Attivo (simulato locale)"}'),
            ("subito", "Attivo (4/4 deleghe)", "ecosystem@ricambi.it", '{"rules": "Pubblicazione automatica sopra 30 EUR"}'),
            ("ovoko", "Collegato", "ecosystem_ovoko", '{"url": "https://rrr.lt/", "username": "ecosystem_ovoko"}'),
            ("alibaba", "Non collegato", "", '{"partnership": "Disponibile su richiesta"}'),
        ]
        for ch in channels:
            conn.execute("INSERT INTO channel_configs (channel, status, account_name, config_json, updated_at) VALUES (?, ?, ?, ?, ?)", (*ch, now_str))

    conn.commit()
