"""Sales reports, channel order lists, shipping, order details, returns, and billing pages."""

import json

from db import get_connection
from pages_layout import CARRIERS_LIST, ESC, render_layout


def render_global_sales(user: dict, query: dict) -> str:
    year = (query.get("year", [""])[0] or "").strip()
    dfrom = (query.get("from", [""])[0] or "").strip()
    dto = (query.get("to", [""])[0] or "").strip()

    conn = get_connection()
    try:
        sql = "SELECT * FROM orders WHERE 1=1"
        params = []
        if year:
            sql += " AND order_date LIKE ?"
            params.append(f"{year}%")
        if dfrom:
            sql += " AND order_date >= ?"
            params.append(dfrom)
        if dto:
            sql += " AND order_date <= ?"
            params.append(dto + " 23:59")
        orders = conn.execute(sql, params).fetchall()
    finally:
        conn.close()

    tot_amt = sum(o["total"] for o in orders)
    tot_cnt = len(orders)
    rp_orders = [o for o in orders if "RicambiPro" in o["platform"]]
    ov_orders = [o for o in orders if "Ovoko" in o["platform"]]
    eb_orders = [o for o in orders if "eBay" in o["platform"]]

    by_plat_amt = {}
    by_plat_cnt = {}
    for o in orders:
        p = o["platform"]
        by_plat_amt[p] = round(by_plat_amt.get(p, 0.0) + o["total"], 2)
        by_plat_cnt[p] = by_plat_cnt.get(p, 0) + 1

    labels_js = json.dumps(list(by_plat_amt.keys()))
    amt_js = json.dumps(list(by_plat_amt.values()))
    cnt_js = json.dumps(list(by_plat_cnt.values()))

    content = f"""
    <div class="page-header">
      <h1 class="page-title">Vendite globali</h1>
      <div class="inline-form">
        <a class="btn btn-sm {'btn-primary' if not year else 'btn-outline'}" href="/pannello/index.php?m=reports&v=index">Tutti gli anni</a>
        {''.join(f'<a class="btn btn-sm {"btn-primary" if year==y else "btn-outline"}" href="/pannello/index.php?m=reports&v=index&year={y}">{y}</a>' for y in ("2023","2024","2025","2026"))}
      </div>
    </div>

    <div class="panel">
      <div class="panel-body">
        <form method="GET" action="/pannello/index.php" class="inline-form">
          <input type="hidden" name="m" value="reports"><input type="hidden" name="v" value="index">
          <label style="margin:0;">Da:</label><input type="date" name="from" value="{ESC(dfrom)}" class="form-control" style="width:auto;">
          <label style="margin:0;">A:</label><input type="date" name="to" value="{ESC(dto)}" class="form-control" style="width:auto;">
          <button class="btn btn-primary" type="submit">Filtra</button>
        </form>
      </div>
    </div>

    <div class="kpi-grid">
      <div class="kpi-box"><div class="kpi-label">Totale</div><div class="kpi-val">€ {tot_amt:.2f}</div><div style="font-size:12px;color:#636e72;">{tot_cnt} ordini</div></div>
      <div class="kpi-box"><div class="kpi-label">Rete vendita RicambiPro</div><div class="kpi-val">€ {sum(o['total'] for o in rp_orders):.2f}</div><div style="font-size:12px;color:#636e72;">{len(rp_orders)} ordini</div></div>
      <div class="kpi-box"><div class="kpi-label">Ovoko</div><div class="kpi-val">€ {sum(o['total'] for o in ov_orders):.2f}</div><div style="font-size:12px;color:#636e72;">{len(ov_orders)} ordini</div></div>
      <div class="kpi-box"><div class="kpi-label">Tuo account eBay</div><div class="kpi-val">€ {sum(o['total'] for o in eb_orders):.2f}</div><div style="font-size:12px;color:#636e72;">{len(eb_orders)} ordini</div></div>
    </div>

    <div class="row">
      <div class="col-md-6">
        <div class="panel">
          <div class="panel-heading">Report per importi (€)</div>
          <div class="panel-body"><canvas id="chart-amt" width="540" height="240" style="width:100%;height:auto;"></canvas></div>
        </div>
      </div>
      <div class="col-md-6">
        <div class="panel">
          <div class="panel-heading">Report per quantità (ordini)</div>
          <div class="panel-body"><canvas id="chart-cnt" width="540" height="240" style="width:100%;height:auto;"></canvas></div>
        </div>
      </div>
    </div>
    <script>
      window.addEventListener('DOMContentLoaded', () => {{
        renderBarChart('chart-amt', {labels_js}, {amt_js}, '#0075ff', '€');
        renderBarChart('chart-cnt', {labels_js}, {cnt_js}, '#22a06b', '');
      }});
    </script>
    """
    return render_layout("Vendite globali", "sales", user, content)


