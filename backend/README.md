# Backend: Multimodal AI Workspace

Schelet de backend (FastAPI). Ce face acum, **fără AI**:
- primește un PDF (upload), îl salvează sigur pe disc;
- îl împarte în pagini: text, imaginea paginii, câteva măsurători;
- hotărăște pentru fiecare pagină dacă ajunge la model ca **text** sau ca **imagine** (routing) și păstrează motivul;
- listează, arată și șterge fișierele.

Apelul către Claude vine în pasul următor, peste acest schelet.

## Pornire (Windows, PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest                      # rulează testele
uvicorn app.main:create_app --factory --reload
```

Deschide http://127.0.0.1:8000/docs: FastAPI generează o pagină unde poți încerca fiecare rută din browser (butonul „Try it out”). Încarcă `tests/data/specificatie.pdf` la `POST /files`.

Rezultat așteptat: 8 pagini, pagina 6 are `route: visual` (diagrama), celelalte `text`.

## Rute

| Rută | Ce face |
|---|---|
| `POST /files` | încarcă un PDF, îl analizează, răspunde cu paginile |
| `GET /files` | lista fișierelor |
| `GET /files/{id}` | un fișier cu toate paginile (rezumat) |
| `GET /files/{id}/pages/{n}` | pagina n cu textul întreg |
| `GET /files/{id}/pages/{n}/image` | imaginea PNG a paginii |
| `DELETE /files/{id}` | șterge fișierul, paginile și imaginile |
| `GET /health` | verificare că rulează |

## Structura

| Fișier | Rol |
|---|---|
| `app/main.py` | rutele; subțiri, doar primesc și răspund |
| `app/service.py` | logica: validare, salvare, analiză, ștergere, curățenie la eroare |
| `app/pdf_pipeline.py` | citește PDF-ul cu PyMuPDF (text, imagini, randare) |
| `app/routing.py` | regula text vs imagine; funcție pură, ușor de testat |
| `app/database.py` | tot SQL-ul (SQLite); aici se schimbă când trec pe PostgreSQL |
| `app/schemas.py` | forma răspunsurilor |
| `app/config.py` | setări și praguri de routing |
| `tests/` | teste |

## Regula de routing (punct de plecare)

O pagină merge ca **imagine** dacă are sub 50 de caractere, sau imaginile ocupă peste 10% din pagină, sau are peste 100 de elemente vectoriale. Altfel merge ca **text**. Pragurile sunt în `config.py` și sunt alese după un singur PDF, deci le calibrez mai târziu pe benchmark.

## Teste

`pytest` rulează trei grupe: routing (reguli), service (salvare, respingere, curățenie, ștergere; cu analizor fals) și API. Testul din `test_api.py` cu PDF-ul real are nevoie de PyMuPDF și verifică exact cele 8 pagini și ruta fiecăreia.
