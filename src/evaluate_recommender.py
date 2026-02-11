# -*- coding: utf-8 -*-
"""
Evaluación del recomendador de módulos.

Métricas:
- Hit@K  : acierto exacto contra ground-truth de co-cambio (cochange.csv)
- Func@K : acierto si el TOP-K contiene algún vecino funcional del origen,
           donde "vecino funcional" = co-composición en programas (.prg)
           y/o compartir tablas (module_tables.csv)

Guarda el detalle por par en: data/processed/eval_details.csv
"""

from pathlib import Path
import argparse
import random
from typing import List, Dict, Set

import pandas as pd
from impact_ai.recommend import suggest_for_module

# Rutas de datos procesados
DATA_DIR = Path("data/processed")
CO_PATH  = DATA_DIR / "cochange.csv"
CAT_TXT  = DATA_DIR / "modules_catalog.txt"
PRG_CSV  = DATA_DIR / "prg_deps.csv"         # columnas esperadas: program,module
TAB_CSV  = DATA_DIR / "module_tables.csv"    # columnas esperadas: module,table
OUT_CSV  = DATA_DIR / "eval_details.csv"


# ------------------------------
# Utilidades
# ------------------------------
def hit_at_k(ranked: List[str], target: str, k: int) -> float:
    ranked = [x.lower() for x in ranked[:k]]
    return 1.0 if target.lower() in ranked else 0.0


def safe_lower_strip(s: pd.Series) -> pd.Series:
    return s.astype(str).str.strip().str.lower()


def load_catalog_modules(cat_txt: Path) -> Set[str]:
    """
    Intenta leer modules_catalog.txt.
    Soporta:
      - lista simple (una línea por módulo)
      - TSV/CSV con 1a columna 'module' (o sin cabecera)
    Devuelve: set de módulos válidos en minúscula.
    """
    if not cat_txt.exists():
        return set()

    # 1) Primer intento: parseo tipo tabla con separadores (tab o coma)
    try:
        cat_df = pd.read_csv(
            cat_txt, sep=r"\t|,", engine="python",
            names=["module", "path", "dependencies"], comment="#"
        )
        if "module" in cat_df.columns:
            mods = set(safe_lower_strip(cat_df["module"]))
            mods.discard("module")  # por si el archivo trae cabecera literal
            mods.discard("")        # limpiar vacíos
            if mods:
                return mods
    except Exception:
        pass

    # 2) Fallback: leer líneas crudas
    text = cat_txt.read_text(encoding="utf-8", errors="ignore").splitlines()
    mods = {line.strip().lower() for line in text if line.strip()}
    return mods


def load_func_clusters() -> Dict[str, Set[str]]:
    """
    Construye un mapa: módulo -> {vecinos funcionales}
    Vecino funcional si:
      - Comparte el mismo programa (.prg) en prg_deps.csv
      - Comparte tabla en module_tables.csv
    """
    func: Dict[str, Set[str]] = {}

    # PRG co-membership
    if PRG_CSV.exists():
        prg = pd.read_csv(PRG_CSV)
        if {"program", "module"} <= set(prg.columns):
            prg["program"] = safe_lower_strip(prg["program"])
            prg["module"]  = safe_lower_strip(prg["module"])
            for p, g in prg.groupby("program"):
                mods = set(g["module"])
                for m in mods:
                    func.setdefault(m, set()).update(mods - {m})

    # Tablas compartidas
    if TAB_CSV.exists():
        t = pd.read_csv(TAB_CSV)
        if {"module", "table"} <= set(t.columns):
            t["module"] = safe_lower_strip(t["module"])
            t["table"]  = safe_lower_strip(t["table"])
            for tb, g in t.groupby("table"):
                mods = set(g["module"])
                for m in mods:
                    func.setdefault(m, set()).update(mods - {m})

    return func


def func_hit_at_k(ranked: List[str], src: str, funcmap: Dict[str, Set[str]], k: int) -> float:
    """
    Acierto funcional: 1 si alguna recomendación en top-k pertenece
    al cluster funcional de 'src'.
    """
    src = (src or "").strip().lower()
    if src not in funcmap:
        return 0.0
    tgtset = funcmap[src]
    if not tgtset:
        return 0.0
    return 1.0 if any(r in tgtset for r in [x.lower() for x in ranked[:k]]) else 0.0


