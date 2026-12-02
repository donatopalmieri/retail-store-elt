import duckdb
import pandas as pd
from src.config import RAW_DIR, DB_PATH

# Contratto minimo di colonne obbligatorie (dopo normalizzazione in minuscolo/underscore)
COLONNE_OBBLIGATORIE = {
    "clienti": ["id_cliente"],
    "categorie": ["id_categoria"],
    "prodotti": ["id_prodotto"],
    "ordini": ["id_ordine", "id_cliente"],
    "dettaglio_ordini": ["id_dettaglio", "id_ordine", "id_prodotto"],
    "eventi_web": [],
    "resi": [],
}


def run_ingestion_data():
    print("Avvio processo di ingestion completo...\n")

    tabelle_da_caricare = {
        "clienti": "clienti.csv",
        "categorie": "categorie.csv",
        "prodotti": "prodotti.csv",
        "ordini": "ordini.csv",
        "dettaglio_ordini": "dettaglio_ordini.csv",
        "eventi_web": "eventi_web.csv",
        "resi": "resi.csv",
    }

    con = duckdb.connect(str(DB_PATH))

    successi = 0
    errori = 0
    conteggi = {}

    for nome_chiave, nome_file in tabelle_da_caricare.items():
        csv_file = RAW_DIR / nome_file
        table_name = f"raw_{nome_chiave}"

        if not csv_file.exists():
            print(f"[ERRORE] Il file {nome_file} non è stato trovato in {RAW_DIR}.")
            errori += 1
            continue

        try:
            print(f"Elaborazione in corso: {nome_file} -> {table_name}")

            df = pd.read_csv(csv_file)
            df.columns = [col.strip().lower().replace(" ", "_") for col in df.columns]

            if df.empty:
                raise ValueError(f"Il file {nome_file} è vuoto (0 righe).")

            colonne_attese = COLONNE_OBBLIGATORIE.get(nome_chiave, [])
            colonne_mancanti = [c for c in colonne_attese if c not in df.columns]
            if colonne_mancanti:
                raise ValueError(
                    f"Violazione contratto schema in {nome_file}: colonne mancanti {colonne_mancanti}"
                )

            con.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM df")

            count = con.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
            conteggi[f"raw_{nome_chiave}"] = count
            print(f"-> Tabella '{table_name}' creata con successo ({count} righe).\n")
            successi += 1

        except Exception as e:
            print(f"[ERRORE] Errore durante l'elaborazione di {nome_file}: {e}\n")
            errori += 1

    con.close()

    print("--------------------------------------------------")
    print(f"Ingestion completata! Tabelle caricate: {successi}, Errori: {errori}")
    print("--------------------------------------------------")

    if errori > 0:
        raise RuntimeError(
            f"Ingestion fallita con {errori} errori su {len(tabelle_da_caricare)} tabelle."
        )

    return conteggi


if __name__ == "__main__":
    run_ingestion_data()