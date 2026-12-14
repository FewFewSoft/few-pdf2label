from dataclasses import dataclass
from typing import cast

import cv2
import numpy as np
import pymupdf as fitz
from numpy.typing import NDArray

RGBImage = NDArray[np.uint8]


@dataclass(frozen=True)
class RenderedPage:
    source: str
    index: int
    rgb: RGBImage


def render_page(page: fitz.Page, scale: float = 2.0) -> RGBImage:
    # PyMuPDF leaves parts of its pixmap API untyped.
    pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)  # pyright: ignore[reportUnknownMemberType]
    height = cast(int, pix.height)  # pyright: ignore[reportUnknownMemberType]
    width = cast(int, pix.width)  # pyright: ignore[reportUnknownMemberType]
    channels = cast(int, pix.n)  # pyright: ignore[reportUnknownMemberType]
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(height, width, channels)
    if channels == 4:
        arr = cv2.cvtColor(arr, cv2.COLOR_RGBA2RGB)
    elif channels == 1:
        arr = cv2.cvtColor(arr, cv2.COLOR_GRAY2RGB)
    return cast(RGBImage, arr)
