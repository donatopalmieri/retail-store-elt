import os
import sys
from pathlib import Path
from dagster import (
    AssetExecutionContext,
    AssetOut,
    Definitions,
    MaterializeResult,
    multi_asset,
)
from dagster_dbt import DbtCliResource, dbt_assets

# Percorso alla cartella del progetto dbt (dove si trova dbt_project.yml)
DBT_PROJECT_DIR = Path(__file__).resolve().parent

# Cartella radice del repository (ProgettiPandas\retail_store)
PROJECT_ROOT = DBT_PROJECT_DIR.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ingestion.load_csv_data import run_ingestion_data  # noqa: E402

# Percorso alla cartella dei profili dbt dell'utente (es. C:\Users\xxxx\.dbt)
PROFILES_DIR = Path.home() / ".dbt"

# Le 7 tabelle raw caricate dallo script Python e dichiarate in sources.yml
RAW_TABLES = [
    "raw_categorie",
    "raw_clienti",
    "raw_dettaglio_ordini",
    "raw_eventi_web",
    "raw_ordini",
    "raw_prodotti",
    "raw_resi",
]


# 1. MULTI-ASSET DI INGESTION PYTHON (produce tutte e 7 le tabelle sorgente)
@multi_asset(
    outs={
        table: AssetOut(
            key=["staging_raw", table],
            group_name="ingestion_layer",
            description=f"Tabella grezza {table} caricata su DuckDB.",
        )
        for table in RAW_TABLES
    },
    compute_kind="python",
)
def python_csv_ingestion(context: AssetExecutionContext):
    context.log.info("=== AVVIO INGESTION CSV -> DUCKDB ===")
    conteggi = run_ingestion_data()
    context.log.info("=== INGESTION COMPLETATA ===")

    for table in RAW_TABLES:
        metadata = {"num_rows": conteggi[table]} if table in conteggi else {}
        yield MaterializeResult(
            asset_key=["staging_raw", table],
            metadata=metadata,
        )


# 2. ASSET DBT GENERATI DAL MANIFEST
@dbt_assets(
    manifest=DBT_PROJECT_DIR / "target" / "manifest.json",
)
def ecommerce_dbt_assets(context: AssetExecutionContext, dbt: DbtCliResource):
    yield from dbt.cli(["build"], context=context).stream()


# 3. REGISTRAZIONE DELLE DEFINIZIONI E RISORSE
defs = Definitions(
    assets=[python_csv_ingestion, ecommerce_dbt_assets],
    resources={
        "dbt": DbtCliResource(
            project_dir=os.fspath(DBT_PROJECT_DIR),
            profiles_dir=os.fspath(PROFILES_DIR),
        ),
    },
)