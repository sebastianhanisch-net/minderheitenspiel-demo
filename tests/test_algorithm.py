"""Kern gegen Handrechnung, Invarianten und Randfälle (DEMO-PLAYBOOK §1b und §12). Der Vergleich mit einem zweiten Rechenweg steht in test_oracle_minderheitenspiel.py."""

import numpy as np
import pytest

import mnh_algorithm as A
import mnh_constants as C
import mnh_evaluation as ev


def _handtabelle():
    """3 Personen, M = 1 (zwei Lagen), 2 Strategien. Person 0: beide Strategien immer +1. Person 1: beide immer −1.
    Person 2: Strategie 0 immer +1, Strategie 1 immer −1."""
    tab = np.zeros((2, 3, 2), dtype=np.int8)
    tab[:, 0, :] = 1
    tab[:, 1, :] = -1
    tab[:, 2, 0] = 1
    tab[:, 2, 1] = -1
    return tab


def test_handbeispiel_drei_personen():
    """Von Hand: Person 0 und 1 heben sich auf, also ist A = ±1 = die Wahl von Person 2, und Person 2 steht immer auf der größeren Seite (2 gegen 1).
    Person 0 gewinnt genau dann, wenn A = −1 ist (dann stehen +1: nur sie), Person 1 genau dann, wenn A = +1."""
    lauf = A.spiele(3, 1, 2, 11, einlauf=0, messung=500, tabelle=_handtabelle(), start=0)
    a = lauf.A
    assert set(a.tolist()) == {1, -1}
    assert a[1] == -a[0]                                      # nach Runde 1 hat die gewählte Strategie −1 Punkt, die andere +1: Wechsel
    assert lauf.siege.tolist() == [int(np.sum(a < 0)), int(np.sum(a > 0)), 0]
    assert lauf.siege.sum() == 500                            # (N − |A|)/2 = 1 Gewinner je Runde
    assert A.kennzahlen(lauf, 3)["vola"] == pytest.approx(1 / 3)       # A² = 1 in jeder Runde, geteilt durch N = 3


def test_ungerade_summe_und_gewinnerzahl():
    """Invarianten: A ist ungerade und |A| ≤ N; die Gewinner einer Runde sind (N − |A|)/2 Personen, nie mehr als (N − 1)/2."""
    for N, M, S, zufall in ((11, 3, 2, False), (21, 4, 3, True), (101, 5, 2, False)):
        lauf = A.spiele(N, M, S, 3, zufall, einlauf=200, messung=700)
        assert np.all(lauf.A % 2 == 1) and np.all(np.abs(lauf.A) <= N)
        assert lauf.siege.sum() == np.sum((N - np.abs(lauf.A)) // 2)
        assert np.all((N - np.abs(lauf.A)) // 2 <= (N - 1) // 2)


def test_dieselben_zufalls_seeds_geben_dieselben_laeufe_und_andere_geben_andere():
    a = A.spiele(31, 4, 2, 5, einlauf=100, messung=300).A
    assert a.tolist() == A.spiele(31, 4, 2, 5, einlauf=100, messung=300).A.tolist()
    assert a.tolist() != A.spiele(31, 4, 2, 6, einlauf=100, messung=300).A.tolist()


def test_ein_block_oder_viele_ergeben_dasselbe():
    """Die Blockgröße ist nur eine Frage des Speichers: mit anderer Blockgröße kommt dieselbe Folge heraus."""
    alt = A.BLOCK
    try:
        A.BLOCK = 37
        klein = A.spiele(21, 3, 2, 4, einlauf=100, messung=300)
        klein3 = A.spiele(21, 3, 3, 4, einlauf=100, messung=300)
    finally:
        A.BLOCK = alt
    gross, gross3 = A.spiele(21, 3, 2, 4, einlauf=100, messung=300), A.spiele(21, 3, 3, 4, einlauf=100, messung=300)
    assert klein.A.tolist() == gross.A.tolist() and klein3.A.tolist() == gross3.A.tolist()
    assert klein.siege.tolist() == gross.siege.tolist()


def test_zufallslage_aendert_den_lauf():
    assert A.spiele(31, 4, 2, 5, False, einlauf=100, messung=300).A.tolist() != A.spiele(31, 4, 2, 5, True, einlauf=100, messung=300).A.tolist()


def test_muenzwurf_ist_ungerade_und_hat_schieflage_eins():
    a = A.muenzwurf(101, 3, 40000)
    assert np.all(a % 2 == 1)
    assert np.mean(a.astype(float) ** 2) / 101 == pytest.approx(1.0, abs=0.04)      # Standardabweichung des Mittels bei 40 000 Runden etwa 0,007


def test_einlauf_und_messlaenge():
    assert (C.EINLAUF_MIN, C.EINLAUF_FAKTOR, C.MESS_MIN, C.MESS_FAKTOR) == (30000, 30, 10000, 30)
    assert A.einlauf_runden(1) == 30000 and A.einlauf_runden(10) == 30720 and A.einlauf_runden(11) == 61440      # 30 · 1024 = 30 720 > 30 000
    assert A.mess_runden(1) == 10000 and A.mess_runden(8) == 10000 and A.mess_runden(9) == 15360 and A.mess_runden(10) == 30720


def test_randfaelle_n_gleich_1_und_ungueltige_eingaben():
    """N = 1: die eine Person steht immer allein auf ihrer Seite, also immer auf der größeren: nie ein Sieg. Gerade N, M < 1, S < 2: Fehler."""
    lauf = A.spiele(1, 1, 2, 3, einlauf=5, messung=50)
    assert lauf.siege.tolist() == [0] and np.all(np.abs(lauf.A) == 1)
    for args in ((4, 2, 2), (0, 2, 2), (5, 0, 2), (5, 2, 1)):
        with pytest.raises(ValueError):
            A.spiele(*args, 1, einlauf=1, messung=1)


def test_m_gleich_1_und_groesstes_m_laufen_durch():
    assert len(A.spiele(21, 1, 2, 1, einlauf=100, messung=100).A) == 100
    assert len(A.spiele(21, 12, 2, 1, einlauf=100, messung=100).A) == 100


def test_aeusserste_regler_stellung_laeuft_und_bleibt_gueltig():
    """Slider-Maximum (N = 201, M = 10, S = 4): kein Hänger, gültige Werte (die Laufzeit steht in der README, nicht in einem Test)."""
    e = ev.analyse(ev.Settings(C.M_MAX, C.N_MAX, C.S_MAX, False, 1))
    assert e.runden == 30720 and e.einlauf == 30720
    assert 0 < e.vola < 3 and 0 < e.quote < 0.5 and e.quote_min <= e.quote <= e.quote_max
    assert sum(e.verteilung) == pytest.approx(1.0)
