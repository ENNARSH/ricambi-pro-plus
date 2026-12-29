"""Operators, loaded/unloaded logs, sales channels, and settings pages."""

from datetime import datetime

from db import get_connection
from pages_layout import ESC, render_layout


def render_users(user: dict) -> str:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM users ORDER BY id").fetchall()
    finally:
        conn.close()

    tr = ""
    for r in rows:
        role_badge = "👑 Admin" if r["is_admin"] else "👤 Dipendente"
        perms = "Accesso completo" if r["is_admin"] else ", ".join(
            [p for p, ok in [("products", r["perm_products"]), ("documents", r["perm_documents"])] if ok]
        ) or "Nessuna"
        st_badge = '<span class="badge badge-green">Attivo</span>' if r["is_active"] else '<span class="badge badge-red">Bloccato</span>'
        tr += f"""
        <tr>
          <td>{r['id']}</td>
          <td><strong>{ESC(r['username'])}</strong></td>
          <td>{role_badge}</td>
          <td>{ESC(r['last_login'] or '-')}</td>
          <td><span class="badge badge-blue">{ESC(perms)}</span></td>
          <td>{st_badge}</td>
          <td>
            <button class="btn btn-sm btn-outline" onclick="toggleActive({r['id']}, {0 if r['is_active'] else 1})">
              {'Blocca' if r['is_active'] else 'Attiva'}
            </button>
          </td>
        </tr>"""

    content = f"""
    <div class="page-header">
      <h1 class="page-title">Gestione sotto utenti</h1>
      <button class="btn btn-primary" onclick="openModal('modal-new-user')">+ Nuovo utente</button>
    </div>
    <div class="panel">
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead><tr><th>ID</th><th>Username</th><th>Ruolo</th><th>Ultimo accesso</th><th>Sezioni abilitate</th><th>Stato</th><th>Azioni</th></tr></thead>
          <tbody>{tr}</tbody>
        </table>
      </div>
    </div>

    <div id="modal-new-user" class="modal-backdrop">
      <div class="modal-box">
        <div class="modal-header"><span>+ Nuovo utente</span><button class="btn btn-sm" onclick="closeModal('modal-new-user')">✕</button></div>
        <div class="modal-body">
          <div class="form-group"><label>Username *</label><input id="nu-user" class="form-control" required></div>
          <div class="form-group"><label>Password *</label><input id="nu-pass" type="password" class="form-control" placeholder="Minimo 8 caratteri"></div>
          <div class="form-group">
            <label>Ruolo</label>
            <label style="font-weight:400;"><input type="radio" name="nu-role" value="Admin"> Admin - Accesso completo a tutte le sezioni</label>
            <label style="font-weight:400;"><input type="radio" name="nu-role" value="Dipendente" checked> Dipendente - Accesso limitato alle sezioni abilitate</label>
          </div>
          <div class="form-group">
            <label>Permessi sezioni (Dipendente)</label>
            <label style="font-weight:400;"><input id="nu-p" type="checkbox" checked> Gestione Ricambi (Visualizza)</label>
            <label style="font-weight:400;"><input id="nu-pe" type="checkbox" checked> Gestione Ricambi (Consenti modifiche)</label>
            <label style="font-weight:400;"><input id="nu-pp" type="checkbox"> Gestione Ricambi (Visualizzazione prezzi)</label>
            <label style="font-weight:400;"><input id="nu-d" type="checkbox" checked> Gestione Ordini (Visualizza)</label>
            <label style="font-weight:400;"><input id="nu-de" type="checkbox"> Gestione Ordini (Consenti modifiche)</label>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" onclick="closeModal('modal-new-user')">Annulla</button>
          <button class="btn btn-primary" onclick="createUser()">Salva utente</button>
        </div>
      </div>
    </div>
    <script>
      async function createUser() {{
        const role = document.querySelector('input[name="nu-role"]:checked').value;
        try {{
          await apiCall('/api/users', 'POST', {{
            username: document.getElementById('nu-user').value,
            password: document.getElementById('nu-pass').value,
            role,
            perm_products: document.getElementById('nu-p').checked,
            perm_products_edit: document.getElementById('nu-pe').checked,
            perm_products_prices: document.getElementById('nu-pp').checked,
            perm_documents: document.getElementById('nu-d').checked,
            perm_documents_edit: document.getElementById('nu-de').checked,
            is_active: true
          }});
          location.reload();
        }} catch (e) {{ showToast(e.message, 'error'); }}
      }}
      async function toggleActive(id, active) {{
        await apiCall('/api/users/' + id, 'PUT', {{ is_active: !!active }});
        location.reload();
      }}
    </script>
    """
    return render_layout("Gestione sotto utenti", "users", user, content)


