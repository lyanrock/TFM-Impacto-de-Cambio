import base64, json, requests
from pathlib import Path
from config import AZDO_ORG_URL, AZDO_PROJECT, AZDO_REPO_ID, AZDO_PAT, HEADERS

DATA_DIR = Path("data/raw")
DATA_DIR.mkdir(parents=True, exist_ok=True)

def _auth_header():
    token = f":{AZDO_PAT}".encode("utf-8")
    return {"Authorization": "Basic " + base64.b64encode(token).decode("utf-8")}

def fetch_commits(since="2024-01-01", top=200):
    url = (f"{AZDO_ORG_URL}/{AZDO_PROJECT}/_apis/git/repositories/"
           f"{AZDO_REPO_ID}/commits?searchCriteria.fromDate={since}"
           f"&$top={top}&api-version=7.1-preview.1")
    r = requests.get(url, headers={**HEADERS, **_auth_header()})
    r.raise_for_status()
    commits = r.json().get("value", [])
    (DATA_DIR/"commits.json").write_text(json.dumps(commits, indent=2, ensure_ascii=False))
    print(f"Guardados {len(commits)} commits en data/raw/commits.json")

if __name__ == "__main__":
    fetch_commits()
