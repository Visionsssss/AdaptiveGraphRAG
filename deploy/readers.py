"""Bounded, in-memory readers for PDFs, images, Markdown and OOXML Word files."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

MAX_BYTES = 16 * 1024 * 1024
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
FORMATS = IMAGES | {".md", ".markdown", ".pdf", ".docx"}


def table_lines(rows):
    if rows:
        yield " | ".join(rows[0])
        for row in rows[1:]:
            yield "；".join(f"{rows[0][i]}：{v}" if i < len(rows[0]) else v
                           for i, v in enumerate(row))


def blocks(name, raw):
    ext = Path(name).suffix.lower()
    if not 0 < len(raw) <= MAX_BYTES:
        raise ValueError(f"{name}: empty or larger than 16 MiB")
    if ext in (".md", ".markdown"):
        from markdown_it import MarkdownIt
        tokens = MarkdownIt("commonmark").enable("table").parse(raw.decode("utf-8-sig"))
        lines, rows = [], None
        for t in tokens:
            if t.type == "table_open":
                rows = []
            elif t.type == "tr_open":
                rows.append([])
            elif t.type == "table_close":
                lines.extend(table_lines(rows))
                rows = None
            elif t.type == "inline":
                dest = rows[-1] if rows is not None else lines
                dest.append("".join(c.content if c.type in ("text", "code_inline", "image")
                                    else " " for c in t.children).strip())
            elif t.type in ("fence", "code_block"):
                lines.append(t.content)
        yield "正文", "\n".join(lines)
    elif ext == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(BytesIO(raw))
        if reader.is_encrypted:
            raise ValueError(f"{name}: encrypted PDF")
        from local_ocr import pdf_blocks
        yield from pdf_blocks(name, raw, reader)
    elif ext in IMAGES:
        from local_ocr import image_blocks
        yield from image_blocks(name, raw)
    elif ext == ".docx":
        from docx import Document
        from docx.table import Table
        with ZipFile(BytesIO(raw)) as z:
            if sum(x.file_size for x in z.infolist()) > 64 * 1024 * 1024:
                raise ValueError(f"{name}: expanded Word content exceeds 64 MiB")
        doc = Document(BytesIO(raw))
        parts = []
        for item in doc.iter_inner_content():
            if isinstance(item, Table):
                rows = [[c.text.strip() for c in row.cells] for row in item.rows]
                parts.extend(table_lines(rows))
            else:
                parts.append(item.text)
        yield "正文", "\n".join(parts)
    else:
        raise ValueError(f"{name}: expected .md, .markdown, .pdf, .docx or supported raster image")


def chunks(name, raw, limit=650):
    count = 0
    for location, text in blocks(name, raw):
        text = "\n".join(line.strip() for line in text.splitlines() if line.strip())
        while text:
            stop = len(text)
            if stop > limit:
                stop = max(text.rfind(x, limit // 2, limit) for x in "\n。！？. ") + 1 or limit
            count += 1
            yield dict(source=name, location=location, number=count, content=text[:stop].strip())
            text = text[stop:].lstrip()
    if not count:
        raise ValueError(f"{name}: no readable text")
