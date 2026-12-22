"""Aussagen der README gegen die Messreihen (mnh_tables.json) und gegen frisch gerechnete Läufe.

Die Tabellen der README werden hier aus den Rohzeilen der Tabelle neu berechnet (numpy, ohne mnh_evaluation) und müssen wörtlich in der README stehen;
dazu die Kernaussagen als Ungleichungen über die Rohzeilen. Stichproben der Tabelle werden mit dem Kern nachgerechnet (bis auf die Rundung auf 9 Stellen)."""

import json
import re
from pathlib import Path

import numpy as np
import pytest

import mnh_algorithm as A
import mnh_constants as C
import mnh_evaluation as ev

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
T = json.loads((ROOT / "mnh_tables.json").read_text(encoding="utf-8"))
SEEDS = len(C.SWEEP_SEEDS)


def kom(x, st=2):
    return f"{x:.{st}f}".replace(".", ",")


def pro(x, st=1):
    return f"{100 * x:.{st}f}".replace(".", ",") + " %"


def med(rows, spalte=0):
    return float(np.median(np.array(rows, dtype=float)[:, spalte]))


def bereich(rows):
    """95-%-Bereich des Medians für 100 Seeds: 40. und 61. Wert (Rangbereich der Binomialverteilung)."""
    w = np.sort(np.array(rows, dtype=float)[:, 0])
    assert len(w) == 100
    return float(w[39]), float(w[60])


def test_tabellenstruktur_passt_zu_den_konstanten():
    e = T["einstellung"]
    assert (e["einlauf_min"], e["einlauf_faktor"], e["mess_min"], e["mess_faktor"]) == (C.EINLAUF_MIN, C.EINLAUF_FAKTOR, C.MESS_MIN, C.MESS_FAKTOR)
    assert e["seeds"] == SEEDS == 100 and e["einlauf_seeds"] == len(C.EINLAUF_SEEDS) == 100 and e["einlauf_verlaengerung"] == C.EINLAUF_VERLAENGERUNG
    assert {int(n): sorted(int(m) for m in ms) for n, ms in T["n"].items()} == {n: list(ms) for n, ms in C.M_JE_N.items()}
    assert sorted(int(m) for m in T["zufall"]["101"]) == list(C.M_JE_N[101])
    assert {int(s): sorted(int(m) for m in ms) for s, ms in T["s"].items()} == {s: list(C.M_JE_S) for s in C.S_TABELLE}
    for reihe in list(T["n"].values()) + list(T["zufall"].values()) + list(T["s"].values()):
        for zeilen in reihe.values():
            assert len(zeilen) == SEEDS and all(len(z) == 4 for z in zeilen)
    assert [(z["N"], z["M"], z["S"]) for z in T["einlauf"]] == [tuple(x) for x in C.EINLAUF_PRUEFUNG]
    assert [(z["N"], z["M"], z["S"]) for z in T["ohne"]] == [tuple(x) for x in C.EINLAUF_OHNE]
    assert set(C.EINLAUF_OHNE) <= set(C.EINLAUF_PRUEFUNG)
    for z in T["einlauf"]:
        assert len(z["regel"]) == len(z["lang"]) == 100
    for z in T["ohne"]:
        assert len(z["ohne"]) == 100
    # jede Zahl ist eine Schieflage oder Quote in Spielreichweite (die beste Person kann mehr als die Hälfte gewinnen, der Durchschnitt nicht)
    for zeilen in T["n"]["101"].values():
        for vola, quote, qmin, qmax in zeilen:
            assert 0 < vola < 40 and 0 < qmin <= quote <= 0.5 and quote <= qmax <= 1
    # jede (N, M)-Gruppe der Alpha-Tabelle liegt in den Messreihen
    for gruppe in C.ALPHA_GRUPPEN:
        for n, m in gruppe:
            assert str(m) in T["n"][str(n)]


@pytest.mark.parametrize("m", range(1, 11))
def test_readme_nennt_die_zeile_des_gedaechtnisses(m):
    rows = np.array(T["n"]["101"][str(m)], dtype=float)
    zeile = (f"| {m} | {kom((1 << m) / 101)} | {kom(np.median(rows[:, 0]))} | {kom(np.quantile(rows[:, 0], 0.1))} bis {kom(np.quantile(rows[:, 0], 0.9))} | "
             f"{int((rows[:, 0] < 1).sum())} von {SEEDS} | {pro(np.median(rows[:, 1]))} | {pro(np.median(rows[:, 2]))} bis {pro(np.median(rows[:, 3]))} |")
    assert zeile in README


