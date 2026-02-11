import re
from pathlib import Path

RX_FUNC_DEF = re.compile(r"\bFUNCTION\s+([a-zA-Z0-9_]+)", re.IGNORECASE)
RX_END_FUNC = re.compile(r"\bEND\s+FUNCTION\b", re.IGNORECASE)

def find_function_in_file(path: str, line_number: int) -> str | None:
    """
    Devuelve el nombre de la función donde está la línea.
    Si no está dentro de ninguna, devuelve None.
    """

    p = Path(path)
    if not p.exists():
        return None

    lines = p.read_text("latin-1", errors="ignore").splitlines()

    current_function = None

    for i, line in enumerate(lines, start=1):
        # Detecta inicio de función
        m = RX_FUNC_DEF.search(line)
        if m:
            current_function = m.group(1).lower()

        # Si estamos en la línea pedida devolver función actual
        if i == line_number:
            return current_function

        # Detecta fin de función
        if RX_END_FUNC.search(line):
            current_function = None

    return None
