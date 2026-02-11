import pandas as pd
import json
from pathlib import Path

# RUTAS (no tocar)
INPUT_CSV = r"C:\Users\rochi\Documents\tfm-impacto-cambio\data\processed\data\training\training_dataset.csv"
OUTPUT_CSV = r"C:\Users\rochi\Documents\tfm-impacto-cambio\data\processed\data\training\training_by_commit.csv"

def main():
    # leer CSV (UTF-16, ya lo sabemos)
    df = pd.read_csv(INPUT_CSV, encoding="utf-16")

    # asegurarnos de strings
    df["commit"] = df["commit"].astype(str)
    df["file"] = df["file"].astype(str)
    df["module"] = df["module"].astype(str)

    # agrupar por commit
    grouped = (
        df.groupby("commit")
        .agg({
            "file": lambda x: sorted(set(x)),
            "module": lambda x: sorted(set(x))
        })
        .reset_index()
    )

    # guardar como JSON string (para ML)
    grouped["files"] = grouped["file"].apply(json.dumps)
    grouped["modules"] = grouped["module"].apply(json.dumps)

    grouped = grouped[["commit", "files", "modules"]]

    Path(OUTPUT_CSV).parent.mkdir(parents=True, exist_ok=True)
    grouped.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")

    print("Dataset por commit generado")
    print("Filas:", len(grouped))
    print("Archivo:", OUTPUT_CSV)

if __name__ == "__main__":
    main()
