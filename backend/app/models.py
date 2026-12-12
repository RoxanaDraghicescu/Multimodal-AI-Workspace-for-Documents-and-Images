"""Structuri simple pentru datele care circulă între părți."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PageAnalysis:
    """Rezultatul analizei unei pagini de PDF."""
    page_number: int      # începe de la 1
    text: str
    image_ratio: float    # cât din pagină acoperă imaginile (0..1)
    drawings: int         # număr de elemente vectoriale
    image_file: str       # numele fișierului PNG randat, ex. page_001.png
