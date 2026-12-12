"""Decide cum ajunge fiecare pagină la model: ca text sau ca imagine.

Funcția e pură (fără fișiere, fără PDF), deci se testează simplu și se explică ușor în lucrare.
Returnează și motivul, ca decizia să se poată afișa și verifica.
"""
from __future__ import annotations

TEXT = "text"
VISUAL = "visual"


def decide_route(
    text_chars: int,
    image_ratio: float,
    drawings: int,
    *,
    min_text_chars: int,
    max_image_ratio: float,
    max_drawings: int,
) -> tuple[str, str]:
    if text_chars < min_text_chars:
        return VISUAL, f"puțin text extras ({text_chars} caractere)"
    if image_ratio > max_image_ratio:
        return VISUAL, f"imaginile ocupă {image_ratio:.0%} din pagină"
    if drawings > max_drawings:
        return VISUAL, f"multe elemente grafice ({drawings})"
    return TEXT, "text suficient, fără conținut vizual important"