def test_readme_kernaussagen_gegen_rohzeilen():
    med101 = {m: med(T["n"]["101"][str(m)]) for m in range(1, 11)}
    assert all(med101[m] > 1 for m in (1, 2, 3, 4)) and all(med101[m] < 1 for m in range(5, 11))              # „M = 1 bis 4 größer, M = 5 bis 10 kleiner“
    assert min(med101, key=med101.get) == 6 and max(med101, key=med101.get) == 1                              # „am kleinsten bei M = 6, am größten bei M = 1“
    besser4 = sum(z[0] < 1 for z in T["n"]["101"]["4"])
    assert 0 < besser4 and f"(M = 4) liegt der Median über 1, doch in {besser4} von {SEEDS} Seeds" in README
    for m in range(5, 11):
        assert all(z[0] < 1 for z in T["n"]["101"][str(m)])                                                      # alle Seeds
    assert "Am kleinsten ist sie bei M = 6 (0,23)" in README or f"Am kleinsten ist sie bei M = 6 ({kom(med101[6])})" in README
    # stärkste Streuung bei M = 5 (Verhältnis 90. zu 10. Perzentil)
    ratio = {m: np.quantile(np.array(T["n"]["101"][str(m)])[:, 0], 0.9) / np.quantile(np.array(T["n"]["101"][str(m)])[:, 0], 0.1) for m in range(1, 11)}
    assert max(ratio, key=ratio.get) == 5 and "Am stärksten streuen die Zufalls-Seeds bei M = 5" in README
    lo, hi = bereich(T["n"]["101"]["5"])
    assert f"(95-%-Bereich {kom(lo)} bis {kom(hi)})" in README
    # Gewinnquote: Münzwurf 46,0 %, Median höchstens wenige Punkte darüber
    quoten = [med(T["n"]["101"][str(m)], 1) for m in range(1, 11)]
    assert pro(ev.muenz_quote(101)) == "46,0 %" and max(quoten) - ev.muenz_quote(101) < 0.03 and min(quoten) > ev.muenz_quote(101) - 0.08
    # mit mehr Strategien tiefer (Behauptung der Grenzen-Zeile)
    tief = min(med(T["s"][s][str(m)], 1) for s in ("3", "4") for m in T["s"][s])
    assert tief < min(quoten) - 0.04 and f"{pro(tief)} bei M = 2 und 4 Strategien" in README
    # Vormessungswerte in der README gegen die neue Messung
    assert f"M = 4: 1,70 in der Vormessung gegen {kom(med101[4])} hier, M = 5: 0,37 gegen {kom(med101[5])})" in README


def test_readme_alpha_gruppen_und_gleiches_m():
    verh = {}
    for gruppe in C.ALPHA_GRUPPEN:
        meds = [med(T["n"][str(n)][str(m)]) for n, m in gruppe]
        alpha = float(np.mean([(1 << m) / n for n, m in gruppe]))                                              # Mittel der drei Werte 2^M / N
        zeile = f"| {kom(alpha)} | " + " | ".join(f"M = {m}: {kom(x)}" for (n, m), x in zip(gruppe, meds)) + f" | {kom(max(meds) / min(meds))} |"
        assert zeile in README
        verh[alpha] = max(meds) / min(meds)
    assert max(verh, key=verh.get) == min(verh)                                                                # bei kleinstem 2^M / N am schlechtesten
    assert max(v for a, v in verh.items() if a >= 0.6) < 1.05                                                  # ab 2^M / N ≈ 0,6 höchstens 1,05
    assert "Am schlechtesten stimmen die drei bei kleinem 2^M / N überein" in README
    for m in (6, 7, 8):
        meds = [med(T["n"][str(n)][str(m)]) for n in C.N_TABELLE]
        assert max(meds) / min(meds) > 1.7                                                                     # bei gleichem M deutlich verschieden
        assert f"| M = {m} | " + " | ".join(kom(x) for x in meds) + f" | {kom(max(meds) / min(meds))} |" in README
    # die Gruppe bei 2^M / N ≈ 0,32 enthält M = 5 (101 Personen), dessen Median breit streut: das Verhältnis ist dort unsicher
    lo, hi = bereich(T["n"]["101"]["5"])
    assert hi / lo > ev.UNSICHER and "Bei 2^M / N ≈ 0,32 streut ein Median so stark" in README


