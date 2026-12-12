# Decizii și observații

## 12 decembrie 2026: primul experiment cu Claude API

Script: `spike/spike_claude.py` trimite un PDF, opțional o captură, și o întrebare către Claude (`claude-sonnet-5-5`). Răspunsul vine cu citări (pagină și text exact).
Date de test în `test_data/`: `specificatie.pdf` (BiblioNet, 8 pagini, diagrama pe pag. 6), două capturi, `raspunsuri_asteptate.md`.

### Rezultate

| Experiment | Tokeni intrare | Tokeni ieșire | Timp | Rezultat |
|---|---|---|---|---|
| Listare cerințe (R1–R8, N1–N4) | 14.937 | 1.164 | 6,8 s | corect, pagini bune |
| „Câte rezervări?” | 14.927 | 104 | 1,8 s | corect (3, pag. 4) |
| Întrebare fără răspuns (buget) | 14.919 | 12 | 1,2 s | „Nu am găsit în document.” |
| Fără răspuns (dezvoltator, limbaj) | – | – | – | „Nu am găsit în document.” la ambele |
| Componentele arhitecturii (doar în imagine) | 14.922 | 521 | 4,9 s | toate 4 + HTTPS, SQL, SMTP |
| Login vs R2, prompt simplu | 15.821 | 466 | 4,7 s | „nevăzută” (cheia: contrazisă) |
| Dashboard vs R4 | 15.960 | 727 | 6,5 s | „nevăzută” (corect) |
| Login vs R2, cu verdicte definite | 15.905 | 672 | 6,0 s | „contrazisă” (corect) |

Costul în bani: `tokeni_intrare / 1.000.000 × preț_intrare + tokeni_ieșire / 1.000.000 × preț_ieșire`, cu prețurile din consolă (de notat).

### Ce am observat

1. Citările cu pagină și text exact funcționează; nu inventează (3 din 3 întrebări fără răspuns).
2. Modelul citește diagrame: a găsit componentele care nu sunt în textul PDF-ului. Aici apare diferența VLM vs OCR+LLM, de comparat mai târziu cu Tesseract.
3. Documentul întreg costă cam 15.000 de tokeni la fiecare întrebare, deci merită comparația cu RAG. O captură adaugă cam 900.
4. Citările nu acoperă imaginile (dovezile arată doar text). Pentru răspunsuri din imagini arăt pagina însăși ca dovadă.
5. Promptul schimbă verdictul: fără definiții, login a ieșit „nevăzută”, cu definiții „contrazisă”. Promptul de comparare se evaluează ca parte din sistem.
6. Probleme rezolvate: răspuns tăiat la 1024 de tokeni (acum 4096 și avertisment la `max_tokens`), caractere `\r` în textul citat, dovezi duplicate (le elimin în aplicație).

### Decizii

- Verdicte de comparare, definite în prompt:
  - *satisfăcută*: elementul cerut se vede în captură
  - *contrazisă*: captura arată pagina relevantă și elementul lipsește sau e diferit
  - *nevăzută*: captura nu arată partea de aplicație la care se referă cerința
- Modelul spune întâi ce ecran arată captura, apoi dă verdictul.
- Pagina o iau din citările API, nu din textul scris de model.
- Citările și extracția structurată sunt apeluri separate (API-ul dă eroare 400 dacă le combin).
- Cheia API doar în `.env` (în `.gitignore`), niciodată în cod, Git sau capturi.

### De verificat

- [x] Întrebări fără răspuns
- [x] Arhitectura din imagine
- [x] Login cu verdicte definite
- [ ] Prețurile din consolă și costul per experiment
- [ ] Limită de cheltuieli în consolă

---

## Întrebări pentru coordonatoare (luni, 14 decembrie)

1. Web sau mobil?
2. Termen final: ținta mea e februarie. Care e data oficială?
3. Limba și formatul lucrării
4. E în regulă Claude ca model principal, cu un al doilea model pentru comparație?

## Pași următori

- Duminică: schelet backend FastAPI (upload, PDF în pagini, routing text vs vizual)
- Luni dimineață: 2–3 diagrame, lista de întrebări, demo de 3 minute
- După întâlnire: refac `PLAN.md` cu datele spre februarie și decizia web/mobil