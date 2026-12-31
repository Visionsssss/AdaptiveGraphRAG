"""Package only the explicitly selected files. No host directories are mounted."""
import base64
import json
import sys
from pathlib import Path
from readers import FORMATS, MAX_BYTES


def pack(paths):
    files = {}
    total = 0
    for path in map(Path, paths):
        if path.suffix.lower() not in FORMATS or not path.is_file():
            raise ValueError(f"Expected Markdown, PDF, DOCX or a supported image: {path}")
        if path.name in files or not path.name.isprintable():
            raise ValueError("File names must be unique and printable")
        size = path.stat().st_size
        total += size
        if not 0 < size <= MAX_BYTES or total > MAX_BYTES * 3 or len(files) >= 32:
            raise ValueError("Limit: 32 nonempty files, 16 MiB each, 48 MiB total")
        files[path.name] = base64.b64encode(path.read_bytes()).decode("ascii")
    if not files:
        raise ValueError("No input files")
    return json.dumps(files, sort_keys=True, ensure_ascii=False)


if __name__ == "__main__":
    try:
        print(pack(sys.argv[1:]))
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
