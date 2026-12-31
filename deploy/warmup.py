"""Test both local inference endpoints from the isolated server."""
import requests
from run import CHAT, MODELS, embed

embed(["知识库初始化"])
print("Embedding OK: 1024", flush=True)
reply = requests.post(MODELS + "/api/generate", timeout=(5, 240), json={
    "model": CHAT["model"], "prompt": "Reply OK", "think": False, "stream": False,
    "options": {"num_predict": 8, "temperature": 0}})
reply.raise_for_status()
if not reply.json().get("response", "").strip():
    raise RuntimeError("No generated text")
print("Generation OK")
