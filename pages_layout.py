"""Shared layout, navbar, login, dashboard, and info pages for RicambiPro Plus."""

from datetime import datetime
import html

from db import get_connection

ESC = html.escape

FUEL_OPTIONS = [
    "Seleziona", "Benzina", "Diesel", "Bifuel/Gas", "Bifuel/Metano",
    "Hybrid", "Elettrica", "TwinAir", "GPL", "Metano",
]

CARRIERS_LIST = [
    "GLS", "Bartolini (BRT)", "SDA", "DHL", "Poste Italiane", "UPS", "TNT",
    "FedEx", "Nexive", "Susa", "Arco Spedizioni", "FERCAM", "TWS", "InPost",
    "Ritiro in sede",
]


def render_login(error_msg: str = "") -> str:
    err_html = f'<div class="alert alert-danger">{ESC(error_msg)}</div>' if error_msg else ""
    return f"""<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>RicambiPro - Accesso Locale</title>
  <link rel="stylesheet" href="/static/css/ricambipro.css">
</head>
<body>
  <div class="login-wrap">
    <div class="login-card">
      <div style="text-align:center;margin-bottom:20px;">
        <span class="brand-badge" style="font-size:18px;padding:6px 14px;">🚚 RPM PLUS</span>
        <div class="brand-sub" style="margin-top:6px;">by RicambiPro Marketplace • Edizione Locale</div>
      </div>
      {err_html}
      <form method="POST" action="/login">
        <div class="form-group">
          <label>Username</label>
          <input class="form-control" type="text" name="username" required autofocus placeholder="es. gennaro.liguori">
        </div>
        <div class="form-group">
          <label>Password</label>
          <input class="form-control" type="password" name="password" required placeholder="Password">
        </div>
        <button class="btn btn-primary" style="width:100%;margin-top:6px;" type="submit">Accedi al gestionale</button>
      </form>
      <div style="margin-top:16px;font-size:12px;color:#636e72;text-align:center;">
        Database locale SQLite • Nessuna dipendenza esterna
      </div>
    </div>
  </div>
</body>
</html>"""


