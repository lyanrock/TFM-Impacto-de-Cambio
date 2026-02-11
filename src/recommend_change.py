import pandas as pd
from pathlib import Path
from find_function import find_function_in_file

BASE = Path(__file__).resolve().parents[1]   # carpeta: src/…
DATA = BASE / "data" / "processed"

FUNCS = DATA / "module_functions.csv"
FTABS = DATA / "function_tables_filtered.csv"   # USAR ARCHIVO FILTRADO

def recommend_from_change(file: str, line_number: int):
    """
    Retorna:
        - función impactada
        - tablas reales usadas por esa función
        - módulos que también usan esas tablas
    """

    func = find_function_in_file(file, line_number)
    module = Path(file).stem.lower()

    if not func:
        return {"error": "No se encontró función para esa línea"}

    df_funcs = pd.read_csv(FUNCS)
    df_tabs = pd.read_csv(FTABS)

    # tablas de la función REAL
    tabs = df_tabs[
        (df_tabs["module"] == module) &
        (df_tabs["function"] == func)
    ]["table"].unique().tolist()

    # módulos que de verdad tocan esas tablas
    impacted = df_tabs[df_tabs["table"].isin(tabs)]["module"].unique().tolist()

    return {
        "module": module,
        "function": func,
        "tables": tabs,
        "impacted_modules": impacted
    }
