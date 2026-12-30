"""Degrade the clean PDFs so they look like noisy scans (for OCR testing)."""

import random
from pathlib import Path

import numpy as np
import pymupdf as fitz  # PyMuPDF
from PIL import Image, ImageFilter

SRC = Path("data/synthetic/pdf")
DST = Path("data/synthetic/scanned")
random.seed(7)
rng = np.random.default_rng(7)


def degrade(img: Image.Image) -> Image.Image:
    img = img.convert("L")
    img = img.rotate(random.uniform(-2.0, 2.0), expand=True, fillcolor=255)
    img = img.filter(ImageFilter.GaussianBlur(radius=random.uniform(0.4, 1.0)))
    arr = np.asarray(img, dtype=np.float32)
    arr += rng.normal(0, random.uniform(8, 18), arr.shape)  # sensor noise
    arr = (arr - 128) * random.uniform(0.75, 0.95) + 128 + random.uniform(-10, 10)  # contrast
    return Image.fromarray(np.clip(arr, 0, 255).astype("uint8"))


def main() -> None:
    n = 0
    for pdf in sorted(SRC.rglob("*.pdf")):
        out = DST / pdf.relative_to(SRC)
        out.parent.mkdir(parents=True, exist_ok=True)
        pages = []
        with fitz.open(pdf) as doc:
            for page in doc:
                pix = page.get_pixmap(dpi=200)
                pages.append(degrade(Image.frombytes("RGB", (pix.width, pix.height), pix.samples)))
        pages[0].save(out, save_all=True, append_images=pages[1:], resolution=200)
        n += 1
    print(f"Created {n} scanned PDFs in {DST}")


if __name__ == "__main__":
    main()
