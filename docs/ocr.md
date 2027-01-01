# 本地 OCR 部署与验证

> RC3 桌面版请按[首次安装](quickstart.md)操作，使用 `./start` 或 `./start --ocr`。本文的 deploy/stack 命令仅用于旧版独立实例。桌面版的设置和原始文件包保存在工作台专属卷中。

扫描页和图片使用 RapidOCR、PP-OCRv4 与 ONNX Runtime 在 CPU 上识别。PDFium 渲染没有文字层的页面。识别后的文字进入已有的分块、模型抽取、向量化、原生图检索和问答流程。无需外部 OCR API。

## 使用新实例

按[隔离环境说明](isolated.md)准备 Linux x86-64、Docker、固定镜像和本地 Ollama 模型。在项目根目录执行以下命令。每次打开终端都要先导出实例名，已有实例跳过 init。

```bash
export AGRAG_INSTANCE=ocr
deploy/stack init
# 首次使用且镜像未缓存时执行 deploy/stack pull
deploy/stack ocr-setup
deploy/stack up
deploy/stack audit
deploy/stack test
deploy/stack import port examples/ocr/waybill.pdf examples/ocr/office.png
deploy/stack inspect port
deploy/stack ask port '晨光号货轮停靠的码头由哪个调度中心管理？'
deploy/stack stop
```

首次 ocr-setup 仅下载锁定的二进制依赖及随包模型，不传文档。未缓存时需要访问 PyPI 及其文件服务。依赖清单和校验值见 [ocr.lock](../deploy/ocr.lock)。安装在无网络的一次性容器内进行，复用固定镜像的 Python 3.10、NumPy 和 Pillow。安装目录为本实例的 .runtime/ocr/packages，运行容器只读挂载。目录名随 AGRAG_INSTANCE 改变。

离线安装时，将已经核验的 wheels 目录复制到目标实例的配置目录下，运行 `deploy/stack ocr-setup --offline`。缺少包时终止，不会联网下载。升级或重装前先停止目标实例，避免替换使用中的文件。原有文字 PDF、Markdown 和 Word 可不安装 OCR。不要把 .runtime、模型或第三方二进制文件提交到仓库。

## 文件范围

- PDF 逐页处理。有可提取文字时优先保留原文，无文字时渲染页面，最长边不超过 2600 像素。纯文字和扫描页可以在同一文件内混排。若同一页已有页眉文字但正文是图片，不会自动补识别图片部分。
- PNG、JPEG、WebP、BMP、TIFF 支持直接导入。读取 EXIF 方向，透明区域按白底处理。多帧文件按帧编号。单帧上限 2400 万像素，每个文件最多 64 个图片帧或需要 OCR 的 PDF 页面。
- 空白页、识别不到文字、加密 PDF 和超出限制的文件会明确报错。其余大小与分块限制见[文档导入](documents.md)。多栏、手写、模糊小字和复杂表格可能改变顺序或漏字。请对照原件复核数字、专名和否定词。
- OCR 识别的是页面文字，未实现图片内容理解、表格结构重建或 Word 内嵌图片识别。来源保留文件、页或帧以及片段编号。导入包仍留在本实例的 MinIO 中。

## 新样本

[冷链运输单](../examples/ocr/waybill.pdf)为单页栅格 PDF，无可提取文字。[港区值班公告](../examples/ocr/office.png)为独立图片。两份均为新编的虚构测试资料，由排版稿栅格化得到，未使用旧知识库记录。前者说明货轮停靠哪个码头，后者说明谁管理该码头。测试不将正确答案传给抽取器。

使用 `python3 benchmarks/ocr.py` 离线检查[逐题结果](../benchmarks/ocr-results.json)。启动实例后可用 `python3 benchmarks/ocr.py --live port02` 导入并实时验证。使用新的库标识才能从空库抽取。脚本检查两条关系及其来源、同一原生分支的完整路径、温度、夜间电话和缺失信息拒答。关键字检查无法覆盖回答中的全部附加陈述。

上传后的五项增强另见[备用更新分支计划](post-upload.md)。
