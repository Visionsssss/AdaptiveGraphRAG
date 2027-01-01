# Changelog

## Unreleased

- Select automatic, NVIDIA GPU or CPU inference for managed Ollama. Check actual model placement after warmup and in the Web console.
- Existing loopback Ollama servers retain control of their devices. [Setup and measurements](docs/acceleration.md).

## v0.1.0-rc.2 · 2027-01-01

- Launch the Linux console and inference stack in Docker with managed Ollama, a read-only model cache or an existing local service.
- Add desktop start and stop, browser dispatch after readiness checks, resumable model downloads and bilingual setup guides.
- Keep RC1 data separate. The old launcher remains available as `./start-legacy`.

## v0.1.0-rc.1 · 2026-12-31

First local release candidate for Linux x86-64 and the pinned OpenSPG/KAG stack.

- Run `./start doctor` and `./start` for a local CPU deployment with a two-document harbor tutorial.
- Build collections from Markdown, DOCX, PDF and images. Optional OCR runs locally with locked wheels.
- Explore directed paths in the Chinese web console and compare answers with retrieved source locations.
- Recompute the recorded 18-question benchmark and inspect the limitations of each comparison.
- Restrict runtime paths and Web request sizes, serialize upload reads and tighten browser response headers.

Existing CLI instances retain their own configuration. Use a fresh instance name for evaluation. Model weights, Docker images, raw uploads and credentials are excluded. See [security](SECURITY.md), [licenses](docs/licenses.md) and [release checks](docs/release.md) before distribution.
