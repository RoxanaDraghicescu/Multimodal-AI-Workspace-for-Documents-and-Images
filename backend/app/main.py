"""API-ul FastAPI. Rutele sunt subțiri: primesc cererea, apelează service/database, răspund."""
from __future__ import annotations

from fastapi import Depends, FastAPI, File, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse

from . import database as db
from . import service
from .config import Settings
from .pdf_pipeline import analyze_pdf
from .schemas import FileDetail, FileSummary, PageDetail, PageOut

PREVIEW_CHARS = 200


def _page_out(row) -> PageOut:
    return PageOut(
        page_number=row["page_number"], text_chars=row["text_chars"],
        image_ratio=row["image_ratio"], drawings=row["drawings"],
        route=row["route"], reason=row["reason"],
        text_preview=row["text"][:PREVIEW_CHARS],
    )


def create_app(settings: Settings | None = None, analyzer=analyze_pdf) -> FastAPI:
    """Fabrică de aplicație: în teste îi dau setări temporare și un analizor fals."""
    settings = settings or Settings.from_env()
    settings.ensure_dirs()
    db.init_db(settings.db_path)

    app = FastAPI(title="Multimodal AI Workspace", version="0.1.0")

    def get_conn():
        conn = db.connect(settings.db_path)
        try:
            yield conn
        finally:
            conn.close()

    def file_or_404(conn, file_id: int):
        row = db.get_file(conn, file_id)
        if row is None:
            raise HTTPException(404, "Fișierul nu există")
        return row

    @app.get("/health")
    def health():
        return {"status": "ok"}

    # Funcțiile sunt `def` (nu `async def`): lucrul cu PDF-ul blochează, iar FastAPI
    # rulează funcțiile `def` pe fire separate, deci o cerere lentă nu oprește restul.
    @app.post("/files", response_model=FileDetail, status_code=201)
    def upload_file(file: UploadFile = File(...), conn=Depends(get_conn)):
        content = file.file.read(settings.max_upload_bytes + 1)
        try:
            file_id = service.ingest_pdf(
                conn, settings, file.filename or "document.pdf", content, analyzer)
        except service.FileTooLarge as error:
            raise HTTPException(413, f"Fișier prea mare: {error}")
        except service.InvalidFile as error:
            raise HTTPException(422, str(error))
        return _file_detail(conn, file_id)

    @app.get("/files", response_model=list[FileSummary])
    def list_files(conn=Depends(get_conn)):
        return [dict(row) for row in db.list_files(conn)]

    @app.get("/files/{file_id}", response_model=FileDetail)
    def get_file(file_id: int, conn=Depends(get_conn)):
        file_or_404(conn, file_id)
        return _file_detail(conn, file_id)

    @app.get("/files/{file_id}/pages/{page_number}", response_model=PageDetail)
    def get_page(file_id: int, page_number: int, conn=Depends(get_conn)):
        file_or_404(conn, file_id)
        row = db.get_page(conn, file_id, page_number)
        if row is None:
            raise HTTPException(404, "Pagina nu există")
        return PageDetail(**_page_out(row).model_dump(), text=row["text"])

    @app.get("/files/{file_id}/pages/{page_number}/image")
    def get_page_image(file_id: int, page_number: int, conn=Depends(get_conn)):
        file_row = file_or_404(conn, file_id)
        page = db.get_page(conn, file_id, page_number)
        if page is None:
            raise HTTPException(404, "Pagina nu există")
        path = service.page_image_path(settings, file_row["storage_key"], page["image_file"])
        if not path.exists():
            raise HTTPException(404, "Imaginea paginii lipsește de pe disc")
        return FileResponse(path, media_type="image/png")

    @app.delete("/files/{file_id}", status_code=204)
    def delete_file(file_id: int, conn=Depends(get_conn)):
        if not service.delete_file(conn, settings, file_id):
            raise HTTPException(404, "Fișierul nu există")
        return Response(status_code=204)

    def _file_detail(conn, file_id: int) -> FileDetail:
        row = db.get_file(conn, file_id)
        pages = [_page_out(p) for p in db.list_pages(conn, file_id)]
        return FileDetail(**dict(row), pages=pages)

    return app


# Pornire: `uvicorn app.main:create_app --factory --reload`
