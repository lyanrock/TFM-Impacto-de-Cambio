# src/extract_prg_deps.py
from pathlib import Path
import argparse
import re
import csv

r"""
Objetivo:
- Escanear todos los .prg del repo 4GL e inferir program -> modules.
- Soporta:
  a) referencias a *.4gl / *.4go
  b) destino de build *.4gi (para inferir el nombre del programa)

Salida:
- CSV con columnas: program,module,source

Ejemplo de uso (PowerShell):
python .\src\extract_prg_deps.py --root "C:\ruta\al\repo" --out "data\processed\prg_deps.csv"
"""

RGX_TOKEN = re.compile(r'([A-Za-z0-9_]+)\.(4gl|4go|4gi)', re.IGNORECASE)

def normalize(name: str) -> str:
    return name.strip().lower()

def extract_from_text(text: str):
    modules = set()
    gi_targets = set()
    for m in RGX_TOKEN.finditer(text):
        base = normalize(m.group(1))
        ext = m.group(2).lower()
        if ext in ("4gl", "4go"):
            modules.add(base)
        elif ext == "4gi":
            gi_targets.add(base)
    return modules, gi_targets

def guess_program(prg_path: Path, gi_targets: set[str]) -> str:
    if gi_targets:
        return sorted(list(gi_targets))[0]
    return normalize(prg_path.stem)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="Carpeta raíz del repo 4GL (.prg)")
    ap.add_argument("--out", required=True, help="CSV de salida (e.g., data/processed/prg_deps.csv)")
    args = ap.parse_args()

    root = Path(args.root)
    out_csv = Path(args.out)
    out_csv.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    prg_files = list(root.rglob("*.prg"))

    if not prg_files:
        print(f"[WARN] No se encontraron .prg en {root}")
    else:
        print(f"[INFO] Encontrados {len(prg_files)} archivos .prg bajo {root}")

    for prg in prg_files:
        try:
            txt = prg.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            txt = prg.read_bytes().decode("latin-1", errors="ignore")

        modules, gi_targets = extract_from_text(txt)
        program = guess_program(prg, gi_targets)

        deps = {m for m in modules if m != program}
        for m in sorted(deps):
            rows.append({"program": program, "module": m, "source": "prg"})

    unique = {(r["program"], r["module"], r["source"]) for r in rows}
    rows = [{"program": a, "module": b, "source": c} for (a, b, c) in sorted(unique)]

    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["program", "module", "source"])
        w.writeheader()
        w.writerows(rows)

    print(f"[OK] Guardado catálogo PRG en: {out_csv} (filas: {len(rows)})")

if __name__ == "__main__":
    main()
