# 🛍️ Retail Store Data Warehouse (ELT, dbt & Dagster)

Progetto di **Data Engineering end-to-end** che implementa una pipeline **ELT** basata su **Python**, **DuckDB**, **dbt** e **Dagster**, integrando **Data Contracts** e test di qualità dei dati. Il modello analitico segue un approccio dimensionale a stella (**Star Schema**) con layer separati.

---

## 🏗️ Architettura del Progetto

1. **Raw Layer (`data/raw/`)**: File CSV sorgente (clienti, categorie, prodotti, ordini, dettaglio ordini, eventi web, resi) mantenuti intatti.
2. **Ingestion Layer (`src/ingestion/load_csv_data.py`)**: Script Python (Pandas + DuckDB) che legge i CSV, normalizza i nomi colonna, verifica i requisiti minimi in ingresso e popola le tabelle `raw_*` su `data/processed/warehouse.duckdb`.
3. **Transformation Layer (`retail_store_dbt/`)**: Progetto **dbt** strutturato in `staging`, `intermediate` e `marts` (`dim_clienti`, `dim_prodotti`, `fct_ordini`).
4. **Orchestration Layer (`retail_store_dbt/definitions.py`)**: **Dagster** collega il `@multi_asset` di ingestion (`python_csv_ingestion` sulle 7 sorgenti `staging_raw`) ai modelli dbt (`@dbt_assets`), offrendo lineage completo, esecuzione unificata e visibilità sui check.

---

## 🛡️ Data Contracts & Data Quality

La qualità e l'affidabilità dello schema sono presidiate su due livelli lungo la pipeline:

### 1. Controlli in Ingestion (Python)
* Verifica dell'esistenza e non-vuotezza dei file CSV in `data/raw/`.
* Normalizzazione deterministica dei nomi colonna (`strip`, minuscolo, underscore).
* Controllo delle colonne obbligatorie per ogni tabella prima della scrittura su DuckDB: in caso di file mancanti o anomalie di schema, lo script solleva un'eccezione bloccando la pipeline a monte prima dell'avvio di dbt.

### 2. Model Contracts & Test in dbt (`marts`)
* **Contratti applicati (`contract: enforced: true`)**: Sui modelli finali (`dim_clienti`, `dim_prodotti`, `fct_ordini`) ogni colonna dichiara esplicitamente nome e `data_type` (es. `INTEGER`, `VARCHAR`, `DOUBLE`, `DATE`, `TIMESTAMP`). Durante `dbt build`, dbt valida che l'output della query rispetti esattamente lo schema pattuito e impedisce modifiche accidentali che romperebbero i consumatori a valle.
* **Test di integrità e dominio**: Regole `unique`, `not_null`, integrità referenziale (`relationships` tra fatti e dimensioni) e domini ammessi (`accepted_values`), esposti direttamente anche come **Asset Checks** nell'interfaccia di Dagster.

---

## 📂 Struttura delle Cartelle

```text
retail_store/
├── data/
│   ├── raw/                     # File CSV grezzi di origine
│   └── processed/               # Database DuckDB locale (warehouse.duckdb)
├── src/
│   ├── config.py                # Percorsi e configurazioni centralizzate
│   └── ingestion/
│       └── load_csv_data.py     # Caricamento CSV -> tabelle raw_* in DuckDB
├── retail_store_dbt/
│   ├── models/
│   │   ├── staging/             # Modelli stg_* e sources.yml
│   │   ├── intermediate/        # Modelli int_* di aggregazione e logica
│   │   └── marts/               # dim_clienti, dim_prodotti, fct_ordini e contratti
│   ├── definitions.py           # Asset, multi-asset e risorse Dagster
│   └── dbt_project.yml          # Configurazione del progetto dbt
├── requirements.txt             # Dipendenze Python
└── README.md