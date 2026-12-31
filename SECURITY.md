# Security and data handling

This candidate is for one trusted user on a local Linux workstation. The Web service binds to 127.0.0.1 and has no login. Other local processes can access it. Do not forward the port, expose it through a proxy or deploy on shared infrastructure.

- Use a local Docker engine with dedicated Ollama distribution and model directories. Docker access is privileged. Never mount your home directory. The five runtime services use an internal network and private volumes. Pulling images, downloading models and installing OCR wheels can use the network.
- Import only trusted documents. Size limits and local OCR cannot guarantee safe parsing. Retrieved text and model output may be inaccurate or contain misleading instructions. Verify against the original files before acting.
- The web server accepts same-origin JSON. An upload may contain up to 32 files, 16 MiB each and 48 MiB total. Temporary copies are removed when a job exits normally. Source bundles, indexes and project data persist in Docker volumes. Questions may be visible in local process arguments and backend records.
- Stop the console with Ctrl+C and run `./start stop` under the same instance name. This retains data. Check the instance identity and backups before any destructive cleanup. Never publish .runtime, expanded Compose output, uploads, service logs or keys.

## Reporting

Contact the maintainer privately using a verified channel. No dedicated reporting endpoint is configured for this local candidate. Include the version, affected component, expected behavior and a sanitized description. Do not post private documents, credentials or sensitive details in a public issue. No supported production branch or response SLA is currently offered.
