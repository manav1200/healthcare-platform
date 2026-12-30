"""OCR scanned PDFs page by page with RapidOCR (pure pip, CPU-only)."""

from pathlib import Path

import numpy as np
import pymupdf as fitz  # PyMuPDF
from rapidocr_onnxruntime import RapidOCR

_engine = RapidOCR()
LINE_TOLERANCE = 16  # pixels at 200 dpi: boxes this close vertically share a line


def _page_to_text(img: np.ndarray) -> str:
    result, _ = _engine(img)
    if not result:
        return ""
    boxes = []
    for box, text, _score in result:
        ys = [p[1] for p in box]
        xs = [p[0] for p in box]
        boxes.append((sum(ys) / 4, min(xs), text))
    boxes.sort()
    lines: list[list[tuple[float, str]]] = []
    last_y = None
    for y, x, text in boxes:
        if last_y is None or abs(y - last_y) > LINE_TOLERANCE:
            lines.append([])
        lines[-1].append((x, text))
        last_y = y
    return "\n".join("  ".join(t for _, t in sorted(line)) for line in lines)


def ocr_pdf(path: Path, dpi: int = 150) -> list[str]:
    pages = []
    with fitz.open(path) as doc:
        for page in doc:
            pix = page.get_pixmap(dpi=dpi, colorspace=fitz.csRGB)
            img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
            pages.append(_page_to_text(img))
    return pages
