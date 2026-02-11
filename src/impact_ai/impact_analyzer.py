import pandas as pd
from pathlib import Path

GRAPH = Path("data/processed/module_graph.csv")
COCHANGE = Path("data/processed/cochange_v2_fixed.csv")

# -------------------------------------------------------
# Carga de datos
# -------------------------------------------------------
df_graph = pd.read_csv(GRAPH)
df_coch = pd.read_csv(COCHANGE)

def normalize(s):
    if isinstance(s, str):
        return s.lower().strip()
    return s

df_graph["src_module"] = df_graph["src_module"].apply(normalize)
df_graph["dst_module"] = df_graph["dst_module"].apply(normalize)
df_graph["dst_file_or_function"] = df_graph["dst_file_or_function"].apply(normalize)
df_graph["src_file"] = df_graph["src_file"].apply(normalize)

df_coch["src_module"] = df_coch["src_module"].apply(normalize)
df_coch["dst_module"] = df_coch["dst_module"].apply(normalize)

# -------------------------------------------------------
# Obtener módulo de un archivo
# -------------------------------------------------------
def get_module_from_file(file_path):
    file_path = normalize(file_path)
    m = df_graph[df_graph["src_file"].str.contains(file_path, na=False)]
    if len(m):
        return m["src_module"].iloc[0]
    return None

# -------------------------------------------------------
# Impacto por dependencias (module_graph_v2)
# -------------------------------------------------------
def dependency_impact(module):
    module = normalize(module)
    deps = df_graph[df_graph["src_module"] == module]
    result = deps[["dst_module", "dst_file_or_function"]]
    return result.drop_duplicates()

# -------------------------------------------------------
# Impacto por co-change
# -------------------------------------------------------
def cochange_impact(module):
    module = normalize(module)
    related = df_coch[df_coch["src_module"] == module]
    return related.sort_values("count", ascending=False)

# -------------------------------------------------------
# Función principal
# -------------------------------------------------------
def analyze_change(file_changed):
    print("\n ANALIZANDO IMPACTO PARA:", file_changed)

    module = get_module_from_file(file_changed)
    if not module:
        print(" No se encontró el módulo del archivo.")
        return

    print(f" Módulo detectado: {module}")

    print("\n Dependencias detectadas:")
    deps = dependency_impact(module)
    print(deps.to_string(index=False))

    print("\n Co-change (módulos que suelen cambiar juntos):")
    coch = cochange_impact(module)
    print(coch.to_string(index=False))

    return {
        "module": module,
        "dependencies": deps,
        "cochange": coch
    }


if __name__ == "__main__":
    analyze_change("abocre.4gl")