def render_orders_list(user: dict, m_mod: str, query: dict) -> str:
    t = query.get("t", [""])[0]
    ea = (query.get("ea", [""])[0] or "").strip()
    is_ebay = (m_mod == "ebay")

    conn = get_connection()
    try:
        sql = "SELECT * FROM orders WHERE 1=1"
        params = []
        if is_ebay:
            sql += " AND platform LIKE '%eBay%'"
            if ea:
                sql += " AND ebay_account = ?"
                params.append(ea)
            title = "Vendite dal tuo negozio eBay" if t == "1" else "Vendite RicambiPro/eBay"
        else:
            plat_map = {"1": "RicambiPro", "5": "Ovoko", "7": "Subito.it"}
            if t in plat_map:
                sql += " AND platform = ?"
                params.append(plat_map[t])
                title = f"Vendite {plat_map[t]}"
            else:
                title = "Elenco vendite"
        sql += " ORDER BY id DESC"
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()

    tot = sum(r["total"] for r in rows)
    tr = ""
    for r in rows:
        view_url = f"/pannello/index.php?m=ebay&v=viewDocument&d={r['id']}" if "eBay" in r["platform"] else f"/pannello/index.php?m=documents&v=edit&d={r['id']}"
        acc_td = f"<td>{ESC(r['ebay_account'] or '-')}</td>" if is_ebay else ""
        tr += f"""
        <tr>
          <td><strong>{ESC(r['order_number'])}</strong></td>
          {acc_td}
          <td>{ESC(r['order_date'])}</td>
          <td>{ESC(r['buyer_name'])}</td>
          <td><strong>€ {r['total']:.2f}</strong></td>
          <td><span class="badge badge-blue">{ESC(r['status'])}</span></td>
          <td><a class="btn btn-sm btn-outline-blue" href="{view_url}">Visualizza scheda</a></td>
        </tr>"""
    if not tr:
        tr = f'<tr><td colspan="{7 if is_ebay else 6}" style="text-align:center;">Nessun ordine trovato.</td></tr>'

    ea_filter = ""
    if is_ebay:
        ea_filter = f"""
        <form method="GET" action="/pannello/index.php" class="inline-form" style="margin-bottom:12px;">
          <input type="hidden" name="m" value="ebay"><input type="hidden" name="v" value="documents"><input type="hidden" name="t" value="{ESC(t)}">
          <select name="ea" class="form-control" style="width:auto;" onchange="this.form.submit()">
            <option value="">Tutti gli account eBay</option>
            <option value="ecosystem_ricambi_usati" {'selected' if ea=='ecosystem_ricambi_usati' else ''}>ecosystem_ricambi_usati</option>
            <option value="ecosystem_cassino" {'selected' if ea=='ecosystem_cassino' else ''}>ecosystem_cassino</option>
          </select>
        </form>"""

    content = f"""
    <div class="page-header">
      <h1 class="page-title">{ESC(title)}</h1>
      <button class="btn btn-success" onclick="openModal('modal-new-order')">+ Nuovo ordine manuale</button>
    </div>
    <div class="panel">
      <div class="panel-heading"><span>Totale periodo: € {tot:.2f} ({len(rows)} ordini)</span></div>
      <div class="panel-body">
        {ea_filter}
        <div class="table-wrap">
          <table class="rp-table">
            <thead><tr><th>Numero</th>{'<th>Account</th>' if is_ebay else ''}<th>Data</th><th>Acquirente</th><th>Importo</th><th>Stato</th><th>Azioni</th></tr></thead>
            <tbody>{tr}</tbody>
          </table>
        </div>
      </div>
    </div>

    <div id="modal-new-order" class="modal-backdrop">
      <div class="modal-box">
        <div class="modal-header"><span>Registra Ordine</span><button class="btn btn-sm" onclick="closeModal('modal-new-order')">✕</button></div>
        <div class="modal-body">
          <div class="form-group"><label>Piattaforma</label>
            <select id="no-plat" class="form-control"><option>RicambiPro</option><option>Gest-eBay</option><option>Ovoko</option><option>Subito.it</option></select>
          </div>
          <div class="form-group"><label>Acquirente *</label><input id="no-buyer" class="form-control" required></div>
          <div class="form-group"><label>Ricambio venduto</label><input id="no-item" class="form-control" placeholder="es. Faro anteriore destro"></div>
          <div class="form-group"><label>Totale (€)</label><input id="no-total" type="number" step="0.01" class="form-control" value="100.00"></div>
          <div class="form-group"><label>Indirizzo spedizione</label><input id="no-addr" class="form-control"></div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-outline" onclick="closeModal('modal-new-order')">Annulla</button>
          <button class="btn btn-primary" onclick="createOrder()">Crea ordine</button>
        </div>
      </div>
    </div>
    <script>
      async function createOrder() {{
        await apiCall('/api/orders', 'POST', {{
          platform: document.getElementById('no-plat').value,
          buyer_name: document.getElementById('no-buyer').value,
          item_title: document.getElementById('no-item').value,
          total: document.getElementById('no-total').value,
          shipping_address: document.getElementById('no-addr').value,
          billing_address: document.getElementById('no-addr').value
        }});
        location.reload();
      }}
    </script>
    """
    return render_layout(title, "sales", user, content)


