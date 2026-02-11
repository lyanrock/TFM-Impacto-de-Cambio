import base64, json, time, requests
from pathlib import Path
from config import AZDO_ORG_URL, AZDO_PROJECT, AZDO_REPO_ID, AZDO_PAT, HEADERS

RAW_DIR = Path("data/raw"); RAW_DIR.mkdir(parents=True, exist_ok=True)
COMMITS_FILE = RAW_DIR/"commits.json"
OUT_FILE = RAW_DIR/"commit_changes.jsonl"

def _auth_header():
    token = f":{AZDO_PAT}".encode("utf-8")
    return {"Authorization": "Basic " + base64.b64encode(token).decode("utf-8")}

def main():
    commits = json.loads(COMMITS_FILE.read_bytes().decode("utf-8", errors="ignore"))
    out = OUT_FILE.open("w", encoding="utf-8")
    for i, c in enumerate(commits, 1):
        cid = c.get("commitId")
        url = (f"{AZDO_ORG_URL}/{AZDO_PROJECT}/_apis/git/repositories/"
               f"{AZDO_REPO_ID}/commits/{cid}/changes?api-version=7.1-preview.1")
        r = requests.get(url, headers={**HEADERS, **_auth_header()})
        if r.status_code == 200:
            data = r.json()
            out.write(json.dumps({"commitId": cid, "changes": data.get("changes", [])}, ensure_ascii=False) + "\n")
            print(f"[{i}/{len(commits)}] OK {cid} ({len(data.get('changes', []))} changes)")
        else:
            print(f"[{i}/{len(commits)}] ERROR {cid}: {r.status_code} {r.text[:120]}")
        time.sleep(0.05)  # gentil con la API
    out.close()
    print(f" Guardado: {OUT_FILE}")

if __name__ == "__main__":
    main()
