# Paullese Monitor

Prima base del monitoraggio comunitario della SS415, direzione serale San Donato → Crema.

## Cosa contiene
- 15 punti GPS e 14 segmenti consecutivi.
- Modello di configurazione dei pendolari: orario per giorno, smart working e intervallo ferie.
- Motore iniziale di confronto con baseline, con soglie configurabili.
- Registro tecnico di rilevazioni, anomalie e invii.
- Endpoint protetti per dashboard e feed RSS corrente.
- Workflow GitHub Actions ogni 5 minuti.
- Test automatici.

## Cosa NON è ancora attivo
Non è collegato alcun fornitore di traffico. `TRAFFIC_PROVIDER=disabled` è intenzionale: prima bisogna verificare licenza, conservazione privata e pubblicazione dei valori correnti. Senza provider non vengono inventati tempi o allarmi.
La persistenza online richiede un PostgreSQL esterno. Non usare SQLite su GitHub Actions come archivio: il filesystem del runner è effimero.

## Avvio e test
Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

## Segreti e variabili
Copiare `.env.example` in `.env` per lo sviluppo locale. Non committare mai `.env`.

- `DATABASE_URL`: URL PostgreSQL.
- `TRAFFIC_PROVIDER`: lasciare `disabled` fino alla scelta del provider.
- `ADMIN_TOKEN`: token lungo e casuale per gli endpoint amministrativi.
- `TELEGRAM_BOT_TOKEN`: token bot.
- `TELEGRAM_ADMIN_CHAT_IDS`: chat ID amministrative, separati da virgola.

Per GitHub Actions, impostare i valori come Repository Secrets. Il workflow fallisce in modo esplicito se mancano configurazioni essenziali.

## Endpoint
Con `uvicorn app.web:app --host 0.0.0.0 --port 8000`:
- `GET /health` stato applicativo senza dati sensibili.
- `GET /admin/status` registro operativo, richiede `Authorization: Bearer <ADMIN_TOKEN>`.
- `GET /admin/commuters` riepilogo profili (non espone token).
- `GET /feed.xml` feed RSS pubblico con soli allarmi correnti; vuoto finché non esistono dati reali.

La dashboard tabellare è in `/admin` e richiede autenticazione Bearer via header; per uso ordinario va collocata dietro un reverse proxy con autenticazione o un identity-aware proxy. Non pubblicarla su GitHub Pages.

## Calendario pendolari
Il modello supporta orario abituale distinto per giorno della settimana, giorni non lavorati e intervallo ferie. Non sono previsti override occasionali per singolo giorno.

## Attenzione alla pianificazione
GitHub Actions `schedule` ogni 5 minuti è soggetto a ritardi e non garantisce puntualità assoluta. Il feed RSS può essere aggiornato dai lettori con frequenze diverse; Telegram è il canale più adatto agli avvisi tempestivi.

## Interrogazione database (Neon)
https://console.neon.tech/app/projects/rough-tree-38372121/branches/br-misty-glade-ba3cb75f/sql-editor?database=neondb#plan
SELECT segment_id, duration_seconds FROM segment_observations
WHERE observed_at = (SELECT max(observed_at) FROM segment_observations)
ORDER BY segment_id;

## prova e numerazione tratte
Numerazione. La tratta N va dal punto N al punto N+1 della lista, nella direzione San Donato → Crema. Tempi del 17 novembre alle 17:51 italiane, velocità minime dalla distanza in linea retta (la strada reale è più lunga):

Tratta	Da → A	Tempo	Velocità minima
1	Parcheggio San Donato → Bugliano	486 s	14 km/h
2	Bugliano → Zeloforamagno	145 s	67 km/h
3	Zeloforamagno → Pantigliate	116 s	75 km/h
4	Pantigliate → Caleppio	132 s	70 km/h
5	Caleppio → Silos	147 s	29 km/h
6	Silos → Rondò TEEM Paullo	606 s	15 km/h
7	Rondò TEEM Paullo → Semaforo Zelo BP	163 s	12 km/h
8	Semaforo Zelo BP → Confluenza Quartieri	164 s	35 km/h
9	Confluenza Quartieri → Ingresso Spino	167 s	40 km/h
10	Ingresso Spino → Uscita Dovera	247 s	90 km/h
11	Uscita Dovera → Uscita Vaiano	124 s	102 km/h
12	Uscita Vaiano → Uscita Bagnolo	140 s	96 km/h
13	Uscita Bagnolo → Mezzo Via Milano	118 s	38 km/h
14	Mezzo Via Milano → Rondò Coop	103 s	49 km/h