def render_orders_to_ship(user: dict) -> str:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM orders WHERE status = 'Da spedire' ORDER BY id DESC").fetchall()
        db_couriers = [c["name"] for c in conn.execute("SELECT name FROM couriers ORDER BY name").fetchall()]
    finally:
        conn.close()

    all_couriers = sorted(set(CARRIERS_LIST + db_couriers))
    tr = ""
    for r in rows:
        c_opts = '<option value="">-- Corriere --</option>' + "".join(
            f'<option value="{ESC(c)}" {"selected" if r["courier"]==c else ""}>{ESC(c)}</option>' for c in all_couriers
        )
        view_url = f"/pannello/index.php?m=ebay&v=viewDocument&d={r['id']}" if "eBay" in r["platform"] else f"/pannello/index.php?m=documents&v=edit&d={r['id']}"
        tr += f"""
        <tr>
          <td><span class="badge badge-blue">{ESC(r['platform'])}</span></td>
          <td><strong>{ESC(r['order_number'])}</strong></td>
          <td>{ESC(r['order_date'])}</td>
          <td>{ESC(r['buyer_name'])}</td>
          <td><strong>€ {r['total']:.2f}</strong></td>
          <td><select id="cour-{r['id']}" class="form-control" style="min-width:140px;">{c_opts}</select></td>
          <td><input id="trk-{r['id']}" class="form-control" style="min-width:140px;" value="{ESC(r['tracking'])}" placeholder="Tracking"></td>
          <td style="white-space:nowrap;">
            <button class="btn btn-sm btn-primary" onclick="saveShip({r['id']}, false)">Salva</button>
            <a class="btn btn-sm btn-outline" href="{view_url}">Visualizza</a>
            <button class="btn btn-sm btn-success" onclick="saveShip({r['id']}, true)">✓ Spedito</button>
          </td>
        </tr>"""
    if not tr:
        tr = '<tr><td colspan="8" style="text-align:center;color:#636e72;">Nessun ordine da spedire!</td></tr>'

    content = f"""
    <div class="page-header">
      <h1 class="page-title">Ordini da spedire</h1>
      <button class="btn btn-outline no-print" onclick="window.print()">🖨️ Stampa riepilogo</button>
    </div>
    <div class="panel">
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead><tr><th>PIATTAFORMA</th><th>NUMERO</th><th>DATA</th><th>ACQUIRENTE</th><th>TOTALE</th><th>CORRIERE</th><th>TRACKING</th><th>AZIONI</th></tr></thead>
          <tbody>{tr}</tbody>
        </table>
      </div>
    </div>
    <script>
      async function saveShip(id, markShipped) {{
        const payload = {{
          courier: document.getElementById('cour-' + id).value,
          tracking: document.getElementById('trk-' + id).value
        }};
        if (markShipped) payload.status = 'Spedito';
        await apiCall('/api/orders/' + id, 'PUT', payload);
        showToast(markShipped ? 'Ordine contrassegnato come spedito!' : 'Tracking salvato!', 'success');
        if (markShipped) setTimeout(() => location.reload(), 600);
      }}
    </script>
    """
    return render_layout("Ordini da spedire", "sales", user, content)


