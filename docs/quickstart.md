# Linux 安装与使用 · RC3

[English](quickstart.en.md) · [工作台操作](web.md) · [安全说明](../SECURITY.md)

## 1. 准备本机 Docker

适用于 Linux x86-64 单用户电脑。暂未适配 macOS 或 Windows。按 [Docker Engine 安装指南](https://docs.docker.com/engine/install/) 选择发行版，安装 Engine 和 Compose v2 插件，启动服务。用平时登录桌面的账号执行以下命令，确认能看到服务端和 Compose 版本。

```bash
docker info
docker compose version
```

仅使用本机 Unix 套接字。Docker 权限很高，请遵守本机权限策略。系统需要 Bash、awk、coreutils 与 util-linux 的 flock。自动打开浏览器需有图形会话和 xdg-open。无需另装 Python、数据库或 Ollama。首次联网获取固定镜像和约 7 GB 模型，另留镜像解压与知识库空间。下载和首次推理可能较慢。

## 2. 选择一种启动方式

把 tar.gz 解压到自己可写的固定目录，进入含 start 的文件夹。不要从压缩包预览窗口运行。以下命令均在此目录执行。

**自动托管（推荐）**　双击 **Start.desktop**。若桌面提示，检查文件后选择「允许启动」。若文件管理器只显示文本，直接在终端执行 `./start`。若解压工具丢失执行权限，先执行下行。

```bash
chmod +x start stop Start.desktop Stop.desktop deploy/desktop-click
```

启动器按需获取镜像与权重、校验下载、启动私有 Ollama、检查向量与生成能力、准备 harbor 示例，最后请求打开浏览器。托管模型不占用宿主机 11434 端口。等待终端显示网址后再关闭窗口。

**接入已有服务**　请在第一次双击前选择此方式。确认本机 Ollama 已启动，在该服务中准备下列两个标签。已有模型可跳过 pull。

```bash
ollama pull qwen3.5:9b-q4_K_M
ollama pull qwen3-embedding:0.6b
./start --ollama http://127.0.0.1:11434
```

只接受本机 HTTP 回环地址，端口可换。无需更改 Ollama 监听地址。程序检查模型，通过受限桥接传递文档片段和问题。请使用可信服务。启动器不替外部服务下载模型、重启或关闭服务。

**复用已有权重**　已缓存全部镜像和两个模型时，可运行 `./start --offline --models "$HOME/.ollama/models"`。目录须含 blobs 和 manifests，按只读方式挂载，仍由容器负责推理。仅用专门的模型目录。

模型来源和端口按实例保存。以后双击沿用默认实例的配置。要试另一种来源，先停止原实例，再用新名字，如 `AGRAG_INSTANCE=second ./start --port 8766`。停止它用 `AGRAG_INSTANCE=second ./stop`。不同实例的库互相独立。

### RC3 推理设备

启动前运行 `./start devices` 检查显卡，无需下载模型。提问后立即运行 `./start status` 查看已加载模型实际使用的设备及显存。

托管实例默认 `./start --device auto`，优先尝试 NVIDIA GPU 0。要求使用显卡请运行 `./start --device gpu`，仅使用 CPU 请运行 `./start --device cpu`。等任务结束，执行 `./stop` 后再切换。选项按实例保存，之后双击启动沿用。已有 Ollama 自行管理设备，强制模式只校验加载结果。[设备状态、故障排查和性能实测](acceleration.md)。

## 3. 验证回答并导入自己的文件

1. 打开终端显示的网址（默认 [本机工作台](http://127.0.0.1:8765)）。选择 harbor，点击「星澜号停靠的码头位于哪个港区？」并发送。预期经青石码头找到芦湾港区。查看回答下方的两份来源。
2. 选择「新建知识库」，输入小写字母开头的 1–20 位小写字母或数字。上传 Markdown、文字 PDF 或 DOCX。扫描 PDF 和图片先停止再用 `./start --ocr`，首次需下载锁定的 OCR 依赖。每批最多 32 个不同名文件，单个 16 MiB，合计 48 MiB。
3. 等待解析、关系抽取、向量化和索引完成。点击图谱节点检查原文位置，输入问题按 Enter。模型配置可调整生成模型、抽取温度和检索深度。设置对下一任务生效。请核对证据，更新文件时另建新库。

## 4. 停止、重启和排错

双击 **Stop.desktop** 或执行 `./stop`。关闭浏览器不会停止后台服务。等待任务完成再停止。保留解压目录下的 .runtime 和 Docker 数据卷，重启用同一入口。不要公开配置、上传内容或日志。保留 RC1 和 RC2 原目录与数据，将 RC3 解压到新目录。没有自动数据迁移。旧命令入口为 `./start-legacy`。

| 情况 | 操作 |
|---|---|
| 首次启动失败 | 执行 `./start doctor`。空缓存时提示缺镜像或模型属正常，联网执行 `./start`。下载中断可重试，快照摘要变化时停止并核对版本。 |
| 无法连接 Docker | 检查本机服务、当前账号权限、Compose v2 和 Docker 上下文。 |
| 浏览器没有打开 | 执行 `./start status`，按终端网址手动打开。端口冲突时用 `./start --port 8766`。无桌面环境可用 `--no-browser`。 |
| 已有服务检查失败 | 用 `ollama list` 核对两个完整标签、地址和端口。 |
| 离线 OCR | 除镜像和权重外，还需把符合 deploy/ocr.lock 的 wheel 放在 .runtime/docker-desktop/wheels，再执行 `./start --offline --ocr`。 |
| 检查隔离 | 启动成功后运行 `./start audit`。工作台无登录功能，勿对外转发。 |