Le due tratte lente di questa sera sono la 1 e la 6, con circa 8-10 minuti ciascuna. Quelle che dici critiche per gli incidenti sono le tratte 10, 11 e 12, tra Spino e Bagnolo.


# PAULLESE MONITOR
## Specifiche tecniche e diario di sviluppo

**Versione:** 1.0  
**Data:** 21 novembre 2026  
**Stato:** acquisizione dati e database funzionanti

---

## 1. Obiettivo del progetto

Paullese Monitor raccoglie informazioni sul traffico della SS415 Paullese, nella direzione serale San Donato Milanese → Crema.

Il sistema deve permettere di:

- rilevare i tempi di percorrenza delle singole tratte;
- misurare i ritardi rispetto alla percorrenza senza traffico;
- calcolare le velocità medie;
- conservare uno storico delle rilevazioni;
- analizzare le singole giornate;
- individuare situazioni di traffico critiche;
- in una fase successiva, fornire informazioni e notifiche ai pendolari.

## 2. Percorso monitorato

Il percorso è composto da 15 punti GPS, che identificano 14 segmenti consecutivi.

| ID | Partenza | Arrivo | Distanza (m) |
|---:|---|---|---:|
| 1 | Parcheggio San Donato | Bugliano | 2.027 |
| 2 | Bugliano | Zeloforamagno | 2.696 |
| 3 | Zeloforamagno | Pantigliate | 2.435 |
| 4 | Pantigliate | Caleppio | 2.597 |
| 5 | Caleppio | Silos | 1.238 |
| 6 | Silos | Rondò TEEM Paullo | 2.594 |
| 7 | Rondò TEEM Paullo | Semaforo Zelo BP | 537 |
| 8 | Semaforo Zelo BP | Confluenza Quartieri | 1.574 |
| 9 | Confluenza Quartieri | Ingresso Spino | 1.945 |
| 10 | Ingresso Spino | Uscita Dovera | 6.441 |
| 11 | Uscita Dovera | Uscita Vaiano | 3.516 |
| 12 | Uscita Vaiano | Uscita Bagnolo | 3.781 |
| 13 | Uscita Bagnolo | Mezzo Via Milano | 1.349 |
| 14 | Mezzo Via Milano | Rondò Coop | 1.419 |

**Distanza complessiva: 34.149 metri (34,149 km).**

Le distanze sono state ottenute da Google Routes, non da stime geometriche.

## 3. Acquisizione dei dati

### Provider: Google Routes API

È stato scelto Google Routes dopo aver valutato anche HERE e TomTom.

Il file `provider.py`:

- invia una richiesta a Google Routes API v2;
- utilizza i 15 punti del percorso;
- imposta la modalità `DRIVE`;
- utilizza `TRAFFIC_AWARE`;
- richiede durata effettiva, durata statica e distanza di ogni segmento.

La richiesta include questa field mask:

```text
routes.legs.duration,
routes.legs.staticDuration,
routes.legs.distanceMeters
```

Per ciascuna delle 14 tratte vengono restituiti:

- `segment_id`
- `duration_seconds`
- `static_duration_seconds`
- `traffic_delay_seconds`
- `distance_meters`

### File `collector.py`

È il programma che coordina l'acquisizione e il salvataggio nel database.

Il suo funzionamento è:

1. inizializza il database;
2. interroga `provider.py`;
3. riceve i dati delle 14 tratte;
4. aggiorna le distanze nella tabella `segments`;
5. inserisce le osservazioni in `segment_observations`;
6. registra l'esito dell'acquisizione in `collection_runs`.

Il file è stato modificato il 21 novembre per salvare anche le distanze che prima venivano ricevute da Google ma non registrate.

Il file `provider.py` non ha richiesto modifiche.

## 4. Database Neon

Il database PostgreSQL è ospitato su Neon.

Sono coinvolte tre tabelle e una vista.

### Tabella `segments`

Contiene le informazioni permanenti delle 14 tratte:

- identificativo;
- nome del punto di partenza;
- nome del punto di arrivo;
- distanza in metri;
- coordinate geografiche.

SQL utilizzato per creare la tabella:

```sql
CREATE TABLE IF NOT EXISTS segments (
    segment_id INTEGER PRIMARY KEY,
    origin_name TEXT NOT NULL,
    destination_name TEXT NOT NULL,
    distance_meters INTEGER,
    origin_lat DOUBLE PRECISION,
    origin_lon DOUBLE PRECISION,
    destination_lat DOUBLE PRECISION,
    destination_lon DOUBLE PRECISION,
    CHECK (distance_meters IS NULL OR distance_meters > 0)
);
```

