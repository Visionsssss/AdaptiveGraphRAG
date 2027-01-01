# Linux installation and usage · RC3

[中文](quickstart.md) · [Security](../SECURITY.md)

## Prepare Docker

Use a trusted single-user Linux x86-64 workstation. macOS and Windows are outside this release. Follow the [Docker Engine guide](https://docs.docker.com/engine/install/) for your distribution, install the Compose v2 plugin and start the daemon. Run both commands as your desktop user.

```sh
docker info
docker compose version
```

Check that the server and Compose versions appear. Use a local Unix socket only. Docker access is privileged. Follow your machine's access policy. The launcher uses Bash, awk, coreutils and flock from util-linux. Browser launch needs a graphical session and xdg-open. Python, databases and managed Ollama run in containers. Allow space for about 7 GB of models, the extracted images and your collections.

## Choose a first launch

Extract the tar.gz to a permanent, writable folder. Open the folder containing start. Run the commands below from that folder.

**Managed Ollama (default).** Double-click **Start.desktop**. Review the file and select Allow Launching if prompted. If your file manager displays text, run `./start` in a terminal. If extraction lost execute permissions, first run the following command.

```sh
chmod +x start stop Start.desktop Stop.desktop deploy/desktop-click
```

The launcher fetches missing images and verified model snapshots, starts private Ollama without publishing port 11434, tests embeddings and generation, prepares the harbor collection and requests your browser. The first download and inference can take time. Wait for the URL before closing the terminal.

**Existing Ollama.** Choose this before double-clicking for the first time. Start your local service and make both tags available. Skip pull for installed models.

```sh
ollama pull qwen3.5:9b-q4_K_M
ollama pull qwen3-embedding:0.6b
./start --ollama http://127.0.0.1:11434
```

Only an HTTP service at 127.0.0.1 is accepted. Adjust the port as needed. Keep Ollama on loopback. A restricted bridge relays document text and questions to this service. Choose a trusted endpoint. The launcher checks tags and leaves model downloads and service lifecycle to you.

**Read-only model cache.** With all images and both models cached, run `./start --offline --models "$HOME/.ollama/models"`. Use a dedicated directory containing blobs and manifests. Inference runs in the managed container.

The default instance remembers its source and port for future double-clicks. To try a different source, stop the original and create a separate instance, for example `AGRAG_INSTANCE=second ./start --port 8766`. Stop that instance with `AGRAG_INSTANCE=second ./stop`. Collections are separate.

### Inference device in RC3

Run `./start devices` before startup without downloading models. After a question, run `./start status` to see actual device and VRAM usage per loaded model.

Managed instances default to `./start --device auto` and try NVIDIA GPU 0 first. Run `./start --device gpu` to require offload or `./start --device cpu` to force CPU. Finish active jobs and run `./stop` before switching. The choice persists for desktop launches. Existing Ollama servers control their own hardware. Forced modes validate their reported placement. [Details and measurements](acceleration.md).

## Get a sourced answer

1. Open the printed URL (default [local console](http://127.0.0.1:8765)). The UI is in Chinese. Select **harbor** and send the first suggested question, 星澜号停靠的码头位于哪个港区？ Follow the ship through 青石码头 to 芦湾港区 and inspect the two sources.
2. Select **新建知识库** (new collection). Use 1–20 lowercase letters or digits starting with a letter. Upload Markdown, text PDFs or DOCX. For scans and images, stop first and run `./start --ocr` to install pinned OCR dependencies. Each batch accepts up to 32 distinct filenames, 16 MiB each, 48 MiB total.
3. Watch parsing, extraction, embedding and indexing. Click graph nodes to inspect references. Type a question and press Enter. **模型配置** (model settings) adjusts the generation model, extraction temperature and search depth for subsequent tasks. Verify claims against the sources. Use a new collection ID for revised documents.

## Stop, restart and troubleshoot

Wait for active tasks to finish. Double-click **Stop.desktop** or run `./stop`. Closing the browser leaves the stack running. Keep the .runtime directory and Docker volumes private and intact. Start again from the same directory. Keep RC1 and RC2 in their original folders and extract RC3 separately. There is no automatic data migration. The older launcher remains available as `./start-legacy`.

| Symptom | Action |
|---|---|
| First start fails | Run `./start doctor`. Missing images or models are expected with an empty cache. Run `./start` online to download or resume. Investigate changed snapshot digests before proceeding. |
| Docker unavailable | Check the daemon, account access, local context and Compose v2. |
| No browser | Run `./start status` and open the printed URL manually. For a port conflict run `./start --port 8766`. Use `--no-browser` on headless machines. |
| External check fails | Check the endpoint and both exact tags with `ollama list`. |
| Offline OCR | Cache images, weights and all wheels matching deploy/ocr.lock in their respective locations. Place wheels in .runtime/docker-desktop/wheels and run `./start --offline --ocr`. |
| Isolation check | Run `./start audit` after startup. The console has no login. Never forward its port. |
