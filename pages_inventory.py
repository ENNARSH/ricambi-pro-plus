"""Inventory, Infocar, quick load, search, edit, trash, and warehouse pages."""

from datetime import datetime
import html

from db import get_connection
from pages_layout import ESC, FUEL_OPTIONS, render_layout

INFOCAR_CATEGORIES = [
    ("Lamierati esterni/interni", ["Cofano anteriore", "Parafango anteriore DX", "Parafango anteriore SX", "Porta anteriore DX", "Porta anteriore SX", "Portellone posteriore"]),
    ("Fanaleria", ["Faro anteriore destro", "Faro anteriore sinistro", "Fanale posteriore destro", "Fanale posteriore sinistro"]),
    ("Paraurti", ["Paraurti anteriore", "Paraurti posteriore", "Griglia radiatore"]),
    ("Motore e cambio", ["Motore completo", "Turbina", "Alternatore", "Motorino avviamento", "Cambio manuale", "Cambio automatico"]),
    ("Impianto frenante & Sospensioni", ["Pompa ABS", "Pinza freno anteriore DX", "Ammortizzatore anteriore", "Scatola sterzo"]),
    ("Interni & Sicurezza", ["Kit airbag", "Volante", "Cruscotto", "Sedile anteriore", "Specchietto sinistro", "Specchietto destro"]),
]

COMMON_PROTOTYPES = [
    "Faro anteriore destro", "Faro anteriore sinistro", "Fanale posteriore destro", "Fanale posteriore sinistro",
    "Paraurti anteriore", "Paraurti posteriore", "Cofano anteriore", "Parafango anteriore DX",
    "Porta anteriore DX", "Portellone posteriore", "Specchietto sinistro", "Specchietto destro",
    "Motore completo", "Turbina", "Alternatore", "Motorino avviamento", "Compressore clima",
    "Cambio manuale", "Pompa ABS", "Centralina motore", "Kit airbag", "Volante", "Scatola sterzo",
    "Radiatore acqua", "Intercooler", "Alzacristalli anteriore",
]


