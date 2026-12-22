"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Schwelle und jede Zahl im Text steht hier."""

import pytest

import mnh_evaluation as ev


def _r(m, median, besser=0, n=101, seeds=100, quote=0.46, breite=0.2):
    return {"m": m, "n": n, "alpha": (1 << m) / n, "median": median, "ki_lo": median * (1 - breite), "ki_hi": median * (1 + breite),
            "p10": median * 0.9, "p90": median * 1.1, "besser": besser, "seeds": seeds,
            "quote": quote, "q_min": quote - 0.04, "q_max": quote + 0.04}


def test_ms_text_fasst_folgen_zusammen():
    assert ev.ms_text([4]) == "4"
    assert ev.ms_text([4, 5]) == "4 und 5"
    assert ev.ms_text([1, 2, 3, 4]) == "1 bis 4"
    assert ev.ms_text([8, 6, 7, 1, 2]) == "1 und 2 und 6 bis 8"
    assert ev.ms_text([1, 3, 5]) == "1, 3 und 5"


def test_komma_und_prozent():
    assert ev.komma(0.2275, 2) == "0,23" and ev.komma(7.0, 1) == "7,0"
    assert ev.prozent(0.46020538, 1) == "46,0 %" and ev.prozent(0.1) == "10 %"


def test_median_bereich_rangbereich():
    assert ev.median_bereich(range(1, 101)) == (40, 61)               # 100 Seeds: 40. und 61. Wert
    assert ev.median_bereich(range(1, 11)) == (2, 9)                  # P(Bin(10, ½) ≤ 1) = 1,07 % ≤ 2,5 %, P(≤ 2) = 5,5 %
    assert ev.median_bereich([5.0]) == (5.0, 5.0)                     # ein Wert: kein Bereich
    lo, hi = ev.median_bereich([9, 1, 5, 3, 7, 2, 8, 4, 6, 10])       # unsortiert
    assert (lo, hi) == (2, 9)


def test_verdikt_lauf_schwellen_und_zahlen():
    art, text = ev.verdict_lauf(0.5, 0.48, 0.46, 6, 101)
    assert art == "success" and "Gedächtnis 6" in text and "besser als beim Münzwurf" in text
    assert "Schieflage 0,50 gegen 1" in text and "48,5 von 101" in text and "Münzwurf: 46,5" in text and "mehr als 50 geht nie" in text
    assert ev.verdict_lauf(0.8999, 0.47, 0.46, 6, 101)[0] == "success"
    assert ev.verdict_lauf(0.9, 0.47, 0.46, 6, 101)[0] == "info"           # genau 10 % darunter: noch gleichauf
    assert ev.verdict_lauf(1.1, 0.47, 0.46, 6, 101)[0] == "info"
    art, text = ev.verdict_lauf(1.1001, 0.47, 0.46, 6, 101)
    assert art == "warning" and "schlechter als beim Münzwurf" in text
    art, text = ev.verdict_lauf(5.0, 0.40, 0.46, 2, 101)
    assert art == "warning" and "Schieflage 5,00 gegen 1" in text and "40,4 von 101" in text
    assert "viel mehr Personen auf einer Seite als auf der anderen" in text and "alle auf dieselbe" not in text
    art, text = ev.verdict_lauf(1.0, 0.46, 0.46, 3, 101)
    assert art == "info" and "gleichauf" in text and "±10 %" in text


def test_verdikt_gedaechtnis_nennt_bereiche_beste_grenze_und_streuung():
    rs = [_r(1, 8.0), _r(2, 4.0), _r(3, 1.2, besser=3), _r(4, 0.3), _r(5, 0.2), _r(6, 0.5)]
    art, text = ev.verdict_gedaechtnis(rs)
    assert art == "info"
    assert "101 Personen" in text and "100 Zufalls-Seeds" in text
    assert "bei M = 1 bis 3 größer als beim Münzwurf (am größten bei M = 1: 8,00)" in text and "bei M = 4 bis 6 kleiner" in text
    assert "Am kleinsten ist sie bei M = 5 (0,20)" in text
    assert "(M = 3) liegt der Median über 1, doch in 3 von 100 Seeds" in text
    assert "Am stärksten streuen die Zufalls-Seeds bei M = 1 (10. bis 90. Perzentil: 7,20 bis 8,80)" in text and "(95-%-Bereich 6,40 bis 9,60)" in text
    breit = [_r(1, 8.0), _r(2, 4.0)]
    breit[1]["p10"], breit[1]["p90"] = 1.0, 9.0                         # M = 2 streut viel stärker
    assert "bei M = 2 (10. bis 90. Perzentil: 1,00 bis 9,00)" in ev.verdict_gedaechtnis(breit)[1]
    assert "An der Grenze" not in ev.verdict_gedaechtnis([_r(1, 4.0), _r(2, 0.5)])[1]


def _g(alpha, verh, unsicher=False):
    return {"alpha": alpha, "gruppe": (), "mediane": [], "verhaeltnis": verh, "unsicher": unsicher}


def test_verdikt_alpha_nennt_alle_gruppen_beste_und_schlechteste():
    gruppen = [_g(0.0785, 1.3299), _g(0.3163, 1.1499, True), _g(0.63, 1.04), _g(5.06, 1.0142)]
    gleiche = [{"m": 6, "mediane": {}, "verhaeltnis": 1.7959}, {"m": 7, "mediane": {}, "verhaeltnis": 2.5636}]
    text = ev.verdict_alpha(gruppen, gleiche)[1]
    assert "≈ 0,08: 1,33; ≈ 0,32: 1,15; ≈ 0,63: 1,04; ≈ 5,06: 1,01" in text
    assert "Am schlechtesten stimmen die drei bei kleinem 2^M / N überein (≈ 0,08: 1,33)" in text
    assert "ab 2^M / N ≈ 0,63 ist das Verhältnis höchstens 1,04" in text
    assert "M = 6: 1,80; M = 7: 2,56" in text
    assert "Bei 2^M / N ≈ 0,32 streut ein Median so stark (95-%-Bereich mehr als 25 % breit)" in text
    assert "streut ein Median" not in ev.verdict_alpha([_g(0.1, 1.2), _g(1.0, 1.01)], gleiche)[1]


