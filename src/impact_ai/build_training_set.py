import pandas as pd
from pathlib import Path
from recommend_change import recommend_from_change
import re

BASE = Path(__file__).resolve().parents[2]
DATA_DIR = BASE / "data" / "processed"

RAW = DATA_DIR / "commits_raw.txt"
OUTPUT = DATA_DIR / "data" / "training" / "training_dataset.csv"

VALID_EXT = {".4gl", ".per", ".sql"}

def is_sha(line):
    """Detecta si la línea es un SHA real de git."""
    return bool(re.fullmatch(r"[0-9a-f]{40}", line.strip()))

def is_file(line):
    """Detecta si la línea es un archivo válido."""
    line = line.strip()
    ext = Path(line).suffix.lower()
    return any(line.endswith(e) for e in VALID_EXT)

def normalize_module(file):
    """Convierte nombre archivo módulo (sin extensión)."""
    return Path(file).stem.lower()

records = []
current_sha = None

with open(RAW, "r", encoding="utf-16") as f:
    for line in f:
        line = line.strip()

        if not line:
            continue

        # Si es SHA, iniciar bloque nuevo
        if is_sha(line):
            current_sha = line
            continue

        # Si no hay SHA previo, ignorar
        if current_sha is None:
            continue

        # Si es archivo válido
        if is_file(line):
            module = normalize_module(line)
            records.append([current_sha, module, line])

df = pd.DataFrame(records, columns=["commit", "module", "file"])

df.to_csv(OUTPUT, index=False, encoding="utf-16")

print(" Dataset generado en:", OUTPUT)
print(df.head())
print("Total registros:", len(df))