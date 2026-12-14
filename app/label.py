from io import BytesIO

import cv2
import numpy as np
import pymupdf as fitz
from PIL import Image

from app.pdf import RGBImage

Crop = tuple[int, int, int, int]

DPI = 300
LABEL_W_IN = 4
LABEL_H_IN = 6


def detect_label_crop(rgb: RGBImage) -> Crop | None:
    """
    Best-effort automatic label detection. Finds large rectangular regions using
    edge/contour analysis. Returns (x, y, w, h) in image pixels or None.
    """
    h, w = rgb.shape[:2]
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    # Try multiple thresholds because PDFs vary in contrast/background.
    candidates: list[tuple[float, Crop]] = []
    for mode in (0, 1):
        if mode == 0:
            edges = cv2.Canny(gray, 35, 110)
            edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=2)
        else:
            _, bw = cv2.threshold(gray, 225, 255, cv2.THRESH_BINARY_INV)
            edges = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8), iterations=2)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for c in contours:
            x, y, cw, ch = cv2.boundingRect(c)
            area = cw * ch
            if area < w * h * 0.08 or cw < w * 0.18 or ch < h * 0.12:
                continue
            ratio = cw / max(ch, 1)
            # Shipping labels are commonly portrait 4x6 or landscape 6x4.
            ratio_score = min(abs(ratio - 2 / 3), abs(ratio - 1.5))
            area_score = area / (w * h)
            # Prefer large, label-like rectangles, with a little tolerance for margins.
            score = area_score - ratio_score * 0.12
            candidates.append((score, (x, y, cw, ch)))
    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0], reverse=True)
    x, y, cw, ch = candidates[0][1]
    # Slight inset avoids capturing a surrounding box border.
    inset = max(2, int(min(cw, ch) * 0.004))
    x += inset
    y += inset
    cw = max(1, cw - inset * 2)
    ch = max(1, ch - inset * 2)
    return (x, y, cw, ch)


def crop_to_4x6(rgb: RGBImage, rect: Crop | None = None, rotation: int = 0) -> Image.Image:
    h, w = rgb.shape[:2]
    if rect is not None:
        x, y, cw, ch = rect
        rgb = rgb[max(0, y) : min(h, y + ch), max(0, x) : min(w, x + cw)]
    if rgb.size == 0:
        raise ValueError("The selected crop is empty.")
    image = Image.fromarray(rgb).convert("RGB")
    # Keep automatic orientation for landscape selections before applying the user's rotation.
    if image.width > image.height:
        image = image.transpose(Image.Transpose.ROTATE_270)
    image = image.rotate(-rotation, expand=True)

    tw, th = LABEL_W_IN * DPI, LABEL_H_IN * DPI
    scale = min(tw / image.width, th / image.height)
    size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
    image = image.resize(size, Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (tw, th), "white")
    canvas.paste(image, ((tw - image.width) // 2, (th - image.height) // 2))
    return canvas


def encode_label_pdf(label: Image.Image) -> bytes:
    # Create a true 4x6 inch PDF page, with the rendered label image at 300 DPI.
    with fitz.open() as document:
        page = document.new_page(width=LABEL_W_IN * 72, height=LABEL_H_IN * 72)
        image_buffer = BytesIO()
        label.save(image_buffer, format="PNG")
        page.insert_image(page.rect, stream=image_buffer.getvalue())  # pyright: ignore[reportUnknownMemberType]
        return document.tobytes()  # pyright: ignore[reportUnknownMemberType]
