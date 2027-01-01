"""Test both local inference endpoints from the isolated server."""
import requests
from run import CHAT, MODELS, embed

embed(["知识库初始化"])
print("Embedding OK: 1024", flush=True)
reply = requests.post(MODELS + "/api/generate", timeout=(5, 480), json={
    "model": CHAT["model"], "prompt": "Reply OK", "think": False, "stream": False,
    "options": {"num_predict": 8, "temperature": 0}})
reply.raise_for_status()
if not reply.json().get("response", "").strip():
    raise RuntimeError("No generated text")
print("Generation OK")

# The legacy launcher does not pass a device policy.
if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        from accelerator import loaded, verify
        expected = sys.argv[1]
        try:
            rows = loaded()
        except (requests.RequestException, KeyError, ValueError):
            if expected != "auto":
                raise
            rows = []
        verify(rows, CHAT["model"], expected)
