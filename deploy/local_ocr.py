"""CPU-only OCR. Import optional wheels only for raster inputs."""
from functools import lru_cache
from io import BytesIO
from math import isfinite
from pathlib import Path
import sys

PACKAGES = Path("/opt/agrag-ocr")
MAX_PIXELS = 24_000_000
MAX_PAGES = 64


@lru_cache(maxsize=1)
def engine():
    if not (PACKAGES / "rapidocr_onnxruntime").is_dir():
        raise RuntimeError("OCR unavailable. Run deploy/stack ocr-setup then deploy/stack up")
    sys.path.insert(0, str(PACKAGES))
    import cv2
    from rapidocr_onnxruntime import RapidOCR
    cv2.setNumThreads(1)
    return RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1, text_score=0.60)


def recognize(image, label):
    from PIL import Image, ImageOps
    if image.width * image.height > MAX_PIXELS:
        raise ValueError(f"{label}: image exceeds 24 megapixels")
    img = ImageOps.exif_transpose(image)
    img.thumbnail((2600, 2600))
    if "A" in img.getbands() or "transparency" in img.info:
        rgba = img.convert("RGBA")
        img = Image.new("RGB", rgba.size, "white")
        img.paste(rgba, mask=rgba.getchannel("A"))
    result, _ = engine()(img.convert("RGB"))
    text = "\n".join(line.strip() for _, line, _ in result or [] if line.strip())
    if not text:
        raise ValueError(f"{label}: OCR found no readable text")
    return text


def image_blocks(name, raw):
    from PIL import Image
    with Image.open(BytesIO(raw), formats=["PNG", "JPEG", "WEBP", "BMP", "TIFF"]) as img:
        frames = getattr(img, "n_frames", 1)
        if frames > MAX_PAGES:
            raise ValueError(f"{name}: too many frames")
        for i in range(frames):
            img.seek(i)
            location = f"图片第{i+1}帧 OCR" if frames > 1 else "图片 OCR"
            yield location, recognize(img, f"{name} {location}")


def pdf_blocks(name, raw, reader):
    pdf = None
    scanned = 0
    try:
        for i, page in enumerate(reader.pages):
            location = f"第{i+1}页"
            text = page.extract_text() or ""
            if text.strip():
                yield location, text
                continue
            if "/Contents" not in page:
                raise ValueError(f"{name} {location}: blank page, nothing to OCR")
            scanned += 1
            if scanned > MAX_PAGES:
                raise ValueError(f"{name}: more than 64 OCR pages")
            if pdf is None:
                engine()
                import pypdfium2
                pdf = pypdfium2.PdfDocument(raw)
            raster = pdf[i]
            try:
                w, h = raster.get_size()
                if not all(isfinite(x) and x > 0 for x in (w, h)):
                    raise ValueError(f"{name}: invalid PDF dimensions")
                scale = min(220 / 72, 2600 / max(w, h))
                bitmap = raster.render(scale=scale)
                try:
                    text = recognize(bitmap.to_pil(), f"{name} {location}")
                finally:
                    bitmap.close()
            finally:
                raster.close()
            yield location + " OCR", text
    finally:
        if pdf is not None:
            pdf.close()
