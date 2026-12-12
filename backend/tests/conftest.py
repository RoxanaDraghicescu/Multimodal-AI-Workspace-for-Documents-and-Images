import sys
from pathlib import Path

import pytest

# Permite `from app...` când rulez pytest din folderul backend.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import database as db  # noqa: E402
from app.config import Settings  # noqa: E402
from app.models import PageAnalysis  # noqa: E402

SAMPLE_PDF = Path(__file__).parent / "data" / "specificatie.pdf"


@pytest.fixture
def settings(tmp_path):
    s = Settings(data_dir=tmp_path / "data")
    s.ensure_dirs()
    db.init_db(s.db_path)
    return s


@pytest.fixture
def conn(settings):
    connection = db.connect(settings.db_path)
    yield connection
    connection.close()


def fake_analyzer(pdf_path, out_dir, settings):
    """Analizor fals: 3 pagini, a doua e aproape o imagine. Scrie și PNG-uri goale."""
    pages = [
        PageAnalysis(1, "x" * 300, 0.0, 0, "page_001.png"),
        PageAnalysis(2, "scurt", 0.6, 0, "page_002.png"),
        PageAnalysis(3, "y" * 400, 0.0, 5, "page_003.png"),
    ]
    for page in pages:
        (out_dir / page.image_file).write_bytes(b"png")
    return pages


def failing_analyzer(pdf_path, out_dir, settings):
    (out_dir / "page_001.png").write_bytes(b"png")  # lasă ceva pe disc, să verific curățenia
    raise RuntimeError("PDF corupt")


PDF_BYTES = b"%PDF-1.4\ncontinut de test"
