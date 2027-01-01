# Changelog

## v0.1.0-rc.3 · 2027-01-01

### GPU auto-detection and deployment compatibility

- On Linux x86-64, double-click **Start.desktop** or run `./start`. Managed Ollama tries NVIDIA GPU 0 and falls back to CPU if chat offload cannot be verified at startup. The launcher also checks common Linux driver library directories when Docker's NVIDIA runtime is unavailable.
- Choose `./start --device auto`, `./start --device gpu` or `./start --device cpu`. The instance remembers your choice. GPU mode requires at least partial chat model offload. Existing local Ollama services retain device control.
- **Before startup** run `./start devices` without downloading model weights. A missing Ollama image leaves container support unverified.
- **After a question** run `./start status` or reopen the model settings to check the actual device and VRAM used by each loaded model.
- Extract RC3 into a new directory. Keep RC1 and RC2 data separate. No automatic migration. Only the RTX 3080 was tested on physical hardware. Managed mode does not configure AMD or Intel GPUs.

### GPU 自动加速与部署兼容性优化

- Linux x86-64 用户首次双击 **Start.desktop** 或运行 `./start`，托管 Ollama 优先尝试 NVIDIA 0 号卡。启动时无法确认对话模型使用显存则自动回退 CPU。Docker 缺少 NVIDIA 运行时时，启动器还会检查常见 Linux 驱动库目录。
- 可选 `./start --device auto`、`./start --device gpu`、`./start --device cpu`。按实例保存选择。GPU 模式要求对话模型至少部分使用显存。接入已有本机 Ollama 时由该服务决定设备。
- **启动前**运行 `./start devices` 检查显卡，无需下载模型。若尚未缓存 Ollama 镜像，容器能否使用显卡仍待确认。
- **提问后**立即运行 `./start status` 或重新打开「模型配置」，查看已加载模型实际使用的设备及显存。
- 将 RC3 解压到新目录，保留 RC1、RC2 目录及数据。不会自动迁移知识库。实机验证使用 RTX 3080，托管模式暂不自动配置 AMD 或 Intel 显卡。

[Setup and measurements · 配置与实测](docs/acceleration.md)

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
