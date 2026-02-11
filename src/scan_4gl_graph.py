import re, os, json
from pathlib import Path
import pandas as pd

# === CONFIG ===
REPO_DIR = Path(r"C:\Users\rochi\Documents\sicom2") 
OUT_CSV = Path("data/processed/module_graph.csv")
OUT_TBL = Path("data/processed/module_tables.csv")

# Extensiones relevantes
CODE_EXT = {".4gl", ".4gh", ".per", ".frm"}  # 4GL + forms
SQL_WORDS = re.compile(r"\b(SELECT|INSERT|UPDATE|DELETE)\b", re.IGNORECASE)

# Patrones de dependencia
RX_INCLUDE = re.compile(r'\bINCLUDE\s+"([^"]+)"', re.IGNORECASE)
RX_CALL    = re.compile(r'\bCALL\s+([a-zA-Z0-9_]+)', re.IGNORECASE)
RX_FUNCEXT = re.compile(r'\bFUNCTION\s+EXTERNAL\b', re.IGNORECASE)
RX_FORM    = re.compile(r'\bOPEN\s+(?:FORM|WINDOW).*?FORM\s+"([^"]+)"', re.IGNORECASE)

# Tablas (muy simple): buscar FROM/UPDATE/INSERT INTO <tabla>
RX_TABLE = re.compile(r'\b(?:FROM|UPDATE|INTO)\s+([a-zA-Z0-9_\.]+)', re.IGNORECASE)

def _rel_parts(p: Path):
    # partes de la ruta relativas al repo, en minúsculas
    try:
        rel = p.resolve().relative_to(REPO_DIR.resolve())
    except Exception:
        # último recurso: quitar lo que va antes del nombre del repo
        txt = str(p).replace("\\", "/")
        anchor = REPO_DIR.name + "/"
        rel = Path(txt.split(anchor, 1)[-1])
    return [x.lower() for x in rel.parts]

def module_name_from_path(path: Path) -> str:
    parts = _rel_parts(path)
    # Caso 1: hay carpetas → toma la 1ª carpeta del repo como “módulo”
    if len(parts) >= 2:
        return parts[0]
    # Caso 2: archivo en la raíz → usa el nombre base como módulo
    stem = path.stem.lower()
    # si tiene guiones/underscores, usa el prefijo como heurística
    for sep in ["_", "-"]:
        if sep in stem:
            return stem.split(sep)[0]
    return stem

def scan_file_edges(src_path: Path, text: str):
    edges = []

    # INCLUDE
    for inc in RX_INCLUDE.findall(text):
        edges.append(("include", src_path, inc))

    # CALL (opcional: más adelante mapeamos función->archivo)
    for fn in RX_CALL.findall(text):
        edges.append(("call", src_path, fn))

    # FUNCTION EXTERNAL (marca que este archivo expone funciones a otros)
    if RX_FUNCEXT.search(text):
        edges.append(("funcexternal", src_path, src_path.name))

    # FORM
    for form in RX_FORM.findall(text):
        edges.append(("form", src_path, form))

    return edges

def scan_file_tables(src_path: Path, text: str):
    tables = []
    if SQL_WORDS.search(text):
        for tb in RX_TABLE.findall(text):
            # Limpieza simple de nombre de tabla
            t = tb.strip().strip('",()').lower()
            tables.append((src_path, t))
    return tables

def main():
    edge_rows = []
    table_rows = []

    for root, dirs, files in os.walk(REPO_DIR):
        for fn in files:
            p = Path(root) / fn
            if p.suffix.lower() not in CODE_EXT:
                continue
            try:
                content = p.read_text(encoding="latin-1", errors="ignore")
            except Exception:
                content = p.read_bytes().decode("latin-1", errors="ignore")

            # Edges por patrones
            for kind, src, target in scan_file_edges(p, content):
                src_mod = module_name_from_path(src)
                # Destino como módulo “aproximado”: por ahora, el nombre base sin ruta
                dst_mod = Path(target).stem.lower()
                edge_rows.append({
                    "src_module": src_mod,
                    "dst_module": dst_mod,
                    "kind": kind,
                    "src_file": str(src),
                    "raw_target": target
                })

            # Tablas usadas por archivo
            for src, tb in scan_file_tables(p, content):
                table_rows.append({
                    "module": module_name_from_path(src),
                    "file": str(src),
                    "table": tb
                })

    df_edges = pd.DataFrame(edge_rows).drop_duplicates()
    df_tables = pd.DataFrame(table_rows).drop_duplicates()

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df_edges.to_csv(OUT_CSV, index=False)
    df_tables.to_csv(OUT_TBL, index=False)

    print(f"Grafo (edges) guardado en: {OUT_CSV}  (filas: {len(df_edges)})")
    print(f"Uso de tablas guardado en: {OUT_TBL}  (filas: {len(df_tables)})")
    if len(df_edges):
        print(df_edges.head(10).to_string(index=False))

if __name__ == "__main__":
    main()
