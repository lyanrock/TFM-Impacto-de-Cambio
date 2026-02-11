# src/plot_hitk.py
import argparse
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", nargs="?", default="data/processed/eval_details.csv",
                        help="Ruta al eval_details.csv")
    parser.add_argument("--save", default="data/processed/hitk.png",
                        help="Ruta donde guardar la figura (PNG)")
    args = parser.parse_args()

    df = pd.read_csv(args.csv)

    # Columnas reales en tu archivo
    cand_cols = ["hit@1", "hit@3", "hit@5", "hit@10"]
    cols = [c for c in cand_cols if c in df.columns]
    if not cols:
        raise ValueError(f"No se encontraron columnas hit@K. Revisadas: {cand_cols}")

    # Métricas promedio
    metrics = df[cols].mean().rename(index=lambda s: s.replace("@", " @ "))
    n = len(df)

    # Gráfico
    plt.figure(figsize=(6,4))
    metrics.plot(kind="bar")
    plt.ylabel("Proporción de aciertos")
    plt.ylim(0, 1)
    plt.title(f"Hit@K promedio (n={n} pares)")

    # Guardar y mostrar
    out = Path(args.save)
    out.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    print(f" Gráfico guardado en: {out}")

if __name__ == "__main__":
    main()