def render_infocar_add(user: dict, query: dict) -> str:
    conn = get_connection()
    try:
        action = query.get("action", [""])[0]
        r_id = query.get("r", [""])[0]
        if action == "search" and r_id.isdigit():
            veh = conn.execute("SELECT * FROM vehicles WHERE id = ?", (int(r_id),)).fetchone()
            if veh:
                return _render_infocar_parts_picker(user, dict(veh), conn)
        q = (query.get("q", [""])[0] or "").strip()
        sql = "SELECT v.*, (SELECT COUNT(*) FROM products p WHERE p.vehicle_id = v.id AND p.is_deleted=0) AS loaded_cnt FROM vehicles v WHERE 1=1"
        params = []
        if q:
            sql += " AND (v.plate LIKE ? OR v.manufacturer LIKE ? OR v.model LIKE ?)"
            like = f"%{q}%"
            params.extend([like, like, like])
        sql += " ORDER BY v.id DESC"
        vehicles = conn.execute(sql, params).fetchall()
    finally:
        conn.close()

    rows = ""
    for v in vehicles:
        rows += f"""
        <tr>
          <td><strong>{ESC(v['plate'])}</strong></td>
          <td>{ESC(v['manufacturer'])} {ESC(v['model'])}</td>
          <td>{v['year'] or '-'}</td>
          <td>{v['selected_count']}</td>
          <td><span class="badge badge-green">{v['loaded_cnt']}</span></td>
          <td>{ESC(v['created_at'])}</td>
          <td style="white-space:nowrap;">
            <a class="btn btn-sm btn-primary" href="/pannello/index.php?m=products&v=add&action=search&r={v['id']}">Inserisci</a>
            <button class="btn btn-sm btn-outline" onclick="alert('Targa: {ESC(v['plate'])}\\nTelaio: {ESC(v['vin'])}\\nCod.Motore: {ESC(v['engine_code'])}')">Consulta</button>
            <button class="btn btn-sm btn-danger" onclick="delVehicle({v['id']})">🗑</button>
          </td>
        </tr>"""
    if not rows:
        rows = '<tr><td colspan="7" style="text-align:center;">Nessun veicolo presente.</td></tr>'

    content = f"""
    <div class="page-header">
      <h1 class="page-title">Inserisci con Infocar</h1>
      <a class="btn btn-outline" href="/pannello/index.php?m=warehouse&v=quickLoadNew">Passa a Inserimento standard</a>
    </div>

    <div class="row">
      <div class="col-md-3">
        <div class="panel">
          <div class="panel-heading">Inserisci targa</div>
          <div class="panel-body">
            <div class="form-group">
              <input id="ic-plate" class="form-control" placeholder="es. AB123CD o FG412KL">
            </div>
            <button class="btn btn-primary" onclick="lookupPlate()">Cerca risultati</button>
          </div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="panel">
          <div class="panel-heading">Cerca veicoli inseriti</div>
          <div class="panel-body">
            <form method="GET" action="/pannello/index.php">
              <input type="hidden" name="m" value="products">
              <input type="hidden" name="v" value="add">
              <div class="form-group">
                <input class="form-control" name="q" value="{ESC(q)}" placeholder="Nome veicolo o targa">
              </div>
              <button class="btn btn-outline-blue" type="submit">Cerca risultati</button>
            </form>
          </div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="panel">
          <div class="panel-heading">Cod. omologazione (K)</div>
          <div class="panel-body">
            <div class="form-group">
              <input id="ic-hom" class="form-control" placeholder="Voce (K) libretto">
            </div>
            <button class="btn btn-outline-blue" onclick="lookupHom()">Cerca risultati</button>
          </div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="panel">
          <div class="panel-heading">Inserimento manuale</div>
          <div class="panel-body">
            <p style="font-size:12.5px;color:#636e72;margin-top:0;">Inserisci un veicolo senza targa nel catalogo locale.</p>
            <button class="btn btn-success" onclick="openModal('modal-new-vehicle')">+ Nuovo veicolo manuale</button>
          </div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="panel" style="border-left:3px solid #0984e3;">
          <div class="panel-heading">🔎 Decodifica VIN (NHTSA reale)</div>
          <div class="panel-body">
            <div class="form-group">
              <input id="ic-vin" class="form-control" placeholder="es. ZFA19800005ABCDEF" maxlength="17">
            </div>
            <button class="btn btn-outline-blue" onclick="decodeVin()">Decodifica telaio</button>
            <p style="font-size:11.5px;color:#636e72;margin:8px 0 0;">Database USA gratuito NHTSA vPIC: casa, modello, anno, motore, cilindrata, carburante. I VIN europei sono spesso decodificabili solo parzialmente.</p>
          </div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="panel" style="border-left:3px solid #e17055;">
          <div class="panel-heading">🛒 Cerca su Autodoc</div>
          <div class="panel-body">
            <div class="form-group">
              <input id="ic-adq" class="form-control" placeholder="Codice OE o nome ricambio">
            </div>
            <button class="btn btn-outline" onclick="autodocSearch()">Apri su Autodoc</button>
            <p style="font-size:11.5px;color:#636e72;margin:8px 0 0;">Autodoc non ha API pubblica né ricerca targa: link diretto al loro catalogo per OE/nome parte.</p>
          </div>
        </div>
      </div>
    </div>

    <div class="panel">
      <div class="panel-heading">Veicoli inseriti</div>
      <div class="panel-body">
        <div class="table-wrap">
          <table class="rp-table">
            <thead>
              <tr><th>Targa</th><th>Auto</th><th>Anno</th><th>Totale selezionati</th><th>Totale caricati</th><th>Data</th><th>Azioni</th></tr>
            </thead>
            <tbody>{rows}</tbody>
          </table>
        </div>
      </div>
    </div>

    <div id="modal-new-vehicle" class="modal-backdrop">
      <div class="modal-box">
        <div class="modal-header"><span>Registra Veicolo</span><button class="btn btn-sm" onclick="closeModal('modal-new-vehicle')">✕</button></div>
        <div class="modal-body">
          <div class="row">
            <div class="col-md-6 form-group"><label>Targa</label><input id="nv-plate" class="form-control" placeholder="AB123CD"></div>
            <div class="col-md-6 form-group"><label>Marca</label><input id="nv-man" class="form-control" placeholder="FIAT"></div>
            <div class="col-md-6 form-group"><label>Modello</label><input id="nv-mod" class="form-control" placeholder="500X"></div>
            <div class="col-md-6 form-group"><label>Anno</label><input id="nv-year" type="number" class="form-control" value="2019"></div>
            <div class="col-md-6 form-group"><label>Alimentazione</label><input id="nv-fuel" class="form-control" value="Diesel"></div>
            <div class="col-md-6 form-group"><label>Cilindrata</label><input id="nv-disp" class="form-control" value="1598"></div>
            <div class="col-md-6 form-group"><label>Cod. Motore</label><input id="nv-eng" class="form-control"></div>
            <div class="col-md-6 form-group"><label>Telaio (VIN)</label><input id="nv-vin" class="form-control"></div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" onclick="closeModal('modal-new-vehicle')">Annulla</button>
          <button class="btn btn-primary" onclick="saveVehicle()">Salva veicolo</button>
        </div>
      </div>
    </div>

    <script>
      async function lookupPlate() {{
        const plate = document.getElementById('ic-plate').value.trim();
        if (!plate) return showToast('Inserisci una targa', 'error');
        const res = await apiCall('/api/vehicles/lookup', 'POST', {{ plate }});
        document.getElementById('nv-plate').value = res.vehicle.plate || plate;
        document.getElementById('nv-man').value = res.vehicle.manufacturer || '';
        document.getElementById('nv-mod').value = res.vehicle.model || '';
        document.getElementById('nv-year').value = res.vehicle.year || 2020;
        document.getElementById('nv-fuel').value = res.vehicle.fuel || '';
        document.getElementById('nv-disp').value = res.vehicle.displacement || '';
        document.getElementById('nv-eng').value = res.vehicle.engine_code || '';
        openModal('modal-new-vehicle');
      }}
      async function lookupHom() {{
        const hom = document.getElementById('ic-hom').value.trim();
        const res = await apiCall('/api/vehicles/lookup', 'POST', {{ homologation_code: hom }});
        document.getElementById('nv-plate').value = res.vehicle.plate || '';
        document.getElementById('nv-man').value = res.vehicle.manufacturer || '';
        document.getElementById('nv-mod').value = res.vehicle.model || '';
        openModal('modal-new-vehicle');
      }}
      async function decodeVin() {{
        const vin = document.getElementById('ic-vin').value.trim();
        if (!vin) return showToast('Inserisci un telaio VIN', 'error');
        showToast('Decodifica VIN in corso (NHTSA)...', 'info');
        let res;
        try {{ res = await apiCall('/api/vehicles/decode_vin', 'POST', {{ vin }}); }}
        catch (e) {{ return showToast(e.message || 'VIN non trovato', 'error'); }}
        document.getElementById('nv-plate').value = document.getElementById('ic-plate').value.trim() || '';
        document.getElementById('nv-vin').value = res.vin || vin;
        document.getElementById('nv-man').value = res.manufacturer || '';
        document.getElementById('nv-mod').value = res.model || '';
        document.getElementById('nv-year').value = res.year || '';
        document.getElementById('nv-fuel').value = res.fuel || '';
        document.getElementById('nv-disp').value = res.displacement || '';
        document.getElementById('nv-eng').value = res.engine_code || '';
        let extra = [];
        if (res.body) extra.push('Carrozzeria: ' + res.body);
        if (res.drive) extra.push('Trazione: ' + res.drive);
        if (res.plant_city) extra.push('Stabilimento: ' + res.plant_city + ' ' + (res.plant_country || ''));
        showToast('Veicolo decodificato' + (extra.length ? ' — ' + extra.join(' · ') : ''), 'success');
        openModal('modal-new-vehicle');
      }}
      async function autodocSearch() {{
        const q = document.getElementById('ic-adq').value.trim();
        if (!q) return showToast('Inserisci un codice OE o nome ricambio', 'error');
        try {{
          const res = await apiCall('/api/autodoc/links?q=' + encodeURIComponent(q), 'GET');
          if (res.ok && res.search) window.open(res.search, '_blank');
          else showToast(res.error || 'Errore Autodoc', 'error');
        }} catch (e) {{ showToast(e.message || 'Errore Autodoc', 'error'); }}
      }}
      async function saveVehicle() {{
        await apiCall('/api/vehicles', 'POST', {{
          plate: document.getElementById('nv-plate').value,
          manufacturer: document.getElementById('nv-man').value,
          model: document.getElementById('nv-mod').value,
          year: document.getElementById('nv-year').value,
          fuel: document.getElementById('nv-fuel').value,
          displacement: document.getElementById('nv-disp').value,
          engine_code: document.getElementById('nv-eng').value,
          vin: document.getElementById('nv-vin').value
        }});
        location.reload();
      }}
      async function delVehicle(id) {{
        if (!confirm('Eliminare questo veicolo dalla lista?')) return;
        await apiCall('/api/vehicles/' + id, 'DELETE');
        location.reload();
      }}
    </script>
    """
    return render_layout("Inserisci con Infocar", "insert", user, content)


