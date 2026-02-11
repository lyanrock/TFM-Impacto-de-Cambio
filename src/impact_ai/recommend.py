# impact_ai/recommend.py
from pathlib import Path
from difflib import get_close_matches
import pandas as pd
from typing import Dict, Iterable, Set, List

DATA = Path("data/processed")

CO        = DATA / "cochange_v2_fixed.csv"
CATALOG   = DATA / "modules_catalog.txt"
PROG      = DATA / "program_index.csv"
PRGDEPS   = DATA / "prg_deps.csv"
FUNCS     = DATA / "module_functions.csv"

ALPHA = 0.70
BOOST_DECL = 1.0
BOOST_SCAN = 1.4
BONUS_MULTI = 0.25
TH_CO = 0.20


def _norm(x: str) -> str:
    return (x or "").strip().lower()


def _load_catalog() -> Set[str]:
    if not CATALOG.exists():
        return set()
    return {
        line.strip().lower()
        for line in CATALOG.read_text("utf-8").splitlines()
        if line.strip()
    }


def _read(path: Path, cols: Iterable[str]):
    if not path.exists():
        return pd.DataFrame(columns=list(cols))
    df = pd.read_csv(path)
    for c in cols:
        if c not in df.columns:
            df[c] = pd.NA
    return df


def _add(agg: Dict[str, float],
         src: Dict[str, Set[str]],
         module: str,
         weight: float,
         tag: str,
         deny: Set[str],
         catalog: Set[str]):

    if module in deny:
        return
    if module not in catalog:
        return

    agg[module] = agg.get(module, 0.0) + weight
    src.setdefault(module, set()).add(tag)


def load_functions_index():
    df = _read(FUNCS, ["module", "function"])
    if df.empty:
        return {}

    df["module"] = df["module"].str.lower()
    df["function"] = df["function"].str.lower()

    return {
        m: sorted(sub["function"].dropna().unique())
        for m, sub in df.groupby("module")
    }


def load_program_index():
    pm = _read(PROG, ["program", "module"])
    if pm.empty:
        return {}

    pm["program"] = pm["program"].str.lower()
    pm["module"] = pm["module"].str.lower()

    return {
        m: sorted(sub["program"].unique())
        for m, sub in pm.groupby("module")
    }


def suggest_for_module(module: str, topk: int = 20) -> pd.DataFrame:
    m = _norm(module)
    catalog = _load_catalog()

    if m not in catalog:
        sims = get_close_matches(m, list(catalog), n=5, cutoff=0.6)
        raise ValueError(f"'{module}' no es módulo válido. Sugerencias: {sims}")

    co = _read(CO, ["src_module", "dst_module", "P_b_given_a"])
    pm = _read(PROG, ["program", "module"])
    pdps = _read(PRGDEPS, ["program", "module"])

    pm["program"] = pm["program"].str.lower()
    pm["module"] = pm["module"].str.lower()
    pdps["program"] = pdps["program"].str.lower()
    pdps["module"] = pdps["module"].str.lower()

    agg, src = {}, {}
    deny = {m}

    # 1) PRG declaración
    progs_decl = set(pm[pm["module"] == m]["program"])
    mods_decl = set(pm[pm["program"].isin(progs_decl)]["module"])
    for k in mods_decl:
        _add(agg, src, k, BOOST_DECL, "prg_decl", deny, catalog)

    # 2) PRG escaneado
    progs_scan = set(pdps[pdps["module"] == m]["program"])
    mods_scan = set(pdps[pdps["program"].isin(progs_scan)]["module"])
    for k in mods_scan:
        _add(agg, src, k, BOOST_SCAN, "prg_scan", deny, catalog)

    # 3) co-change
    if not co.empty:
        sub = co[co["src_module"].str.lower() == m]
        sub = sub[sub["P_b_given_a"] >= TH_CO]
        if not sub.empty:
            s = sub.set_index(sub["dst_module"].str.lower())["P_b_given_a"]
            if s.max() > 0:
                s = s / s.max()
            for k, v in s.items():
                _add(agg, src, k, ALPHA * v, "cochange", deny, catalog)

    # 4) Bonus multi-fuente
    for k in list(agg.keys()):
        n = len(src[k])
        if n > 1:
            agg[k] += BONUS_MULTI * (n - 1)

    if not agg:
        return pd.DataFrame()

    df = pd.DataFrame({
        "module": list(agg.keys()),
        "score": list(agg.values()),
        "source": [", ".join(sorted(src[k])) for k in agg.keys()],
    })

    funcs = load_functions_index()
    progs = load_program_index()

    df["functions"] = df["module"].apply(lambda x: ", ".join(funcs.get(x, [])))
    df["programs"]  = df["module"].apply(lambda x: ", ".join(progs.get(x, [])))

    return df.sort_values("score", ascending=False).head(topk)
