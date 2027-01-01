"""Check actual model residency after inference, including partial offload."""


def placement(rows, name):
    row = next((m for m in rows if name in (m.get("name"), m.get("model"))), {})
    vram = row.get("size_vram")
    if type(vram) is not int or vram < 0:
        return "unknown", None
    return ("gpu" if vram else "cpu"), vram


def verify(rows, name, expected):
    actual, used = placement(rows, name)
    print(f"{name}: {actual.upper()} · VRAM {used // 2**20 if used is not None else '?'} MiB", flush=True)
    if expected != "auto" and expected != actual:
        raise RuntimeError(f"Expected {expected}, got {actual} for {name}")
    return actual


def loaded():
    import requests
    reply = requests.get("http://models:11434/api/ps", timeout=(3, 10))
    reply.raise_for_status()
    return reply.json()["models"]


if __name__ == "__main__":
    for row in loaded():
        verify([row], row["name"], "auto")