def render_layout(title: str, active_nav: str, user: dict, content_html: str) -> str:
    uname = ESC(user.get("username", ""))
    role = ESC(user.get("role", ""))
    return f"""<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{ESC(title)} - RicambiPro</title>
  <link rel="stylesheet" href="/static/css/ricambipro.css">
</head>
<body>
  <nav class="navbar-default no-print">
    <div class="navbar-inner">
      <a class="navbar-brand" href="/pannello/index.php">
        <span class="brand-badge">🚚 RPM PLUS</span>
      </a>
      <ul class="nav-menu">
        <li class="nav-item {'active' if active_nav == 'home' else ''}">
          <a class="nav-link" href="/pannello/index.php">Home</a>
        </li>
        <li class="nav-item {'active' if active_nav == 'insert' else ''}">
          <a class="nav-link dropdown-toggle" href="#"><span class="nav-cam-icon">📷</span> Inserisci ricambi ▾</a>
          <ul class="dropdown-menu">
            <li class="dropdown-header">Inserimento</li>
            <li><a href="/pannello/index.php?m=products&v=add">Inserisci con Infocar</a></li>
            <li><a href="/pannello/index.php?m=warehouse&v=quickLoadNew">Inserimento standard</a></li>
          </ul>
        </li>
        <li class="nav-item {'active' if active_nav == 'search' else ''}">
          <a class="nav-link" href="/pannello/index.php?m=products&v=search">Cerca prodotti</a>
        </li>
        <li class="nav-item {'active' if active_nav == 'trash' else ''}">
          <a class="nav-link" href="/pannello/index.php?m=products&v=trash">Cestino</a>
        </li>
        <li class="nav-item {'active' if active_nav == 'warehouse' else ''}">
          <a class="nav-link dropdown-toggle" href="#">Magazzino ▾</a>
          <ul class="dropdown-menu">
            <li class="dropdown-header">Gestione magazzino</li>
            <li><a href="/pannello/index.php?m=warehouses&v=locations&action=camera">Movimentazioni di magazzino</a></li>
            <li><a href="/pannello/index.php?m=warehouses&v=locations">Gestione ubicazioni di magazzino</a></li>
            <li><a href="/pannello/index.php?m=products&v=list&online=0">Lista prodotti offline</a></li>
            <li><a href="/pannello/index.php?m=warehouse&v=print&type=perDay">Stampa carico giornaliero</a></li>
            <li><a href="/pannello/index.php?m=products&v=list">Giacenze prodotti</a></li>
            <li><a href="/pannello/index.php?m=products&v=list_new">Lista prodotti per veicolo</a></li>
            <li><a href="/pannello/index.php?m=exports&v=list">Lista esportazione database</a></li>
          </ul>
        </li>
        <li class="nav-item {'active' if active_nav == 'sales' else ''}">
          <a class="nav-link dropdown-toggle" href="#">Vendite ▾</a>
          <ul class="dropdown-menu">
            <li class="dropdown-header">Gestione vendite</li>
            <li><a href="/pannello/index.php?m=reports&v=index">Vendite globali</a></li>
            <li><a href="/pannello/index.php?m=ebay&v=documents&t=1">Vendite dal tuo negozio eBay</a></li>
            <li><a href="/pannello/index.php?m=ebay&v=documents&t=4">Vendite RicambiPro/eBay</a></li>
            <li><a href="/pannello/index.php?m=documents&v=list&t=1">Vendite RicambiPro e-commerce</a></li>
            <li><a href="/pannello/index.php?m=documents&v=list&t=7">Vendite Subito.it</a></li>
            <li><a href="/pannello/index.php?m=documents&v=list&t=5">Vendite Negozio Ovoko</a></li>
            <li class="dropdown-divider"></li>
            <li class="dropdown-header">Utility</li>
            <li><a href="/pannello/index.php?m=documents&v=ship">Ordini da spedire</a></li>
            <li><a href="/pannello/index.php?m=billing&v=list">Riepiloghi e fatture</a></li>
            <li class="dropdown-divider"></li>
            <li class="dropdown-header">Gestione resi</li>
            <li><a href="/pannello/index.php?m=documents&v=returns">Resi RicambiPro-eBay</a></li>
            <li><a href="/pannello/index.php?m=documents&v=returned">Resi rete carrozzerie</a></li>
          </ul>
        </li>
        <li class="nav-item {'active' if active_nav == 'channels' else ''}">
          <a class="nav-link dropdown-toggle" href="#">Canali di vendita ▾</a>
          <ul class="dropdown-menu">
            <li class="dropdown-header">Config. canali di vendita</li>
            <li><a href="/pannello/index.php?m=ebay&v=list">eBay.it</a></li>
            <li><a href="/pannello/index.php?m=subito&v=delegations">Subito.it</a></li>
            <li><a href="/pannello/index.php?m=tools&v=ovoko">Ovoko</a></li>
            <li><a href="/pannello/index.php?m=alibaba&v=delegations">Alibaba</a></li>
            <li><a href="/pannello/index.php?m=updates&v=index&page=Negozio-RicambiPro">Negozio RicambiPro</a></li>
          </ul>
        </li>
        <li class="nav-item {'active' if active_nav == 'users' else ''}">
          <a class="nav-link dropdown-toggle" href="#">Gestione operatori ▾</a>
          <ul class="dropdown-menu">
            <li class="dropdown-header">Gestisci operatori</li>
            <li><a href="/pannello/index.php?m=users&v=identities">Gestione sotto utenti</a></li>
            <li><a href="/pannello/index.php?m=products&v=loaded">Prodotti inseriti per data</a></li>
            <li><a href="/pannello/index.php?m=products&v=unloading">Prodotti scaricati per data</a></li>
          </ul>
        </li>
        <li class="nav-item {'active' if active_nav == 'settings' else ''}">
          <a class="nav-link dropdown-toggle" href="#">Impostazioni ▾</a>
          <ul class="dropdown-menu">
            <li class="dropdown-header">Impostazioni e aggiornamenti</li>
            <li><a href="/pannello/index.php?m=payments&v=methods">Impostazione metodi di pagamento</a></li>
            <li><a href="/pannello/index.php?m=shipping&v=couriers">Impostazione corrieri</a></li>
            <li><a href="/pannello/index.php?m=shipping&v=groups">Impostazione costo spedizioni (Gruppi)</a></li>
            <li><a href="/pannello/index.php?m=shipping&v=prototypes">Imp. costo spedizioni singoli</a></li>
            <li><a href="/pannello/index.php?m=products&v=prototypes&action=alias">Imp. nomi ricambi personalizzati</a></li>
            <li><a href="/pannello/index.php?m=tools&v=seo">Imp. titoli e descrizioni personalizzati</a></li>
            <li class="dropdown-divider"></li>
            <li><a href="/pannello/index.php?m=updates&v=index&page=impostazioni_iniziali">Impostazioni iniziali</a></li>
            <li><a href="/pannello/index.php?m=updates&v=index&page=vantaggi">Vantaggi e condizioni generali</a></li>
          </ul>
        </li>
        <li class="nav-item">
          <a class="nav-link" href="#" onclick="openModal('modal-assistenza');return false;">Assistenza</a>
        </li>
      </ul>
      <div class="nav-right">
        <span class="user-pill">{'👑' if user.get('is_admin') else '👤'} {uname} ({role})</span>
        <a class="btn btn-sm btn-outline" href="/pannello/index.php?m=index&v=login&action=logout" title="Esci">Esci ↪</a>
      </div>
    </div>
  </nav>

  <main class="main-content">
    {content_html}
  </main>

  <!-- Modal Assistenza -->
  <div id="modal-assistenza" class="modal-backdrop">
    <div class="modal-box">
      <div class="modal-header">
        <span>Assistenza RPM PLUS (Locale)</span>
        <button class="btn btn-sm" onclick="closeModal('modal-assistenza')">✕</button>
      </div>
      <div class="modal-body">
        <p>Stai utilizzando la riproduzione locale di <strong>RicambiPro (RPM PLUS)</strong>.</p>
        <ul>
          <li>Tutti i dati sono salvati localmente in SQLite (<code>ricambipro.db</code>).</li>
          <li>Le foto caricate vengono salvate in <code>static/uploads/</code>.</li>
          <li>Gli export CSV vengono generati nella cartella <code>exports/</code>.</li>
        </ul>
      </div>
      <div class="modal-footer">
        <button class="btn btn-primary" onclick="closeModal('modal-assistenza')">Chiudi</button>
      </div>
    </div>
  </div>

  <script src="/static/js/app.js"></script>
  <script src="/static/js/charts.js"></script>
</body>
</html>"""