def render_loaded_unloaded(user: dict, v_mode: str, query: dict) -> str:
    is_loaded = (v_mode == "loaded")
    title = "Prodotti inseriti per data" if is_loaded else "Prodotti scaricati per data"
    dfrom = (query.get("from", [datetime.now().strftime("%Y-%m-%d")])[0] or "").strip()
    dto = (query.get("to", [datetime.now().strftime("%Y-%m-%d")])[0] or "").strip()

    conn = get_connection()
    try:
        if is_loaded:
            rows = conn.execute(
                "SELECT id, title, ricambipro_code, created_at AS dt, created_by AS op FROM products WHERE created_at >= ? AND created_at <= ? ORDER BY id DESC",
                (dfrom, dto + " 23:59:59"),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT product_id AS id, product_title AS title, product_code AS ricambipro_code, created_at AS dt, operator AS op FROM warehouse_movements WHERE action_type LIKE '%Scarica%' AND created_at >= ? AND created_at <= ? ORDER BY id DESC",
                (dfrom, dto + " 23:59:59"),
            ).fetchall()
    finally:
        conn.close()

    tr = "".join(
        f"""<tr>
          <td>{ESC(r['title'])}</td>
          <td><strong>{ESC(r['ricambipro_code'])}</strong></td>
          <td>{ESC(r['dt'])}</td>
          <td>{ESC(r['op'])}</td>
          <td>{'<a class="btn btn-sm btn-outline-blue" href="/pannello/index.php?m=products&v=edit&id=' + str(r['id']) + '">Scheda</a>' if r['id'] else '-'}</td>
        </tr>"""
        for r in rows
    )
    content = f"""
    <div class="page-header"><h1 class="page-title">{ESC(title)}</h1></div>
    <div class="panel">
      <div class="panel-body">
        <form method="GET" action="/pannello/index.php" class="inline-form">
          <input type="hidden" name="m" value="products"><input type="hidden" name="v" value="{ESC(v_mode)}">
          <label style="margin:0;">Da:</label><input type="date" name="from" value="{ESC(dfrom)}" class="form-control" style="width:auto;">
          <label style="margin:0;">A:</label><input type="date" name="to" value="{ESC(dto)}" class="form-control" style="width:auto;">
          <button class="btn btn-primary" type="submit">Filtra</button>
        </form>
      </div>
    </div>
    <div class="panel">
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead><tr><th>Ricambio</th><th>Codice</th><th>Data</th><th>Account</th><th>Azioni</th></tr></thead>
          <tbody>{tr or '<tr><td colspan="5" style="text-align:center;">Nessun movimento nel periodo.</td></tr>'}</tbody>
        </table>
      </div>
    </div>
    """
    return render_layout(title, "users", user, content)


def render_channels(user: dict, channel: str) -> str:
    conn = get_connection()
    try:
        cfg = conn.execute("SELECT * FROM channel_configs WHERE channel = ?", (channel,)).fetchone()
    finally:
        conn.close()
    status = cfg["status"] if cfg else "Non collegato"
    acc = cfg["account_name"] if cfg else ""
    titles = {"ebay": "Canale eBay.it", "subito": "Canale Subito.it", "ovoko": "Canale Ovoko", "alibaba": "Canale Alibaba"}
    t = titles.get(channel, channel.title())

    content = f"""
    <div class="page-header"><h1 class="page-title">{ESC(t)}</h1></div>
    <div class="panel">
      <div class="panel-heading">Stato collegamento: <span class="badge badge-blue">{ESC(status)}</span></div>
      <div class="panel-body">
        <div class="form-group"><label>Account / Negozio</label><input id="ch-acc" class="form-control" value="{ESC(acc)}"></div>
        <div class="form-group"><label>Stato</label>
          <select id="ch-st" class="form-control">
            <option value="Collegato (Locale)" {'selected' if 'Collegato' in status else ''}>Collegato (Locale)</option>
            <option value="Attivo" {'selected' if 'Attivo' in status else ''}>Attivo</option>
            <option value="Non collegato" {'selected' if 'Non collegato' in status else ''}>Non collegato</option>
          </select>
        </div>
        <button class="btn btn-primary" onclick="saveChannel()">Salva configurazione</button>
      </div>
    </div>
    <script>
      async function saveChannel() {{
        await apiCall('/api/channels', 'POST', {{
          channel: '{ESC(channel)}',
          account_name: document.getElementById('ch-acc').value,
          status: document.getElementById('ch-st').value
        }});
        showToast('Configurazione canale salvata!', 'success');
        setTimeout(() => location.reload(), 600);
      }}
    </script>
    """
    return render_layout(t, "channels", user, content)