Inserimento dei 14 segmenti:

```sql
INSERT INTO segments
    (segment_id, origin_name, destination_name)
VALUES
    (1,  'Parcheggio San Donato', 'Bugliano'),
    (2,  'Bugliano', 'Zeloforamagno'),
    (3,  'Zeloforamagno', 'Pantigliate'),
    (4,  'Pantigliate', 'Caleppio'),
    (5,  'Caleppio', 'Silos'),
    (6,  'Silos', 'Rondò TEEM Paullo'),
    (7,  'Rondò TEEM Paullo', 'Semaforo Zelo BP'),
    (8,  'Semaforo Zelo BP', 'Confluenza Quartieri'),
    (9,  'Confluenza Quartieri', 'Ingresso Spino'),
    (10, 'Ingresso Spino', 'Uscita Dovera'),
    (11, 'Uscita Dovera', 'Uscita Vaiano'),
    (12, 'Uscita Vaiano', 'Uscita Bagnolo'),
    (13, 'Uscita Bagnolo', 'Mezzo Via Milano'),
    (14, 'Mezzo Via Milano', 'Rondò Coop')
ON CONFLICT (segment_id) DO NOTHING;
```

`ON CONFLICT DO NOTHING` impedisce di inserire nuovamente un segmento già presente con lo stesso identificativo.

### Tabella `segment_observations`

Contiene lo storico delle rilevazioni.

Ogni acquisizione produce 14 righe, una per segmento.

I campi utilizzati dal programma comprendono:

- `segment_id`
- `duration_seconds`
- `baseline_seconds`
- `deviation_pct`
- `static_duration_seconds`
- `request_started_at`
- `response_received_at`

La tabella era già presente nel progetto. Non abbiamo ricreato la tabella né modificato la sua struttura in questa fase.

### Tabella `collection_runs`

Registra l'esito delle acquisizioni:

- `ok`: acquisizione riuscita;
- `blocked`: acquisizione non eseguita per configurazione mancante;
- `error`: errore durante l'esecuzione.

Anche questa tabella è utilizzata dal programma esistente.

### Vista `v_segment_observations_complete`

Una vista SQL combina le osservazioni con le informazioni permanenti delle tratte.

È stata creata con:

```sql
CREATE OR REPLACE VIEW v_segment_observations_complete AS
SELECT
    o.observed_at,
    s.segment_id,
    s.origin_name,
    s.destination_name,
    s.distance_meters,
    o.duration_seconds,
    o.static_duration_seconds,
    ROUND(
        (s.distance_meters::NUMERIC /
         NULLIF(o.duration_seconds, 0)) * 3.6,
        2
    ) AS speed_kmh,
    ROUND(
        (s.distance_meters::NUMERIC /
         NULLIF(o.static_duration_seconds, 0)) * 3.6,
        2
    ) AS static_speed_kmh,
    o.duration_seconds - o.static_duration_seconds
        AS delay_seconds
FROM segment_observations o
JOIN segments s
    ON s.segment_id = o.segment_id;
```

La vista non duplica i dati: li combina quando vengono interrogati.

Calcola automaticamente:

- `speed_kmh`: velocità media effettiva;
- `static_speed_kmh`: velocità media senza traffico;
- `delay_seconds`: ritardo in secondi rispetto alla durata statica.

La formula della velocità è:

**velocità = distanza / tempo × 3,6**

Il fattore 3,6 serve a convertire i metri al secondo in chilometri orari.

## 5. Aggiornamento automatico delle distanze

Il 21 novembre 2026 è stato modificato `collector.py` per aggiungere questo aggiornamento:

```python
conn.execute(
    """UPDATE segments
       SET distance_meters = %s
       WHERE segment_id = %s""",
    (distance, item["segment_id"])
)
```

In questo modo, quando Google restituisce le distanze, il programma le registra nella tabella `segments`.

È stato anche aggiunto un controllo per impedire di salvare distanze nulle o non valide.

## 6. Verifiche effettuate il 21 novembre 2026

L'acquisizione delle 17:19 (ora italiana) ha avuto esito positivo.

Sono state verificate:

- 14 distanze presenti nella tabella `segments`;
- 14 osservazioni nella vista per l'acquisizione esaminata;
- velocità effettive e statiche calcolate correttamente.

Distanza complessiva: **34,149 km**.

Esempi di risultati:

