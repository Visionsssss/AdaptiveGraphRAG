# AdaptiveGraphRAG

**v0.1.0-rc.1 · Local release candidate**　[中文](README.zh-CN.md) · [Setup](docs/quickstart.md) · [Benchmarks](benchmarks/README.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

Build a graph from local files and trace how an answer connects two documents. AdaptiveGraphRAG selects retrieval branches in OpenSPG/KAG, checks directed paths in Neo4j 5 and shows the retrieved passages alongside the answer.

![The harbor demo links a ship to a port district through its dock, with both source documents visible](docs/assets/harbor.png)

## First launch

Use Linux x86-64, Python 3.10+, Bash, local Docker Compose v2 and a Linux Ollama distribution. With both models cached, run the commands below. To fetch missing weights, replace the second command with `./start --download-models`.

```bash
./start doctor
./start
```

Open the [local console](http://127.0.0.1:8765). In **harbor**, click the first Chinese question and send it. The answer should connect the ship to the port district through the dock and cite both documents. Press Ctrl+C, then run `./start stop`. Use only on a trusted single-user machine.

## From files to answers

```mermaid
flowchart LR
  A[Files and scans] --> B[Parsing and optional OCR]
  B --> C[Extraction and embedding]
  C --> D[(Neo4j graph and chunks)]
  E[Question] --> F[KAG retrieval planner]
  D --> F
  F --> G[Path checks and document retrieval]
  G --> H[Local answer and sources]
```

[Integration](docs/integration.md) · [Licensing](docs/licenses.md) · [Release checks](docs/release.md)

## Local web console

With your isolated stack running, use `deploy/stack web 8765` and open http://127.0.0.1:8765 to upload documents, track builds, explore the graph, configure local inference and ask questions with sources. The [Chinese UI guide](docs/web.md) includes an isolated setup and a browser test. This unauthenticated console is for a trusted single-user machine only.

## Build a collection from files

The [document importer](docs/documents.md) supports UTF-8 Markdown, text and scanned PDFs, raster images and Word .docx paragraphs and tables. It uses local model extraction and records source chunks per directed edge. With the documents instance running, use `deploy/stack import museum examples/museum/*` followed by `deploy/stack inspect museum` and `deploy/stack ask museum '澄沙博物馆的馆长是谁？'`. Set `AGRAG_INSTANCE=documents` in your shell before initialization and keep it exported. For scans and images run `deploy/stack ocr-setup` before startup. [Local CPU OCR](docs/ocr.md) runs inside the isolated stack.

## Start a fresh isolated demo

See the [deployment guide (Chinese)](docs/isolated.md). Requires Linux x86-64, Python 3.10+, Docker Compose v2, a Linux Ollama distribution and cached qwen3.5:9b-q4_K_M and qwen3-embedding:0.6b. From the repository root:

```sh
deploy/stack init
deploy/stack check
deploy/stack pull  # skip if the pinned images are cached
deploy/stack up
deploy/stack verify
deploy/stack stop
```

This CLI demo uses a deterministic parser for the supplied operations register, real embeddings, native KAG retrieval and local CPU generation. It publishes no ports. For a custom query use `deploy/stack run '流光采集器安装在哪个机柜？'` while the stack is up. Use `deploy/stack destroy` only to discard this demo's volumes.

## Try it offline

From the project root, use Python 3.10+ with the standard library to check the recorded evidence and recompute the nine summary rows.

```sh
python3 benchmarks/check.py
```

For the KAG unit suite, use Docker Compose v2 and the pinned server image. The first pull requires registry access. The test container has networking disabled and mounts the patches and tests read-only.

```sh
docker compose -f compose.test.yaml pull tests
docker compose -f compose.test.yaml run --rm --no-deps --pull never tests
```

## What the measurements show

| Policy | Runs | Mean pipeline time | Embedding requests | Verified expected edges | Core answer matches |
|---|---:|---:|---:|---:|---:|
| Earlier P0-B | 36 | 2.85 s | 120 | 58/58 | 36/36 |
| Adaptive P0-C | 36 | 1.14 s | 58 | 58/58 | 36/36 |

These are two passes over 18 synthetic Chinese questions. The document-only ablation also matched 18/18 core targets. The comparison includes generation changes and excludes startup and queueing. It does not establish an accuracy advantage or a speedup over other frameworks. [Data and scoring limitations](benchmarks/README.md).

This snapshot targets a specific KAG build. It includes neither a standalone RAG server nor the historical model environment. Review [NOTICE](NOTICE) and [LICENSE](LICENSE) for attribution and licensing.