def render_payments(user: dict) -> str:
    conn = get_connection()
    try:
        pp = conn.execute("SELECT value FROM app_settings WHERE key='payment_paypal_email'").fetchone()["value"]
        iban = conn.execute("SELECT value FROM app_settings WHERE key='payment_sdd_iban'").fetchone()["value"]
    finally:
        conn.close()
    content = f"""
    <div class="page-header"><h1 class="page-title">Impostazione metodi di pagamento</h1></div>
    <div class="row">
      <div class="col-md-6">
        <div class="panel">
          <div class="panel-heading">Metodi in entrata (PayPal)</div>
          <div class="panel-body">
            <div class="form-group"><label>Email PayPal</label><input id="pay-pp" class="form-control" value="{ESC(pp)}"></div>
            <button class="btn btn-primary" onclick="savePay()">Salva PayPal</button>
          </div>
        </div>
      </div>
      <div class="col-md-6">
        <div class="panel">
          <div class="panel-heading">SDD B2B (TSPay)</div>
          <div class="panel-body">
            <div class="form-group"><label>IBAN addebito</label><input id="pay-iban" class="form-control" value="{ESC(iban)}"></div>
            <button class="btn btn-primary" onclick="savePay()">Salva IBAN</button>
          </div>
        </div>
      </div>
    </div>
    <script>
      async function savePay() {{
        await apiCall('/api/payments', 'POST', {{
          payment_paypal_email: document.getElementById('pay-pp').value,
          payment_sdd_iban: document.getElementById('pay-iban').value
        }});
        showToast('Metodi di pagamento salvati!', 'success');
      }}
    </script>
    """
    return render_layout("Metodi di pagamento", "settings", user, content)


def render_couriers(user: dict) -> str:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM couriers ORDER BY name").fetchall()
    finally:
        conn.close()
    tr = "".join(
        f"""<tr>
          <td><strong>{ESC(r['name'])}</strong></td>
          <td>{ESC(r['email'])}</td>
          <td style="font-size:12px;">{ESC(r['tracking_url'])}</td>
          <td><button class="btn btn-sm btn-danger" onclick="delCourier({r['id']})">Elimina</button></td>
        </tr>"""
        for r in rows
    )
    content = f"""
    <div class="page-header">
      <h1 class="page-title">Impostazione corrieri</h1>
      <button class="btn btn-primary" onclick="openModal('modal-cour')">+ Aggiungi nuovo corriere</button>
    </div>
    <div class="panel">
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead><tr><th>Corriere</th><th>E-mail</th><th>Link cerca spedizione</th><th>Azioni</th></tr></thead>
          <tbody>{tr}</tbody>
        </table>
      </div>
    </div>
    <div id="modal-cour" class="modal-backdrop">
      <div class="modal-box">
        <div class="modal-header"><span>Aggiungi nuovo corriere</span><button class="btn btn-sm" onclick="closeModal('modal-cour')">✕</button></div>
        <div class="modal-body">
          <div class="form-group"><label>Nome Corriere *</label><input id="c-name" class="form-control"></div>
          <div class="form-group"><label>E-mail *</label><input id="c-email" class="form-control"></div>
          <div class="form-group"><label>Link cerca spedizione</label><input id="c-url" class="form-control"></div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" onclick="closeModal('modal-cour')">Annulla</button>
          <button class="btn btn-primary" onclick="addCourier()">Salva</button>
        </div>
      </div>
    </div>
    <script>
      async function addCourier() {{
        await apiCall('/api/couriers', 'POST', {{
          name: document.getElementById('c-name').value,
          email: document.getElementById('c-email').value,
          tracking_url: document.getElementById('c-url').value
        }});
        location.reload();
      }}
      async function delCourier(id) {{ await apiCall('/api/couriers/' + id, 'DELETE'); location.reload(); }}
    </script>
    """
    return render_layout("Impostazione corrieri", "settings", user, content)


