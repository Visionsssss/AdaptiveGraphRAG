# 候选版许可与分发范围

本次核对范围为 v0.1.0-rc.2 的源码、示例、实验记录及其后 main 分支的首发图文材料。以下信息用于识别来源及待确认事项，不构成法律意见或再分发授权。

## 随仓库提供

仓库采用 [Apache-2.0](../LICENSE)，保留 [NOTICE](../NOTICE)。分发时请遵循[上游许可第 4 条](https://www.apache.org/licenses/LICENSE-2.0)，随附许可、保留适用声明、标注修改并处理上游 NOTICE。商标和第三方组件各有独立权利边界。

[OpenSPG/KAG 的公开许可](https://github.com/OpenSPG/KAG/blob/master/LICENSE)为 Apache-2.0。对照固定 server 镜像中的 openspg-kag 0.8.0.20250703.2020，以下六个文件均在 integrations/openspg 下标注修改。

| 本仓库文件 | 镜像中对应文件的声明 |
|---|---|
| knowledge_unit_extractor.py、kag_model_hybrid_executor.py、kag_static_pipeline.py、self_cognition_pipeline.py | 保留 OpenSPG Authors 2023 版权及 Apache 许可头 |
| open_spg_reporter.py、kag_thinker.yaml | 原文件头无独立许可标记，已在 NOTICE 中说明来源 |

该构建的 Python 包元数据未声明 License 字段，但安装包实际包含 `openspg_kag-0.8.0.20250703.2020.dist-info/licenses/LICENSE`。从固定镜像读取该文件后与仓库 LICENSE 比较，两者仅相差开头一个空行，正文均为 Apache-2.0。包发行清单中未发现独立 NOTICE。本次以实际构建包为依据，未定位到精确的上游源码提交。

示例为虚构业务资料，工作台截图展示港区和帆船赛两个合成案例。实验记录为整理后的指标和案例。项目维护者确认有权公开自行开发的代码、示例、截图及整理后的实验数据。第三方内容仍遵循各自声明。

[巡展公告](../examples/museum/notice.pdf) 内嵌 Droid Sans Fallback 1.00c 子集。字体名称表记录 Google Corporation 2006 版权和 Apache-2.0 许可。将复合字形引用归一后，88 个不同的非空字形均与 fonts-droid-fallback 中的 DroidSansFallbackFull.ttf 匹配。字体已为 PDF 嵌入裁取，署名见 [NOTICE](../NOTICE)。冻结候选归档保留原版 NOTICE 和字体内部声明，另备补充署名文件。

## 由使用者另行取得

- RC2 托管模式使用 [Ollama 官方镜像](https://hub.docker.com/r/ollama/ollama)，实测版本 0.40.25。镜像摘要见 compose.managed.yaml，模型快照摘要见 deploy/weights.py。源码包不包含镜像或模型。

- [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) 和 [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) 的官方模型卡标注 Apache-2.0。使用的 Ollama 标签和量化产物需按实际来源复核。仓库不携带权重或 Ollama 二进制。
- Compose 引用固定摘要的 OpenSPG server、MySQL、Neo4j、MinIO 镜像。镜像内部组件与运行依赖不随源码包提供。变更分发方式、托管方式或打包镜像前，应分别核查对应版本的条款及源代码提供义务。
- [OCR 锁文件](../deploy/ocr.lock)记录版本和摘要。下表根据本次实际 wheel 的元数据归类，仅覆盖直接安装项。

| 许可标识 | 包 |
|---|---|
| Apache-2.0 | rapidocr-onnxruntime 1.4.4、opencv-python-headless 4.11.0.86、flatbuffers 24.12.23 |
| MIT | onnxruntime 1.20.1、pyclipper 1.3.0.post6、coloredlogs 15.0.1、humanfriendly 10.0 |
| BSD 系列 | shapely 2.0.7、sympy 1.13.3、mpmath 1.3.0 |
| (Apache-2.0 OR BSD-3-Clause) AND LicenseRef-PdfiumThird | pypdfium2 4.30.0 |

此表不替代 wheel 内附的第三方声明，特别是 PDFium、OpenCV、GEOS 和 OCR 模型。浏览器回归测试另需 Node.js、Playwright 和 Chromium。仓库不分发这些运行时或安装包。
