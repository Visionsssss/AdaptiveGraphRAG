"""Verify saved OCR evidence, or run the same queries on a local isolated stack."""
import json
from pathlib import Path
import re
import sys
from museum import run, require

ROOT = Path(__file__).resolve().parents[1]
EDGES = {("晨光号货轮", "停靠", "青松码头"): "waybill.pdf · 第1页 OCR",
         ("远山调度中心", "管理", "青松码头"): "office.png · 图片 OCR"}
QUESTIONS = [
    "晨光号货轮停靠的码头由哪个调度中心管理？",
    "冷链运输单上注明的运输温度是多少？",
    "港区公告中的夜间值班电话是什么？",
    "港区公告有没有注明白天值班电话？",
]


def validate(data):
    mapping = {tuple(item["triple"]): item["sources"] for item in data["index"]["relations"]}
    for edge, origin in EDGES.items():
        require(any(source.startswith(origin) for source in mapping.get(edge, [])), edge)
    answers = data["queries"]
    require([a["question"] for a in answers] == QUESTIONS, "Unexpected question set")
    cross, temperature, contact, unknown = answers
    require(set(map(tuple, cross["edges"])) == set(EDGES), "Wrong directed edges")
    require(any(set(map(tuple, native)) == set(EDGES) for native in cross["native"]),
            "No single branch verified both edges")
    require("远山调度中心" in cross["answer"], "Wrong management center")
    for item, prefix in [(temperature, "waybill.pdf"), (contact, "office.png")]:
        require(any(s.startswith(prefix) for s in item["sources"]), prefix)
    require(re.search("零下八|零下8|[-−]8", temperature["answer"]), "Wrong temperature")
    require(re.search("六三九二|6392", contact["answer"]), "Wrong night number")
    require(not unknown["edges"] and re.search("未|没|无法|不足|无从|不确定|不含", unknown["answer"]),
            "Expected abstention on day number")
    print("OK: 2 OCR sources, verified two-hop path, 4 queries", file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--live":
        key = sys.argv[2]
        index = run("import", key, *sorted((ROOT / "examples/ocr").iterdir()))[-1]
        report = dict(index=index, queries=run("ask", key, *QUESTIONS))
        print(json.dumps(report, indent=2, ensure_ascii=False))
    elif len(sys.argv) == 1:
        report = json.loads(Path(__file__).with_name("ocr-results.json").read_text())
    else:
        sys.exit("Usage: python3 benchmarks/ocr.py [--live COLLECTION]")
    validate(report)
