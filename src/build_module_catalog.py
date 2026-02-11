# -*- coding: utf-8 -*-
from pathlib import Path
import pandas as pd

# Ruta del repositorio principal 
REPO_DIR = Path(r"C:\Users\rochi\Documents\sicom2")
GRAPH = Path("data/processed/module_graph.csv")
OUT = Path("data/processed/modules_catalog.txt")

SKIP_DIRS = {".git", "bin", "obj", "build", "dist", "node_modules", "packages"}

def list_top_dirs(repo: Path):
    mods = set()
    for p in repo.iterdir():
        if p.is_dir() and p.name not in SKIP_DIRS and not p.name.startswith("."):
            mods.add(p.name.lower())
    return mods

def list_from_graph(graph_csv: Path):
    if not graph_csv.exists():
        return set()
    df = pd.read_csv(graph_csv)
    cols = []
    for c in ("src_module", "dst_module"):
        if c in df.columns:
            cols.extend(df[c].astype(str).str.lower().tolist())
    return set(cols)

if __name__ == "__main__":
    mods = list_top_dirs(REPO_DIR) | list_from_graph(GRAPH)
    mods = {m for m in mods if m.isalpha() or m.replace("_", "").isalnum()}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(sorted(mods)))
    print(f"Catálogo de módulos generado: {OUT}")
    print(f"Total módulos: {len(mods)}")
