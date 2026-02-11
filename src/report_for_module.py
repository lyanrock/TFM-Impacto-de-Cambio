# -*- coding: utf-8 -*-
import pandas as pd
from pathlib import Path

CO = Path("data/processed/cochange.csv")
GRAPH = Path("data/processed/module_graph.csv")
TABLES = Path("data/processed/module_tables.csv")
OUT_DIR = Path("data/processed/reports"); OUT_DIR.mkdir(parents=True, exist_ok=True)

ALPHA = 0.6   # co-cambio histórico
BETA  = 0.3   # vecindad en grafo
GAMMA = 0.1   # tablas compartidas

def load_data():
    co = pd.read_csv(CO)
    g  = pd.read_csv(GRAPH)
    t  = pd.read_csv(TABLES)
    return co, g, t

def s_graph(g, mod):
    neigh = g[g["src_module"].str.lower() == mod]["dst_module"].str.lower().value_counts()
    if neigh.empty: return pd.Series(dtype=float)
    return (neigh / neigh.max()).rename("graph_score")

def s_tables(t, mod):
    tabs = set(t[t["module"].str.lower() == mod]["table"].str.lower())
    if not tabs: return pd.Series(dtype=float)
    other = t[t["module"].str.lower() != mod]
    other = other[other["table"].str.lower().isin(tabs)]
    counts = other.groupby(other["module"].str.lower())["table"].nunique()
    return (counts / counts.max()).rename("tables_score")

def s_cochange(co, mod):
    sub = co[co["src_module"].str.lower() == mod]
    if sub.empty: return pd.Series(dtype=float)
    s = sub.set_index(sub["dst_module"].str.lower())["P_b_given_a"]
    if s.max() > 0: s = s / s.max()
    return s.rename("cochange_score")

def report_for_module(module_name: str, topk: int = 15, threshold: float = 0.30):
    mod = module_name.strip().lower()
    co, g, t = load_data()
    df = pd.concat([s_cochange(co, mod), s_graph(g, mod), s_tables(t, mod)], axis=1).fillna(0.0)
    if df.empty:
        print("Sin candidatos; quizá no hay historial suficiente.")
        return None
    df["score"] = ALPHA*df["cochange_score"] + BETA*df["graph_score"] + GAMMA*df["tables_score"]
    df = df.sort_values("score", ascending=False)
    df = df[df.index != mod]
    df["module"] = df.index
    df = df[["module","cochange_score","graph_score","tables_score","score"]].head(topk)
    df = df[df["score"] >= threshold]
    out = OUT_DIR / f"recomendaciones_{mod}.csv"
    df.to_csv(out, index=False)
    print(f" Reporte guardado: {out} (filas: {len(df)})")
    return df

if __name__ == "__main__":
    modulo = input("Módulo base: ").strip()
    report_for_module(modulo, topk=15, threshold=0.30)
