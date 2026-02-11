import os
from dotenv import load_dotenv
load_dotenv()

AZDO_ORG_URL = os.getenv("AZDO_ORG_URL")
AZDO_PROJECT = os.getenv("AZDO_PROJECT")
AZDO_REPO_ID = os.getenv("AZDO_REPO_ID")
AZDO_PAT = os.getenv("AZDO_PAT")

HEADERS = {"Content-Type": "application/json"}
