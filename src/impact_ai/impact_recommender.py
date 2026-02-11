import pandas as pd
from pathlib import Path
from find_function import find_function_in_file

DATA = Path("data/processed")
FUNCS = DATA / "module_functions.csv"
FTABS = DATA / "function_tables.csv"

def recommend_from_change(file: str, line_number: int):
    """
    Devuelve:
        - función impactada
        - tablas impactadas
        - módulos que también tocan esas tablas
    """

    # 1) identificar función exacta
    func = find_function_in_file(file, line_number)
    module = Path(file).stem.lower()

    if not func:
        return {"error": "No se pudo identificar función para esa línea."}

    # 2) cargar índices
    df_funcs = pd.read_csv(FUNCS)
    df_tabs = pd.read_csv(FTABS)

    # 3) tablas usadas por esa función
    tabs = df_tabs[
        (df_tabs["module"] == module) &
        (df_tabs["function"] == func)
    ]["table"].unique().tolist()

    # 4) módulos que también usan esas tablas
    impacted_modules = df_tabs[df_tabs["table"].isin(tabs)]["module"].unique().tolist()

    return {
        "module": module,
        "function": func,
        "tables": tabs,
        "impacted_modules": impacted_modules
    }