def _render_infocar_parts_picker(user: dict, veh: dict, conn) -> str:
    locs = conn.execute("SELECT name FROM locations ORDER BY name").fetchall()
    loc_opts = "".join(f'<option value="{ESC(l["name"])}">{ESC(l["name"])}</option>' for l in locs)
    cats_html = ""
    for cat, items in INFOCAR_CATEGORIES:
        cbs = "".join(
            f'<label style="display:flex;align-items:center;gap:6px;margin-bottom:5px;font-weight:400;"><input type="checkbox" class="ic-part-cb" value="{ESC(it)}"> {ESC(it)}</label>'
            for it in items
        )
        cats_html += f"""
        <div class="col-md-4">
          <div class="panel">
            <div class="panel-heading">{ESC(cat)}</div>
            <div class="panel-body">{cbs}</div>
          </div>
        </div>"""

    content = f"""
    <div class="page-header">
      <h1 class="page-title">Seleziona ricambi da {ESC(veh['manufacturer'])} {ESC(veh['model'])} ({ESC(veh['plate'])})</h1>
      <a class="btn btn-outline" href="/pannello/index.php?m=products&v=add">← Torna ai veicoli</a>
    </div>
    <div class="panel">
      <div class="panel-body inline-form">
        <label style="margin:0;">Prezzo base predefinito (€):</label>
        <input id="ic-default-price" type="number" class="form-control" style="width:110px;" value="85">
        <label style="margin:0;">Ubicazione:</label>
        <select id="ic-default-loc" class="form-control" style="width:140px;">{loc_opts}</select>
        <button class="btn btn-success" onclick="createSelectedParts()">+ Carica ricambi selezionati in magazzino</button>
      </div>
    </div>
    <div class="row">{cats_html}</div>
    <script>
      async function createSelectedParts() {{
        const checked = Array.from(document.querySelectorAll('.ic-part-cb:checked')).map(c => ({{
          name: c.value,
          price: parseFloat(document.getElementById('ic-default-price').value || '80'),
          location: document.getElementById('ic-default-loc').value
        }}));
        if (!checked.length) return showToast('Seleziona almeno un ricambio', 'error');
        const res = await apiCall('/api/vehicles/{veh['id']}/parts', 'POST', {{ parts: checked }});
        showToast('Creati ' + res.created.length + ' ricambi!', 'success');
        setTimeout(() => location.href = '/pannello/index.php?m=products&v=search', 900);
      }}
    </script>
    """
    return render_layout("Carica ricambi Infocar", "insert", user, content)


def render_quick_load(user: dict) -> str:
    conn = get_connection()
    try:
        locs = conn.execute("SELECT name FROM locations ORDER BY name").fetchall()
        aliases = conn.execute("SELECT original_name, custom_name FROM part_aliases").fetchall()
    finally:
        conn.close()

    proto_opts = "".join(f'<option value="{ESC(p)}">' for p in COMMON_PROTOTYPES)
    for a in aliases:
        proto_opts += f'<option value="{ESC(a["custom_name"])}">'
    loc_opts = '<option value="">-- Seleziona --</option>' + "".join(f'<option value="{ESC(l["name"])}">{ESC(l["name"])}</option>' for l in locs)
    fuel_opts = "".join(f'<option value="{ESC(f)}">{ESC(f)}</option>' for f in FUEL_OPTIONS)

    content = f"""
    <div class="page-header">
      <h1 class="page-title">Inserimento standard</h1>
      <a class="btn btn-outline" href="/pannello/index.php?m=products&v=search">Vai a Cerca prodotti</a>
    </div>
    <div class="row">
      <div class="col-md-8">
        <div class="panel">
          <div class="panel-heading">Nuovo ricambio</div>
          <div class="panel-body">
            <form id="ql-form" onsubmit="submitQuickLoad(event)">
              <div class="row">
                <div class="col-md-6 form-group">
                  <label>TIPOLOGIA</label>
                  <select id="ql-tipologia" class="form-control">
                    <option>Ins. ricambio standard</option>
                    <option>Ins. da codice</option>
                    <option>Ins. ricambi da auto completa</option>
                    <option>Inserimento auto completa</option>
                    <option>Ins. con allestimento</option>
                    <option>Ins ricambi Motociclo</option>
                    <option>Ins. Pneumatici usati</option>
                    <option>Ins. Pneumatici nuovi</option>
                  </select>
                </div>
                <div class="col-md-6 form-group">
                  <label>NOME RICAMBIO *</label>
                  <input id="ql-proto" list="proto-list" class="form-control" required placeholder="es. Faro anteriore destro">
                  <datalist id="proto-list">{proto_opts}</datalist>
                </div>
                <div class="col-md-4 form-group">
                  <label>MARCA</label>
                  <input id="ql-man" class="form-control" placeholder="es. FIAT, VOLKSWAGEN">
                </div>
                <div class="col-md-4 form-group">
                  <label>MODELLO</label>
                  <input id="ql-mod" class="form-control" placeholder="es. 500X, GOLF VII">
                </div>
                <div class="col-md-4 form-group">
                  <label>ANNO</label>
                  <input id="ql-year" type="number" class="form-control" placeholder="2019">
                </div>
                <div class="col-md-4 form-group">
                  <label>TARGA</label>
                  <input id="ql-plate" class="form-control" placeholder="AB123CD">
                </div>
                <div class="col-md-4 form-group">
                  <label>CODICE OE</label>
                  <input id="ql-oe" class="form-control" placeholder="es. 51951478">
                </div>
                <div class="col-md-4 form-group">
                  <label>CODICE INTERNO / RICAMBIO</label>
                  <input id="ql-partcode" class="form-control" placeholder="Cod. interno">
                </div>
                <div class="col-md-4 form-group">
                  <label>ALIMENTAZIONE</label>
                  <select id="ql-fuel" class="form-control">{fuel_opts}</select>
                </div>
                <div class="col-md-4 form-group">
                  <label>PREZZO BASE (€) *</label>
                  <input id="ql-price" type="number" step="0.01" class="form-control" required value="90.00">
                </div>
                <div class="col-md-4 form-group">
                  <label>SPEDIZIONE ITALIA (€)</label>
                  <input id="ql-ship" type="number" step="0.01" class="form-control" value="12.00">
                </div>
                <div class="col-md-4 form-group">
                  <label>QUANTITÀ</label>
                  <input id="ql-qty" type="number" class="form-control" value="1">
                </div>
                <div class="col-md-4 form-group">
                  <label>UBICAZIONE</label>
                  <select id="ql-loc" class="form-control">{loc_opts}</select>
                </div>
                <div class="col-md-4 form-group">
                  <label>STATO PUBBLICAZIONE</label>
                  <select id="ql-online" class="form-control">
                    <option value="1">Online (Si)</option>
                    <option value="0">Offline (No)</option>
                  </select>
                </div>
                <div class="col-md-12 form-group">
                  <label>TITOLO PERSONALIZZATO (opzionale, generato in automatico se vuoto)</label>
                  <input id="ql-title" class="form-control" placeholder="Lascia vuoto per generare da Nome Ricambio + Marca + Modello">
                </div>
                <div class="col-md-6 form-group">
                  <label>NOTE</label>
                  <textarea id="ql-notes" class="form-control" rows="2"></textarea>
                </div>
                <div class="col-md-6 form-group">
                  <label>FOTO RICAMBIO</label>
                  <input id="ql-photo" type="file" accept="image/*" class="form-control">
                </div>
              </div>
              <button class="btn btn-success" type="submit">✓ Salva e inserisci ricambio</button>
            </form>
          </div>
        </div>
      </div>
      <div class="col-md-4">
        <div class="panel">
          <div class="panel-heading">Scorciatoie</div>
          <div class="panel-body">
            <div class="shortcut-grid">
              <a class="shortcut-tile" href="/pannello/index.php?m=shipping&v=groups">🚚 Costo spedizioni</a>
              <a class="shortcut-tile" href="/pannello/index.php?m=tools&v=seo">✏️ Titoli e descrizioni</a>
              <a class="shortcut-tile" href="/pannello/index.php?m=products&v=prototypes&action=alias">🏷️ Nomi ricambi</a>
              <a class="shortcut-tile" href="/pannello/index.php?m=warehouse&v=quickLoadNew">🔄 Resetta pagina</a>
              <a class="shortcut-tile" href="/pannello/index.php?m=products&v=search">🔍 Cerca prodotti</a>
              <a class="shortcut-tile" href="/pannello/index.php?m=warehouses&v=locations">📦 Ubicazioni</a>
            </div>
          </div>
        </div>
      </div>
    </div>
    <script>
      async function submitQuickLoad(e) {{
        e.preventDefault();
        const img = await readImageAsBase64(document.getElementById('ql-photo'));
        const payload = {{
          tipologia: document.getElementById('ql-tipologia').value,
          prototype_name: document.getElementById('ql-proto').value,
          title: document.getElementById('ql-title').value,
          manufacturer: document.getElementById('ql-man').value,
          model: document.getElementById('ql-mod').value,
          year: document.getElementById('ql-year').value,
          plate: document.getElementById('ql-plate').value,
          oe_code: document.getElementById('ql-oe').value,
          part_code: document.getElementById('ql-partcode').value,
          fuel: document.getElementById('ql-fuel').value === 'Seleziona' ? '' : document.getElementById('ql-fuel').value,
          price: document.getElementById('ql-price').value,
          shipping_italy: document.getElementById('ql-ship').value,
          quantity: document.getElementById('ql-qty').value,
          location: document.getElementById('ql-loc').value,
          online: document.getElementById('ql-online').value,
          notes: document.getElementById('ql-notes').value,
          photo_base64: img ? img.base64 : '',
          photo_ext: img ? img.ext : 'png'
        }};
        try {{
          const res = await apiCall('/api/products', 'POST', payload);
          showToast('Ricambio inserito: ' + res.ricambipro_code, 'success');
          setTimeout(() => location.href = '/pannello/index.php?m=products&v=edit&id=' + res.id, 800);
        }} catch (err) {{ showToast(err.message, 'error'); }}
      }}
    </script>
    """
    return render_layout("Inserimento standard", "insert", user, content)


