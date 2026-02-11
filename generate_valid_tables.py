import re
from pathlib import Path

ROOT = Path(r"C:\Repositorios\sicom2\sicom2")
OUTPUT = Path("valid_tables.txt")

# Palabras que no son tablas
STOPWORDS = {
    "select","from","where","and","or","into","update","delete","insert",
    "values","join","left","right","outer","inner","on","if","then","else",
    "begin","end","let","define","function","return","temp","table",
}

# Regex para capturar nombres de tabla
TABLE_REGEX = re.compile(
    r"""
    (?:from|join|update|into|delete\s+from)   # palabra clave
    \s+                                       
    ([a-zA-Z_][a-zA-Z0-9_]*)                  # nombre tabla
    """,
    re.IGNORECASE | re.VERBOSE
)

def extract_tables_from_text(text: str):
    tables = set()
    for match in TABLE_REGEX.findall(text):
        name = match.lower().strip()

        # Filtrar alias: r.campo  NO ES TABLA
        if "." in name:
            continue

        # Filtrar palabras prohibidas
        if name in STOPWORDS:
            continue

        # Filtrar tablas temporales
        if name.startswith("temp") or name.endswith("_temp"):
            continue

        # Filtrar variables (muy cortas)
        if len(name) <= 2:
            continue

        tables.add(name)
    return tables


def scan_repo():
    tables = set()

    for file in ROOT.rglob("*.*"):
        if file.suffix.lower() not in {".4gl", ".sql", ".err", ".frm"}:
            continue

        try:
            text = file.read_text(errors="ignore")
            found = extract_tables_from_text(text)
            tables.update(found)
        except Exception:
            pass

    return tables


if __name__ == "__main__":
    tables = scan_repo()
    tables = sorted(tables)

    OUTPUT.write_text("\n".join(tables), encoding="utf8")

    print(f" Archivo generado: {OUTPUT}")
    print(f" Tablas encontradas: {len(tables)}")
    for t in tables[:20]:
        print(" →", t)
