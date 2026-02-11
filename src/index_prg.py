# -*- coding: utf-8 -*-
import re, os
from pathlib import Path
import pandas as pd

# Ruta base de tu repositorio 
REPO_DIR = Path(r"C:\Users\rochi\Documents\sicom2")
CAT       = Path("data/processed/modules_catalog.txt")
OUT       = Path("data/processed/program_modules.csv")

# Detecta entradas y salida en los .prg tipo:
# cat /home/.../sicom2/abocre.4go /home/.../sicom2/funciones.4go > ABOCRE.4gi
RE_INPUT  = re.compile(r"/sicom2/([A-Za-z0-9_]+)\.(?:4g[lo]|frm|per)\b", re.IGNORECASE)
RE_OUTPUT = re.compile(r">\s*([A-Za-z0-9_]+)\.4gi\b", re.IGNORECASE)

def load_catalog():
    if not CAT.exists():
        return set()
    return {x.strip().lower() for x in CAT.read_text(encoding="utf-8").splitlines() if x.strip()}

def scan_prg_file(p: Path, catalog: set):
    """Devuelve (programa, {modulos}) si se reconoce el formato."""
    try:
        text = p.read_text(encoding="latin-1", errors="ignore")
    except Exception:
        text = p.read_bytes().decode("latin-1", errors="ignore")

    m_prog = RE_OUTPUT.search(text)
    program = (m_prog.group(1).lower() if m_prog else p.stem.lower())

    mods = {m.lower() for m in RE_INPUT.findall(text)}
    if catalog:
        mods = {m for m in mods if m in catalog}
    return program, mods

if __name__ == "__main__":
    catalog = load_catalog()
    rows = []
    for root, _, files in os.walk(REPO_DIR):
        for fn in files:
            p = Path(root) / fn
            if p.suffix.lower() != ".prg":
                continue
            program, mods = scan_prg_file(p, catalog)
            for m in sorted(mods):
                rows.append({"program": program, "module": m, "file": str(p)})

    df = pd.DataFrame(rows).drop_duplicates()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f" Programa Módulos guardado: {OUT} (filas: {len(df)})")

    if not df.empty:
        print(df.groupby("program")["module"]
              .apply(lambda s: ", ".join(sorted(set(s)))).head(10))