def render_product_search(user: dict, query: dict) -> str:
    conn = get_connection()
    try:
        plate = (query.get("plate", [""])[0] or "").strip()
        keyword = (query.get("keyword", [""])[0] or "").strip()
        online = (query.get("online", [""])[0] or "").strip()
        dfrom = (query.get("from", [""])[0] or "").strip()
        dto = (query.get("to", [""])[0] or "").strip()

        sql = "SELECT * FROM products WHERE is_deleted = 0"
        params = []
        if plate:
            sql += " AND plate LIKE ?"
            params.append(f"%{plate}%")
        if keyword:
            sql += " AND (title LIKE ? OR ricambipro_code LIKE ? OR internal_code LIKE ? OR oe_code LIKE ? OR part_code LIKE ?)"
            like = f"%{keyword}%"
            params.extend([like, like, like, like, like])
        if online in ("0", "1"):
            sql += " AND online = ?"
            params.append(int(online))
        if dfrom:
            sql += " AND created_at >= ?"
            params.append(dfrom)
        if dto:
            sql += " AND created_at <= ?"
            params.append(dto + " 23:59:59")
        sql += " ORDER BY id DESC"
        rows = conn.execute(sql, params).fetchall()

        tot_qty = sum(r["quantity"] for r in rows)
        tot_on = sum(1 for r in rows if r["online"] == 1)
        tot_off = sum(1 for r in rows if r["online"] == 0)
    finally:
        conn.close()

    tr_html = ""
    for r in rows:
        thumb = f'<img class="thumb-img" src="{ESC(r["photo_path"])}" alt="foto">' if r["photo_path"] else '<div class="thumb-img">No foto</div>'
        status_b = '<span class="badge badge-green">Online</span>' if r["online"] else '<span class="badge badge-orange">Offline</span>'
        price_str = f"€ {r['price']:.2f}" if (user.get("is_admin") or user.get("perm_products_prices")) else "•••"
        tr_html += f"""
        <tr>
          <td><input type="checkbox" name="p[]" value="{r['id']}"></td>
          <td>{thumb}</td>
          <td><strong>{ESC(r['ricambipro_code'])}</strong><div style="font-size:11px;color:#636e72;">{ESC(r['oe_code'])}</div></td>
          <td>
            <a href="/pannello/index.php?m=products&v=edit&id={r['id']}"><strong>{ESC(r['title'])}</strong></a>
            <div>{status_b} <span style="font-size:11.5px;color:#636e72;">{ESC(r['plate'])}</span></div>
          </td>
          <td>{r['quantity']}</td>
          <td><strong>{price_str}</strong></td>
          <td><button class="btn btn-sm btn-danger" onclick="trashProduct({r['id']})">Elimina</button></td>
          <td><span class="badge badge-blue">{ESC(r['location'] or '-')}</span></td>
          <td style="font-size:12px;">{ESC(r['created_at'][:16])}</td>
        </tr>"""
    if not tr_html:
        tr_html = '<tr><td colspan="9" style="text-align:center;color:#636e72;">Nessun ricambio trovato.</td></tr>'

    content = f"""
    <div class="page-header">
      <h1 class="page-title">Cerca prodotti</h1>
      <div class="inline-form">
        <a class="btn btn-success" href="/pannello/index.php?m=warehouse&v=quickLoadNew">+ Inserisci ricambio</a>
        <button class="btn btn-outline" onclick="document.getElementById('adv-search').style.display = document.getElementById('adv-search').style.display==='none' ? 'block' : 'none'">Ricerca per date</button>
      </div>
    </div>

    <div class="panel">
      <div class="panel-body">
        <form method="GET" action="/pannello/index.php" class="inline-form">
          <input type="hidden" name="m" value="products">
          <input type="hidden" name="v" value="search">
          <input class="form-control" style="width:170px;" name="plate" value="{ESC(plate)}" placeholder="Cerca per Targa es. AB123CD">
          <input class="form-control" style="flex:1;min-width:220px;" name="keyword" value="{ESC(keyword)}" placeholder="Cerca per titolo, codice prodotto o OE">
          <select class="form-control" style="width:160px;" name="online">
            <option value="">Online/offline</option>
            <option value="1" {'selected' if online=='1' else ''}>Prodotti online</option>
            <option value="0" {'selected' if online=='0' else ''}>Prodotti offline</option>
          </select>
          <button class="btn btn-primary" type="submit">Cerca</button>
          <a class="btn btn-outline" href="/pannello/index.php?m=products&v=search">Reset</a>
        </form>
        <div id="adv-search" style="display:{'block' if (dfrom or dto) else 'none'};margin-top:10px;padding-top:10px;border-top:1px solid #eee;">
          <form method="GET" action="/pannello/index.php" class="inline-form">
            <input type="hidden" name="m" value="products"><input type="hidden" name="v" value="search">
            <label style="margin:0;">Data da:</label><input type="date" name="from" value="{ESC(dfrom)}" class="form-control" style="width:auto;">
            <label style="margin:0;">fino alla data:</label><input type="date" name="to" value="{ESC(dto)}" class="form-control" style="width:auto;">
            <button class="btn btn-outline-blue" type="submit">Cerca risultati</button>
          </form>
        </div>
      </div>
    </div>

    <div class="kpi-grid">
      <div class="kpi-box"><div class="kpi-label">Quantità totale</div><div class="kpi-val">{tot_qty}</div></div>
      <div class="kpi-box"><div class="kpi-label">Totale online</div><div class="kpi-val" style="color:#147a4b;">{tot_on}</div></div>
      <div class="kpi-box"><div class="kpi-label">Totale offline</div><div class="kpi-val" style="color:#d35400;">{tot_off}</div></div>
    </div>

    <div class="panel">
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead>
            <tr><th>Sel.</th><th>FOTO</th><th>COD. ART.</th><th>NOME</th><th>QUANTITÀ</th><th>PREZZO</th><th>ELIMINA</th><th>UBICAZIONE</th><th>INSERITO</th></tr>
          </thead>
          <tbody>{tr_html}</tbody>
        </table>
      </div>
    </div>
    <script>
      async function trashProduct(id) {{
        if (!confirm('Spostare questo ricambio nel cestino?')) return;
        await apiCall('/api/products/' + id, 'DELETE');
        location.reload();
      }}
    </script>
    """
    return render_layout("Cerca prodotti", "search", user, content)


