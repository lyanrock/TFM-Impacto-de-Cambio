import json, re
import pandas as pd
from pathlib import Path

RAW = Path("data/raw/commits.json")
OUT = Path("data/processed/features_commits.csv")
OUT.parent.mkdir(parents=True, exist_ok=True)

def simple_features_from_commit(c):
    msg = (c.get("comment") or "")
    lower = msg.lower()
    return {
        "commit_id": c.get("commitId"),
        "author": (c.get("author") or {}).get("name"),
        "date": (c.get("author") or {}).get("date"),
        "msg_len": len(msg),
        "has_fix": int(any(w in lower for w in ["fix", "bug", "hotfix", "error", "rollback"])),
        "has_sql_word": int("sql" in lower or ".sql" in lower),
        "has_refactor": int("refactor" in lower),
        "has_test_word": int("test" in lower or "prueba" in lower),
    }

def main():
    commits = json.loads(RAW.read_bytes().decode("utf-8", errors="ignore"))
    rows = [simple_features_from_commit(c) for c in commits]
    df = pd.DataFrame(rows)
    df.to_csv(OUT, index=False)
    print(f" Dataset generado: {OUT} (filas: {len(df)})")
    print("   Columnas:", ", ".join(df.columns))

if __name__ == "__main__":
    main()
