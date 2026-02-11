import re, os
from pathlib import Path
import pandas as pd

REPO = Path(r"C:\Repositorios\sicom2\sicom2")

OUT_GRAPH = Path("data/processed/module_graph.csv")
OUT_FUNCS = Path("data/processed/module_functions.csv")

EXT_OK = {".4gl", ".4gh", ".per", ".frm"}

RX_FUNC = re.compile(r"\bFUNCTION\s+([a-zA-Z0-9_]+)", re.IGNORECASE)
RX_CALL = re.compile(r"\bCALL\s+([a-zA-Z0-9_]+)", re.IGNORECASE)
RX_INCLUDE = re.compile(r'\bINCLUDE\s+"([^"]+)"', re.IGNORECASE)
RX_FORM = re.compile(r'FORM\s+"([^"]+)"', re.IGNORECASE)

def main():
    edges = []
    funcs = []

    for fn in os.listdir(REPO):
        p = REPO / fn
        if p.suffix.lower() not in EXT_OK:
            continue

        text = p.read_text("latin-1", errors="ignore")
        module = p.stem.lower()

        # 1) Funciones
        for f in RX_FUNC.findall(text):
            funcs.append({
                "module": module,
                "function": f.lower(),
                "file": str(p)
            })

        # 2) Dependencias por CALL
        for target in RX_CALL.findall(text):
            edges.append({
                "src_module": module,
                "relation": "call",
                "target": target.lower()
            })

        # 3) INCLUDE
        for target in RX_INCLUDE.findall(text):
            edges.append({
                "src_module": module,
                "relation": "include",
                "target": Path(target).stem.lower()
            })

        # 4) FORM
        for target in RX_FORM.findall(text):
            edges.append({
                "src_module": module,
                "relation": "form",
                "target": target.lower()
            })

    df_edges = pd.DataFrame(edges)
    df_funcs = pd.DataFrame(funcs)

    OUT_GRAPH.parent.mkdir(parents=True, exist_ok=True)
    df_edges.to_csv(OUT_GRAPH, index=False)
    df_funcs.to_csv(OUT_FUNCS, index=False)

    print(f"[OK] Grafo generado  {len(df_edges)} filas")
    print(f"[OK] Funciones indexadas {len(df_funcs)} filas")
    print(df_edges.head())

if __name__ == "__main__":
    main()
