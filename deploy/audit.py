"""Fail closed if the running demo shares writable storage or publishes ports."""
import json
import subprocess
import sys
from pathlib import Path


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True)


def require(value, message):
    if not value:
        raise SystemExit(message)


project = sys.argv[1]
network = project + "_default"
require(json.loads(docker("network", "inspect", network))[0]["Internal"],
        "Expected an internal Docker network")
ids = docker("ps", "-q", "--filter", "label=com.docker.compose.project=" + project).split()
require(len(ids) == 5, "Expected five running demo containers")
services = set()
for info in json.loads(docker("inspect", *ids)):
    service = info["Config"]["Labels"]["com.docker.compose.service"]
    services.add(service)
    host = info["HostConfig"]
    require(not host["PortBindings"] and not host["Privileged"], service + ": exposed service")
    require(not host.get("DeviceRequests") and not host.get("Devices"), service + ": device access")
    require(set(info["NetworkSettings"]["Networks"]) == {network}, service + ": extra network")
    require(host["NanoCpus"] and host["Memory"], service + ": missing resource limits")
    for mount in info["Mounts"]:
        if mount["Type"] == "volume":
            require(mount["Name"].startswith(project + "_"), service + ": external volume")
        else:
            require(mount["Type"] == "bind" and not mount["RW"], service + ": writable bind")
            require(Path(mount["Source"]).resolve().is_relative_to(Path.cwd())
                    or (service == "models" and mount["Destination"] in ("/weights", "/opt/ollama")),
                    service + ": unexpected source")
require(services == {"server", "models", "neo4j", "minio", "mysql"}, "Unexpected services")
print("Isolation OK: 5 services, internal network, private volumes, read-only binds, no ports or GPU")