def test_zufall_vergleich_belastbar_nur_ohne_ueberlappung():
    echt = [_r(1, 1.0, breite=0.1), _r(2, 2.0, breite=0.1), _r(3, 3.0, breite=0.5)]
    zuf = [_r(1, 1.05, breite=0.1), _r(2, 2.6, breite=0.1), _r(3, 2.6, breite=0.5)]
    v = ev.zufall_vergleich(echt, zuf)
    assert v["klein"] == [1] and v["anzahl"] == 3 and v["gross"][0] == 2 and v["gross"][1] == pytest.approx(0.3)
    assert v["belastbar"] == [2]                      # M = 1: Bereiche 0,9 bis 1,1 und 0,945 bis 1,155 überlappen; M = 2: 1,8 bis 2,2 und 2,34 bis 2,86 nicht; M = 3: breit
    art, text = ev.verdict_zufall(v)
    assert "in 1 von 3 Werten" in text and "nur bei M = 2 (+30,0 %)" in text
    assert "Bei M = 3 ist die Abweichung zwar größer als 10 %, aber nicht belastbar" in text
    zuf2 = [_r(1, 1.0, breite=0.1), _r(2, 1.0, breite=0.1), _r(3, 3.0, breite=0.5)]
    assert "(−50,0 %)" in ev.verdict_zufall(ev.zufall_vergleich(echt, zuf2))[1]
    gleich = ev.verdict_zufall(ev.zufall_vergleich(echt, echt))[1]
    assert "kein Unterschied ist belastbar" in gleich


def test_verdikt_strategien():
    v = {"med": {2: [5.0, 9.0, 12.0], 8: [0.57, 0.54, 0.55]}, "waechst": [2]}
    text = ev.verdict_strategien(v)[1]
    assert "bei M = 2." in text and "Bei M = 8 wächst er nicht in allen drei Schritten (M = 8: 0,57, 0,54, 0,55)" in text and "bei M = 8 liegen 3 und 4 Strategien sogar unter 2." in text
    v2 = {"med": {2: [5.0, 9.0, 12.0], 8: [0.5, 0.6, 0.55]}, "waechst": [2]}
    assert "sogar unter" not in ev.verdict_strategien(v2)[1]
    assert "wächst er nicht" not in ev.verdict_strategien({"med": {2: [5.0, 9.0, 12.0]}, "waechst": [2]})[1]


def test_verdikt_einzelne():
    rs = [_r(1, 8.0, quote=0.38), _r(2, 1.0, quote=0.45), _r(3, 0.3, quote=0.48), _r(4, 0.5, quote=0.47)]
    e = ev.einzelne(rs, 101)
    assert e["beste"]["m"] == 3 and e["schlechteste"]["m"] == 1 and e["ueber"] == [3, 4] and e["tief"] is None
    text = ev.verdict_einzelne(e)[1]
    assert "Bei 101 Personen und 2 Strategien" in text and "beim Münzwurf bei 46,0 %" in text
    assert "am höchsten bei M = 3 (48,0 %, 2,0 Prozentpunkte darüber)" in text and "am niedrigsten bei M = 1 (38,0 %, 8,0 Prozentpunkte darunter)" in text
    assert "bei M = 3 und 4." in text and "Mit mehr Strategien" not in text
    mit = ev.verdict_einzelne(ev.einzelne(rs, 101, {"s": 4, "m": 2, "quote": 0.33}))[1]
    assert "33,0 % bei M = 2 und 4 Strategien (13,0 Prozentpunkte unter dem Münzwurf)" in mit


def test_verdikt_einlauf():
    lang = [{"N": 101, "M": 5, "S": 2, "regel": 0.2, "lang": 0.19, "abw": -0.05}, {"N": 101, "M": 6, "S": 2, "regel": 0.5, "lang": 0.51, "abw": 0.02}]
    ohne = [{"N": 101, "M": 6, "S": 2, "regel": 0.5, "ohne": 0.6, "abw": 0.2}, {"N": 101, "M": 10, "S": 2, "regel": 0.8, "ohne": 0.84, "abw": 0.05}]
    text = ev.verdict_einlauf(lang, ohne)[1]
    assert "in den 2 geprüften Fällen um höchstens 5,0 % (am meisten bei N = 101, M = 5, S = 2); in 1 von 2 Fällen liegt er dabei etwas niedriger, der Wert der App also eher etwas zu hoch." in text
    assert "in den 2 geprüften Fällen um bis zu 20,0 % höher (am meisten bei N = 101, M = 6, S = 2)" in text and "ein Einlauf ist also nötig" in text
    assert "Bei der Voreinstellung (M = 6) wären es +20,0 %." in text and "mindestens 10 000 Runden; ob das genügt, wurde nicht getrennt geprüft" in text


def test_muenzwurf_quote_und_verteilung():
    """N = 3 von Hand: alle drei gleich (Wahrscheinlichkeit 2/8) gibt 0 Gewinner, sonst genau einen (6/8): im Mittel 3/4 Gewinner, also 1/4 je Person."""
    assert ev.muenz_quote(3) == pytest.approx(0.25)
    assert ev.muenz_verteilung(3) == pytest.approx([1 / 8, 3 / 8, 3 / 8, 1 / 8])
    assert sum(ev.muenz_verteilung(11)) == pytest.approx(1.0)
