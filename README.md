# MTG Collection App

Puzzi Applicazione web locale per gestire la collezione di carte *Magic: The Gathering* utilizzando file CSV di DelverLens e l'API di Scryfall.

## Requisiti

- Python 3.11+
- Ambiente virtuale consigliato

## Setup

1. **Installa/Verifica Python 3.11 o superiore**
   ```bash
   python --version
   ```
   Se vedi una versione più vecchia, scarica l'installer da [python.org](https://www.python.org/downloads/) e assicurati di selezionare l'opzione *Add Python to PATH* durante l'installazione su Windows.

2. **Clona o copia il progetto in una cartella locale**
   ```bash
   git clone https://<url-del-repo>/mtg_collection_app.git
   cd mtg_collection_app
   ```
   > In alternativa copia l'intera cartella del progetto nel percorso desiderato.

3. **Crea un ambiente virtuale isolato**
   ```bash
   python -m venv .venv
   ```

4. **Attiva l'ambiente virtuale**
   - Windows PowerShell:
     ```bash
     .venv\Scripts\Activate.ps1
     ```
   - Windows CMD:
     ```cmd
     .venv\Scripts\activate.bat
     ```
   - macOS/Linux:
     ```bash
     source .venv/bin/activate
     ```

5. **Aggiorna `pip` (facoltativo ma consigliato)**
   ```bash
   python -m pip install --upgrade pip
   ```

6. **Installa le dipendenze del progetto**
   ```bash
   pip install -r requirements.txt
   ```

7. **Configura le variabili ambiente**
   ```bash
   copy .env.example .env   # Windows
   cp .env.example .env     # macOS/Linux
   ```
   Apri il file `.env` e aggiorna, se necessario:
   - `DELVERLENS_CSV_DIR`: percorso della cartella dove salverai i CSV esportati da DelverLens.
   - `DATABASE_URL`: percorso del database SQLite (il default va bene per l'uso locale).
   - `SCRYFALL_RATE_LIMIT_DELAY`: modifica solo se vuoi rallentare/accelerare le chiamate alle API.
   - `HISTORY_QUERY_LIMIT`: quante righe di storico vengono caricate dal database per il grafico (default 600).
   - `HISTORY_TIMELINE_LIMIT`: numero massimo di punti nel grafico (default 120, il downsampling mantiene il punto finale).

8. **Prepara la cartella per i CSV** (se non esiste verrà creata automaticamente, ma puoi crearla subito):
   ```bash
   mkdir delverlens_csv
   ```
   All'interno verranno creati automaticamente i sotto-folder `imported/` ed `errors/` alle prime importazioni.

9. **Avvia l'applicazione Flask**
   ```bash
   flask --app app run
   ```
   - Aggiungi `--debug` per attivare l'auto-reload durante lo sviluppo.
   - Il database `instance/mtg_collection.db` viene creato al primo avvio se non esiste.

10. **Apri la dashboard nel browser**
    Visita [http://localhost:5000](http://localhost:5000) e guarda la tua collezione.

11. **(Opzionale) Test rapido dell'import**
    Copia un CSV da DelverLens nella cartella configurata (`delverlens_csv/` di default). Entro pochi secondi il file watcher lo importerà e lo sposterà in `delverlens_csv/imported/`. Aggiorna la pagina per vedere le carte.

## Formato CSV per l'importazione

Il file CSV deve contenere i seguenti campi (obbligatori):

| Campo | Tipo | Descrizione | Esempio |
|-------|------|-------------|---------|
| **Scryfall ID** | UUID | ID univoco della carta su Scryfall | `e0ad9eed-75e1-4eb9-a0c6-87c643c35c7f` |
| **Quantity** | Numero | Quantità di copie della carta | `2` |
| **Language** | Testo (max 30 car.) | Lingua della carta | `en`, `it`, `de`, `fr` |
| **Condition** | Testo (NM/SP/MP/PL/PO) | Condizione della carta | `NM`, `SP`, `MP`, `PL`, `PO` |
| **Foil** | SI/NO | Se la carta è foil | `SI`, `NO` |

**Nota**: Tutti gli altri dati (Nome, Set, Numero Collezionista, Immagini, Prezzi) vengono recuperati automaticamente da Scryfall usando lo Scryfall ID.

**Esempio di CSV valido**:
```
Scryfall ID,Quantity,Language,Condition,Foil
e0ad9eed-75e1-4eb9-a0c6-87c643c35c7f,2,en,NM,NO
a1b2c3d4-e5f6-7890-abcd-ef1234567890,1,it,SP,SI
```

## Funzionalità principali

- Import automatico dei CSV dalla cartella `delverlens_csv/` (tracciato semplificato con Scryfall ID)
- Salvataggio/aggiornamento delle carte in SQLite
- Recupero automatico da Scryfall: nome, set, numero collezionista, immagini e prezzi
- Dashboard con filtro, ordinamento e storico variazioni
- API REST: `GET /api/cards`, `GET /api/cards/<id>`, `GET /api/prices`, `GET /api/prices/<id>`

## Docker Setup (Alternativo)

Se hai Docker installato, puoi avviare l'intera applicazione senza configurare Python localmente:

1. **Configura il file `.env`** (come descritto sopra).
2. **Avvia i container**:
   ```bash
   docker-compose up --build -d
   ```
3. **Accedi all'app**: [http://localhost:5000](http://localhost:5000)

I dati del database e i CSV rimarranno persistenti nelle cartelle locali `instance/` e `delverlens_csv/`.

## Struttura del progetto

- `app/`
  - `__init__.py`: factory Flask e avvio file watcher
  - `config.py`: configurazioni
  - `models.py`: ORM SQLAlchemy
  - `routes/`: blueprint dashboard HTML
  - `api/`: endpoint REST
  - `services/`: import CSV, client Scryfall, aggiornamento prezzi
  - `templates/`: interfaccia Bootstrap
  - `static/`: stili CSS
- `delverlens_csv/`: cartella monitorata; i file importati vengono spostati in `imported/`
- `instance/`: database SQLite

## Operazioni manuali

- Per importare subito i CSV: pulsante "Importa CSV ora" nella dashboard.
- Per aggiornare i prezzi: pulsante "Aggiorna prezzi".

## Suggerimenti

- Configura `PRICE_HISTORY_THRESHOLD` in `.env` per registrare solo variazioni oltre una certa soglia.
- Esegui backup periodici del database `instance/mtg_collection.db`.
- Per esportare i dati, usa `sqlite3` o scrivi uno script basato su pandas.
