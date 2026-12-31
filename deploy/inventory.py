"""Return only safe identifiers, never project configs or connection details."""
import json
from pathlib import Path
import re

import requests
from knext.project.client import ProjectClient

from run import CHAT, HOST, MODELS, VECTOR

if __name__ == "__main__":
    names = [m["name"] for m in requests.get(MODELS + "/api/tags", timeout=10).json()["models"]]
    projects = ProjectClient(HOST).get_all()
    print(json.dumps(dict(
        chats=[n for n in names if "embed" not in n.lower()], default=CHAT["model"],
        embedding=VECTOR["model"], ocr=Path("/opt/agrag-ocr/rapidocr_onnxruntime").is_dir(),
        collections=[ns[4:] for ns in projects if re.fullmatch(r"Docs[a-z][a-z0-9]{0,19}", ns)]
    )))
