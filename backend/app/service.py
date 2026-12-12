"""Logica de lucru cu fișierele: primire, analiză, salvare, ștergere.

Primește `analyzer` ca parametru, deci în teste îl pot înlocui cu unul fals
(fără PyMuPDF), iar în aplicație folosesc analyze_pdf.
"""
from __future__ import annotations

import shutil
import sqlite3
import uuid
from pathlib import Path
from typing import Callable

from . import database as db
from .config import Settings
from .models import PageAnalysis
from .routing import decide_route

Analyzer = Callable[[Path, Path, Settings], list[PageAnalysis]]


class InvalidFile(Exception):
    """Fișierul nu e acceptat (nu e PDF, e corupt, are prea multe pagini)."""


class FileTooLarge(Exception):
    pass


def ingest_pdf(conn: sqlite3.Connection, settings: Settings, filename: str,
               content: bytes, analyzer: Analyzer) -> int:
    """Salvează PDF-ul, îl analizează pagină cu pagină și scrie totul în baza de date."""
    if len(content) > settings.max_upload_bytes:
        raise FileTooLarge(f"peste {settings.max_upload_mb} MB")
    if not content.startswith(b"%PDF"):
        raise InvalidFile("fișierul nu este PDF")

    # Pe disc folosesc un nume generat de mine, niciodată numele primit de la utilizator
    # (un nume ca ../../ceva ar putea scrie în afara folderului).
    storage_key = uuid.uuid4().hex
    pdf_path = settings.uploads_dir / f"{storage_key}.pdf"
    pages_dir = settings.pages_dir / storage_key

    try:
        pdf_path.write_bytes(content)
        pages_dir.mkdir(parents=True)
        try:
            analyses = analyzer(pdf_path, pages_dir, settings)
        except Exception as error:
            raise InvalidFile(f"PDF invalid sau nu poate fi citit: {error}") from error

        file_id = db.insert_file(
            conn, filename=filename, storage_key=storage_key,
            size_bytes=len(content), page_count=len(analyses),
        )
        for page in analyses:
            route, reason = decide_route(
                len(page.text), page.image_ratio, page.drawings,
                min_text_chars=settings.min_text_chars,
                max_image_ratio=settings.max_image_ratio,
                max_drawings=settings.max_drawings,
            )
            db.insert_page(
                conn, file_id=file_id, page_number=page.page_number, text=page.text,
                image_ratio=page.image_ratio, drawings=page.drawings,
                route=route, reason=reason, image_file=page.image_file,
            )
        conn.commit()
        return file_id
    except Exception:
        conn.rollback()
        _remove_from_disk(settings, storage_key)  # nu las fișiere orfane
        raise


def delete_file(conn: sqlite3.Connection, settings: Settings, file_id: int) -> bool:
    row = db.get_file(conn, file_id)
    if row is None:
        return False
    db.delete_file(conn, file_id)
    conn.commit()
    _remove_from_disk(settings, row["storage_key"])
    return True


def page_image_path(settings: Settings, storage_key: str, image_file: str) -> Path:
    return settings.pages_dir / storage_key / image_file


def _remove_from_disk(settings: Settings, storage_key: str) -> None:
    (settings.uploads_dir / f"{storage_key}.pdf").unlink(missing_ok=True)
    shutil.rmtree(settings.pages_dir / storage_key, ignore_errors=True)
