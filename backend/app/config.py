"""Setările aplicației, într-un singur loc.

Pragurile de routing sunt aici ca să le pot schimba ușor când le calibrez pe benchmark.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    data_dir: Path = BASE_DIR / "data"
    max_upload_mb: int = 50
    max_pages: int = 300
    render_dpi: int = 110

    # Routing: o pagină merge ca imagine (visual) dacă oricare condiție e adevărată.
    min_text_chars: int = 50       # sub atâtea caractere, pagina e goală/scanată
    max_image_ratio: float = 0.10  # imaginile ocupă mai mult de 10% din pagină
    max_drawings: int = 100        # multe linii/forme vectoriale (diagrame)

    @property
    def db_path(self) -> Path:
        return self.data_dir / "app.db"

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def pages_dir(self) -> Path:
        return self.data_dir / "pages"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    def ensure_dirs(self) -> None:
        for directory in (self.data_dir, self.uploads_dir, self.pages_dir):
            directory.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_env(cls) -> "Settings":
        data_dir = os.getenv("DATA_DIR")
        return cls(
            data_dir=Path(data_dir) if data_dir else BASE_DIR / "data",
            max_upload_mb=int(os.getenv("MAX_UPLOAD_MB", "50")),
        )
