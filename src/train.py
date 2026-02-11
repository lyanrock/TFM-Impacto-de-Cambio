import json
import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from sklearn.ensemble import RandomForestClassifier
from joblib import dump

PROC = Path("data/processed/features_commits.csv")
MODELS = Path("models")
MODELS.mkdir(exist_ok=True)

def load_dataset():
    df = pd.read_csv(PROC)
    y = df["has_fix"]  # etiqueta proxy
    X = df.drop(columns=["commit_id", "author", "date", "has_fix"])
    return X, y

if __name__ == "__main__":
    X, y = load_dataset()
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=42, stratify=y)

    clf = RandomForestClassifier(
        n_estimators=300, 
        random_state=42, 
        class_weight="balanced"
    )

    clf.fit(Xtr, ytr)
    ypred = clf.predict(Xte)

    print("\n RESULTADOS DEL MODELO BASE")
    print(classification_report(yte, ypred, digits=3))

    dump(clf, MODELS/"model.pkl")
    (MODELS/"features_list.json").write_text(json.dumps(list(X.columns)))

    print("\n Modelo guardado en models/model.pkl")
