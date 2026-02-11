# src/impact_ai/build_cochange_v2.py
# -*- coding: utf-8 -*-

from git import Repo
from itertools import combinations
from pathlib import Path
import pandas as pd

# ========= CONFIGURA  LA RUTA DEL REPO DE SICOM =========
#   C:\Repositorios\sicom2\sicom2
REPO_PATH = r"C:\Repositorios\sicom2\sicom2"

# Fichero con el catálogo de módulos válidos
CATFILE = Path("data/processed/modules_catalog.txt")

OUT_FILE = Path("data/processed/cochange_v2.csv")


def load_catalog() -> set[str]:
    """Carga el catálogo de módulos que usamos en el recomendador."""
    if not CATFILE.exists():
        print(f" No existe {CATFILE}, catálogo vacío.")
        return set()

    lines = CATFILE.read_text(encoding="utf-8").splitlines()
    catalog = {x.strip().lower() for x in lines if x.strip()}
    print(f"Catálogo cargado: {len(catalog)} módulos.")
    return catalog


def module_from_path(filepath: str, catalog: set[str]) -> str | None:
    """
    Mapea una ruta de archivo a un nombre de módulo, usando el catálogo.

    Probamos varias heurísticas:
      - primera carpeta
      - segunda carpeta
      - nombre del fichero (stem) cortado por "_"
    y nos quedamos con el primer candidato que exista en el catálogo.
    """
    fp = filepath.replace("\\", "/").lstrip("/").lower()
    parts = fp.split("/")

    candidates: list[str] = []

    if len(parts) > 1:
        candidates.append(parts[0])       
    if len(parts) > 2:
        candidates.append(parts[1])       

    # último componente = fichero
    stem = Path(parts[-1]).stem          
    if stem:
        
        base = stem.split("_")[0]
        candidates.append(base)

    # devolvemos el primer candidato que esté en el catálogo
    for c in candidates:
        if c in catalog:
            return c

    return None


def build_cochange():
    catalog = load_catalog()
    if not catalog:
        print(" No hay catálogo de módulos, abortando.")
        return

    # Abrimos el repo real de SICOM
    repo = Repo(REPO_PATH)
    commits = list(repo.iter_commits())
    total_commits = len(commits)
    print(f"Procesando {total_commits} commits...")

    pair_counts: dict[tuple[str, str], int] = {}

    for i, commit in enumerate(commits, start=1):
        # Un poco de feedback cada cierto tiempo
        if i % 200 == 0 or i == total_commits:
            print(f"  · Commit {i}/{total_commits}: {commit.hexsha[:8]}")

        files: set[str] = set()

        for parent in commit.parents:
            diff = commit.diff(parent)
            for d in diff:
                if d.a_path:
                    files.add(d.a_path.lower())
                if d.b_path:
                    files.add(d.b_path.lower())

        # Convertimos rutas a módulos válidos del catálogo
        mods: set[str] = set()
        for f in files:
            m = module_from_path(f, catalog)
            if m:
                mods.add(m)

        # Si en este commit solo tocamos 0 ó 1 módulo, no aporta co-cambio
        if len(mods) < 2:
            continue

        # Sumamos co-cambio para todos los pares de módulos del commit
        for a, b in combinations(sorted(mods), 2):
            pair_counts[(a, b)] = pair_counts.get((a, b), 0) + 1
            pair_counts[(b, a)] = pair_counts.get((b, a), 0) + 1

    # Pasamos a DataFrame
    rows = [
        {"src_module": a, "dst_module": b, "count": c}
        for (a, b), c in pair_counts.items()
    ]

    if not rows:
        print(" No se generaron pares de co-cambio. Revisa el mapeo de módulos.")
        return

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT_FILE, index=False, encoding="utf-8")
    print(f" {OUT_FILE} generado con {len(df)} pares de co-cambio.")


if __name__ == "__main__":
    build_cochange()