def render_shipping_groups(user: dict) -> str:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM shipping_groups ORDER BY id").fetchall()
    finally:
        conn.close()
    tr = "".join(
        f"""<tr>
          <td><strong>{ESC(r['name'])}</strong></td>
          <td>{ESC(r['carton'])}</td>
          <td>{ESC(r['prototypes'])}</td>
          <td>€ {r['rate_italy']:.2f}</td>
          <td>€ {r['rate_france']:.2f}</td>
          <td>€ {r['rate_germany']:.2f}</td>
          <td>€ {r['rate_spain']:.2f}</td>
          <td><button class="btn btn-sm btn-danger" onclick="delGrp({r['id']})">Elimina</button></td>
        </tr>"""
        for r in rows
    )
    content = f"""
    <div class="page-header">
      <h1 class="page-title">Costo spedizioni per gruppi</h1>
      <button class="btn btn-primary" onclick="openModal('modal-grp')">+ Aggiungi nuovo gruppo</button>
    </div>
    <div class="panel">
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead><tr><th>Gruppo</th><th>Cartone</th><th>Prototipi - Ricambi</th><th>Italia</th><th>Francia</th><th>Germania</th><th>Spagna</th><th>Azioni</th></tr></thead>
          <tbody>{tr}</tbody>
        </table>
      </div>
    </div>
    <div id="modal-grp" class="modal-backdrop">
      <div class="modal-box">
        <div class="modal-header"><span>Aggiungi nuovo gruppo</span><button class="btn btn-sm" onclick="closeModal('modal-grp')">✕</button></div>
        <div class="modal-body">
          <div class="form-group"><label>Nome gruppo</label><input id="g-name" class="form-control"></div>
          <div class="form-group"><label>Cartone</label><input id="g-cart" class="form-control" value="Cartone M"></div>
          <div class="form-group"><label>Prototipi / Ricambi</label><input id="g-proto" class="form-control"></div>
          <div class="row">
            <div class="col-md-3 form-group"><label>Italia (€)</label><input id="g-it" type="number" class="form-control" value="12"></div>
            <div class="col-md-3 form-group"><label>Francia (€)</label><input id="g-fr" type="number" class="form-control" value="22"></div>
            <div class="col-md-3 form-group"><label>Germania (€)</label><input id="g-de" type="number" class="form-control" value="20"></div>
            <div class="col-md-3 form-group"><label>Spagna (€)</label><input id="g-es" type="number" class="form-control" value="24"></div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" onclick="closeModal('modal-grp')">Annulla</button>
          <button class="btn btn-primary" onclick="addGrp()">Salva</button>
        </div>
      </div>
    </div>
    <script>
      async function addGrp() {{
        await apiCall('/api/shipping/groups', 'POST', {{
          name: document.getElementById('g-name').value,
          carton: document.getElementById('g-cart').value,
          prototypes: document.getElementById('g-proto').value,
          rate_italy: document.getElementById('g-it').value,
          rate_france: document.getElementById('g-fr').value,
          rate_germany: document.getElementById('g-de').value,
          rate_spain: document.getElementById('g-es').value
        }});
        location.reload();
      }}
      async function delGrp(id) {{ await apiCall('/api/shipping/groups/' + id, 'DELETE'); location.reload(); }}
    </script>
    """
    return render_layout("Costo spedizioni per gruppi", "settings", user, content)


def render_shipping_prototypes(user: dict) -> str:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM shipping_prototypes ORDER BY prototype_name").fetchall()
    finally:
        conn.close()
    tr = "".join(
        f"<tr><td><strong>{ESC(r['prototype_name'])}</strong></td><td>€ {r['rate_italy']:.2f}</td><td>€ {r['rate_france']:.2f}</td><td>€ {r['rate_germany']:.2f}</td><td>€ {r['rate_spain']:.2f}</td><td><button class='btn btn-sm btn-danger' onclick='delSp({r['id']})'>Elimina</button></td></tr>"
        for r in rows
    )
    content = f"""
    <div class="page-header"><h1 class="page-title">Configurazione costi spedizioni singoli</h1></div>
    <div class="panel">
      <div class="panel-heading">Aggiungi prodotto singolo</div>
      <div class="panel-body inline-form">
        <input id="sp-name" class="form-control" style="flex:1;" placeholder="Nome ricambio (es. Paraurti anteriore)">
        <input id="sp-it" type="number" class="form-control" style="width:90px;" value="15" title="Italia">
        <input id="sp-fr" type="number" class="form-control" style="width:90px;" value="28" title="Francia">
        <input id="sp-de" type="number" class="form-control" style="width:90px;" value="25" title="Germania">
        <input id="sp-es" type="number" class="form-control" style="width:90px;" value="30" title="Spagna">
        <button class="btn btn-primary" onclick="addSp()">Aggiungi</button>
      </div>
    </div>
    <div class="panel">
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead><tr><th>Ricambio</th><th>Italia</th><th>Francia</th><th>Germania</th><th>Spagna</th><th>Azioni</th></tr></thead>
          <tbody>{tr}</tbody>
        </table>
      </div>
    </div>
    <script>
      async function addSp() {{
        await apiCall('/api/shipping/prototypes', 'POST', {{
          prototype_name: document.getElementById('sp-name').value,
          rate_italy: document.getElementById('sp-it').value,
          rate_france: document.getElementById('sp-fr').value,
          rate_germany: document.getElementById('sp-de').value,
          rate_spain: document.getElementById('sp-es').value
        }});
        location.reload();
      }}
      async function delSp(id) {{ await apiCall('/api/shipping/prototypes/' + id, 'DELETE'); location.reload(); }}
    </script>
    """
    return render_layout("Costi spedizioni singoli", "settings", user, content)


