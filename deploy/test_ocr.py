"""Offline OCR tests on a raster-only PDF, a separate image and a mixed PDF."""
from io import BytesIO
from pathlib import Path
import unittest
from unittest.mock import patch

from PIL import Image
from pypdf import PdfReader, PdfWriter
from local_ocr import PACKAGES
from readers import chunks

ROOT = Path("/examples/ocr")


class NativeTextTests(unittest.TestCase):
    def test_text_does_not_load_ocr(self):
        text = Path("/examples/museum/notice.pdf").read_bytes()
        with patch("local_ocr.engine", side_effect=AssertionError):
            part = next(chunks("native.pdf", text))
        self.assertEqual(part["location"], "第1页")
        self.assertIn("澄沙博物馆", part["content"])


@unittest.skipUnless((PACKAGES / "rapidocr_onnxruntime").exists(), "run ocr-setup first")
class RasterTests(unittest.TestCase):
    def test_scan(self):
        data = (ROOT / "waybill.pdf").read_bytes()
        self.assertFalse(PdfReader(BytesIO(data)).pages[0].extract_text().strip())
        part = next(chunks("scan.pdf", data))
        self.assertEqual(part["location"], "第1页 OCR")
        self.assertIn("晨光号货轮停靠青松码头", part["content"])
        self.assertIn("零下八度", part["content"])

    def test_image(self):
        part = next(chunks("office.PNG", (ROOT / "office.png").read_bytes()))
        self.assertIn("远山调度中心管理青松码头", part["content"])
        self.assertIn("六三九二", part["content"])

    def test_mixed(self):
        pdf = PdfWriter()
        pdf.append("/examples/museum/notice.pdf")
        pdf.append(str(ROOT / "waybill.pdf"))
        data = BytesIO()
        pdf.write(data)
        parts = list(chunks("mixed.pdf", data.getvalue()))
        self.assertEqual([p["location"] for p in parts], ["第1页", "第2页 OCR"])
        self.assertIn("零下八度", parts[1]["content"])

    def test_jpeg(self):
        data = BytesIO()
        with Image.open(ROOT / "office.png") as image:
            image.convert("RGB").save(data, format="JPEG", quality=83)
        self.assertIn("青松码头", next(chunks("office.jpg", data.getvalue()))["content"])

    def test_more_formats(self):
        with Image.open(ROOT / "office.png") as image:
            for ext, fmt in [("bmp", "BMP"), ("webp", "WEBP"), ("tiff", "TIFF")]:
                with self.subTest(fmt=fmt):
                    data = BytesIO()
                    image.save(data, format=fmt)
                    self.assertIn("青松码头", next(chunks("office." + ext, data.getvalue()))["content"])

    def test_unreadable(self):
        data = BytesIO()
        Image.new("RGB", (300, 200), "white").save(data, format="PNG")
        with self.assertRaisesRegex(ValueError, "OCR"):
            list(chunks("blank.png", data.getvalue()))


if __name__ == "__main__":
    unittest.main()