def render_product_edit(user: dict, pid: int) -> str:
    conn = get_connection()
    try:
        p = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
        if not p:
            return render_layout("Non trovato", "search", user, '<div class="alert alert-danger">Prodotto non trovato.</div>')
        p = dict(p)
    finally:
        conn.close()

    fuel_opts = "".join(
        f'<option value="{ESC(f)}" {"selected" if p["fuel"]==f else ""}>{ESC(f)}</option>'
        for f in FUEL_OPTIONS
    )
    img_preview = f'<img src="{ESC(p["photo_path"])}" style="max-width:100%;max-height:220px;border-radius:8px;border:1px solid #ddd;">' if p["photo_path"] else '<div style="padding:30px;text-align:center;background:#f4f6f9;border-radius:8px;color:#888;">Nessuna foto caricata</div>'

    content = f"""
    <div class="page-header">
      <h1 class="page-title">Scheda Prodotto: {ESC(p['ricambipro_code'])}</h1>
      <div class="inline-form no-print">
        <button class="btn btn-danger" onclick="deleteNow()">Scarica/elimina prodotto</button>
        <button class="btn btn-outline" onclick="window.print()">🖨️ Stampa etichetta</button>
        <button class="btn btn-success" onclick="saveProduct()">💾 Salva modifiche</button>
      </div>
    </div>

    <div class="row">
      <div class="col-md-4">
        <div class="panel">
          <div class="panel-heading">Dettagli di magazzino</div>
          <div class="panel-body">
            <div class="form-group"><label>Prezzo base (€)</label><input id="ed-price" type="number" step="0.01" class="form-control" value="{p['price']}"></div>
            <div class="form-group"><label>Spedizione per l'Italia (€)</label><input id="ed-ship" type="number" step="0.01" class="form-control" value="{p['shipping_italy']}"></div>
            <div class="form-group"><label>Disponibilità (Quantità)</label><input id="ed-qty" type="number" class="form-control" value="{p['quantity']}"></div>
            <div class="form-group"><label>Aggiungi movimento (+/-)</label><input id="ed-mov" type="number" class="form-control" placeholder="es. -1 o +2"></div>
            <div class="form-group"><label>Ubicazione</label><input id="ed-loc" class="form-control" value="{ESC(p['location'])}"></div>
            <div class="form-group"><label>Ubicazione magazzino</label><input id="ed-wloc" class="form-control" value="{ESC(p['warehouse_location'])}"></div>
            <div class="form-group"><label>Online</label>
              <select id="ed-online" class="form-control">
                <option value="1" {'selected' if p['online']==1 else ''}>Si</option>
                <option value="0" {'selected' if p['online']==0 else ''}>No</option>
              </select>
            </div>
            <div class="form-group"><label>Note</label><textarea id="ed-notes" class="form-control" rows="2">{ESC(p['notes'])}</textarea></div>
          </div>
        </div>

        <div class="panel">
          <div class="panel-heading">Foto</div>
          <div class="panel-body">
            {img_preview}
            <div class="form-group" style="margin-top:10px;">
              <label>Carica / sostituisci foto</label>
              <input id="ed-photo" type="file" accept="image/*" class="form-control">
            </div>
          </div>
        </div>
      </div>

      <div class="col-md-8">
        <div class="panel">
          <div class="panel-heading">Prodotto</div>
          <div class="panel-body">
            <div class="row">
              <div class="col-md-12 form-group"><label>Titolo</label><input id="ed-title" class="form-control" value="{ESC(p['title'])}"></div>
              <div class="col-md-4 form-group"><label>Codice RicambiPro</label><input class="form-control" value="{ESC(p['ricambipro_code'])}" disabled></div>
              <div class="col-md-4 form-group"><label>Codice interno</label><input id="ed-int" class="form-control" value="{ESC(p['internal_code'])}"></div>
              <div class="col-md-4 form-group"><label>Codice ricambio</label><input id="ed-part" class="form-control" value="{ESC(p['part_code'])}"></div>
              <div class="col-md-4 form-group"><label>Codice OE</label><input id="ed-oe" class="form-control" value="{ESC(p['oe_code'])}"></div>
              <div class="col-md-4 form-group"><label>Codice alternativo</label><input id="ed-alt" class="form-control" value="{ESC(p['alt_code'])}"></div>
              <div class="col-md-4 form-group"><label>Cod. costruttore</label><input id="ed-mancode" class="form-control" value="{ESC(p['manufacturer_code'])}"></div>
              <div class="col-md-4 form-group"><label>Marca</label><input id="ed-man" class="form-control" value="{ESC(p['manufacturer'])}"></div>
              <div class="col-md-4 form-group"><label>Modello</label><input id="ed-mod" class="form-control" value="{ESC(p['model'])}"></div>
              <div class="col-md-4 form-group"><label>Anno</label><input id="ed-year" type="number" class="form-control" value="{p['year'] or ''}"></div>
              <div class="col-md-4 form-group"><label>Cilindrata</label><input id="ed-disp" class="form-control" value="{ESC(p['displacement'])}"></div>
              <div class="col-md-4 form-group"><label>Alimentazione</label><select id="ed-fuel" class="form-control">{fuel_opts}</select></div>
              <div class="col-md-4 form-group"><label>Targa</label><input id="ed-plate" class="form-control" value="{ESC(p['plate'])}"></div>
              <div class="col-md-4 form-group"><label>Telaio</label><input id="ed-vin" class="form-control" value="{ESC(p['vin'])}"></div>
              <div class="col-md-4 form-group"><label>Codici motore</label><input id="ed-eng" class="form-control" value="{ESC(p['engine_codes'])}"></div>
              <div class="col-md-4 form-group"><label>Codice Motore (P5)</label><input id="ed-p5" class="form-control" value="{ESC(p['engine_code_p5'])}"></div>
              <div class="col-md-4 form-group"><label>Chilometri percorsi</label><input id="ed-km" type="number" class="form-control" value="{p['km']}"></div>
              <div class="col-md-4 form-group"><label>Kw (chilowatt)</label><input id="ed-kw" class="form-control" value="{ESC(p['kw'])}"></div>
              <div class="col-md-4 form-group"><label>Rottamazione (CDR)</label><input id="ed-cdr" class="form-control" value="{ESC(p['cdr_code'])}"></div>
              <div class="col-md-12 form-group"><label>Note interne</label><textarea id="ed-inotes" class="form-control" rows="2">{ESC(p['internal_notes'])}</textarea></div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <script>
      async function saveProduct() {{
        const img = await readImageAsBase64(document.getElementById('ed-photo'));
        const payload = {{
          title: document.getElementById('ed-title').value,
          price: document.getElementById('ed-price').value,
          shipping_italy: document.getElementById('ed-ship').value,
          quantity: document.getElementById('ed-qty').value,
          add_movement: document.getElementById('ed-mov').value,
          location: document.getElementById('ed-loc').value,
          warehouse_location: document.getElementById('ed-wloc').value,
          online: document.getElementById('ed-online').value,
          notes: document.getElementById('ed-notes').value,
          internal_code: document.getElementById('ed-int').value,
          part_code: document.getElementById('ed-part').value,
          oe_code: document.getElementById('ed-oe').value,
          alt_code: document.getElementById('ed-alt').value,
          manufacturer_code: document.getElementById('ed-mancode').value,
          manufacturer: document.getElementById('ed-man').value,
          model: document.getElementById('ed-mod').value,
          year: document.getElementById('ed-year').value,
          displacement: document.getElementById('ed-disp').value,
          fuel: document.getElementById('ed-fuel').value === 'Seleziona' ? '' : document.getElementById('ed-fuel').value,
          plate: document.getElementById('ed-plate').value,
          vin: document.getElementById('ed-vin').value,
          engine_codes: document.getElementById('ed-eng').value,
          engine_code_p5: document.getElementById('ed-p5').value,
          km: document.getElementById('ed-km').value,
          kw: document.getElementById('ed-kw').value,
          cdr_code: document.getElementById('ed-cdr').value,
          internal_notes: document.getElementById('ed-inotes').value,
          photo_base64: img ? img.base64 : '',
          photo_ext: img ? img.ext : 'png'
        }};
        try {{
          await apiCall('/api/products/{p['id']}', 'PUT', payload);
          showToast('Modifiche salvate!', 'success');
          setTimeout(() => location.reload(), 600);
        }} catch (e) {{ showToast(e.message, 'error'); }}
      }}
      async function deleteNow() {{
        if (!confirm('Spostare il prodotto nel cestino?')) return;
        await apiCall('/api/products/{p['id']}', 'DELETE');
        location.href = '/pannello/index.php?m=products&v=search';
      }}
    </script>
    """
    return render_layout(f"Scheda {p['ricambipro_code']}", "search", user, content)