def render_order_detail(user: dict, oid: int, is_ebay: bool) -> str:
    conn = get_connection()
    try:
        o = conn.execute("SELECT * FROM orders WHERE id = ?", (oid,)).fetchone()
        if not o:
            return render_layout("Ordine non trovato", "sales", user, '<div class="alert alert-danger">Ordine non trovato.</div>')
        items = conn.execute("SELECT * FROM order_items WHERE order_id = ?", (oid,)).fetchall()
        db_couriers = [c["name"] for c in conn.execute("SELECT name FROM couriers ORDER BY name").fetchall()]
    finally:
        conn.close()

    all_couriers = sorted(set(CARRIERS_LIST + db_couriers))
    c_opts = '<option value="">Seleziona corriere</option>' + "".join(
        f'<option value="{ESC(c)}" {"selected" if o["courier"]==c else ""}>{ESC(c)}</option>' for c in all_couriers
    )
    statuses = ["Da spedire", "In attesa", "Accettato", "Pagato/Preso in carico", "Spedito", "Annullato"]
    st_opts = "".join(f'<option value="{s}" {"selected" if o["status"]==s else ""}>{s}</option>' for s in statuses)

    items_html = "".join(
        f"<tr><td>{ESC(it['product_code'] or '-')}</td><td>{ESC(it['title'])}</td><td>{it['quantity']}</td><td>€ {it['unit_price']:.2f}</td></tr>"
        for it in items
    )

    content = f"""
    <div class="page-header">
      <h1 class="page-title">Ordine {ESC(o['order_number'])} ({ESC(o['platform'])})</h1>
      <div class="inline-form no-print">
        <button class="btn btn-outline" onclick="window.print()">🖨️ Riepilogo</button>
        <a class="btn btn-outline" href="/pannello/index.php?m=documents&v=ship">← Ordini da spedire</a>
      </div>
    </div>

    <div class="row">
      <div class="col-md-6">
        <div class="panel">
          <div class="panel-heading">Spedizione & Stato</div>
          <div class="panel-body">
            <div class="form-group"><label>Corriere</label><select id="od-cour" class="form-control">{c_opts}</select></div>
            <div class="form-group"><label>Tracking</label><input id="od-trk" class="form-control" value="{ESC(o['tracking'])}"></div>
            <div class="form-group"><label>Stato ordine</label><select id="od-status" class="form-control">{st_opts}</select></div>
            <div class="form-group"><label>Note interne</label><textarea id="od-notes" class="form-control" rows="2">{ESC(o['internal_notes'])}</textarea></div>
            <button class="btn btn-primary" onclick="saveOrder(false)">Salva modifiche</button>
            <button class="btn btn-success" onclick="saveOrder(true)">✓ Contrassegna come spedito</button>
          </div>
        </div>
      </div>

      <div class="col-md-6">
        <div class="panel">
          <div class="panel-heading">Indirizzi & Contatti acquirente</div>
          <div class="panel-body">
            <p><strong>Acquirente:</strong> {ESC(o['buyer_name'])}</p>
            <p><strong>Email:</strong> {ESC(o['buyer_email'] or '-')} • <strong>Tel:</strong> {ESC(o['buyer_phone'] or '-')}</p>
            <p><strong>Spedizione:</strong> {ESC(o['shipping_address'] or '-')}</p>
            <p><strong>Fatturazione:</strong> {ESC(o['billing_address'] or '-')}</p>
            <p><strong>C.F. / P.IVA:</strong> {ESC(o['fiscal_code'] or '-')} / {ESC(o['vat_number'] or '-')} • <strong>SDI:</strong> {ESC(o['sdi_code'] or '-')}</p>
          </div>
        </div>
      </div>

      <div class="col-md-12">
        <div class="panel">
          <div class="panel-heading">Articoli dell'ordine (Totale: € {o['total']:.2f})</div>
          <div class="panel-body table-wrap">
            <table class="rp-table">
              <thead><tr><th>Codice</th><th>Ricambio</th><th>Quantità</th><th>Prezzo unit.</th></tr></thead>
              <tbody>{items_html or '<tr><td colspan="4">Nessun dettaglio articolo.</td></tr>'}</tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
    <script>
      async function saveOrder(shipNow) {{
        await apiCall('/api/orders/{o['id']}', 'PUT', {{
          courier: document.getElementById('od-cour').value,
          tracking: document.getElementById('od-trk').value,
          status: shipNow ? 'Spedito' : document.getElementById('od-status').value,
          internal_notes: document.getElementById('od-notes').value
        }});
        showToast('Ordine aggiornato!', 'success');
        setTimeout(() => location.reload(), 600);
      }}
    </script>
    """
    return render_layout(f"Ordine {o['order_number']}", "sales", user, content)


