"""Check local links and release identifiers without network access."""
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
version = "v" + (root / "VERSION").read_text().strip()
for name in ("README.md", "README.zh-CN.md", "CHANGELOG.md", "docs/assets/status.svg"):
    if version not in (root / name).read_text():
        raise SystemExit(f"Version mismatch in {name}")
for path in (root / "docs/assets").glob("*.svg"):
    ET.parse(path)

count = 0
docs = list(root.glob("*.md"))
for folder in ("docs", "benchmarks", ".github", "examples"):
    docs.extend((root / folder).rglob("*.md"))
for path in docs:
    for href in re.findall(r"\]\(([^)\s]+)\)", path.read_text()):
        url = urlsplit(href)
        if url.scheme or url.netloc:
            continue
        target = (path.parent / unquote(url.path)).resolve() if url.path else path
        if not target.is_relative_to(root) or not target.exists():
            raise SystemExit(f"{path.name}: broken link {href}")
        if url.fragment and target.suffix == ".md":
            headings = re.findall(r"^#+ (.+)$", target.read_text(), re.M)
            slugs = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
            if unquote(url.fragment) not in slugs:
                raise SystemExit(f"{path.name}: missing heading {href}")
        count += 1
print(f"OK: {version}, {count} local links")
