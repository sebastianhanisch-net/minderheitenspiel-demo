"""Abbildungen: alle Achsen gesperrt, Spuren vorhanden, kleine Figuren (Übertragung), y-Achse umfasst jeden gezeigten Punkt (auch „Ihr Lauf“)."""

import math

import mnh_constants as C
import mnh_evaluation as ev
import mnh_visualization as V


def _gesperrt(fig):
    assert fig.layout.xaxis.fixedrange and fig.layout.yaxis.fixedrange


def _r(m, n=101, median=None):
    med = median if median is not None else 1.0 / m
    return {"m": m, "n": n, "alpha": (1 << m) / n, "median": med, "p10": 0.5 * med, "p90": 2.0 * med, "besser": 0, "seeds": 100}


def _y_bereich(fig):
    lo, hi = fig.layout.yaxis.range
    return 10 ** lo, 10 ** hi


def test_verlauf_und_verteilung():
    fig = V.build_verlauf((1, -1, 3), (1, 1, -1), 101)
    _gesperrt(fig)
    assert [t.name for t in fig.data] == ["Münzwurf", "Spiel mit Strategien"] and tuple(fig.layout.yaxis.range) == (-101, 101)
    fig = V.build_verteilung([0.0] * 10 + [1.0] + [0.0] * 10, ev.muenz_verteilung(20 + 1), 21)
    _gesperrt(fig)
    assert len(fig.data) == 2 and len(fig.data[0].x) == 22
    assert fig.layout.xaxis.title.text == "Personen auf Seite A"          # kurz genug für zwei Spalten bei 1024 px


def test_achsentitel_sind_kurz():
    rn = {n: [_r(m, n) for m in range(2, 6)] for n in C.N_TABELLE}
    figs = [V.build_verteilung([0.0] * 22, [0.0] * 22, 21), V.build_gedaechtnis([_r(m) for m in range(1, 6)]), V.build_alpha(rn),
            V.build_zufall([_r(1)], [_r(1)]), V.build_strategien({2: [_r(2)], 3: [_r(2)], 4: [_r(2)]})]
    for fig in figs:
        assert len(fig.layout.xaxis.title.text) <= 45, fig.layout.xaxis.title.text


def test_gedaechtnis_mit_und_ohne_lauf_marker():
    rs = [_r(m) for m in range(1, 6)]
    ohne = V.build_gedaechtnis(rs)
    mit = V.build_gedaechtnis(rs, 3, 0.4)
    _gesperrt(ohne)
    assert len(mit.data) == len(ohne.data) + 1 and mit.data[-1].name == "Ihr Lauf" and list(mit.data[-1].x) == [3]
    assert ohne.layout.yaxis.type == "log"


def test_y_achse_umfasst_ihren_lauf_auch_ausserhalb_des_bandes():
    """Codeverdacht der Aussagenprüfung: M = 5, Zufalls-Seed 30 hat Schieflage 0,096 und lag unter der festen Achse (0,158 bis 12,6)."""
    rs = [_r(m, median=2.0 ** (6 - m)) for m in range(1, 11)]
    for vola in (0.096, 23.7, 1.0):
        fig = V.build_gedaechtnis(rs, 5, vola)
        lo, hi = _y_bereich(fig)
        assert lo <= vola <= hi and lo <= 1 <= hi
        fig = V.build_alpha({101: rs}, 0.3, vola)
        lo, hi = _y_bereich(fig)
        assert lo <= vola <= hi and lo <= 1 <= hi
    lo, hi = _y_bereich(V.build_gedaechtnis(rs))
    assert lo <= min(r["p10"] for r in rs) and hi >= max(r["p90"] for r in rs)
    ticks = V.build_gedaechtnis(rs, 5, 0.096).layout.yaxis.tickvals
    assert all(_y_bereich(V.build_gedaechtnis(rs, 5, 0.096))[0] <= t <= _y_bereich(V.build_gedaechtnis(rs, 5, 0.096))[1] for t in ticks) and 1 in ticks


def test_echter_lauf_m5_seed30_liegt_im_bild():
    e = ev.analyse(ev.Settings(5, 101, 2, False, 30))
    rs = ev.reihe_n(ev.tabellen(), 101)
    fig = V.build_gedaechtnis(rs, 5, e.vola)
    lo, hi = _y_bereich(fig)
    assert lo <= e.vola <= hi and math.isfinite(e.vola)


def test_alpha_zufall_strategien():
    rn = {n: [_r(m, n) for m in range(2, 6)] for n in C.N_TABELLE}
    fig = V.build_alpha(rn)
    _gesperrt(fig)
    assert len(fig.data) == 3 and fig.layout.xaxis.type == "log"
    assert len(V.build_alpha(rn, 0.5, 0.3).data) == 4
    fig = V.build_zufall([_r(1), _r(2)], [_r(1), _r(2)])
    _gesperrt(fig)
    fig = V.build_strategien({2: [_r(2)], 3: [_r(2, median=18.8)], 4: [_r(2, median=23.7)]})
    _gesperrt(fig)
    assert [t.name for t in fig.data] == ["2 Strategien", "3 Strategien", "4 Strategien"]
    assert _y_bereich(fig)[1] >= 23.7


def test_figuren_bleiben_klein():
    """Übertragung: die Figur mit dem größten Datensatz (200 Runden) bleibt unter 60 KB als JSON."""
    fig = V.build_verlauf(tuple(range(200)), tuple(range(200)), 201)
    assert len(fig.to_json()) < 60_000
