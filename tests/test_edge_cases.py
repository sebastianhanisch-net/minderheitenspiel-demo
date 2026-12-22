"""Eckfälle der Reglerkombinationen: alle kleinsten, alle größten, gemischte Ecken; jede Auswertung (Kennzahlen, Verdikt, Verteilung) muss sauber durchlaufen."""

import math

import pytest

import mnh_constants as C
import mnh_evaluation as ev

ECKEN = [
    (C.M_MIN, C.N_MIN, C.S_MIN, False, 0),
    (C.M_MAX, C.N_MAX, C.S_MAX, True, C.SEED_MAX),
    (C.M_MIN, C.N_MAX, C.S_MAX, False, 1),
    (C.M_MAX, C.N_MIN, C.S_MIN, False, 1),
    (C.M_MIN, C.N_MIN, C.S_MAX, True, 5),
]


@pytest.mark.parametrize("m,n,s,zufall,seed", ECKEN)
def test_eckfall_laeuft_sauber_durch(m, n, s, zufall, seed):
    e = ev.analyse(ev.Settings(m, n, s, zufall, seed))
    assert math.isfinite(e.vola) and e.vola > 0
    assert 0 <= e.quote_min <= e.quote <= e.quote_max <= 1 and e.quote <= 0.5 and e.gewinner == pytest.approx(n * e.quote)
    assert len(e.verteilung) == n + 1 and sum(e.verteilung) == pytest.approx(1.0)
    assert len(e.zeit) == len(e.muenze) == C.ZEIT_RUNDEN
    art, text = ev.verdict_lauf(e.vola, e.quote, ev.muenz_quote(n), m, n)
    assert art in ("success", "info", "warning") and text