# ------------------------------
# Evaluación
# ------------------------------
def evaluate(th_prob: float = 0.55, topk: int = 10, sample_n: int = 200, seed: int = 42):
    random.seed(seed)

    # 1) Ground truth de co-cambio
    if not CO_PATH.exists():
        raise FileNotFoundError(f"No existe {CO_PATH}. Recontruye cochange.csv antes de evaluar.")

    co = pd.read_csv(CO_PATH)
    # Normalizar nombres
    co["src_module"] = safe_lower_strip(co["src_module"])
    co["dst_module"] = safe_lower_strip(co["dst_module"])
    # Umbral mínimo de probabilidad
    co = co[co["P_b_given_a"] >= th_prob]

    # 2) Catálogo de módulos válidos
    catalog = load_catalog_modules(CAT_TXT)
    print(f" Catálogo cargado desde TXT. Total módulos: {len(catalog)}")

    # Filtrar pares que existan en el catálogo
    co = co[co["src_module"].isin(catalog) & co["dst_module"].isin(catalog)]
    if co.empty:
        raise ValueError("No hay pares de co-cambio válidos tras filtrar por catálogo y th_prob.")

    # 3) Muestreo estratificado por origen (1 par aleatorio por src)
    groups = co.groupby("src_module", sort=False)
    candidates = []
    for src, df in groups:
        row = df.sample(1, random_state=random.randint(0, 10_000)).iloc[0]
        candidates.append((src, row["dst_module"]))

    random.shuffle(candidates)
    candidates = candidates[:sample_n]
    total = len(candidates)

    # 4) Cargar clusters funcionales (PRG + Tablas)
    funcmap = load_func_clusters()

    # 5) Bucle de evaluación
    hits1 = hits3 = hits5 = hits10 = 0.0
    fh1 = fh3 = fh5 = fh10 = 0.0
    rows = []

    for src, true_dst in candidates:
        df = suggest_for_module(src, topk=max(10, topk))
        ranked = df["module"].tolist() if not df.empty else []

        # Hit@K (co-cambio exacto)
        h1  = hit_at_k(ranked, true_dst, 1)
        h3  = hit_at_k(ranked, true_dst, 3)
        h5  = hit_at_k(ranked, true_dst, 5)
        h10 = hit_at_k(ranked, true_dst, 10)
        hits1 += h1; hits3 += h3; hits5 += h5; hits10 += h10

        # Func@K (proximidad funcional)
        f1  = func_hit_at_k(ranked, src, funcmap, 1)
        f3  = func_hit_at_k(ranked, src, funcmap, 3)
        f5  = func_hit_at_k(ranked, src, funcmap, 5)
        f10 = func_hit_at_k(ranked, src, funcmap, 10)
        fh1 += f1; fh3 += f3; fh5 += f5; fh10 += f10

        rows.append({
            "src": src,
            "true": true_dst,
            "ranked": ranked[:10],
            "hit@1": h1,  "hit@3": h3,  "hit@5": h5,  "hit@10": h10,
            "func@1": f1, "func@3": f3, "func@5": f5, "func@10": f10
        })

    # 6) Métricas agregadas
    metrics = {
        "n_pairs": total,
        "Hit@1":  round(hits1/total,  3),
        "Hit@3":  round(hits3/total,  3),
        "Hit@5":  round(hits5/total,  3),
        "Hit@10": round(hits10/total, 3),
        "Func@1":  round(fh1/total,  3),
        "Func@3":  round(fh3/total,  3),
        "Func@5":  round(fh5/total,  3),
        "Func@10": round(fh10/total, 3),
    }

    res = pd.DataFrame(rows)
    return metrics, res


# ------------------------------
# Main
# ------------------------------
if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--th_prob",  type=float, default=0.55, help="Umbral P(b|a) para el ground-truth de co-cambio.")
    p.add_argument("--topk",     type=int,   default=10,   help="K de evaluación.")
    p.add_argument("--sample_n", type=int,   default=200,  help="Número máximo de pares muestreados.")
    p.add_argument("--seed",     type=int,   default=42,   help="Semilla de muestreo.")
    args = p.parse_args()

    metrics, res = evaluate(th_prob=args.th_prob, topk=args.topk, sample_n=args.sample_n, seed=args.seed)

    print("\n== RESULTADOS ==")
    for k, v in metrics.items():
        print(f"{k}: {v}")

    # Guardar detalle
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(OUT_CSV, index=False, encoding="utf-8")
    print(f"\nDetalle por par guardado en {OUT_CSV}")
