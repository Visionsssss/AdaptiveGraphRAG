"""Verify the exported P0-C evidence and main table without a model or database."""
import csv
import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODES = ["before", "after", "S", "F", "D", "SF", "SD", "FD", "SFD"]


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def key(row):
    return row["mode"], int(row["round"]), int(row["i"])


def verify(row, evidence, case):
    record = key(row)
    require(row["q"] == case["question"] and row["kb"] == case["domain"], record)
    if row["mode"] not in ("before", "after"):
        require(row["route"] == row["mode"], record)
    expected = set(map(tuple, case["edges"]))
    require(len(expected) == int(row["gold"]), record)
    for layer in "SFM":
        actual = set(map(tuple, evidence[layer]))
        require(len(actual & expected) == int(row[layer]), (record, layer, "hits"))
        require(len(actual - expected) == int(row[layer + "fp"]), (record, layer, "extra"))
        full = bool(expected) and expected == actual
        require(str(full) == row[layer + "full"], (record, layer, "full"))


def summary(mode, rows):
    def total(field):
        return sum(int(row[field]) for row in rows)

    def yes(field):
        return sum(row[field] == "True" for row in rows)

    seconds = [float(row["seconds"]) for row in rows]
    label = {"before": "P0-B", "after": "P0-C"}.get(mode, mode)
    values = [
        label, len(rows), *(sum(k in r["route"] for r in rows) for k in "SFD"),
        total("S"), total("F"), yes("doc"), total("M"), total("Mfp"),
        yes("Mfull"), yes("target"), total("chat"), total("embed"),
        f"{statistics.mean(seconds):.2f}", f"{statistics.median(seconds):.2f}",
    ]
    return "|" + "|".join(map(str, values)) + "|"


def main():
    cases = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    require([case["id"] for case in cases] == list(range(1, 19)), "case IDs")
    with (ROOT / "results.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    with (ROOT / "edges.jsonl").open(encoding="utf-8") as stream:
        edges = [json.loads(line) for line in stream]
    expected = {(m, n, i) for m in MODES for n in ([1, 2] if m in MODES[:2] else [1])
                for i in range(1, 19)}
    for data in (rows, edges):
        require(len(data) == len(expected) and {key(r) for r in data} == expected,
                "missing, duplicate or unexpected records")
    lookup = {key(r): r for r in edges}
    for row in rows:
        verify(row, lookup[key(row)], cases[int(row["i"]) - 1])
    report = (ROOT / "report.zh-CN.md").read_text(encoding="utf-8")
    table = report.split("## 前后对照和消融")[1].split("## 分轮及分库")[0].strip().splitlines()
    computed = [summary(m, [r for r in rows if r["mode"] == m]) for m in MODES]
    require(computed == table[2:], "summary differs from published table")
    print(*table, sep="\n")
    print(f"OK: {len(cases)} cases, {len(rows)} records, {len(computed)} modes")


if __name__ == "__main__":
    main()