def render_trash(user: dict, query: dict) -> str:
    conn = get_connection()
    try:
        q = (query.get("q", [""])[0] or "").strip()
        sql = "SELECT * FROM products WHERE is_deleted = 1"
        params = []
        if q:
            sql += " AND (title LIKE ? OR ricambipro_code LIKE ? OR oe_code LIKE ? OR cdr_code LIKE ?)"
            like = f"%{q}%"
            params.extend([like, like, like, like])
        sql += " ORDER BY deleted_at DESC"
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()

    tr = ""
    for r in rows:
        tr += f"""
        <tr>
          <td><div class="thumb-img">Foto</div></td>
          <td><strong>{ESC(r['ricambipro_code'])}</strong></td>
          <td>{ESC(r['title'])}</td>
          <td>€ {r['price']:.2f}</td>
          <td>{ESC(r['deleted_at'] or '-')}</td>
          <td>{ESC(r['location'] or '-')}</td>
          <td style="white-space:nowrap;">
            <button class="btn btn-sm btn-success" onclick="restoreProd({r['id']})">Ripristina</button>
            <button class="btn btn-sm btn-danger" onclick="permDel({r['id']})">Elimina def.</button>
          </td>
        </tr>"""
    if not tr:
        tr = '<tr><td colspan="7" style="text-align:center;color:#636e72;">Cestino vuoto.</td></tr>'

    content = f"""
    <div class="page-header"><h1 class="page-title">Cestino</h1></div>
    <div class="panel">
      <div class="panel-body">
        <form method="GET" action="/pannello/index.php" class="inline-form">
          <input type="hidden" name="m" value="products"><input type="hidden" name="v" value="trash">
          <input class="form-control" style="flex:1;" name="q" value="{ESC(q)}" placeholder="Cerca per codice etichetta, OE, rottamazione o nome...">
          <button class="btn btn-primary" type="submit">Cerca</button>
        </form>
      </div>
    </div>
    <div class="panel">
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead><tr><th>FOTO</th><th>CODICE</th><th>NOME</th><th>PREZZO</th><th>DATA SCARICO</th><th>UBICAZIONE</th><th>AZIONI</th></tr></thead>
          <tbody>{tr}</tbody>
        </table>
      </div>
    </div>
    <script>
      async function restoreProd(id) {{ await apiCall('/api/products/' + id + '/restore', 'POST'); location.reload(); }}
      async function permDel(id) {{ if(confirm('Eliminare definitivamente?')) {{ await apiCall('/api/products/' + id + '?permanent=1', 'DELETE'); location.reload(); }} }}
    </script>
    """
    return render_layout("Cestino", "trash", user, content)


