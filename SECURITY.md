# Security and data handling

This candidate is for one trusted user on a local Linux workstation. The Web service binds to 127.0.0.1 and has no login. Other local processes can access it. Do not forward the port, expose it through a proxy or deploy on shared infrastructure.

- Docker access is privileged. Use a local Linux engine and protect the extracted directory, its .runtime credentials and Docker volumes. Mount only a dedicated model cache. Image, model and optional OCR downloads require outbound access on first use.
- The core network is internal. The console joins a second network to publish its loopback port. Managed Ollama has no published port. External mode uses a host-network connector to reach the selected loopback service via a restricted Unix socket bridge. The service receives document text and queries and controls its own logging and network access. Use only a service you trust.
- In the development checkout, managed auto and GPU modes can expose NVIDIA GPU 0 to the model container. If the Docker NVIDIA driver is unavailable, the native Linux fallback passes only the GPU 0, control and UVM nodes with read/write access and mounts three driver libraries read-only. This shares host GPU resources. Use `--device cpu` to avoid GPU access. Existing Ollama hardware remains under its respective operator's control.
- Import only trusted documents. Size limits and local OCR cannot guarantee safe parsing. Retrieved text and model output may be inaccurate or contain misleading instructions. Verify against the original files before acting.
- The web server accepts same-origin JSON. An upload may contain up to 32 files, 16 MiB each and 48 MiB total. Temporary copies are removed when a job exits normally. Source bundles, indexes and project data persist in Docker volumes. Questions may be visible in local process arguments and backend records.
- Run `./stop` under the same instance name. This retains data. Check the instance identity and backups before any destructive cleanup. Never publish .runtime, expanded Compose output, uploads, service logs or keys.

## Reporting

Contact the maintainer privately using a verified channel. No dedicated reporting endpoint is configured for this local candidate. Include the version, affected component, expected behavior and a sanitized description. Do not post private documents, credentials or sensitive details in a public issue. No supported production branch or response SLA is currently offered.
