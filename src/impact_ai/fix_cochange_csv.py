import pandas as pd

# Ruta del archivo generado con tu script anterior
input_file = "data/processed/cochange_v2.csv"
output_file = "data/processed/cochange_v2_fixed.csv"

# Leemos sin encabezado
df = pd.read_csv(input_file, header=None, names=["src_module", "dst_module", "count"])

# Limpiar espacios en blanco
df["src_module"] = df["src_module"].astype(str).str.strip()
df["dst_module"] = df["dst_module"].astype(str).str.strip()

# Eliminar filas vacías o incorrectas
df = df[df["src_module"].notna() & df["dst_module"].notna()]

# Guardar nuevamente
df.to_csv(output_file, index=False)

print("Archivo corregido ", output_file)
print(df.head(10))
