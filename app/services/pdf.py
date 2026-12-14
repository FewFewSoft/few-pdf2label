import os
from pathlib import Path

import pymupdf as fitz

from app import pdf
from app.pdf import RenderedPage


class PdfService:
    def __init__(self, render_scale: float) -> None:
        self._render_scale = render_scale

    def is_candidate(self, source: str) -> bool:
        path = Path(source)
        return path.suffix.lower() == ".pdf" and os.path.isfile(source)

    def page_count(self, source: str) -> int:
        with fitz.open(source, filetype="pdf") as document:
            self._validate(document)
            return len(document)

    def render(self, source: str, index: int) -> RenderedPage:
        with fitz.open(source, filetype="pdf") as document:
            self._validate(document)
            rgb = pdf.render_page(document[index], self._render_scale)
        return RenderedPage(source, index, rgb)

    @staticmethod
    def _validate(document: fitz.Document) -> None:
        if not document.is_pdf:
            raise ValueError("The file is not a PDF.")
        if document.needs_pass:  # pyright: ignore[reportUnknownMemberType]
            raise ValueError("The PDF requires a password.")
        if len(document) == 0:
            raise ValueError("The PDF has no pages.")
