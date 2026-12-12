"""Baza de date: SQLite prin modulul standard `sqlite3`.

Am ales SQLite pentru început (zero instalare). Toate interogările sunt în acest fișier,
deci mutarea pe PostgreSQL mai târziu înseamnă să schimb doar fișierul acesta.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS files (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    filename     TEXT    NOT NULL,   -- numele original, doar pentru afișare
    storage_key  TEXT    NOT NULL UNIQUE,  -- nume generat, sigur pe disc
    size_bytes   INTEGER NOT NULL,
    page_count   INTEGER NOT NULL,
    created_at   TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS pages (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id      INTEGER NOT NULL REFERENCES files(id) ON DELETE CASCADE,
    page_number  INTEGER NOT NULL,
    text         TEXT    NOT NULL,
    text_chars   INTEGER NOT NULL,
    image_ratio  REAL    NOT NULL,
    drawings     INTEGER NOT NULL,
    route        TEXT    NOT NULL,   -- 'text' sau 'visual'
    reason       TEXT    NOT NULL,   -- de ce a fost aleasă ruta
    image_file   TEXT    NOT NULL,
    UNIQUE (file_id, page_number)
);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    # check_same_thread=False: FastAPI poate rula cererea pe alt fir decât cel care a
    # deschis conexiunea; o conexiune e folosită de o singură cerere odată, deci e sigur.
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")  # fără asta, ON DELETE CASCADE nu funcționează
    return conn


def init_db(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def insert_file(conn: sqlite3.Connection, *, filename: str, storage_key: str,
                size_bytes: int, page_count: int) -> int:
    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cursor = conn.execute(
        "INSERT INTO files (filename, storage_key, size_bytes, page_count, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (filename, storage_key, size_bytes, page_count, created_at),
    )
    return cursor.lastrowid


def insert_page(conn: sqlite3.Connection, *, file_id: int, page_number: int, text: str,
                image_ratio: float, drawings: int, route: str, reason: str,
                image_file: str) -> None:
    conn.execute(
        "INSERT INTO pages (file_id, page_number, text, text_chars, image_ratio, drawings, "
        "route, reason, image_file) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (file_id, page_number, text, len(text), image_ratio, drawings, route, reason, image_file),
    )


def list_files(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM files ORDER BY id DESC").fetchall()


def get_file(conn: sqlite3.Connection, file_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM files WHERE id = ?", (file_id,)).fetchone()


def list_pages(conn: sqlite3.Connection, file_id: int) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM pages WHERE file_id = ? ORDER BY page_number", (file_id,)
    ).fetchall()


def get_page(conn: sqlite3.Connection, file_id: int, page_number: int) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM pages WHERE file_id = ? AND page_number = ?", (file_id, page_number)
    ).fetchone()


def delete_file(conn: sqlite3.Connection, file_id: int) -> None:
    conn.execute("DELETE FROM files WHERE id = ?", (file_id,))  # paginile se șterg în cascadă
