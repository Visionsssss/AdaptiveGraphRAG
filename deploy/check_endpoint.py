"""Check a loopback-only Ollama without pulling or loading a model."""
import http.client
import json
import sys

try:
    conn = http.client.HTTPConnection("127.0.0.1", int(sys.argv[1]), timeout=8)
    conn.request("GET", "/api/tags")
    response = conn.getresponse()
    if response.status != 200:
        sys.exit("Ollama did not return model tags")
    names = {m["name"] for m in json.loads(response.read(4 * 1024 * 1024))["models"]}
    missing = {"qwen3.5:9b-q4_K_M", "qwen3-embedding:0.6b"} - names
    if missing:
        sys.exit("Missing on the selected Ollama: " + ", ".join(sorted(missing)))
    print("Ollama OK")
except (OSError, ValueError, TypeError, KeyError, http.client.HTTPException):
    sys.exit("Could not read Ollama /api/tags on this loopback port")
