# -*- coding: utf-8 -*-
"""
Dado un nombre de módulo (ej: 'liquida'), sugiere módulos potencialmente afectados
combinando señales de:
 - co-cambio histórico (cochange.csv)
 - grafo de dependencias (module_graph.csv)
 - tablas compartidas (module_tables.csv)
 - co-composición en programas .prg (program_modules.csv)  [boost fuerte]
"""

from pathlib import Path
import sys
import pandas as pd
from difflib import get_close_matches

# rutas de datos procesados
CO      = Path("data/processed/cochange.csv")
GRAPH   = Path("data/processed/module_graph.csv")
TABLES  = Path("data/processed/module_tables.csv")
CATFILE = Path("data/processed/modules_catalog.txt")
PROG    = Path("data/processed/program_modules.csv")

# pesos (ajústalos si quieres)
ALPHA, BETA, GAMMA = 0.6, 0.3, 0.1    # cochange, graph, tables
BOOST_PRG = 1.0                        # co-composición en .prg

def load_catalog():
    if CATFILE.exists():
        return {x.strip().lower() for x in CATFILE.read_text(encoding="utf-8").splitlines() if x.strip()}
    return set()

def suggest_for_module(module: str, topk: int = 20) -> pd.DataFrame:
    m = module.strip().lower()
    catalog = load_catalog()
    if not catalog:
        return pd.DataFrame(columns=["module","score","source"])

    if m not in catalog:
        # sugerir parecidos si el módulo no está en el catálogo
        sims = get_close_matches(m, list(catalog), n=8, cutoff=0.6)
        raise ValueError(f"El módulo '{module}' no está en el catálogo. ¿Quisiste decir?: {', '.join(sims) or '(sin sugerencias)'}")

    # carga fuentes
    co = pd.read_csv(CO) if CO.exists() else pd.DataFrame()
    g  = pd.read_csv(GRAPH) if GRAPH.exists() else pd.DataFrame()
    t  = pd.read_csv(TABLES) if TABLES.exists() else pd.DataFrame()
    pm = pd.read_csv(PROG) if PROG.exists() else pd.DataFrame(columns=["program","module"])

    agg = {}   # módulo -> score acumulado
    src = {}   # módulo -> marcas de fuentes que aportaron

    def add_score(k, v, tag):
        if k == m:       # nunca recomendar el mismo
            return
        if k not in catalog:
            return
        agg[k] = agg.get(k, 0.0) + v
        src.setdefault(k, set()).add(tag)

    # 1) boost por co-composición en programas .prg
    if not pm.empty:
        pm["program"] = pm["program"].str.lower()
        pm["module"]  = pm["module"].str.lower()
        progs = set(pm[pm["module"]==m]["program"].tolist())
        if progs:
            co_members = set(pm[pm["program"].isin(progs)]["module"].tolist()) - {m}
            for k in co_members:
                add_score(k, BOOST_PRG, "prg")

    # 2) co-cambio histórico
    if not co.empty and "src_module" in co and "dst_module" in co and "P_b_given_a" in co:
        sub = co[co["src_module"].str.lower()==m]
        if not sub.empty:
            s = sub.set_index(sub["dst_module"].str.lower())["P_b_given_a"]
            if s.max() > 0: s = s / s.max()
            for k,v in s.items():
                add_score(k, ALPHA*v, "cochange")

    # 3) grafo de dependencias
    if not g.empty and "src_module" in g and "dst_module" in g:
        s2 = g[g["src_module"].str.lower()==m]["dst_module"].str.lower().value_counts()
        if not s2.empty:
            s2 = s2 / s2.max()
            for k,v in s2.items():
                add_score(k, BETA*v, "graph")

    # 4) tablas compartidas
    if not t.empty and {"module","table"} <= set(t.columns):
        tabs = set(t[t["module"].str.lower()==m]["table"].str.lower())
        if tabs:
            ot = t[t["module"].str.lower()!=m]
            ot = ot[ot["table"].str.lower().isin(tabs)]
            s3 = ot.groupby(ot["module"].str.lower())["table"].nunique()
            if not s3.empty:
                s3 = s3 / s3.max()
                for k,v in s3.items():
                    add_score(k, GAMMA*v, "tables")

    if not agg:
        return pd.DataFrame(columns=["module","score","source"])

    df = pd.DataFrame({"module": list(agg.keys()),
                       "score":  list(agg.values()),
                       "source": [", ".join(sorted(src[k])) for k in agg]})
    df = df.sort_values("score", ascending=False).head(topk)
    return df

if __name__ == "__main__":
    if len(sys.argv) >= 2:
        name = sys.argv[1]
    else:
        name = input("Módulo base: ").strip()
    try:
        res = suggest_for_module(name, topk=20)
    except ValueError as e:
        print(str(e))
        sys.exit(1)

    if res.empty:
        print("Sin candidatos; revisa si hay histórico, grafo o .prg para ese módulo.")
    else:
        print(f"\nMódulos sugeridos para probar cuando cambia '{name}':")
        for _,r in res.iterrows():
            print(f"  - {r['module']:22s} score={r['score']:.3f}  [{r['source']}]")
