"""Run inside the disposable server after the end-to-end sample. One warmup, three repeats."""
import json
import time

import requests

MODEL = "qwen3.5:9b-q4_K_M"
URL = "http://models:11434/api/"
PROMPT = "根据以下资料，用两句话回答问题并解释依据。资料一：星澜号停靠青石码头。资料二：青石码头位于芦湾港区。问题：星澜号停靠的码头位于哪个港区？"


def main():
    for run in range(4):
        start = time.monotonic()
        response = requests.post(URL + "generate", json={
            "model": MODEL, "prompt": PROMPT, "stream": False, "think": False,
            "options": {"temperature": 0, "seed": 42, "num_predict": 96, "num_ctx": 4096}
        }, timeout=300)
        response.raise_for_status()
        data = response.json()
        seconds = time.monotonic() - start
        assert "芦湾港区" in data["response"] and "青石码头" in data["response"]
        print(json.dumps(dict(run=run, seconds=round(seconds, 3), tokens=data["eval_count"],
                              tokens_s=round(1e9 * data["eval_count"] / data["eval_duration"], 2),
                              answer=data["response"]), ensure_ascii=False), flush=True)
    rows = requests.get(URL + "ps", timeout=10).json()["models"]
    print([(m["name"], m["digest"][:12], m["size_vram"], m["size"]) for m in rows])


if __name__ == "__main__":
    main()
