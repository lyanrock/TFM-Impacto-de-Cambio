import json
import joblib
import numpy as np
import pandas as pd
from pathlib import Path

# RUTAS (no tocar)
MODEL_PATH = r"C:\Users\rochi\Documents\tfm-impacto-cambio\src\models\impact_model.joblib"
MAP_PATH   = r"C:\Users\rochi\Documents\tfm-impacto-cambio\src\impact_ai\module_test_map.json"

def recommend_tests(files_changed, top_k_modules=5):
    # cargar modelo
    bundle = joblib.load(MODEL_PATH)
    pipe = bundle["pipeline"]
    mlb = bundle["mlb"]
    threshold = bundle["threshold"]

    # cargar mapeo módulo -> tests
    with open(MAP_PATH, "r", encoding="utf-8") as f:
        module_to_tests = json.load(f)

    # construir entrada
    df = pd.DataFrame([{
        "files_text": " ".join(files_changed),
        "n_files": len(files_changed),
        "total_changes": 0
    }])

    # predecir probabilidades
    proba = pipe.predict_proba(df)[0]

    # seleccionar módulos por threshold
    idx = np.where(proba >= threshold)[0]
    if len(idx) == 0:
        # fallback: top-k módulos
        idx = np.argsort(-proba)[:top_k_modules]

    modules_scored = {
        mlb.classes_[i]: float(proba[i]) for i in idx
    }

    # traducir módulos -> tests con score acumulado
    test_scores = {}
    for module, score in modules_scored.items():
        tests = module_to_tests.get(module, [])
        for t in tests:
            test_scores[t] = test_scores.get(t, 0.0) + score

    # ordenar tests
    ranked_tests = sorted(
        test_scores.items(),
        key=lambda x: x[1],
        reverse=True
    )

    return modules_scored, ranked_tests

if __name__ == "__main__":
    # EJEMPLO DE USO (simula un commit)
    files = [
        "src/profac/per/profac.4gl",
        "src/procon/per/procon.4gl"
    ]

    modules, tests = recommend_tests(files)

    print("\n=== MÓDULOS PREDICHOS ===")
    for m, s in sorted(modules.items(), key=lambda x: -x[1]):
        print(f"{m:25s} {s:.3f}")

    print("\n=== TESTS RECOMENDADOS ===")
    for t, s in tests:
        print(f"{t:35s} {s:.3f}")
