# -*- coding: utf-8 -*-
from pathlib import Path
import pandas as pd

GRAPH = Path("data/processed/module_graph.csv")
TABLES = Path("data/processed/module_tables.csv")
CO = Path("data/processed/cochange.csv")

ALPHA, BETA, GAMMA = 0.6, 0.3, 0.1

def module_from_path(filepath: str) -> str:
    fp = filepath.replace("\\","/").lstrip("/")
    parts = fp.split("/")
    return parts[0].lower() if len(parts) > 1 else Path(fp).stem.split("_")[0].lower()

def recommend_from_files(files):
    mods = sorted({module_from_path(f) for f in files if f})
    if not mods:
        return pd.DataFrame(columns=["module","score"])
    co = pd.read_csv(CO); g = pd.read_csv(GRAPH); t = pd.read_csv(TABLES)
    agg = {}
    for m in mods:
        # cochange
        s1 = co[co["src_module"].str.lower()==m]
        s1 = s1.set_index(s1["dst_module"].str.lower())["P_b_given_a"] if not s1.empty else pd.Series(dtype=float)
        if not s1.empty and s1.max()>0: s1 = s1/s1.max()
        # graph
        s2 = g[g["src_module"].str.lower()==m]["dst_module"].str.lower().value_counts()
        s2 = (s2/s2.max()) if not s2.empty else pd.Series(dtype=float)
        # tables
        tabs = set(t[t["module"].str.lower()==m]["table"].str.lower())
        if tabs:
            other = t[t["module"].str.lower()!=m]
            other = other[other["table"].str.lower().isin(tabs)]
            s3 = other.groupby(other["module"].str.lower())["table"].nunique()
            s3 = (s3/s3.max()) if not s3.empty else pd.Series(dtype=float)
        else:
            s3 = pd.Series(dtype=float)
        # combinar
        s = pd.concat([ALPHA*s1, BETA*s2, GAMMA*s3], axis=1).fillna(0.0).sum(axis=1)
        for k,v in s.items():
            agg[k] = agg.get(k,0.0) + v
    df = pd.DataFrame({"module": list(agg.keys()), "score": list(agg.values())})
    df = df[~df["module"].isin(mods)].sort_values("score", ascending=False)
    return df.head(20)

if __name__ == "__main__":
    print("Ingresa rutas modificadas (una por línea). Termina con una línea vacía:")
    lines = []
    while True:
        try:
            s = input().strip()
        except EOFError:
            break
        if not s: break
        lines.append(s)
    res = recommend_from_files(lines)
    if res.empty:
        print("Sin recomendaciones.")
    else:
        print("\nMódulos sugeridos:")
        for _,r in res.iterrows():
            print(f"  - {r['module']:25s} score={r['score']:.3f}")
