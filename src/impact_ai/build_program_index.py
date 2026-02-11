import os
import re
import pandas as pd
from pathlib import Path

# ================================
# CONFIGURACIÓN
# ================================
REPO_DIR = Path(r"C:\Repositorios\sicom2\sicom2")
OUT_CSV = Path("data/processed/program_index.csv")

# Regex para detectar líneas tipo:
# cat  /home/informix/sicom2/abocre1.4go /home/informix/sicom2/funciones.4go > ABOCRE1.4gi
RX_CAT = re.compile(r'cat\s+(.*?)\s*>\s*([A-Za-z0-9_]+)\.4gi', re.IGNORECASE)


def extract_modules(cat_block: str):
    """
    Recibe el bloque entre 'cat' y '>' y extrae todos los nombres *.4go → módulo
    """
    parts = cat_block.strip().split()
    modules = []

    for p in parts:
        p = p.strip()
        if p.endswith(".4go"):
            m = Path(p).stem.lower()  # ejemplo: abocre1.4go -> abocre1
            modules.append(m)

    return modules


def process_prg_file(path: Path):
    """
    Lee un .prg y devuelve una lista de dicts:
    program, module, module_order, line_text, source_file
    """

    rows = []
    try:
        text = path.read_text("latin-1", errors="ignore")
    except:
        return rows

    for match in RX_CAT.finditer(text):
        raw_block = match.group(1)
        program_name = match.group(2).lower()

        modules = extract_modules(raw_block)

        for order, mod in enumerate(modules, start=1):
            rows.append({
                "program": program_name,
                "module": mod,
                "module_order": order,
                "line_text": match.group(0).strip(),
                "source_file": str(path)
            })

    return rows


def build_index():
    all_rows = []

    print(" Analizando programas .prg...\n")

    for root, dirs, files in os.walk(REPO_DIR):
        for fn in files:
            if fn.lower().endswith(".prg"):
                p = Path(root) / fn
                rows = process_prg_file(p)
                all_rows.extend(rows)

    df = pd.DataFrame(all_rows)

    if df.empty:
        print(" No se detectaron programas válidos.")
    else:
        print(f" Programas analizados = {df['program'].nunique()} programas")
        print(f" Total relaciones programa - módulo = {len(df)}\n")
        print(df.head(20).to_string(index=False))

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_CSV, index=False)

    print(f"\n Archivo generado: {OUT_CSV}")


if __name__ == "__main__":
    build_index()