def render_warehouse_camera(user: dict) -> str:
    conn = get_connection()
    try:
        locs = conn.execute("SELECT name FROM locations ORDER BY name").fetchall()
        movs = conn.execute("SELECT * FROM warehouse_movements ORDER BY id DESC LIMIT 30").fetchall()
    finally:
        conn.close()

    loc_opts = "".join(f'<option value="{ESC(l["name"])}">{ESC(l["name"])}</option>' for l in locs)
    rows = "".join(
        f"<tr><td><strong>{ESC(m['product_code'])}</strong><div style='font-size:11.5px;color:#636e72;'>{ESC(m['product_title'])}</div></td><td>{ESC(m['action_type'])}</td><td>{ESC(m['to_location'] or '-')}</td><td>{ESC(m['response_msg'])}</td><td>{ESC(m['operator'])} • {ESC(m['created_at'])}</td></tr>"
        for m in movs
    )
    content = f"""
    <div class="page-header">
      <h1 class="page-title">Movimentazioni di magazzino</h1>
      <a class="btn btn-outline" href="/pannello/index.php?m=warehouses&v=locations">Gestione ubicazioni</a>
    </div>
    <div class="panel">
      <div class="panel-heading">Scanner / Lettore codice a barre</div>
      <div class="panel-body">
        <form onsubmit="doMove(event)" class="inline-form">
          <select id="mv-action" class="form-control" style="width:220px;">
            <option>Immagazzinamento massivo</option>
            <option>Cambia ubicazione</option>
            <option>Scarica ricambio</option>
            <option>Scarica ricambio manuale</option>
            <option>Imballa</option>
          </select>
          <select id="mv-loc" class="form-control" style="width:160px;">{loc_opts}</select>
          <input id="mv-code" class="form-control" style="flex:1;min-width:200px;" placeholder="Scansiona o digita codice (es. RP-100421)" autofocus required>
          <button class="btn btn-primary" type="submit">Esegui movimento</button>
        </form>
      </div>
    </div>
    <div class="panel">
      <div class="panel-heading">Storico movimentazioni</div>
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead><tr><th>RICAMBIO</th><th>AZIONE</th><th>MAGAZZINO</th><th>RISPOSTA</th><th>STORICO</th></tr></thead>
          <tbody>{rows}</tbody>
        </table>
      </div>
    </div>
    <script>
      async function doMove(e) {{
        e.preventDefault();
        try {{
          const res = await apiCall('/api/warehouse/move', 'POST', {{
            action: document.getElementById('mv-action').value,
            location: document.getElementById('mv-loc').value,
            code: document.getElementById('mv-code').value
          }});
          showToast(res.message, 'success');
          setTimeout(() => location.reload(), 600);
        }} catch (err) {{ showToast(err.message, 'error'); }}
      }}
    </script>
    """
    return render_layout("Movimentazioni di magazzino", "warehouse", user, content)


def render_locations(user: dict) -> str:
    conn = get_connection()
    try:
        locs = conn.execute(
            """SELECT l.*, (SELECT COUNT(*) FROM products p WHERE p.location = l.name AND p.is_deleted=0) AS item_count
               FROM locations l ORDER BY l.name"""
        ).fetchall()
    finally:
        conn.close()

    rows = "".join(
        f"""<tr>
          <td><strong>{ESC(l['name'])}</strong><div style="font-size:12px;color:#636e72;">{ESC(l['notes'])}</div></td>
          <td><span class="badge badge-blue">{l['item_count']}</span> / {l['capacity']}</td>
          <td>
            <button class="btn btn-sm btn-outline" onclick="window.print()">Stampa etichetta scaffale</button>
            <button class="btn btn-sm btn-danger" onclick="delLoc({l['id']})">Elimina</button>
          </td>
        </tr>"""
        for l in locs
    )
    content = f"""
    <div class="page-header">
      <h1 class="page-title">Gestione ubicazioni di magazzino</h1>
      <div class="inline-form">
        <a class="btn btn-outline" href="/pannello/index.php?m=warehouses&v=locations&action=camera">Movimentazioni</a>
        <button class="btn btn-primary" onclick="openModal('modal-loc')">+ Aggiungi ubicazione di magazzino</button>
      </div>
    </div>
    <div class="panel">
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead><tr><th>Nome scaffale</th><th>Capienza / Quantità attuale</th><th>Azioni</th></tr></thead>
          <tbody>{rows}</tbody>
        </table>
      </div>
    </div>
    <div id="modal-loc" class="modal-backdrop">
      <div class="modal-box">
        <div class="modal-header"><span>Nuova ubicazione</span><button class="btn btn-sm" onclick="closeModal('modal-loc')">✕</button></div>
        <div class="modal-body">
          <div class="form-group"><label>Nome scaffale</label><input id="loc-name" class="form-control" placeholder="es. C4-S02"></div>
          <div class="form-group"><label>Capienza</label><input id="loc-cap" type="number" class="form-control" value="80"></div>
          <div class="form-group"><label>Note</label><input id="loc-notes" class="form-control"></div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" onclick="closeModal('modal-loc')">Annulla</button>
          <button class="btn btn-primary" onclick="saveLoc()">Salva</button>
        </div>
      </div>
    </div>
    <script>
      async function saveLoc() {{
        await apiCall('/api/locations', 'POST', {{
          name: document.getElementById('loc-name').value,
          capacity: document.getElementById('loc-cap').value,
          notes: document.getElementById('loc-notes').value
        }});
        location.reload();
      }}
      async function delLoc(id) {{ if(confirm('Eliminare ubicazione?')) {{ await apiCall('/api/locations/' + id, 'DELETE'); location.reload(); }} }}
    </script>
    """
    return render_layout("Gestione ubicazioni", "warehouse", user, content)


