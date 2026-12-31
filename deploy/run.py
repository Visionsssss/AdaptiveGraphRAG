"""Import the synthetic asset register and exercise the installed KAG pipeline."""
import os
import asyncio
import json
import logging
import time
import re
import sys
from pathlib import Path

import requests
from neo4j import GraphDatabase
from knext.project.client import ProjectClient

HOST = "http://server:8887" if os.getenv("AGR_DESKTOP") == "1" else "http://127.0.0.1:8887"
MODELS = "http://models:11434"
NS = "AgragDemo"
VECTOR = dict(type="openai", base_url=MODELS + "/v1", api_key="local",
              model="qwen3-embedding:0.6b", vector_dimensions=1024)
CHAT = dict(type="ollama", base_url=MODELS, model=os.getenv("AGR_CHAT", "qwen3.5:9b-q4_K_M"),
            timeout=180, enable_check=False)


def extract(text):
    """Controlled-language fixture importer, independent of the evaluation labels."""
    for line in text.splitlines():
        first = line.split("。")[0]
        m = re.fullmatch(r"(.+?)(安装在|位于|隶属于)(.+)", first)
        if m:
            a, rel, b = m.groups()
            yield a, "安装于" if rel == "安装在" else rel, b
        m = re.fullmatch(r"(.+?)由(.+?)保障", first)
        if m:
            yield m[2], "保障", m[1]


def embed(texts):
    r = requests.post(MODELS + "/api/embed", json={"model": VECTOR["model"], "input": texts},
                      timeout=120)
    r.raise_for_status()
    vectors = r.json()["embeddings"]
    if len(vectors) != len(texts) or any(len(v) != 1024 for v in vectors):
        raise RuntimeError("Unexpected vector shape")
    return vectors


def build(db):
    from kag.solver.pipeline import native_lookup
    raw = sys.stdin.buffer.read()
    if raw != Path("/examples/operations.md").read_bytes():
        raise RuntimeError("MinIO round trip changed the source")
    text = raw.decode("utf-8")
    chunks = [s for s in text.splitlines() if s and not s.startswith("#")]
    edges = list(extract(text))
    entities = sorted({name for a, _, b in edges for name in (a, b)})
    if len(edges) != 8 or len(chunks) != 9:
        raise RuntimeError("Unexpected asset fixture")
    vectors = embed(chunks + entities)
    print("Input:", len(chunks), "chunks,", len(edges), "edges,", len(entities), "entities", flush=True)
    with db.begin_transaction() as tx:
        for i, content in enumerate(chunks):
            tx.run("""MERGE (n:`AgragDemo.Chunk` {id:$id})
                SET n.name=$title,n.content=$content,n._content_vector=$vec,n._name_vector=$vec""",
                   id=f"asset-{i}", title=f"资产台账 {i}", content=content, vec=vectors[i]).consume()
        for i, name in enumerate(entities):
            tx.run("""MERGE (n:`AgragDemo.Others` {id:$name})
                SET n.name=$name,n._name_vector=$vec""",
                   name=name, vec=vectors[len(chunks)+i]).consume()
        for a, rel, b in edges:
            tx.run(f"""MATCH (a:`AgragDemo.Others` {{id:$a}}),(b:`AgragDemo.Others` {{id:$b}})
                MERGE (a)-[:`{rel}`]->(b)""", a=a, b=b).consume()
        tx.commit()
    native_lookup.install(db, [NS + ".Others"])
    db.run("CALL db.awaitIndexes(120)").consume()


async def ask(pid, store, question, namespace=NS):
    from kag.solver.main_solver import (KAGConfigMgr, KAGConfigAccessor, KAG_CONFIG,
                                        KAG_PROJECT_CONF, ReporterABC, do_qa_pipeline)
    task = 1
    KAG_PROJECT_CONF.host_addr = HOST
    KAG_PROJECT_CONF.language = "zh"
    kb = dict(id=pid, index_list=["kag_hybrid_index"], graph_store=store,
              vectorize_model=VECTOR.copy(), llm=CHAT.copy())
    cfg = KAGConfigMgr()
    cfg.update_conf(kb)
    cfg.global_config.initialize()
    cfg.global_config.project_id = pid
    cfg.global_config.host_addr = HOST
    cfg.global_config.namespace = namespace
    cfg.global_config.language = "zh"
    KAGConfigAccessor.set_task_config(f"{task}_{pid}", cfg)
    config = dict(kb=[kb], llm=CHAT.copy(), vectorize_model=VECTOR.copy())
    KAG_CONFIG.update_conf(config)
    reporter = ReporterABC.from_config(dict(type="kag_open_spg_reporter", task_id=task,
                                             project_id=pid, host_addr=HOST))
    record = reporter.add_report_line
    result = {"question": question, "edges": [], "documents": 0, "native": []}

    def capture(segment, tag_name, content, status, **kwargs):
        tag = tag_name
        if tag == "edges":
            result["edges"] = [[e.from_id, e.type, e.end_id] for e in content]
        elif tag.startswith("verified_"):
            result["native"].append([[e.from_id, e.type, e.end_id] for e in content])
        elif tag == "reference_chunk":
            result["documents"] = len(content)
            result["sources"] = [x.title for x in content]
        elif tag == "routes":
            result["route"] = content
        return record(segment,tag,content,status,**kwargs)
    reporter.add_report_line = capture
    result["answer"] = await do_qa_pipeline(
        "kag_thinker_pipeline", question, config, reporter, task, [pid])
    return result


def main():
    logging.disable(logging.CRITICAL)  # SDK logs may contain connection settings
    client = ProjectClient(HOST)
    project = client.get_by_namespace(NS)
    print("Project:", "existing" if project else "new")
    if not project:
        project = client.create(NS, NS, {"vectorizer": VECTOR.copy()}, auto_schema=True)
    store = json.loads(project.config)["graph_store"]
    if store["uri"] != "neo4j://neo4j:7687" or store["database"] != NS.lower():
        raise RuntimeError("Unexpected graph destination")
    with GraphDatabase.driver(store["uri"], auth=(store["user"], store["password"])) as driver:
        with driver.session(database=store["database"]) as db:
            build(db)
    cases = json.loads(Path("/cases.json").read_text())
    if sys.argv[1] == "verify":
        selected = [cases[i - 1] for i in (7, 12, 9)]
    else:
        selected = [{"question": q} for q in sys.argv[2:]] or [cases[6]]
    for case in selected:
        start = time.monotonic()
        result = asyncio.run(ask(int(project.id), store, case["question"]))
        result["seconds"] = round(time.monotonic() - start, 2)
        print(json.dumps(result, ensure_ascii=False), flush=True)
        if "target" in case:
            validate(case, result)
    print("OK", len(selected))


def validate(case, result):
    expected = set(map(tuple, case["edges"]))
    if set(map(tuple, result["edges"])) != expected:
        raise RuntimeError("Verified directed edges differ from the fixture")
    if expected and not any(set(map(tuple, batch)) == expected for batch in result["native"]):
        raise RuntimeError("No native branch verified the whole path")
    if not result["documents"]:
        raise RuntimeError("No document evidence at generation")
    answer = result["answer"]
    if case["target"]:
        if case["target"] not in answer:
            raise RuntimeError("Missing answer target")
    elif not re.search("无法|没有|未提及|未找到|不确定|不足|未提供|未包含", answer) or any(
            name in answer for name in ("蓝湾服务站", "南浦服务站")):
        raise RuntimeError("Expected abstention without an assigned station")


if __name__ == "__main__":
    main()
