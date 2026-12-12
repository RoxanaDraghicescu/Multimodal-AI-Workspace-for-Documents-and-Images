"""
spike_claude.py - prima încercare: trimit un PDF și/sau o imagine către Claude
și afișez răspunsul, cu pagina din care vine fiecare afirmație (citări).

Nu e încă "aplicația". E un experiment ca să văd cu ochii mei ce primește și
ce întoarce Claude. Ce învăț de aici se mută mai târziu în backend.

Exemple de rulare (din folderul proiectului, cu venv activat):

  python spike\\spike_claude.py --pdf test_data\\specificatie.pdf ^
      --question "Care sunt cerințele principale? Spune pe ce pagină apare fiecare."

  python spike\\spike_claude.py --image test_data\\captura_ui.png ^
      --question "Descrie ce vezi în această captură de ecran."

  python spike\\spike_claude.py --pdf test_data\\specificatie.pdf --image test_data\\captura_ui.png ^
      --question "Respectă captura cerințele din document? Răspunde pe scurt."

(^ la sfârșit de rând e doar continuarea comenzii în cmd; în PowerShell scrie
comanda pe un singur rând.)

NOTĂ: scriptul a fost scris după documentația Claude (pagina de citări), dar
NU a fost rulat împotriva API-ului real. Dacă apare o eroare, copiaz-o
și mi-o dai, e normal la prima rulare.
"""

import argparse
import base64
import mimetypes
import os
import sys
import time
from pathlib import Path

# Modelul se poate schimba fără să modific codul: setez CLAUDE_MODEL în .env.
# Pentru experimente ieftine merge un model mai mic; verific lista de modele
# în documentația Anthropic înainte să aleg definitiv.
DEFAULT_MODEL = "claude-sonnet-5-5"

# Instrucțiunea de "ancorare": modelul trebuie să răspundă doar din fișiere.
SYSTEM_PROMPT = (
    "Răspunde în limba română, doar pe baza fișierelor primite. "
    "Dacă informația nu apare în ele, spune exact: 'Nu am găsit în document.' "
    "Nu inventa informații."
)


def file_to_base64(path: Path) -> str:
    """API-ul primește fișierele ca text base64: citesc octeții și îi codific."""
    return base64.standard_b64encode(path.read_bytes()).decode("utf-8")


def build_content(pdf_path, image_path, question):
    """Construiesc mesajul: o listă de "blocuri" (document, imagine, text)."""
    content = []

    if pdf_path:
        content.append(
            {
                "type": "document",
                "source": {
                    "type": "base64",
                    "media_type": "application/pdf",
                    "data": file_to_base64(pdf_path),
                },
                "title": pdf_path.name,
                # citations enabled = Claude îmi dă pagina din care citează.
                "citations": {"enabled": True},
            }
        )

    if image_path:
        media_type = mimetypes.guess_type(image_path.name)[0] or "image/png"
        content.append(
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": media_type,
                    "data": file_to_base64(image_path),
                },
            }
        )

    # Întrebarea merge la final, după fișiere.
    content.append({"type": "text", "text": question})
    return content


def page_label(citation):
    """
    Transformă o citare de tip page_location într-un text ca 'pag. 3' sau
    'pag. 3-4'. Conform documentației, start_page_number începe de la 1, iar
    end_page_number este EXCLUSIV (ultima pagină citată este end - 1).
    """
    if getattr(citation, "type", None) != "page_location":
        return None
    start = citation.start_page_number
    end = max(start, citation.end_page_number - 1)
    return f"pag. {start}" if end == start else f"pag. {start}-{end}"


def format_answer(blocks):
    """
    Lipește blocurile de text într-un singur răspuns și adaugă după fiecare
    bucată citată pagina, de exemplu: 'Utilizatorul se poate autentifica [pag. 3]'.
    """
    parts = []
    for block in blocks:
        if getattr(block, "type", None) != "text":
            continue
        text = block.text
        labels = []
        for citation in getattr(block, "citations", None) or []:
            label = page_label(citation)
            if label and label not in labels:
                labels.append(label)
        if labels:
            text += " [" + "; ".join(labels) + "]"
        parts.append(text)
    return "".join(parts)


def collect_evidence(blocks):
    """Lista de dovezi: (pagina, textul exact citat din document)."""
    evidence = []
    for block in blocks:
        for citation in getattr(block, "citations", None) or []:
            label = page_label(citation)
            if label:
                text = " ".join(getattr(citation, "cited_text", "").split())
                evidence.append((label, text))
    return evidence


def main():
    # În consolele Windows diacriticele pot ieși urât; cer UTF-8 unde se poate.
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    parser = argparse.ArgumentParser(description="Trimite un PDF/imagine către Claude.")
    parser.add_argument("--pdf", type=Path, help="calea către un fișier PDF")
    parser.add_argument("--image", type=Path, help="calea către o imagine (png/jpg)")
    parser.add_argument("--question", required=True, help="întrebarea ta")
    parser.add_argument("--max-tokens", type=int, default=4096)
    args = parser.parse_args()

    if not args.pdf and not args.image:
        parser.error("dă cel puțin --pdf sau --image")
    for path in (args.pdf, args.image):
        if path and not path.exists():
            parser.error(f"nu găsesc fișierul: {path}")

    # Importurile sunt aici ca să primesc un mesaj clar dacă lipsesc pachetele.
    try:
        import anthropic
    except ImportError:
        sys.exit("Lipsește pachetul 'anthropic'. Rulează: pip install anthropic python-dotenv")
    try:
        from dotenv import load_dotenv

        load_dotenv()  # citește ANTHROPIC_API_KEY din fișierul .env
    except ImportError:
        sys.exit("Lipsește pachetul 'python-dotenv'. Rulează: pip install python-dotenv")

    if not os.getenv("ANTHROPIC_API_KEY"):
        sys.exit("Nu găsesc ANTHROPIC_API_KEY. Pune-o în fișierul .env (vezi ghidul).")

    model = os.getenv("CLAUDE_MODEL", DEFAULT_MODEL)
    client = anthropic.Anthropic()  # ia cheia singur din variabila de mediu

    content = build_content(args.pdf, args.image, args.question)

    print(f"Model: {model}")
    print("Trimit cererea...\n")
    started = time.perf_counter()
    try:
        response = client.messages.create(
            model=model,
            max_tokens=args.max_tokens,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": content}],
        )
    except anthropic.APIError as error:
        sys.exit(f"Eroare de la API: {error}")
    elapsed = time.perf_counter() - started

    print("=== RĂSPUNS ===")
    print(format_answer(response.content))

    evidence = collect_evidence(response.content)
    if evidence:
        print("\n=== DOVEZI (text citat din document) ===")
        for label, cited in evidence:
            snippet = cited.replace("\n", " ")
            print(f"- {label}: {snippet[:200]}")

    if response.stop_reason == "max_tokens":
        print("\n!!! Răspunsul a fost TĂIAT (limita de tokeni). Rulez din nou cu --max-tokens mai mare.")

    print("\n=== STATISTICI ===")
    print(f"Timp: {elapsed:.1f} s")
    print(f"Tokeni intrare: {response.usage.input_tokens}")
    print(f"Tokeni ieșire:  {response.usage.output_tokens}")
    print("(notez aceste cifre: din ele calculez mai târziu costul per sarcină)")


if __name__ == "__main__":
    main()