def test_readme_zufall_und_strategien():
    echt = {m: T["n"]["101"][str(m)] for m in range(1, 11)}
    zuf = {m: T["zufall"]["101"][str(m)] for m in range(1, 11)}
    belastbar = []
    for m in range(1, 11):
        a = med(zuf[m]) / med(echt[m]) - 1
        (elo, ehi), (zlo, zhi) = bereich(echt[m]), bereich(zuf[m])
        ist = zlo > ehi or elo > zhi
        belastbar += [m] if ist else []
        zeile = (f"| {m} | {kom(med(echt[m]))} ({kom(elo)} bis {kom(ehi)}) | {kom(med(zuf[m]))} ({kom(zlo)} bis {kom(zhi)}) | "
                 f"{'+' if a > 0 else '−'}{pro(abs(a))} | {'ja' if ist else 'nein'} |")
        assert zeile in README
    assert belastbar == [7, 8, 9, 10]                                                                          # „nur bei M = 7 bis 10 belastbar“
    assert "nur bei M = 7 bis 10" in README
    klein = sum(abs(med(zuf[m]) / med(echt[m]) - 1) < 0.10 for m in range(1, 11))
    assert f"in {klein} von 10 Werten von M um weniger als 10 %" in README
    assert abs(med(zuf[5]) / med(echt[5]) - 1) >= 0.10 and "Bei M = 5 ist die Abweichung zwar größer als 10 %, aber nicht belastbar" in README
    for m in (2, 4, 6, 8):
        w = [med(T["n"]["101"][str(m)]), med(T["s"]["3"][str(m)]), med(T["s"]["4"][str(m)])]
        assert f"| {m} | " + " | ".join(kom(x) for x in w) + " |" in README
    # M = 8: nicht steigend (Abweichung von der Vormessung)
    assert med(T["s"]["3"]["8"]) < med(T["n"]["101"]["8"]) and med(T["s"]["4"]["8"]) < med(T["n"]["101"]["8"])


def test_readme_einlaufpruefung():
    for z in T["einlauf"]:
        a, b = float(np.median(z["regel"])), float(np.median(z["lang"]))
        ab = b / a - 1
        assert f"| {z['N']} | {z['M']} | {z['S']} | {kom(a, 3)} | {kom(b, 3)} | {'+' if ab > 0 else '−'}{pro(abs(ab))} |" in README
        assert abs(ab) < 0.0505                                                                          # Behauptung: höchstens 5 % mit vierfachem Einlauf
    for z in T["ohne"]:
        regel = next(r["regel"] for r in T["einlauf"] if (r["N"], r["M"], r["S"]) == (z["N"], z["M"], z["S"]))
        a, b = float(np.median(regel)), float(np.median(z["ohne"]))
        ab = b / a - 1
        assert f"| {z['N']} | {z['M']} | {z['S']} | {kom(a, 3)} | {kom(b, 3)} | {'+' if ab > 0 else '−'}{pro(abs(ab))} |" in README
        assert ab > 0                                                                                          # ohne Einlauf immer höher: „ein Einlauf ist also nötig“
    assert "ein Einlauf ist also nötig" in README


@pytest.mark.parametrize("N,M,S,zufall,seed", [(51, 4, 2, False, 1), (101, 6, 2, False, 1), (101, 6, 2, True, 2), (101, 6, 3, False, 3), (101, 2, 4, False, 40), (101, 5, 2, False, 30)])
def test_tabellenzeile_ist_nachrechenbar(N, M, S, zufall, seed):
    lauf = A.spiele(N, M, S, seed, zufall, einlauf=A.einlauf_runden(M), messung=A.mess_runden(M))
    k = A.kennzahlen(lauf, N)
    if S == 2 and not zufall:
        zeile = T["n"][str(N)][str(M)][seed - 1]
    elif zufall:
        zeile = T["zufall"]["101"][str(M)][seed - 1]
    else:
        zeile = T["s"][str(S)][str(M)][seed - 1]
    assert [k["vola"], k["quote"], k["quote_min"], k["quote_max"]] == pytest.approx(zeile, abs=1e-9)


def test_app_laeuft_wie_eine_tabellenzeile():
    """Der Standardlauf der App (M = 6, 101, 2, Zufalls-Seed 7) ist ein Lauf wie in der Tabelle: gleiche Rechnung, nur anderer Seed."""
    e = ev.analyse(ev.Settings())
    assert e.runden == A.mess_runden(6) and e.einlauf == A.einlauf_runden(6)
    assert 0 < e.vola < 1                                                                                     # M = 6: alle Seeds der Tabelle unter dem Münzwurf


def test_readme_ohne_platzhalter_und_mit_testzahl():
    assert re.search(r"\d+ Tests; keine Mutationstests", README)
    assert "TODO" not in README and "TESTS" not in README and "ZEITEN" not in README
