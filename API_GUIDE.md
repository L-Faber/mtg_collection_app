# Guida all'API e Architettura Backend-Database

## Panoramica dell'Architettura

L'applicazione MTG Collection App utilizza un'architettura a tre livelli:

1. **Frontend**: Dashboard HTML/JavaScript con Bootstrap
2. **Backend**: Flask con API REST
3. **Database**: SQLite con SQLAlchemy ORM

## Schema del Database

Il database SQLite contiene due tabelle principali:

### Tabella `cards`

Rappresenta le carte Magic: The Gathering nella collezione dell'utente.

**Colonne principali:**
- `id`: Chiave primaria auto-incrementale
- `name`: Nome della carta (string, 255 char, obbligatorio)
- `set_code`: Codice del set (es. "neo", "mom") (string, 50 char, obbligatorio)
- `collector_number`: Numero del collezionista (string, 50 char, obbligatorio)
- `language`: Lingua della carta (string, 50 char, default "en")
- `quantity`: Quantità di copie (integer, default 1)
- `is_foil`: Se è foil (boolean, default False)
- `scryfall_id`: ID univoco Scryfall (string, 100 char, nullable)
- `image_small`: URL immagine piccola (string, 500 char, nullable)
- `image_large`: URL immagine grande (string, 500 char, nullable)
- `price_eur`: Prezzo in EUR (float, nullable)
- `price_usd`: Prezzo in USD (float, nullable)
- `price_mkm`: Prezzo CardMarket (float, nullable)
- `last_price`: Prezzo principale utilizzato (float, nullable)
- `last_updated`: Timestamp ultimo aggiornamento (datetime, obbligatorio)
- `notes`: Note utente (text, nullable)

**Vincolo univoco:**
La combinazione `(name, set_code, collector_number, language, is_foil)` deve essere unica per evitare duplicati.

### Tabella `price_history`

Traccia le variazioni di prezzo nel tempo.

**Colonne:**
- `id`: Chiave primaria auto-incrementale
- `card_id`: Riferimento alla carta (foreign key a cards.id)
- `old_price`: Prezzo precedente (float, nullable)
- `new_price`: Nuovo prezzo (float, nullable)
- `changed_at`: Timestamp della variazione (datetime, obbligatorio)
- `quantity`: Quantità al momento della variazione (integer, default 1)

**Relazione:**
Ogni carta può avere multiple voci di storico prezzi (relazione one-to-many).

## API REST Endpoints

### Cards API (`/api/cards`)

#### `GET /api/cards/`
Recupera tutte le carte con filtri opzionali.

**Parametri query:**
- `name`: Filtra per nome (case-insensitive, parziale)
- `set`: Filtra per codice set (case-sensitive, esatto)
- `language`: Filtra per lingua (esatto)
- `foil`: Filtra per stato foil ("true" o "false")
- `sort`: Campo di ordinamento ("name", "set", "price", "updated", "quantity")
- `direction`: Direzione ordinamento ("asc" o "desc")

**Esempi:**
```
GET /api/cards/?name=lightning&set=neo&foil=true&sort=price&direction=desc
```

**Response:**
```json
[
  {
    "id": 1,
    "name": "Lightning Bolt",
    "set_code": "lea",
    "collector_number": "68",
    "language": "en",
    "quantity": 4,
    "is_foil": false,
    "image_small": "https://cards.scryfall.io/small/front/e/0/e0ad9eed...",
    "image_large": "https://cards.scryfall.io/large/front/e/0/e0ad9eed...",
    "price_eur": 2.50,
    "price_usd": 2.99,
    "price_mkm": 2.80,
    "last_price": 2.80,
    "last_updated": "2024-01-15T10:30:00.000Z",
    "notes": "My favorite card"
  }
]
```

#### `GET /api/cards/<id>`
Recupera una singola carta per ID.

**Response:** Stesso formato della lista, ma singolo oggetto.

### Prices API (`/api/prices`)

#### `GET /api/prices/`
Recupera tutto lo storico delle variazioni di prezzo.

