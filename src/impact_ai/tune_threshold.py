import numpy as np
import pandas as pd
import joblib
import json

from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score, precision_score, recall_score

DATASET = r"C:\Users\rochi\Documents\tfm-impacto-cambio\data\processed\data\training\training_by_commit.csv"
MODEL   = r"C:\Users\rochi\Documents\tfm-impacto-cambio\src\models\impact_model.joblib"

def to_list(v):
    if isinstance(v, list):
        return v
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return []
    if isinstance(v, str):
        s = v.strip()
        if not s:
            return []
        try:
            out = json.loads(s)
            if isinstance(out, list):
                return out
        except Exception:
            pass
        # fallback
        sep = ";" if ";" in s else ("," if "," in s else None)
        if sep:
            return [x.strip() for x in s.split(sep) if x.strip()]
        return [s]
    return [str(v)]

def precision_at_k(y_true_bin, y_proba, k=5):
    hits = 0.0
    for i in range(y_true_bin.shape[0]):
        topk = np.argsort(-y_proba[i])[:k]
        hits += y_true_bin[i, topk].sum() / float(k)
    return hits / y_true_bin.shape[0]

def main():
    # cargar dataset
    df = pd.read_csv(DATASET, encoding="utf-8")
    df["files"] = df["files"].apply(to_list)
    df["modules"] = df["modules"].apply(to_list)

    df["files_text"] = df["files"].apply(lambda xs: " ".join(xs))
    df["n_files"] = df["files"].apply(len)
    df["total_changes"] = 0

    X = df[["files_text", "n_files", "total_changes"]]
    y = df["modules"]

    # cargar modelo + binarizador
    bundle = joblib.load(MODEL)
    pipe = bundle["pipeline"]
    mlb = bundle["mlb"]

    Y = mlb.transform(y)

    # misma partición que el entrenamiento (random_state=42)
    X_train, X_test, Y_train, Y_test = train_test_split(
        X, Y, test_size=0.2, random_state=42
    )

    proba = pipe.predict_proba(X_test)

    thresholds = [0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8]
    ks = [1,3,5,10]

    rows = []
    for t in thresholds:
        pred = (proba >= t).astype(int)
        rows.append({
            "threshold": t,
            "f1_micro": f1_score(Y_test, pred, average="micro", zero_division=0),
            "precision_micro": precision_score(Y_test, pred, average="micro", zero_division=0),
            "recall_micro": recall_score(Y_test, pred, average="micro", zero_division=0),
            "p@1": precision_at_k(Y_test, proba, k=1),
            "p@3": precision_at_k(Y_test, proba, k=3),
            "p@5": precision_at_k(Y_test, proba, k=5),
            "p@10": precision_at_k(Y_test, proba, k=10),
        })

    out = pd.DataFrame(rows).sort_values("f1_micro", ascending=False)
    print("\n=== TOP (ordenado por F1 micro) ===")
    print(out.head(8).to_string(index=False))

    print("\n=== TODOS ===")
    print(out.sort_values("threshold").to_string(index=False))

if __name__ == "__main__":
    main()
