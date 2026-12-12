from app.routing import TEXT, VISUAL, decide_route

LIMITS = dict(min_text_chars=50, max_image_ratio=0.10, max_drawings=100)


def test_pagina_de_text_ramane_text():
    route, _ = decide_route(500, 0.0, 3, **LIMITS)
    assert route == TEXT


def test_pagina_aproape_goala_merge_ca_imagine():
    route, reason = decide_route(10, 0.0, 0, **LIMITS)
    assert route == VISUAL
    assert "10" in reason


def test_imagine_mare_pe_pagina_cu_text():
    route, reason = decide_route(500, 0.19, 0, **LIMITS)
    assert route == VISUAL
    assert "19%" in reason


def test_multe_elemente_vectoriale():
    route, _ = decide_route(500, 0.0, 250, **LIMITS)
    assert route == VISUAL


def test_pagina_scurta_dar_doar_text_ramane_text():
    # ca pagina 8 din PDF-ul de test: 155 caractere, fără imagini
    route, _ = decide_route(155, 0.0, 0, **LIMITS)
    assert route == TEXT
