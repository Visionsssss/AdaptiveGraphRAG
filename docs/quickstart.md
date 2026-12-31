# 第一次运行

在 Linux x86-64 仓库根目录运行 `./start`。脚本会检查依赖、按需拉取固定镜像、生成实例配置、启动五个容器、验证本地推理、导入示例并打开本机 Web 服务。无需先安装 Python 第三方包、Node.js 或启动宿主机 Ollama 服务。

## 先检查这三项

1. 准备 Python 3.10+、Bash、GNU coreutils、本机 Docker Engine 和 Compose v2。当前用户应可运行 `docker info`。启动器不使用 sudo，不安装系统组件。
2. 准备 Ollama Linux x86-64 发行目录。默认根据 PATH 中的 ollama 解析。若无法识别，设置 `export AGRAG_DIST=/opt/ollama`，目录中应有 bin/ollama 与 lib/ollama。请使用专用目录，整个发行目录和模型目录都会只读挂载给模型容器。
3. 预留内存和磁盘。容器内存上限合计 16.5 GiB，模型使用 CPU。独立下载模型前检查仓库磁盘至少剩余 9 GiB，Docker 镜像、数据卷和文档另计。镜像和模型由使用者按各自许可获取。

```bash
./start doctor             # 只检查。未准备模型时会列出缺失项
./start --download-models  # 首次运行，允许下载缺少的模型
```

如果已有 qwen3.5:9b-q4_K_M 和 qwen3-embedding:0.6b，直接运行 `./start`。默认读取 ~/.ollama/models，首次初始化前可设置 AGRAG_MODELS。缓存检查覆盖清单、文件存在性和大小。启动后还会实际生成文本并验证向量维度。不会向宿主机 Ollama 发送请求。

缺少任一模型且指定 --download-models 时，启动器通过单独的临时 Docker 容器获取两套模型，使用实例自己的 models 目录，保留已有宿主机缓存。这个临时容器需要外网，不发布端口。常驻的五个容器仅使用内部网络。首次镜像下载需要 Docker 能访问对应镜像仓库。完全离线请使用 `./start --offline`，缺少依赖会停止并提示。

## 第一次提问

等终端显示 [http://127.0.0.1:8765](http://127.0.0.1:8765) 后打开网页。服务仅限本机可信单用户使用，没有登录鉴权。选择 harbor，在「试试跨文档问答」下点击首个问题，再点击发送。

> 星澜号停靠的码头位于哪个港区？

[靠泊登记](../examples/welcome/arrival.md)写着星澜号停靠青石码头，[港区名录](../examples/welcome/harbor.md)写着青石码头位于芦湾港区。应答出 **芦湾港区**。核对两份来源，并尝试点击图中的青石码头。生成结果可能随模型版本变化。然后按[工作台指南](web.md)上传自己的文档。

## 日常使用

| 需求 | 操作 |
|---|---|
| 正常启动或重试 | `./start`，复用配置和数据。示例导入按文件摘要去重 |
| 预检已有实例 | `./start doctor --no-web`，跳过 Web 端口检查并查看容器状态 |
| 使用其他端口 | `./start --port 8766` |
| 启用图片和扫描 PDF | `./start --ocr`，首次需要 PyPI 或预置[锁定的离线包](ocr.md) |
| 只启动后台服务 | `./start --no-web` |
| 跳过示例 | `./start --no-sample`，已建示例会保留 |
| 停止 | 先按 Ctrl+C 等待前台退出，再执行 `./start stop`，保留数据卷 |

默认实例名为 quickstart。要与已有环境分开，请在上述命令前执行 `export AGRAG_INSTANCE=trial01`，停止时也使用同一个名字。配置保存在 .runtime/实例名 下。已有实例沿用初始化时的模型和程序路径，换目录时建议使用新实例。使用底层命令操作默认快捷实例时必须显式指定名称，例如 `AGRAG_INSTANCE=quickstart deploy/stack audit`。

## 排查安装失败

| 症状 | 检查与处理 |
|---|---|
| 找不到 Docker 或访问被拒绝 | 先运行 docker info 和 docker compose version。检查本机 Unix 套接字权限及 Docker 上下文，避免远程主机挂载路径不一致 |
| 模型大小异常 | 检查清单对应的 blobs 是否完整。恢复原缓存或在新实例指定 --download-models |
| 镜像下载失败 | 检查 Docker 网络、镜像仓库访问和 docker system df。可从另一台可信机器导入相同摘要的镜像 |
| 启动超时 | 执行 ./start doctor --no-web，检查 restarting 或 unhealthy 服务、剩余内存和磁盘。排除原因后重新启动 |
| 模型初始化失败 | 确认发行包和权重可读、CPU 与二进制兼容，检查模型内存。可按[隔离部署说明](isolated.md)单独执行 deploy/stack warmup |
| 示例命名冲突 | 已有同名不同内容的库会保留。用 --no-sample 启动，或换新实例 |
| 端口忙 | 不要终止未知进程，使用另一个 --port 值 |

启动中断可能保留已启动的容器，使用同一实例名重试或停止。请勿分享 stack.env、原始服务日志或展开的 Compose 配置。提交问题时提供失败阶段、版本及脱敏后的诊断信息。
