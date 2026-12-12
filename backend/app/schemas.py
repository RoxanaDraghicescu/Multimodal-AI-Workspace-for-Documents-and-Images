"""Forma datelor pe care API-ul le trimite înapoi (validate de Pydantic)."""
from __future__ import annotations

from pydantic import BaseModel


class PageOut(BaseModel):
    page_number: int
    text_chars: int
    image_ratio: float
    drawings: int
    route: str
    reason: str
    text_preview: str


class PageDetail(PageOut):
    text: str


class FileSummary(BaseModel):
    id: int
    filename: str
    size_bytes: int
    page_count: int
    created_at: str


class FileDetail(FileSummary):
    pages: list[PageOut]