| Tratta | Durata (s) | Velocità (km/h) |
|---:|---:|---:|
| 1 | 180 | 40,54 |
| 6 | 134 | 69,69 |
| 7 | 61 | 31,69 |
| 10 | 242 | 95,82 |
| 11 | 124 | 102,08 |

La struttura di acquisizione e calcolo è quindi funzionante.

## 7. Pianificazione delle rilevazioni

La pianificazione prevista per l'avvio operativo è:

- dal lunedì 23 novembre 2026;
- dalle 16:30 alle 19:00;
- intervallo di 10 minuti;
- tutte le 14 tratte.

Sono previste 16 acquisizioni per giornata, pari a 224 osservazioni giornaliere.

## 8. Analisi giornaliera e alert: decisioni già prese

È stato deciso che l'analisi dovrà essere effettuata giorno per giorno.

Il venerdì, ad esempio, può avere un traffico diverso dagli altri giorni per effetto dello smart working.

Pertanto:

- gli alert non devono basarsi sulla media settimanale;
- ogni giornata deve essere analizzabile autonomamente;
- dovrà essere possibile confrontare giornate omogenee, ad esempio venerdì con venerdì;
- la media settimanale non deve determinare gli alert.

Non sono ancora state definite le soglie definitive degli alert.

È stata discussa la possibilità di utilizzare un ritardo superiore a 10 minuti come soglia di attenzione, ma la regola deve ancora essere concordata.

## 9. Grafici ed esportazione CSV

Sono previsti due grafici distinti, con la stessa linea temporale e colori coerenti per le 14 tratte:

1. tempi di percorrenza in secondi;
2. velocità medie in km/h.

I grafici saranno separati perché hanno scale e unità differenti.

È prevista un'esportazione CSV che dovrà comprendere:

- timestamp;
- ID tratta;
- origine;
- destinazione;
- distanza in metri;
- durata;
- velocità media.

La selezione della giornata dovrà essere possibile, così da analizzare e scaricare i dati di un singolo giorno.

## 10. Prossimi sviluppi

1. Verificare che le acquisizioni automatiche continuino a funzionare.
2. Aggiornare l'esportazione CSV con distanza e velocità.
3. Realizzare la selezione della giornata da analizzare.
4. Realizzare i due grafici con le 14 tratte.
5. Definire e implementare le regole degli alert.
6. Sviluppare il confronto tra giornate omogenee.
7. Proseguire con le funzionalità rivolte ai pendolari.

---

# APPENDICE A – SQL utile per lavorare con Neon

### A.1 Visualizzare le 14 tratte

```sql
SELECT *
FROM segments
ORDER BY segment_id;
```

`SELECT` legge i dati. `ORDER BY` stabilisce l'ordine dei risultati.

### A.2 Visualizzare le osservazioni più recenti

```sql
SELECT *
FROM segment_observations
ORDER BY observed_at DESC
LIMIT 20;
```

`DESC` ordina dal più recente al meno recente. `LIMIT 20` limita il risultato alle prime 20 righe.

### A.3 Visualizzare le velocità

```sql
SELECT
    observed_at,
    segment_id,
    origin_name,
    destination_name,
    distance_meters,
    duration_seconds,
    speed_kmh,
    static_speed_kmh
FROM v_segment_observations_complete
ORDER BY observed_at DESC, segment_id;
```

### A.4 Selezionare una singola giornata

Esempio per il 21 novembre 2026:

```sql
SELECT *
FROM v_segment_observations_complete
WHERE observed_at >= '2026-11-21'
  AND observed_at < '2026-11-22'
ORDER BY observed_at, segment_id;
```

`WHERE` filtra i dati. L'intervallo comprende tutte le osservazioni del giorno, senza includere quelle del giorno successivo.

### A.5 Contare le osservazioni per giornata

```sql
SELECT
    DATE(observed_at) AS giornata,
    COUNT(*) AS numero_osservazioni
FROM segment_observations
GROUP BY DATE(observed_at)
ORDER BY giornata;
```

`GROUP BY` raggruppa le righe in base alla data. `COUNT(*)` conta le righe di ogni gruppo.

### A.6 Esportare i dati

Per esportare i risultati, eseguire la query desiderata nel Neon SQL Editor e utilizzare la funzione di download dei risultati in formato CSV, se disponibile nell'interfaccia.

---

**Nota di manutenzione:** questo documento descrive lo stato verificato al 21 novembre 2026. Ogni modifica futura a tabelle, viste, codice Python, pianificazione o criteri degli alert dovrà essere riportata in una nuova versione.