def render_product_lists(user: dict, v_mode: str, query: dict) -> str:
    online_param = query.get("online", [""])[0]
    conn = get_connection()
    try:
        if online_param == "0":
            title = "Lista prodotti offline"
            rows = conn.execute("SELECT * FROM products WHERE is_deleted=0 AND online=0 ORDER BY id DESC").fetchall()
        elif v_mode == "list_new":
            title = "Lista prodotti per veicolo"
            rows = conn.execute("SELECT * FROM products WHERE is_deleted=0 ORDER BY manufacturer, model, id DESC").fetchall()
        else:
            title = "Giacenze prodotti"
            rows = conn.execute("SELECT * FROM products WHERE is_deleted=0 ORDER BY id DESC").fetchall()
    finally:
        conn.close()

    tr = "".join(
        f"""<tr>
          <td><strong>{ESC(r['ricambipro_code'])}</strong></td>
          <td><strong>{ESC(r['title'])}</strong><div style="font-size:12px;color:#636e72;">{ESC(r['manufacturer'])} {ESC(r['model'])} • Targa: {ESC(r['plate'] or '-')}</div></td>
          <td>{r['quantity']}</td>
          <td>€ {r['price']:.2f}</td>
          <td>{ESC(r['created_at'][:16])}</td>
          <td><a class="btn btn-sm btn-outline-blue" href="/pannello/index.php?m=products&v=edit&id={r['id']}">Vai alla scheda</a></td>
        </tr>"""
        for r in rows
    )
    content = f"""
    <div class="page-header">
      <h1 class="page-title">{ESC(title)}</h1>
      <div class="inline-form">
        <button class="btn btn-success" onclick="createExport({'true' if online_param=='0' else 'false'})">Crea esportazione CSV</button>
        <a class="btn btn-outline" href="/pannello/index.php?m=exports&v=list">Vedi esportazioni</a>
      </div>
    </div>
    <div class="panel">
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead><tr><th>Codice</th><th>Nome</th><th>Q.tà</th><th>Prezzo</th><th>Data inserimento</th><th>Azioni</th></tr></thead>
          <tbody>{tr or '<tr><td colspan="6" style="text-align:center;">Nessun prodotto.</td></tr>'}</tbody>
        </table>
      </div>
    </div>
    <script>
      async function createExport(offOnly) {{
        const res = await apiCall('/api/exports', 'POST', {{ offline_only: offOnly }});
        showToast('Esportazione creata: ' + res.filename, 'success');
      }}
    </script>
    """
    return render_layout(title, "warehouse", user, content)


def render_daily_print(user: dict, query: dict) -> str:
    day = (query.get("date", [datetime.now().strftime("%Y-%m-%d")])[0] or "").strip()
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM products WHERE is_deleted=0 AND created_at LIKE ? ORDER BY id DESC", (f"{day}%",)).fetchall()
    finally:
        conn.close()
    tr = "".join(
        f"<tr><td>{ESC(r['ricambipro_code'])}</td><td>{ESC(r['title'])}</td><td>{ESC(r['plate'])}</td><td>{ESC(r['location'])}</td><td>€ {r['price']:.2f}</td></tr>"
        for r in rows
    )
    content = f"""
    <div class="page-header">
      <h1 class="page-title">Stampa carico giornaliero</h1>
      <button class="btn btn-primary no-print" onclick="window.print()">🖨️ Stampa</button>
    </div>
    <div class="panel no-print">
      <div class="panel-body">
        <form method="GET" action="/pannello/index.php" class="inline-form">
          <input type="hidden" name="m" value="warehouse"><input type="hidden" name="v" value="print"><input type="hidden" name="type" value="perDay">
          <label style="margin:0;">Inserire la data del carico:</label>
          <input type="date" name="date" value="{ESC(day)}" class="form-control" style="width:auto;">
          <button class="btn btn-primary" type="submit">Cerca risultati</button>
        </form>
      </div>
    </div>
    <div class="panel">
      <div class="panel-heading">Carico del {ESC(day)} ({len(rows)} ricambi)</div>
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead><tr><th>Codice</th><th>Ricambio</th><th>Targa</th><th>Ubicazione</th><th>Prezzo</th></tr></thead>
          <tbody>{tr or '<tr><td colspan="5" style="text-align:center;">Nessun ricambio caricato in questa data.</td></tr>'}</tbody>
        </table>
      </div>
    </div>
    """
    return render_layout("Stampa carico giornaliero", "warehouse", user, content)


def render_exports(user: dict) -> str:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM exports ORDER BY id DESC").fetchall()
    finally:
        conn.close()
    tr = "".join(
        f"""<tr>
          <td><strong>{ESC(r['name'])}</strong> ({r['row_count']} righe)</td>
          <td>{ESC(r['requested_at'])}</td>
          <td>{ESC(r['completed_at'])}</td>
          <td>
            <a class="btn btn-sm btn-primary" href="{ESC(r['file_path'])}" download>Scarica</a>
            <button class="btn btn-sm btn-danger" onclick="delExp({r['id']})">Elimina</button>
          </td>
        </tr>"""
        for r in rows
    )
    content = f"""
    <div class="page-header">
      <h1 class="page-title">Lista esportazione database</h1>
      <button class="btn btn-success" onclick="newExport()">+ Genera nuovo export CSV</button>
    </div>
    <div class="panel">
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead><tr><th>Esportazione</th><th>Richiesta</th><th>Completata</th><th>Azioni</th></tr></thead>
          <tbody>{tr or '<tr><td colspan="4" style="text-align:center;">Nessuna esportazione generata.</td></tr>'}</tbody>
        </table>
      </div>
    </div>
    <script>
      async function newExport() {{
        await apiCall('/api/exports', 'POST', {{ offline_only: false }});
        location.reload();
      }}
      async function delExp(id) {{ await apiCall('/api/exports/' + id, 'DELETE'); location.reload(); }}
    </script>
    """
    return render_layout("Esportazione database", "warehouse", user, content)