def render_dashboard(user: dict, query: dict) -> str:
    conn = get_connection()
    try:
        today = datetime.now().strftime("%Y-%m-%d")
        company = conn.execute("SELECT value FROM app_settings WHERE key='company_name'").fetchone()["value"]
        absence = conn.execute("SELECT value FROM app_settings WHERE key='absence_mode'").fetchone()["value"] == "1"
        seller_level = conn.execute("SELECT value FROM app_settings WHERE key='ebay_seller_level'").fetchone()["value"]

        to_ship_ebay = conn.execute("SELECT COUNT(*) FROM orders WHERE status='Da spedire' AND platform LIKE '%eBay%'").fetchone()[0]
        to_ship_all = conn.execute("SELECT COUNT(*) FROM orders WHERE status='Da spedire'").fetchone()[0]
        returns_pending = conn.execute("SELECT COUNT(*) FROM orders WHERE is_return=1 AND return_status != 'Rimesso in vendita'").fetchone()[0]
        loaded_today = conn.execute("SELECT COUNT(*) FROM products WHERE is_deleted=0 AND created_at LIKE ?", (f"{today}%",)).fetchone()[0]

        plat_filter = (query.get("platform", [""])[0] or "").strip()
        q_filter = (query.get("q", [""])[0] or "").strip()

        sql = """SELECT o.*, GROUP_CONCAT(oi.title, ' | ') AS items_summary
                 FROM orders o
                 LEFT JOIN order_items oi ON oi.order_id = o.id
                 WHERE 1=1"""
        params = []
        if plat_filter:
            sql += " AND o.platform = ?"
            params.append(plat_filter)
        if q_filter:
            sql += " AND (o.order_number LIKE ? OR o.buyer_name LIKE ? OR oi.title LIKE ?)"
            like = f"%{q_filter}%"
            params.extend([like, like, like])
        sql += " GROUP BY o.id ORDER BY o.id DESC LIMIT 20"
        orders = conn.execute(sql, params).fetchall()
    finally:
        conn.close()

    rows_html = ""
    for o in orders:
        st = o["status"]
        badge = "badge-orange" if st == "Da spedire" else ("badge-green" if st == "Spedito" else "badge-blue")
        view_url = f"/pannello/index.php?m=ebay&v=viewDocument&d={o['id']}" if "eBay" in o["platform"] else f"/pannello/index.php?m=documents&v=edit&d={o['id']}"
        rows_html += f"""
        <tr>
          <td><span class="badge badge-blue">{ESC(o['platform'])}</span></td>
          <td><strong>{ESC(o['order_number'])}</strong></td>
          <td>{ESC(o['order_date'])}</td>
          <td>
            <div><strong>{ESC(o['buyer_name'])}</strong></div>
            <div style="font-size:12px;color:#636e72;">{ESC(o['items_summary'] or '-')}</div>
          </td>
          <td><strong>€ {o['total']:.2f}</strong></td>
          <td><span class="badge {badge}">{ESC(st)}</span></td>
          <td><a class="btn btn-sm btn-outline-blue" href="{view_url}">Visualizza</a></td>
        </tr>"""
    if not rows_html:
        rows_html = '<tr><td colspan="7" style="text-align:center;color:#636e72;">Nessun ordine trovato.</td></tr>'

    today_it = datetime.now().strftime("%d/%m/%Y")
    content = f"""
    <div class="row">
      <div class="col-md-4">
        <div class="panel">
          <div class="panel-heading">Ciao {ESC(company)}, oggi è {today_it}</div>
          <div class="panel-body">
            <p style="margin:0;color:#636e72;">Pannello locale operativo • Tutti i moduli attivi.</p>
          </div>
        </div>

        <div class="panel">
          <div class="panel-heading">Azioni</div>
          <div class="panel-body">
            <ul class="kpi-list">
              <li>
                <a href="/pannello/index.php?m=documents&v=ship">🔥 Spedisci per eBay/RicambiPro</a>
                <span class="badge badge-red">{to_ship_ebay}</span>
              </li>
              <li>
                <a href="/pannello/index.php?m=documents&v=returns">Resi in attesa eBay/RicambiPro</a>
                <span class="badge badge-orange">{returns_pending}</span>
              </li>
              <li>
                <a href="/pannello/index.php?m=documents&v=ship">Ordini da spedire</a>
                <span class="badge badge-blue">{to_ship_all}</span>
              </li>
              <li>
                <a href="/pannello/index.php?m=products&v=loaded">Ricambi inseriti oggi</a>
                <span class="badge badge-green">{loaded_today}</span>
              </li>
            </ul>
          </div>
        </div>

        <div class="panel">
          <div class="panel-heading">Nuovo / Attenzione</div>
          <div class="panel-body">
            <div class="alert alert-info" style="margin-bottom:8px;">
              <strong>Modalità Locale:</strong> Backup automatico su <code>ricambipro.db</code>.
            </div>
            <div class="alert alert-warning" style="margin-bottom:0;">
              <strong>Regolamento sicurezza prodotti:</strong> Verifica sempre i codici OE prima della pubblicazione.
            </div>
          </div>
        </div>

        <div class="panel">
          <div class="panel-heading">Livello del venditore eBay</div>
          <div class="panel-body">
            <span class="badge badge-green" style="font-size:13px;">✓ {ESC(seller_level)}</span>
          </div>
        </div>

        <div class="panel">
          <div class="panel-heading">Programma assenza</div>
          <div class="panel-body" style="display:flex;align-items:center;justify-content:space-between;">
            <span>Stato: <strong>{'ATTIVO' if absence else 'Disattivato'}</strong></span>
            <button class="btn btn-sm {'btn-danger' if absence else 'btn-outline'}" onclick="toggleAbsence({0 if absence else 1})">
              {'Disattiva' if absence else 'Attiva assenza'}
            </button>
          </div>
        </div>
      </div>

      <div class="col-md-8">
        <div class="panel">
          <div class="panel-heading">
            <span>Ordini recenti</span>
            <form method="GET" action="/pannello/index.php" class="inline-form">
              <select name="platform" class="form-control" style="width:auto;" onchange="this.form.submit()">
                <option value="">🔥 Vendite globali</option>
                <option value="Gest-eBay" {'selected' if plat_filter=='Gest-eBay' else ''}>Gest-eBay</option>
                <option value="RicambiPro" {'selected' if plat_filter=='RicambiPro' else ''}>RicambiPro</option>
                <option value="Ovoko" {'selected' if plat_filter=='Ovoko' else ''}>Ovoko</option>
                <option value="Subito.it" {'selected' if plat_filter=='Subito.it' else ''}>Subito.it</option>
              </select>
            </form>
          </div>
          <div class="panel-body">
            <form method="GET" action="/pannello/index.php" class="inline-form" style="margin-bottom:12px;">
              <input type="hidden" name="platform" value="{ESC(plat_filter)}">
              <input class="form-control" style="flex:1;min-width:220px;" type="text" name="q" value="{ESC(q_filter)}" placeholder="Cerca ordini, nome cliente o ricambi venduti">
              <button class="btn btn-primary" type="submit">Cerca</button>
              <a class="btn btn-outline" href="/pannello/index.php?m=documents&v=ship">Ordini da spedire</a>
            </form>
            <div class="table-wrap">
              <table class="rp-table">
                <thead>
                  <tr>
                    <th>Piattaforma</th>
                    <th>Numero</th>
                    <th>Data</th>
                    <th>Acquirente</th>
                    <th>Totale</th>
                    <th>Stato</th>
                    <th>Azioni</th>
                  </tr>
                </thead>
                <tbody>{rows_html}</tbody>
              </table>
            </div>
          </div>
        </div>

        <div class="alert alert-warning">
          💡 <em>"L'organizzazione del magazzino è la chiave per spedire più velocemente e ridurre i resi."</em> — <strong>RPM PLUS Locale</strong>
        </div>
      </div>
    </div>
    <script>
      async function toggleAbsence(enable) {{
        try {{
          await apiCall('/api/settings/absence', 'POST', {{ enabled: !!enable }});
          location.reload();
        }} catch (e) {{ showToast(e.message, 'error'); }}
      }}
    </script>
    """
    return render_layout("Dashboard", "home", user, content)


def render_updates_info(user: dict, page: str) -> str:
    titles = {
        "impostazioni_iniziali": "Impostazioni iniziali",
        "vantaggi": "Vantaggi e condizioni generali",
        "Infocar": "Licenza Infocar",
        "ultimi-aggiornamenti": "Aggiornamenti di sistema",
        "Negozio-RicambiPro": "Negozio RicambiPro",
    }
    t = titles.get(page, page.replace("-", " ").title())
    content = f"""
    <div class="page-header">
      <h1 class="page-title">{ESC(t)}</h1>
      <a class="btn btn-outline" href="/pannello/index.php">Torna a Home</a>
    </div>
    <div class="panel">
      <div class="panel-heading">{ESC(t)}</div>
      <div class="panel-body">
        <p>Sezione informativa locale per <strong>{ESC(t)}</strong>.</p>
        <p>In questa istanza locale tutti i dati di magazzino, ordini, spedizioni e operatori sono gestiti autonomamente sul tuo PC senza dipendere dal server remoto.</p>
      </div>
    </div>
    """
    return render_layout(t, "settings", user, content)
