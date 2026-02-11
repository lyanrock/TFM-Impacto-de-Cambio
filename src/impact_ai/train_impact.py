from __future__ import annotations
import os, json
import joblib
import numpy as np
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.multiclass import OneVsRestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score

# --------------------------
# Helpers robustos
# --------------------------
def _pick_col(df: pd.DataFrame, candidates: list[str]) -> str | None:
    for c in candidates:
        if c in df.columns:
            return c
    return None

def _to_list(v):
    if isinstance(v, list):
        return v
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return []
    if isinstance(v, str):
        s = v.strip()
        if not s:
            return []
        # Intentar JSON
        try:
            out = json.loads(s)
            if isinstance(out, list):
                return out
        except Exception:
            pass
        # Separadores típicos
        sep = ";" if ";" in s else ("," if "," in s else None)
        if sep:
            return [x.strip() for x in s.split(sep) if x.strip()]
        return [s]
    return [str(v)]

def precision_at_k(y_true_bin: np.ndarray, y_proba: np.ndarray, k: int = 5) -> float:
    # promedio de (aciertos en top-k / k)
    n = y_true_bin.shape[0]
    hits = 0.0
    for i in range(n):
        topk = np.argsort(-y_proba[i])[:k]
        hits += y_true_bin[i, topk].sum() / float(k)
    return hits / n

# --------------------------
# Entrenamiento
# --------------------------
def main(
    dataset_path: str = "data/training_dataset.csv",
    out_model: str = "models/impact_model.joblib",
    test_size: float = 0.2,
    random_state: int = 42,
    threshold: float = 0.5,
    top_k: int = 5
):
    df = pd.read_csv(dataset_path, encoding="utf-8")

    col_files = _pick_col(df, ["file", "files_changed", "files", "changed_files", "paths"])
    col_msg   = _pick_col(df, ["message", "commit_message", "msg"]) 
    col_lbl   = _pick_col(df, ["module", "modules", "labels", "impacted_modules", "targets"])

    if not col_files or not col_lbl:
        raise ValueError(
            f"No encuentro columnas clave. Columnas actuales: {list(df.columns)}.\n"
            f"Necesito una columna de archivos (files_changed/files/changed_files/paths) "
            f"y una de labels (modules/labels/impacted_modules/targets)."
        )

    if not col_msg:
        df["message"] = ""
        col_msg = "message"

    # Normalizar listas
    df[col_files] = df[col_files].apply(_to_list)
    df[col_lbl]   = df[col_lbl].apply(_to_list)
    df[col_msg]   = df[col_msg].fillna("").astype(str)

    # Features derivadas
    df["files_text"] = df[col_files].apply(lambda xs: " ".join(xs))
    df["n_files"] = df[col_files].apply(len)

    # stats opcionales
    for c in ["additions", "deletions", "total_changes"]:
        if c not in df.columns:
            df[c] = 0
    if (df["total_changes"] == 0).all():
        df["total_changes"] = df["additions"].fillna(0) + df["deletions"].fillna(0)

    # X / Y
    X = df[[col_msg, "files_text", "n_files", "total_changes"]].rename(columns={col_msg: "message"})
    y = df[col_lbl]

    mlb = MultiLabelBinarizer()
    Y = mlb.fit_transform(y)

    X_train, X_test, Y_train, Y_test = train_test_split(
        X, Y, test_size=test_size, random_state=random_state
    )

    pre = ColumnTransformer(
        transformers=[
            ("files", TfidfVectorizer(ngram_range=(1,2), min_df=2), "files_text"),
            ("num",   "passthrough", ["n_files", "total_changes"]),
        ],
        remainder="drop",
        sparse_threshold=0.3
    )

    clf = OneVsRestClassifier(
        LogisticRegression(max_iter=600, n_jobs=-1, class_weight="balanced")
    )

    pipe = Pipeline([("pre", pre), ("clf", clf)])
    pipe.fit(X_train, Y_train)

    # Probabilidades + métricas
    proba = pipe.predict_proba(X_test)
    pred  = (proba >= threshold).astype(int)

    f1_micro = f1_score(Y_test, pred, average="micro", zero_division=0)
    f1_macro = f1_score(Y_test, pred, average="macro", zero_division=0)
    prec     = precision_score(Y_test, pred, average="micro", zero_division=0)
    rec      = recall_score(Y_test, pred, average="micro", zero_division=0)
    p_at_k   = precision_at_k(Y_test, proba, k=top_k)

    print("=== RESULTADOS ===")
    print(f"Clases (módulos): {len(mlb.classes_)}")
    print(f"F1 micro: {f1_micro:.4f}")
    print(f"F1 macro: {f1_macro:.4f}")
    print(f"Precision micro: {prec:.4f}")
    print(f"Recall micro: {rec:.4f}")
    print(f"Precision@{top_k}: {p_at_k:.4f}")
    print(f"Threshold: {threshold}")

    os.makedirs(os.path.dirname(out_model), exist_ok=True)
    joblib.dump({"pipeline": pipe, "mlb": mlb, "threshold": threshold}, out_model)
    print("Modelo guardado en:", out_model)

if __name__ == "__main__":
    main()