def render_returns(user: dict, v_mode: str) -> str:
    title = "Resi RicambiPro-eBay" if v_mode == "returns" else "Resi rete carrozzerie"
    conn = get_connection()
    try:
        rows = conn.execute(
            """SELECT o.*, GROUP_CONCAT(oi.title, ', ') AS items
               FROM orders o LEFT JOIN order_items oi ON oi.order_id=o.id
               WHERE o.is_return = 1 GROUP BY o.id ORDER BY o.id DESC"""
        ).fetchall()
    finally:
        conn.close()

    tr = "".join(
        f"""<tr>
          <td><strong>{ESC(r['order_number'])}</strong></td>
          <td>{ESC(r['order_date'])}</td>
          <td>{ESC(r['items'] or '-')}</td>
          <td><span class="badge badge-orange">{ESC(r['return_status'] or r['status'])}</span></td>
          <td>{ESC(r['buyer_name'])}</td>
          <td>
            <a class="btn btn-sm btn-outline-blue" href="/pannello/index.php?m=documents&v=edit&d={r['id']}">Scheda ordine</a>
            <button class="btn btn-sm btn-success" onclick="relist({r['id']})">Rimetti in vendita</button>
          </td>
        </tr>"""
        for r in rows
    )
    content = f"""
    <div class="page-header"><h1 class="page-title">{ESC(title)}</h1></div>
    <div class="panel">
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead><tr><th>N. ordine</th><th>Data ordine</th><th>Ricambio</th><th>Stato</th><th>Acquirente</th><th>Azioni</th></tr></thead>
          <tbody>{tr or '<tr><td colspan="6" style="text-align:center;">Nessun reso registrato.</td></tr>'}</tbody>
        </table>
      </div>
    </div>
    <script>
      async function relist(id) {{
        await apiCall('/api/orders/' + id + '/relist', 'POST');
        showToast('Ricambio rimesso in vendita online!', 'success');
        setTimeout(() => location.reload(), 600);
      }}
    </script>
    """
    return render_layout(title, "sales", user, content)


def render_billing(user: dict) -> str:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM billing_invoices ORDER BY id DESC").fetchall()
    finally:
        conn.close()

    tr = "".join(
        f"""<tr>
          <td>{ESC(r['issue_date'])}</td>
          <td><strong>{ESC(r['invoice_number'])}</strong></td>
          <td>{ESC(r['description'])}</td>
          <td>{ESC(r['due_date'])}</td>
          <td><strong>€ {r['total']:.2f}</strong></td>
          <td><span class="badge {'badge-green' if r['status']=='Pagata' else 'badge-orange'}">{ESC(r['status'])}</span></td>
          <td>
            {'<button class="btn btn-sm btn-primary" onclick="markPaid(' + str(r['id']) + ')">Allega pagamento</button>' if r['status']!='Pagata' else '<span style="color:#147a4b;font-size:12px;">✓ Saldata</span>'}
          </td>
        </tr>"""
        for r in rows
    )
    content = f"""
    <div class="page-header">
      <h1 class="page-title">Riepiloghi e fatture</h1>
      <a class="btn btn-outline" href="/pannello/index.php">Torna a home</a>
    </div>
    <div class="alert alert-success">✓ Status dei pagamenti regolare!</div>
    <div class="panel">
      <div class="panel-body table-wrap">
        <table class="rp-table">
          <thead><tr><th>Data emissione</th><th>Numero</th><th>Descrizione</th><th>Scadenza</th><th>Totale</th><th>Stato</th><th>Azioni</th></tr></thead>
          <tbody>{tr}</tbody>
        </table>
      </div>
    </div>
    <script>
      async function markPaid(id) {{
        await apiCall('/api/billing/pay', 'POST', {{ id, note: 'Pagamento registrato localmente' }});
        location.reload();
      }}
    </script>
    """
    return render_layout("Riepiloghi e fatture", "sales", user, content)
