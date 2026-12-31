"""Run a new museum collection end to end, or verify a recorded run offline."""
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    ("绯潮螺标本", "参加", "虹湾贝类展"): "catalog.md",
    ("澄沙博物馆", "主办", "虹湾贝类展"): "notice.pdf",
    ("澄沙博物馆", "馆长", "温砚秋"): "directory.docx",
}
QUESTIONS = [
    ("绯潮螺标本参加的展览由哪家机构主办？该机构的馆长是谁？", ["澄沙博物馆", "温砚秋"], None),
    ("借展登记中的藏品编号是什么？", ["BH-702"], "catalog.md"),
    ("观众入场后请勿使用什么？", ["闪光灯"], "notice.pdf"),
    ("澄沙博物馆的馆长是谁？", ["温砚秋"], "directory.docx"),
    ("暮沙博物馆的馆长是谁？", [], None),
]


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def validate(report):
    facts = {tuple(r["triple"]): r["sources"] for r in report["index"]["relations"]}
    for triple, file in EXPECTED.items():
        require(any(x.startswith(file + " ·") for x in facts.get(triple, [])), triple)
    results = report["queries"]
    require(len(results) == len(QUESTIONS), "Missing question")
    for i, ((question, words, source), result) in enumerate(zip(QUESTIONS, results)):
        require(result["question"] == question, question)
        answer = result["answer"]
        require(all(w in answer for w in words), (question, answer))
        if source:
            require(any(x.startswith(source + " ·") for x in result["sources"]), source)
        if i == 0:
            require(set(map(tuple, result["edges"])) == set(EXPECTED), "Incomplete path")
            require(any(set(map(tuple, batch)) == set(EXPECTED) for batch in result["native"]),
                    "No native branch verified the entire path")
        if not words:
            require(not result["edges"] and "温砚秋" not in answer and
                    re.search("无法|不足|没有|未提供|未提及|不清楚|未找到", answer),
                    "Expected an abstention")
    print("OK: 3 formats, 3 source-backed edges, 5 questions", file=sys.stderr)


def run(*args):
    proc = subprocess.run(["deploy/stack", *args], cwd=ROOT, text=True,
                          stdout=subprocess.PIPE, check=True)
    return [json.loads(line) for line in proc.stdout.splitlines() if line.startswith("{")]


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--live":
        key = sys.argv[2]
        files = sorted((ROOT / "examples/museum").iterdir())
        index = run("import", key, *files)[-1]
        answers = run("ask", key, *(q for q, _, _ in QUESTIONS))
        data = dict(index=index, queries=answers)
        print(json.dumps(data, ensure_ascii=False, indent=2))
    elif len(sys.argv) == 1:
        data = json.loads(Path(__file__).with_name("museum-results.json").read_text())
    else:
        sys.exit("Usage: python3 benchmarks/museum.py [--live COLLECTION]")
    validate(data)
