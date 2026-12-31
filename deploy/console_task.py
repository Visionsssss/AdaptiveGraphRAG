"""Run the shared document pipeline in the console, without a Docker socket."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from pack import pack

here = Path(__file__).resolve().parent
action, *args = sys.argv[1:]
os.umask(0o077)
if action == "inventory":
    os.execv(sys.executable, [sys.executable, str(here / "inventory.py")])
cmd = [sys.executable, "-u", str(here / "documents.py"), action]
if action == "import":
    key, *paths = args
    data = pack(paths).encode()
    digest = hashlib.sha256(data).hexdigest()
    directory = Path(os.environ["AGR_RUNTIME"]) / "bundles"
    directory.mkdir(exist_ok=True)
    target = directory / digest
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as temp:
        temp.write(data)
    os.replace(temp.name, target)
    with target.open("rb") as stream:
        sys.exit(subprocess.call([*cmd, key, digest], stdin=stream))
elif action in ("ask", "inspect"):
    os.execv(sys.executable, [*cmd, *args])
else:
    sys.exit("Unknown task")
