from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from git import Repo
from pathlib import Path
import os

# Recomendador 
from recommend_change import recommend_from_change
from impact_ai.recommend import suggest_for_module   


REPO_PATH = r"C:\Repositorios\sicom2\sicom2"

app = FastAPI(title="CIA-TSP API", version="3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------
# MODELOS
# -------------------------

class ChangeRequest(BaseModel):
    file: str
    line_number: int

class CommitRequest(BaseModel):
    commit: str


# -------------------------
# RUTAS
# -------------------------

@app.get("/")
def root():
    return {"msg": "CIA-TSP API funcionando correctamente"}


#  NUEVO ENDPOINT recomendador REAL por línea afectada
@app.post("/recommend/change")
def recommend_change(req: ChangeRequest):
    full_path = os.path.join(REPO_PATH, req.file)

    if not os.path.exists(full_path):
        raise HTTPException(status_code=400, detail=f"Archivo no existe: {full_path}")

    try:
        result = recommend_from_change(full_path, req.line_number)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


#  ENDPOINT POR COMMIT detecta archivos + líneas modificadas
@app.post("/recommend/commit")
def recommend_by_commit(req: CommitRequest):
    try:
        repo = Repo(REPO_PATH)
        commit = repo.commit(req.commit)

        parent = commit.parents[0]
        diff = commit.diff(parent)

        results = []

        for d in diff:
            if d.a_path and d.diff:

                # detectar archivo
                file_path = d.a_path

                # parsear líneas modificadas
                for line in d.diff.decode(errors="ignore").split("\n"):
                    if line.startswith("@@"):
                        # ejemplo: @@ -120,7 +121,6 @@
                        try:
                            chunk = line.split("+")[1].split(",")[0]
                            line_num = int(chunk)
                        except:
                            continue

                        res = recommend_from_change(
                            os.path.join(REPO_PATH, file_path),
                            line_num
                        )
                        res["file"] = file_path
                        res["line"] = line_num
                        results.append(res)

        return results

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
