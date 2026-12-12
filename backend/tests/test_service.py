import pytest

from app import database as db
from app import service
from conftest import PDF_BYTES, failing_analyzer, fake_analyzer


def test_ingest_salveaza_fisier_si_pagini(conn, settings):
    file_id = service.ingest_pdf(conn, settings, "raport.pdf", PDF_BYTES, fake_analyzer)

    row = db.get_file(conn, file_id)
    assert row["filename"] == "raport.pdf"
    assert row["page_count"] == 3
    assert (settings.uploads_dir / f"{row['storage_key']}.pdf").exists()

    routes = [p["route"] for p in db.list_pages(conn, file_id)]
    assert routes == ["text", "visual", "text"]


def test_numele_de_pe_disc_nu_depinde_de_numele_primit(conn, settings):
    file_id = service.ingest_pdf(conn, settings, "../../evil.pdf", PDF_BYTES, fake_analyzer)
    row = db.get_file(conn, file_id)
    assert ".." not in row["storage_key"]
    assert not (settings.data_dir.parent / "evil.pdf").exists()


def test_refuza_ce_nu_e_pdf(conn, settings):
    with pytest.raises(service.InvalidFile):
        service.ingest_pdf(conn, settings, "poza.png", b"\x89PNG....", fake_analyzer)
    assert db.list_files(conn) == []


def test_refuza_fisier_prea_mare(conn, settings):
    mic = type(settings)(data_dir=settings.data_dir, max_upload_mb=0)
    with pytest.raises(service.FileTooLarge):
        service.ingest_pdf(conn, mic, "mare.pdf", PDF_BYTES, fake_analyzer)


def test_pdf_corupt_nu_lasa_urme(conn, settings):
    with pytest.raises(service.InvalidFile):
        service.ingest_pdf(conn, settings, "rau.pdf", PDF_BYTES, failing_analyzer)
    assert db.list_files(conn) == []
    assert list(settings.uploads_dir.iterdir()) == []
    assert list(settings.pages_dir.iterdir()) == []


def test_stergerea_curata_baza_si_discul(conn, settings):
    file_id = service.ingest_pdf(conn, settings, "a.pdf", PDF_BYTES, fake_analyzer)
    key = db.get_file(conn, file_id)["storage_key"]

    assert service.delete_file(conn, settings, file_id) is True

    assert db.get_file(conn, file_id) is None
    assert db.list_pages(conn, file_id) == []  # ștergere în cascadă
    assert not (settings.uploads_dir / f"{key}.pdf").exists()
    assert not (settings.pages_dir / key).exists()


def test_stergere_fisier_inexistent(conn, settings):
    assert service.delete_file(conn, settings, 999) is False
