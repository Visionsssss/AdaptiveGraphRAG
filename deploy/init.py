"""Create private, per-install configuration. Never read the host KAG settings."""
import os
from pathlib import Path
import secrets
import shutil

root = Path(os.environ.get("AGR_RUNTIME", ".runtime"))
if any((root / name).is_symlink() for name in ("kag.properties", "zz-bootstrap.sql", "stack.env")):
    raise SystemExit("Refusing linked configuration files")
binary = Path(shutil.which("ollama") or "/missing").resolve()
dist = Path(os.environ.get("AGRAG_DIST", binary.parent.parent))
models = Path(os.environ.get("AGRAG_MODELS", Path.home() / ".ollama/models")).resolve()
if os.getenv("AGR_DESKTOP") != "1":
    if any(p in (Path("/"), Path.home().resolve()) or any(c in str(p) for c in ("'", "\n", "\r", ":", ","))
           for p in (dist.resolve(), models)):
        raise SystemExit("Use dedicated Ollama directories without quotes or path separators")
    if not (dist / "bin/ollama").is_file() or not (dist / "lib/ollama").is_dir():
        raise SystemExit("Set AGRAG_DIST to an Ollama Linux distribution directory")
    for tag in ["qwen3.5/9b-q4_K_M", "qwen3-embedding/0.6b"]:
        if not (models / "manifests/registry.ollama.ai/library" / tag).is_file():
            raise SystemExit(f"Missing Ollama model {tag} in AGRAG_MODELS")

mysql, graph, obj = [secrets.token_hex(24) for _ in range(3)]
url = f"neo4j://neo4j:7687?user=neo4j&password={graph}&database=neo4j"
(root / "kag.properties").write_text(f"""server.repository.impl.jdbc.host=mysql
server.repository.impl.jdbc.password={mysql}
cloudext.graphstore.url={url}
cloudext.searchengine.url={url}
cloudext.objectstorage.url=minio://minio:9000?accessKey=minio&secretKey={obj}
builder.model.execute.num=1
""")
sql = root / "zz-bootstrap.sql"
sql.write_text(f"""USE openspg;
UPDATE kg_config SET config=REPLACE(config,'neo4j@openspg','{graph}') WHERE config_id='KAG_ENV';
""")
sql.chmod(0o644)  # mysql's unprivileged entrypoint reads this bind inside the container
(root / "stack.env").write_text(f"""#agrag-{secrets.token_hex(8)}
AGR_MYSQL={mysql}
AGR_GRAPH={graph}
AGR_OBJECT={obj}
""")
if os.getenv("AGR_DESKTOP") != "1":
    with (root / "stack.env").open("a") as out:
        out.write(f"AGR_BIN='{dist.resolve()}'\nAGR_CACHE='{models}'\n")
