from pathlib import Path
import pandas as pd

# ================================
# 1. Resolver rutas correctas
# ================================
BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data" / "processed"

TAB_FILE = DATA_DIR / "function_tables.csv"
MOD_FUNCS = DATA_DIR / "module_functions.csv"
PRG_INDEX = DATA_DIR / "program_index.csv"
VALID_TABLES = DATA_DIR / "valid_tables.txt"

print(" Base dir:", BASE_DIR)
print(" Data dir:", DATA_DIR)
print(" CSV de entrada:", TAB_FILE)
print(" valid_tables.txt:", VALID_TABLES)

# ================================
# 2. Verificar archivos
# ================================
if not TAB_FILE.exists():
    raise FileNotFoundError(f" No existe el archivo de tablas:\n{TAB_FILE}")

if not VALID_TABLES.exists():
    raise FileNotFoundError(f" No existe valid_tables.txt:\n{VALID_TABLES}")

# ================================
# 3. Cargar datos
# ================================
df = pd.read_csv(TAB_FILE)
print(" CSV cargado correctamente")

# ================================
# 4. Cargar lista de tablas válidas
# ================================
valid = {t.strip().lower() for t in VALID_TABLES.read_text().splitlines() if t.strip()}

print(f" {len(valid)} tablas válidas cargadas")

# ================================
# 5. Normalizar nombres
# ================================
df["table"] = df["table"].astype(str).str.lower().str.strip()

# ================================
# 6. Filtrar SOLO tablas válidas
# ================================
df_clean = df[df["table"].isin(valid)].copy()

print(f" Filtrado realizado: {len(df_clean)} filas válidas de {len(df)}")

# ================================
# 7. Exportar resultado limpio
# ================================
OUT_FILE = DATA_DIR / "function_tables_filtered.csv"
df_clean.to_csv(OUT_FILE, index=False, encoding="utf-8")

print(f" ARCHIVO GENERADO:\n{OUT_FILE}")