**Response:**
```json
[
  {
    "id": 123,
    "card_id": 45,
    "old_price": 2.50,
    "new_price": 2.80,
    "quantity": 4,
    "changed_at": "2024-01-15T10:30:00.000Z"
  }
]
```

#### `GET /api/prices/<id>`
Recupera una singola voce di storico prezzi.

## Flusso di Dati Backend-Database

### 1. Importazione CSV

**File:** `app/services/importer.py`

**Processo:**
1. **Lettura CSV**: Il file CSV viene letto con pandas
2. **Validazione colonne**: Verifica presenza colonne obbligatorie:
   - Scryfall ID
   - Quantity
   - Language
   - Condition
   - Foil
3. **Per ogni riga**:
   - Estrazione e pulizia dati
   - Chiamata a Scryfall API per ottenere dati carta
   - Upsert nel database (create o update)
   - Aggiornamento prezzi e creazione storico se necessario

**Logica di upsert:**
- Cerca carta esistente con `(name, set_code, collector_number, language, is_foil)`
- Se non esiste: crea nuova carta
- Se esiste: aggiorna quantità e dati Scryfall

### 2. Aggiornamento Prezzi

**File:** `app/services/price_updater.py`

**Processo:**
1. Itera su tutte le carte nel database
2. Per ogni carta con `scryfall_id`:
   - Chiama Scryfall API per dati aggiornati
   - Confronta prezzo precedente con nuovo
   - Se differenza > soglia: crea entry in `price_history`
   - Aggiorna dati carta nel database

**Priorità prezzi:** MKM > EUR > USD

### 3. Interazione con Scryfall API

**File:** `app/services/scryfall_client.py`

**Funzionalità:**
- **Rate limiting**: 0.12s tra le richieste (configurabile)
- **Error handling**: Gestisce 404 e errori di rete
- **Parsing dati**: Estrae immagini, prezzi, metadati
- **Supporto double-faced cards**: Gestisce carte con due facce

**Metodi principali:**
- `get_card_by_id()`: Recupera carta per Scryfall ID
- `get_card()`: Recupera carta per nome (opz. set/collector_number)

### 4. File Watcher

**File:** `app/services/file_watcher.py`

**Funzionalità:**
- Monitora cartella `delverlens_csv/`
- Sposta file importati in `imported/`
- Processa automaticamente nuovi CSV
- Esegue in thread separato (daemon)

## Configurazione

**Variabili ambiente (.env):**
- `DELVERLENS_CSV_DIR`: Cartella monitorata per CSV
- `DATABASE_URL`: URL database SQLite
- `SCRYFALL_RATE_LIMIT_DELAY`: Delay tra richieste API (default 0.12s)
- `PRICE_HISTORY_THRESHOLD`: Soglia minima variazione prezzo
- `HISTORY_QUERY_LIMIT`: Limite query storico
- `HISTORY_TIMELINE_LIMIT`: Limite punti grafico

## Sicurezza e Performance

### Rate Limiting
- Scryfall API: 0.12s tra richieste
- Gestito in `ScryfallClient._request()`

### Database Optimization
- Indici su colonne di ricerca frequenti
- Query efficienti con SQLAlchemy
- Batch operations per importazioni

### Error Handling
- Rollback transazioni su errori
- Logging dettagliato per debug
- Graceful degradation per API esterne

## Esempio Flusso Completo

1. **Utente** copia CSV in `delverlens_csv/`
2. **File watcher** rileva nuovo file
3. **Importer** legge CSV e valida colonne
4. Per ogni riga:
   - Chiama **Scryfall API** per dati carta
   - Esegue **upsert** in tabella `cards`
   - Aggiorna prezzi se cambiati
   - Crea entry in `price_history` se necessario
5. **Frontend** chiama `/api/cards/` per mostrare collezione
6. **Dashboard** mostra filtri, ordinamento, grafici

Questo architettura garantisce separazione delle responsabilità, scalabilità e manutenibilità del codice.
