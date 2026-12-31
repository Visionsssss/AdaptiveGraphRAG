"""Check the RC2 Docker boundary using inspect data streamed by the launcher."""
import json
import sys


def require(ok, msg):
    if not ok:
        raise SystemExit(msg)


def check(items, project, mode, port, web):
    expected = {"server", "models", "mysql", "minio", "neo4j"}
    if mode == "external":
        expected.add("connector")
    if web:
        expected.add("console")
    seen = set()
    for info in items:
        labels = info["Config"]["Labels"]
        name = labels["com.docker.compose.service"]
        require(labels["com.docker.compose.project"] == project, "Wrong project")
        require(name not in seen and name in expected, "Unexpected service")
        seen.add(name)
        host = info["HostConfig"]
        require(info["State"]["Running"] and host["Memory"] and host["NanoCpus"], name + ": resources")
        require(not host["Privileged"] and not host["Devices"] and not host["DeviceRequests"], name + ": privilege")
        nets = {project + "_default"}
        if name == "console":
            nets.add(project + "_ui")
        if name == "connector":
            nets = {"host"}
            require(host["ReadonlyRootfs"] and "ALL" in host["CapDrop"], "Connector restrictions")
        require(set(info["NetworkSettings"]["Networks"]) == nets, name + ": networks")
        allowed = {"8765/tcp": [{"HostIp":"127.0.0.1", "HostPort":str(port)}]} if name == "console" else {}
        bound = {k:v for k,v in (info["NetworkSettings"]["Ports"] or {}).items() if v}
        require(bound == allowed, name + ": published ports")
        for mount in info["Mounts"]:
            if mount["Type"] == "volume":
                require(mount["Name"].startswith(project + "_"), name + ": shared storage")
            else:
                require(mount["Type"] == "bind" and not mount["RW"] and
                        not mount["Source"].endswith(".sock"), name + ": unsafe mount")
    require(seen == expected, "Unexpected running services")
    print(f"Isolation OK · {len(seen)} services · {mode} · private volumes · Web loopback only" if web
          else f"Isolation OK · {len(seen)} services · {mode} · private volumes · no port published")


if __name__ == "__main__":
    check(json.load(sys.stdin), *sys.argv[1:4], sys.argv[4] == "1")
