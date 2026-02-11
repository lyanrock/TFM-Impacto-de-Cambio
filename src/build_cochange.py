import json
from collections import Counter, defaultdict
from pathlib import Path
import pandas as pd

REPO_ROOT = Path(r"C:\Users\rochi\Documents\sicom2")  # ruta del repositorio
CHANGES = Path("data/raw/commit_changes.jsonl")
GRAPH = Path("data/processed/module_graph.csv")
TABLES = Path("data/processed/module_tables.csv")
OUT_CO = Path("data/processed/cochange.csv")

def module_from_path(filepath: str) -> str:
    # normaliza separadores y quita prefijos del servidor
    txt = filepath.replace("\\", "/").lstrip("/")
    p = Path(txt)

    # intenta hacerlo relativo al repo; si no, usa partes tal cual
    try:
        rel = p if str(p).startswith(str(REPO_ROOT.name).lower()) else p
        parts = [x.lower() for x in rel.parts]
    except Exception:
        parts = [x.lower() for x in p.parts]

    # Caso 1: rutas con carpetas  1 carpeta como módulo
    if len(parts) >= 2:
        return parts[0]

    # Caso 2: archivo en la raíz  usa el stem/prefijo
    stem = p.stem.lower()
    for sep in ["_", "-"]:
        if sep in stem:
            return stem.split(sep)[0]
    return stem

def load_commit_modules():
    pair_counts = Counter()
    mod_counts = Counter()
    total_commits = 0

    with CHANGES.open("r", encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            files = []
            for ch in rec.get("changes", []):
                item = ch.get("item") or {}
                path = item.get("path") or item.get("url") or ""
                if not path:
                    continue
                files.append(path)

            mods = sorted({module_from_path(fp) for fp in files if fp})
            if len(mods) >= 1:
                total_commits += 1
                for m in mods:
                    mod_counts[m] += 1
                # co-ocurrencias no dirigidas
                for i in range(len(mods)):
                    for j in range(i+1, len(mods)):
                        a, b = mods[i], mods[j]
                        pair_counts[(a,b)] += 1
                        pair_counts[(b,a)] += 1  # simétrico

    rows = []
    for (a,b), c in pair_counts.items():
        pa = mod_counts[a] / total_commits
        pb = mod_counts[b] / total_commits
        p_ab = c / total_commits
        # P(b|a) + una forma de “fuerza” tipo PMI
        cond = p_ab / pa if pa > 0 else 0.0
        pmi = (p_ab / (pa*pb)) if (pa>0 and pb>0) else 0.0
        rows.append({"src_module": a, "dst_module": b, "co_count": c, "P_b_given_a": cond, "PMI": pmi})

    df = pd.DataFrame(rows).sort_values(["src_module","P_b_given_a"], ascending=[True, False])
    OUT_CO.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_CO, index=False)
    print(f"Co-cambio guardado en {OUT_CO} (filas: {len(df)})")

if __name__ == "__main__":
    load_commit_modules()