def render_part_aliases(user: dict) -> str:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM part_aliases ORDER BY id DESC").fetchall()
    finally:
        conn.close()
    tr = "".join(
        f"<tr><td>{ESC(r['original_name'])}</td><td><strong>{ESC(r['custom_name'])}</strong></td><td><button class='btn btn-sm btn-danger' onclick='delAl({r['id']})'>Elimina</button></td></tr>"
        for r in rows
    )
    content = f"""
    <div class="page-header">
      <h1 class="page-title">Nomi ricambi personalizzati</h1>
      <button class="btn btn-primary" onclick="openModal('modal-alias')">+ Aggiungi nomi</button>
    </div>
    <div class="panel">
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead><tr><th>Nome ricambio attuale</th><th>Tuo nome ricambio</th><th>Azioni</th></tr></thead>
          <tbody>{tr}</tbody>
        </table>
      </div>
    </div>
    <div id="modal-alias" class="modal-backdrop">
      <div class="modal-box">
        <div class="modal-header"><span>Aggiungi nomi</span><button class="btn btn-sm" onclick="closeModal('modal-alias')">✕</button></div>
        <div class="modal-body">
          <div class="form-group"><label>Nome ricambio attuale</label><input id="al-orig" class="form-control"></div>
          <div class="form-group"><label>Tuo nuovo nome</label><input id="al-cust" class="form-control"></div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" onclick="closeModal('modal-alias')">Annulla</button>
          <button class="btn btn-primary" onclick="addAl()">Salva</button>
        </div>
      </div>
    </div>
    <script>
      async function addAl() {{
        await apiCall('/api/aliases', 'POST', {{ original_name: document.getElementById('al-orig').value, custom_name: document.getElementById('al-cust').value }});
        location.reload();
      }}
      async function delAl(id) {{ await apiCall('/api/aliases/' + id, 'DELETE'); location.reload(); }}
    </script>
    """
    return render_layout("Nomi ricambi personalizzati", "settings", user, content)


def render_seo_templates(user: dict) -> str:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM seo_templates ORDER BY id").fetchall()
    finally:
        conn.close()
    cards = ""
    for r in rows:
        cards += f"""
        <div class="panel">
          <div class="panel-heading">{ESC(r['category'])}</div>
          <div class="panel-body">
            <div class="form-group">
              <label>COMPOSIZIONE TITOLO (Max 80 caratteri)</label>
              <input id="seo-t-{r['id']}" class="form-control" value="{ESC(r['title_template'])}">
            </div>
            <div class="form-group">
              <label>COMPOSIZIONE DESCRIZIONE (CORPO ANNUNCIO)</label>
              <textarea id="seo-d-{r['id']}" class="form-control" rows="2">{ESC(r['description_template'])}</textarea>
            </div>
            <button class="btn btn-sm btn-primary" onclick="saveSeo({r['id']}, '{ESC(r['category'])}')">Salva modifiche</button>
          </div>
        </div>"""
    content = f"""
    <div class="page-header"><h1 class="page-title">Titoli e descrizioni personalizzati</h1></div>
    <div class="alert alert-info">Token disponibili: <code>{{NOME_RICAMBIO}}</code>, <code>{{MARCA}}</code>, <code>{{MODELLO}}</code>, <code>{{ANNO}}</code>, <code>{{CILINDRATA}}</code>, <code>{{ALIMENTAZIONE}}</code>, <code>{{CODICE_MOTORE}}</code>, <code>{{CODICE_OE}}</code>, <code>{{KM}}</code>, <code>{{NOTE}}</code></div>
    {cards}
    <script>
      async function saveSeo(id, category) {{
        await apiCall('/api/seo', 'POST', {{
          category,
          title_template: document.getElementById('seo-t-' + id).value,
          description_template: document.getElementById('seo-d-' + id).value
        }});
        showToast('Template SEO salvato per ' + category, 'success');
      }}
    </script>
    """
    return render_layout("Titoli e descrizioni personalizzati", "settings", user, content)
