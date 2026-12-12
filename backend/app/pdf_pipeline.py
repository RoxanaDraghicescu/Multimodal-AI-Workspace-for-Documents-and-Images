"""Citește un PDF cu PyMuPDF: text, măsurători și imaginea fiecărei pagini.

Importul PyMuPDF e făcut în funcție, ca restul aplicației să poată fi încărcat și testat
și fără el.
"""
from __future__ import annotations

from pathlib import Path

from .config import Settings
from .models import PageAnalysis


def analyze_pdf(pdf_path: Path, out_dir: Path, settings: Settings) -> list[PageAnalysis]:
    import pymupdf

    results: list[PageAnalysis] = []
    with pymupdf.open(str(pdf_path)) as doc:
        if doc.needs_pass:
            raise ValueError("PDF protejat cu parolă")
        if doc.page_count == 0:
            raise ValueError("PDF fără pagini")
        if doc.page_count > settings.max_pages:
            raise ValueError(f"prea multe pagini ({doc.page_count} > {settings.max_pages})")

        for number, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()

            page_area = page.rect.width * page.rect.height
            image_area = 0.0
            for info in page.get_image_info():
                x0, y0, x1, y1 = info["bbox"]
                image_area += max(0.0, x1 - x0) * max(0.0, y1 - y0)
            image_ratio = min(1.0, image_area / page_area) if page_area else 0.0

            drawings = len(page.get_drawings())

            image_file = f"page_{number:03d}.png"
            page.get_pixmap(dpi=settings.render_dpi).save(str(out_dir / image_file))

            results.append(PageAnalysis(number, text, image_ratio, drawings, image_file))
    return results
