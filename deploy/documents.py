"""Build immutable document collections and query them through native KAG."""
import asyncio
import base64
from collections import defaultdict
import hashlib
import json
import logging
import os
import re
import sys
import time

from knext.project.client import ProjectClient
from neo4j import GraphDatabase

from extraction import extract
from readers import chunks
from run import HOST, VECTOR, ask, embed


def progress(stage, done=0, total=0):
    if os.getenv("AGR_WEB") == "1":
        print("PROGRESS", stage, done, total, flush=True)


def read_bundle(raw):
    parts = []
    for name, encoded in json.loads(raw).items():
        for row in chunks(name, base64.b64decode(encoded, validate=True)):
            if len(parts) >= 256:
                raise ValueError("Over 256 chunks. Use smaller collections.")
            row["id"] = f"part-{len(parts)+1}"
            row["name"] = f"{name} · {row['location']} · {row['number']}"
            parts.append(row)
    if not parts:
        raise ValueError("No readable documents")
    return parts


def embeddings(values):
    return [v for start in range(0, len(values), 12) for v in embed(values[start:start+12])]


def build(db, ns, parts, digest):
    sources = defaultdict(list)
    for pos, row in enumerate(parts):
        progress("extract", pos, len(parts))
        triples = extract(row["content"])
        for triple in triples:
            sources[triple].append(row["id"])
        print(row["name"], "accepted:", len(triples), flush=True)
    names = sorted({x for a, _, b in sources for x in (a, b)})
    progress("embed")
    vectors = embeddings([r["content"] for r in parts] + names)
    titles = embeddings([r["name"] for r in parts])
    for row, vec, title in zip(parts, vectors, titles):
        row.update(_content_vector=vec, _name_vector=title)
    entities = [dict(id=n, name=n, _name_vector=v) for n, v in zip(names, vectors[len(parts):])]
    # The uniqueness constraint serializes simultaneous initial imports of this collection.
    db.run("CREATE CONSTRAINT import_once IF NOT EXISTS FOR (n:Import) REQUIRE n.id IS UNIQUE").consume()
    progress("write")
    with db.begin_transaction() as tx:
        tx.run("CREATE (:Import {id:'snapshot', digest:$digest})", digest=digest).consume()
        for kind, rows in [("Chunk", parts), ("Others", entities)]:
            tx.run(f"UNWIND $rows AS row CREATE (n:`{ns}.{kind}`) SET n = row", rows=rows).consume()
        for (a, rel, b), ids in sources.items():
            # Only the allowlisted identifier goes into query syntax. Data is parameterized.
            if not re.fullmatch(r"[\w-]{1,40}", rel):
                raise ValueError("Invalid relationship")
            tx.run(f"""MATCH (a:`{ns}.Others` {{id:$a}}),(b:`{ns}.Others` {{id:$b}})
                       CREATE (a)-[:`{rel}` {{sourceIds:$ids}}]->(b)""",
                   a=a, b=b, ids=ids).consume()
        tx.commit()


def summary(db, ns):
    parts = dict(db.run(f"MATCH (n:`{ns}.Chunk`) RETURN n.id, n.name").values())
    relations = db.run(f"""MATCH (a:`{ns}.Others`)-[r]->(b:`{ns}.Others`)
        RETURN a.name, type(r), b.name, r.sourceIds ORDER BY a.name""").values()
    return {"documents": list(parts.values()), "collection": ns, "chunks": len(parts),
            "entities": db.run(f"MATCH (n:`{ns}.Others`) RETURN count(n)").single()[0],
            "relations": [{"triple": [a, r, b], "sources": [parts[i] for i in ids]}
                          for a, r, b, ids in relations]}


def main():
    logging.disable(logging.CRITICAL)
    mode, key, *args = sys.argv[1:]
    if not re.fullmatch("[a-z][a-z0-9]{0,19}", key):
        sys.exit("Use a lowercase collection ID starting with a letter, max 20 characters")
    ns = "Docs" + key
    if mode == "import":
        raw = sys.stdin.buffer.read()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != args[0]:
            sys.exit("MinIO transfer checksum mismatch")
        progress("parse")
        parts = read_bundle(raw)
        progress("project")
    client = ProjectClient(HOST)
    project = client.get_by_namespace(ns)
    if not project:
        if mode != "import":
            sys.exit("Unknown collection")
        project = client.create(ns, ns, {"vectorizer": VECTOR.copy()}, auto_schema=True)
        print("Created", ns, flush=True)
    store = json.loads(project.config)["graph_store"]
    if store["uri"] != "neo4j://neo4j:7687" or store["database"] != ns.lower():
        sys.exit("Unexpected graph destination")
    with GraphDatabase.driver(store["uri"], auth=(store["user"], store["password"])) as driver:
        with driver.session(database=store["database"]) as db:
            prior = db.run("MATCH (n:Import {id:'snapshot'}) RETURN n.digest").single()
            if mode == "import":
                if prior and prior[0] != digest:
                    sys.exit("Collection already exists with different inputs. Choose a new ID.")
                if not prior:
                    build(db, ns, parts, digest)
                progress("index")
                from kag.solver.pipeline import native_lookup
                native_lookup.install(db, [ns + ".Others"])
                db.run("CALL db.awaitIndexes(120)").consume()
            elif not prior:
                sys.exit("Incomplete import")
            if mode != "ask":
                print(json.dumps(summary(db, ns), ensure_ascii=False))
                return
    for query in args:
        start = time.monotonic()
        result = asyncio.run(ask(int(project.id), store, query, ns))
        result["seconds"] = round(time.monotonic() - start, 2)
        print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
