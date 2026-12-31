"""Run in the pinned image without network or model calls."""
from io import BytesIO
from pathlib import Path
import unittest

from pypdf import PdfWriter
from docx import Document
from extraction import validated
from pack import pack
from readers import chunks
from documents import read_bundle
from test_ocr import NativeTextTests, RasterTests

SAMPLES = Path("/examples/museum")


class Readers(unittest.TestCase):
    def test_files(self):
        parts = read_bundle(pack(sorted(SAMPLES.iterdir())))
        self.assertEqual(len(parts), 3)
        self.assertIn("绯潮螺标本", parts[0]["content"])
        self.assertIn("馆长：温砚秋", parts[1]["content"])
        self.assertIn("澄沙博物馆主办虹湾贝类展", parts[2]["content"])
        self.assertEqual(parts[2]["location"], "第1页")

    def test_order(self):
        doc = Document()
        doc.add_paragraph("前言")
        table = doc.add_table(rows=2, cols=1)
        table.cell(0, 0).text = "编号"
        table.cell(1, 0).text = "Z098"
        doc.add_paragraph("后记")
        buf = BytesIO()
        doc.save(buf)
        text = next(chunks("book.DOCX", buf.getvalue()))["content"]
        self.assertLess(text.index("前言"), text.index("编号：Z098"))
        self.assertLess(text.index("Z098"), text.index("后记"))

    def test_markdown(self):
        text = "# 主题\n\n**小雨**与[小雪](https://example.invalid)"
        body = next(chunks("a.markdown", text.encode("utf-8-sig")))["content"]
        self.assertIn("小雨", body)
        self.assertIn("小雪", body)
        self.assertNotIn("https:", body)

    def test_markdown_table(self):
        raw = "|城市|气候|\n|---|---|\n|北城|干燥|".encode()
        self.assertIn("城市：北城；气候：干燥", next(chunks("a.md", raw))["content"])

    def test_long_line(self):
        raw = ("树" * 1310).encode()
        parts = list(chunks("long.md", raw))
        self.assertEqual([len(c["content"]) for c in parts], [650, 650, 10])

    def test_rejections(self):
        for name, raw in [("a.doc", b"x"), ("b.md", b"  "), ("c.md", b"\xff")]:
            with self.assertRaises(ValueError):
                list(chunks(name, raw))

    def test_blank_pdf(self):
        writer = PdfWriter()
        writer.add_blank_page(width=200, height=200)
        data = BytesIO()
        writer.write(data)
        with self.assertRaisesRegex(ValueError, "OCR"):
            list(chunks("scan.pdf", data.getvalue()))

    def test_duplicates(self):
        with self.assertRaises(ValueError):
            pack([SAMPLES / "catalog.md"] * 2)
        self.assertEqual(pack(sorted(SAMPLES.iterdir())), pack(sorted(SAMPLES.iterdir(), reverse=True)))

    def test_grounding(self):
        good = ["甲方", "持有", "北桥"]
        rows = [good, good, ["甲方", "持有", "幻象"], ["甲方", "创建", "北桥"],
                ["甲方", "持有`", "北桥"], None, [1, 2, 3]]
        self.assertEqual(validated(rows, "甲方持有北桥。"), [tuple(good)])


if __name__ == "__main__":
    unittest.main()
