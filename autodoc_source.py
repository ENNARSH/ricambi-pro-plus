"""Integrazione veicoli reale per RicambiPro Plus.

Fonti effettive (verificate, senza API key):
  - NHTSA vPIC API (usa.epa/nhtsa, gratuita): decodifica VIN -> casa, modello,
    anno, motore, cilindrata, carburante, carrozzeria, tipo di cambio.
  - Autodoc: NON ha API pubblica e NON cerca per targa (il loro flusso è
    marca/modello/motore o VIN). Qui usiamo i deep link verso il loro catalogo
    (ricerca per codice OE, categorie, veicolo) aperti nel pannello.
  - Targa: nessuna fonte italiana gratuita esiste (dati PRA/ACI a pagamento
    tramite rivenditori tipo Infocar). Usiamo la cache locale: ogni veicolo
    inserito in magazzino (tabella vehicles) diventa una voce targa->veicolo
    consultabile istantaneamente.
"""

import json
import urllib.parse
import urllib.request

NHTSA_DECODE_URL = "https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVin/{vin}?format=json"
AUTODOC_BASE = "https://www.autodoc.it"

# Mappatura campi NHTSA (nomi reali restituiti da DecodeVin) -> schema RicambiPro
_NHTSA_FIELDS = {
    "Make": "manufacturer",
    "Model": "model",
    "Model Year": "year",
    "Engine Model": "engine_code",
    "Displacement (CC)": "displacement",
    "Displacement (L)": "displacement_l",
    "Fuel Type - Primary": "fuel",
    "Fuel Type - Secondary": "fuel_secondary",
    "Engine Number of Cylinders": "cylinders",
    "Drive Type": "drive",
    "Body Class": "body",
    "Doors": "doors",
    "Trim": "trim",
    "Series": "series",
    "Vehicle Type": "vehicle_type",
    "Plant City": "plant_city",
    "Plant Country": "plant_country",
}

_FUEL_IT = {
    "GASOLINE": "Benzina", "DIESEL": "Diesel", "ELECTRIC": "Elettrico",
    "GASOLINE/ELECTRIC": "Ibrido", "HYBRID": "Ibrido", "Diesel": "Diesel",
}

# Campi interni NHTSA da scartare (rumore)
_NHTSA_SKIP = {"Error Code", "Error Text"}


def _http_get_json(url: str, timeout: int = 15):
    req = urllib.request.Request(url, headers={"User-Agent": "RicambiProPlus/1.0 (locale)"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def decode_vin(vin: str, conn=None) -> dict:
    """Decodifica un VIN via NHTSA vPIC (con cache SQLite se conn fornita)."""
    vin = (vin or "").strip().upper()
    if len(vin) < 6:
        return {"ok": False, "error": "VIN troppo corto (min 6 caratteri)."}
    if conn is not None:
        row = conn.execute("SELECT payload FROM vin_decodes WHERE vin = ?", (vin,)).fetchone()
        if row:
            try:
                cached = json.loads(row["payload"])
                cached["cached"] = True
                return cached
            except Exception:
                pass
    try:
        data = _http_get_json(NHTSA_DECODE_URL.format(vin=urllib.parse.quote(vin)))
    except Exception as exc:  # rete assente, timeout, 5xx
        return {"ok": False, "error": f"Servizio NHTSA non raggiungibile: {exc}"}

    raw = {item.get("Variable"): (item.get("Value") or "").strip()
           for item in data.get("Results", []) if item.get("Variable") not in _NHTSA_SKIP}
    veh = {"vin": vin, "ok": True, "source": "NHTSA vPIC (gratuita)"}
    for nhtsa_key, local_key in _NHTSA_FIELDS.items():
        val = raw.get(nhtsa_key, "")
        if val and val.upper() not in ("NOT APPLICABLE", "NULL"):
            veh[local_key] = val
    if "year" in veh and str(veh["year"]).isdigit():
        veh["year"] = int(veh["year"])
    # cilindrata: preferisci cc su litri (es. "1500.0" -> 1500)
    if veh.get("displacement"):
        try:
            veh["displacement"] = str(int(float(veh["displacement"])))
        except ValueError:
            pass
    elif veh.get("displacement_l"):
        try:
            veh["displacement"] = str(int(float(veh["displacement_l"]) * 1000))
        except ValueError:
            pass
    # carburante in italiano
    if veh.get("fuel"):
        veh["fuel"] = _FUEL_IT.get(veh["fuel"].upper(), veh["fuel"].capitalize())
    if not veh.get("manufacturer"):
        veh["ok"] = False
        veh["error"] = "VIN non riconosciuto dal database NHTSA (tenti con un VIN completo a 17 caratteri)."
    if conn is not None and veh.get("ok"):
        from datetime import datetime
        conn.execute(
            "INSERT OR REPLACE INTO vin_decodes (vin, payload, fetched_at) VALUES (?, ?, ?)",
            (vin, json.dumps(veh), datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
    return veh


def lookup_plate_cached(conn, plate: str):
    """Cache locale targa->veicolo: cerca nei veicoli già inseriti in magazzino."""
    plate = (plate or "").strip().upper()
    if not plate:
        return None
    row = conn.execute(
        "SELECT * FROM vehicles WHERE UPPER(plate) = ? ORDER BY id DESC LIMIT 1", (plate,)
    ).fetchone()
    if not row:
        return None
    return {
        "plate": row["plate"],
        "manufacturer": row["manufacturer"],
        "model": row["model"],
        "year": row["year"],
        "fuel": row["fuel"],
        "displacement": row["displacement"],
        "kw": row["kw"],
        "engine_code": row["engine_code"],
        "vin": row["vin"],
        "homologation_code": row["homologation_code"],
    }


def autodoc_links(query: str) -> dict:
    """Deep link verso il catalogo Autodoc per una ricerca (codice OE, nome parte, veicolo)."""
    q = (query or "").strip()
    if not q:
        return {"ok": False, "error": "Query vuota."}
    enc = urllib.parse.quote(q)
    return {
        "ok": True,
        "query": q,
        "search": f"{AUTODOC_BASE}/?s={enc}",
        "parts_by_vehicle": f"{AUTODOC_BASE}/car-parts/oil-filter",  # categoria es. da/browse
        "oe_search": f"{AUTODOC_BASE}/?s={enc}",
        "note": "Autodoc non espone API pubblica: link diretti al loro catalogo (cerca per OE o nome ricambio).",
    }