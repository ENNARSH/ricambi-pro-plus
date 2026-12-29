# RicambiPro Plus (RPM PLUS) - Edizione Locale

Riproduzione locale autonoma del gestionale ricambi **RicambiPro (RPM PLUS)** in Python + SQLite, senza dipendenze esterne.

## Avvio rapido

```bash
./start.sh
# oppure
python3 app.py
```

Apri nel browser: `http://127.0.0.1:8090/pannello/index.php`

## Credenziali predefinite

- **Admin:** `gennaro.liguori` / `ennarsh123`
- **Operatore:** `operatore.magazzino` / `magazzino123`

## Moduli inclusi

- **Dashboard**: KPI operativi, ordini recenti con filtri per piattaforma/ricerca, programma assenza.
- **Inserimento ricambi**: Inserimento con Infocar locale (targa/omologazione/catalogo categorie) e Inserimento standard con upload foto.

## Fonti dati veicoli (reali, gratuite)

Il modulo "Inserisci con Infocar" ora usa fonti reali oltre al catalogo locale simulato:

- **VIN → NHTSA vPIC API** (`autodoc_source.py`, endpoint `/api/vehicles/decode_vin`): decodifica reale del telaio in casa, modello, anno, motore, cilindrata, carburante, carrozzeria, trazione, stabilimento. Cache SQLite (`vin_decodes`) per non ripetere le chiamate. Gratuita, senza API key.
- **Targa → cache locale**: i veicoli già inseriti in magazzino (tabella `vehicles`) diventano una cache targa→veicolo consultabile istantaneamente via `/api/vehicles/lookup`. Non esiste una fonte italiana gratuita per targa→veicolo (dati PRA/ACI a pagamento tramite rivenditori tipo Infocar): per una targa nuova usa il VIN o l'inserimento manuale.
- **Codice OE / nome ricambio → Autodoc** (endpoint `/api/autodoc/links`): Autodoc non espone API pubblica né ricerca targa, quindi il pannello genera link diretti al loro catalogo (`https://www.autodoc.it/?s=<OE>`) da aprire in una scheda.

Ordine di risoluzione in `/api/vehicles/lookup`: 1) catalogo Infocar locale → 2) VIN via NHTSA → 3) cache targa locale → 4) inserimento manuale.
- **Magazzino**: Cerca prodotti, Scheda prodotto completa con stampa etichetta, Cestino (ripristina/elimina), Movimentazioni con scanner codice, Gestione ubicazioni, Liste offline/giacenze/per veicolo, Stampa carico giornaliero, Export CSV.
- **Vendite & Ordini**: Report Vendite globali con grafici Canvas, Ordini per canale + creazione ordini manuali, Ordini da spedire con corriere/tracking inline, Scheda ordine, Resi con "Rimetti in vendita", Riepiloghi e fatture.
- **Operatori, Canali e Impostazioni**: Gestione sotto-utenti e permessi, log inserimenti/scarichi per data, configurazione canali, metodi di pagamento, corrieri, tariffe spedizione, nomi ricambi personalizzati e template SEO.
