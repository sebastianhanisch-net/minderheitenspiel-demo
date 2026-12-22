"""Auswertung: ein Lauf der App, der Münzwurf als exakter Vergleich, die Verdikte (reine Funktionen: Zahlen rein, (Art, Text) raus) und die festen Messreihen."""

import json
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from math import comb
from pathlib import Path
from statistics import median

import numpy as np

import mnh_algorithm as A
import mnh_constants as C

TABELLEN = Path(__file__).resolve().parent / "mnh_tables.json"


def komma(x: float, stellen: int = 2) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def prozent(x: float, stellen: int = 0) -> str:
    """Anteil 0..1 als Prozentzahl mit Dezimalkomma."""
    return f"{komma(100 * x, stellen)} %"


def ms_text(ms) -> str:
    """Werte von M als Text: aufeinanderfolgende zu „a bis b“ zusammengefasst, sonst mit Komma und „und“."""
    ms = sorted(ms)
    teile, i = [], 0
    while i < len(ms):
        j = i
        while j + 1 < len(ms) and ms[j + 1] == ms[j] + 1:
            j += 1
        teile.append(str(ms[i]) if i == j else (f"{ms[i]} und {ms[j]}" if j == i + 1 else f"{ms[i]} bis {ms[j]}"))
        i = j + 1
    return teile[0] if len(teile) == 1 else ", ".join(teile[:-1]) + " und " + teile[-1]


@dataclass(frozen=True)
class Settings:
    m: int = C.DEFAULT_M
    n: int = C.DEFAULT_N
    s: int = C.DEFAULT_S
    zufall: bool = False
    seed: int = C.DEFAULT_SEED


# ---------------------------------------------------------------- Münzwurf (exakt)

def muenz_quote(N: int) -> float:
    """Anteil der Personen, die bei N Münzwürfen auf der kleineren Seite landen: 1/2 − C(N−1, (N−1)/2) / 2^N."""
    return float(Fraction(1, 2) - Fraction(comb(N - 1, (N - 1) // 2), 2**N))


def muenz_verteilung(N: int) -> list[float]:
    """Wahrscheinlichkeit, dass genau k von N Personen auf Seite +1 landen, k = 0..N."""
    return [comb(N, k) / 2**N for k in range(N + 1)]


# ---------------------------------------------------------------- Ein Lauf

@dataclass(frozen=True)
class Ergebnis:
    settings: Settings
    runden: int                 # Runden der Messung
    einlauf: int
    vola: float                 # Schieflage <A²>/N (Münzwurf: 1)
    quote: float                # mittlere Gewinnquote
    gewinner: float             # mittlere Zahl der Gewinner je Runde (= N · quote)
    quote_min: float
    quote_max: float
    zeit: tuple                 # Differenz A der letzten ZEIT_RUNDEN Runden
    muenze: tuple               # Münzwurf: Differenz A in ZEIT_RUNDEN Runden
    verteilung: tuple           # Häufigkeit, mit der k Personen auf Seite +1 standen (k = 0..N), Anteile der Messrunden


def analyse(s: Settings) -> Ergebnis:
    einlauf, messung = A.einlauf_runden(s.m), A.mess_runden(s.m)
    lauf = A.spiele(s.n, s.m, s.s, s.seed, s.zufall, einlauf=einlauf, messung=messung)
    k = A.kennzahlen(lauf, s.n)
    seite = (s.n + lauf.A) // 2
    verteilung = np.bincount(seite, minlength=s.n + 1) / messung
    return Ergebnis(s, messung, einlauf, k["vola"], k["quote"], s.n * k["quote"], k["quote_min"], k["quote_max"],
                    tuple(int(x) for x in lauf.A[-C.ZEIT_RUNDEN:]), tuple(int(x) for x in A.muenzwurf(s.n, s.seed, C.ZEIT_RUNDEN)),
                    tuple(float(x) for x in verteilung))


def verdict_lauf(vola: float, quote: float, muenze_quote: float, m: int, n: int) -> tuple[str, str]:
    """Verdikt der Kernfrage für diesen einen Lauf (ein Zufalls-Seed); Münzwurf: Schieflage 1."""
    zahlen = (f"Schieflage {komma(vola)} gegen 1 beim Münzwurf; im Mittel stehen {komma(n * quote, 1)} von {n} Personen auf der kleineren Seite "
              f"(Münzwurf: {komma(n * muenze_quote, 1)}, mehr als {(n - 1) // 2} geht nie).")
    if vola < 1 - C.GLEICH:
        return "success", (f"Mit Gedächtnis {m} verteilen sich die Personen in diesem Lauf besser als beim Münzwurf: {zahlen} "
                           "Das gilt für diesen einen Zufalls-Seed; die Messreihen unten zeigen, wie weit es sich auf andere Seeds übertragen lässt.")
    if vola > 1 + C.GLEICH:
        return "warning", (f"Mit Gedächtnis {m} verteilen sich die Personen in diesem Lauf schlechter als beim Münzwurf: {zahlen} "
                           "Oft stehen viel mehr Personen auf einer Seite als auf der anderen, dann gewinnen nur wenige.")
    return "info", f"Mit Gedächtnis {m} liegt dieser Lauf etwa gleichauf mit dem Münzwurf (innerhalb von ±{prozent(C.GLEICH)}): {zahlen}"


# ---------------------------------------------------------------- Messreihen (aus tools/mnh_make_tables.py)

@lru_cache(maxsize=1)
def tabellen() -> dict:
    return json.loads(TABELLEN.read_text(encoding="utf-8"))


def median_bereich(werte) -> tuple[float, float]:
    """95-%-Bereich des Medians ohne Verteilungsannahme (Rangbereich aus der Binomialverteilung): die Werte mit den Rängen k und n + 1 − k, k so groß wie möglich
    mit P(Bin(n, 1/2) < k) ≤ 2,5 %. Für 100 Zufalls-Seeds sind das der 40. und der 61. Wert."""
    w = sorted(float(x) for x in werte)
    n, kum, k = len(w), 0.0, 0
    for i in range(n):
        kum += comb(n, i) / 2**n                     # P(Bin ≤ i)
        if kum > 0.025:
            break
        k = i + 1
    k = max(k, 1)
    return w[k - 1], w[n - k]


def reihe(zeilen_je_m: dict, n: int) -> list[dict]:
    """Je M: Median, sein 95-%-Bereich, 10- und 90-Prozent-Quantil der Schieflage über die Zufalls-Seeds, Zahl der Seeds unter dem Münzwurf (1), Gewinnquoten."""
    aus = []
    for m in sorted(zeilen_je_m, key=int):
        z = np.array(zeilen_je_m[m], dtype=float)                       # Seeds x (vola, quote, qmin, qmax)
        lo, hi = median_bereich(z[:, 0])
        aus.append({"m": int(m), "n": n, "alpha": (1 << int(m)) / n, "median": float(np.median(z[:, 0])), "ki_lo": lo, "ki_hi": hi,
                    "p10": float(np.quantile(z[:, 0], 0.1)), "p90": float(np.quantile(z[:, 0], 0.9)),
                    "besser": int(np.sum(z[:, 0] < 1)), "seeds": len(z), "quote": float(np.median(z[:, 1])),
                    "q_min": float(np.median(z[:, 2])), "q_max": float(np.median(z[:, 3]))})
    return aus


def reihe_n(t: dict, n: int) -> list[dict]:
    return reihe(t["n"][str(n)], n)


def reihe_zufall(t: dict) -> list[dict]:
    return reihe(t["zufall"]["101"], 101)


def reihe_s(t: dict, s: int) -> list[dict]:
    """S = 2 aus der Reihe zu N = 101 (nur die M der anderen Reihen), S = 3 und 4 aus den eigenen Läufen."""
    if s == 2:
        return [r for r in reihe_n(t, 101) if str(r["m"]) in t["s"]["3"]]
    return reihe(t["s"][str(s)], 101)


def zeile(rs: list[dict], m: int) -> dict:
    return next(r for r in rs if r["m"] == m)


def verdict_gedaechtnis(rs: list[dict]) -> tuple[str, str]:
    """Verdikt über die Reihe der Schieflage nach M (N, S = 2, Median über alle Zufalls-Seeds der Tabelle)."""
    n, seeds = rs[0]["n"], rs[0]["seeds"]
    schlechter = [r["m"] for r in rs if r["median"] > 1]
    besser = [r["m"] for r in rs if r["median"] < 1]
    beste = min(rs, key=lambda r: r["median"])
    schlechteste = max(rs, key=lambda r: r["median"])
    teile = [f"Bei {n} Personen und 2 Strategien (Median über {seeds} Zufalls-Seeds) ist die Schieflage "
             + (f"bei M = {ms_text(schlechter)} größer als beim Münzwurf (am größten bei M = {schlechteste['m']}: {komma(schlechteste['median'])})" if schlechter
                else "bei keinem M größer als beim Münzwurf")
             + (f", bei M = {ms_text(besser)} kleiner. " if besser else ", bei keinem M kleiner. ")
             + f"Am kleinsten ist sie bei M = {beste['m']} ({komma(beste['median'])})."]
    grenz = [r for r in rs if r["median"] > 1 and r["besser"] > 0]
    if grenz:
        r = grenz[0]
        teile.append(f"An der Grenze (M = {r['m']}) liegt der Median über 1, doch in {r['besser']} von {r['seeds']} Seeds ist die Schieflage kleiner als 1.")
    w = max(rs, key=lambda r: r["p90"] / r["p10"])
    teile.append(f"Am stärksten streuen die Zufalls-Seeds bei M = {w['m']} (10. bis 90. Perzentil: {komma(w['p10'])} bis {komma(w['p90'])}); dort ist auch der Median "
                 f"unsicher (95-%-Bereich {komma(w['ki_lo'])} bis {komma(w['ki_hi'])}).")
    return "info", " ".join(teile)


UNSICHER = 1.25                                  # Median gilt als unsicher, wenn der obere Rand seines 95-%-Bereichs mehr als 25 % über dem unteren liegt


def alpha_gruppen(t: dict) -> list[dict]:
    """Je Gruppe von (N, M) mit fast gleichem α = 2^M / N: die drei Mediane und ihr Verhältnis größter zu kleinster; „unsicher“, wenn ein Median breit streut."""
    rn = {n: reihe_n(t, n) for n in C.N_TABELLE}
    aus = []
    for gruppe in C.ALPHA_GRUPPEN:
        zs = [zeile(rn[n], m) for n, m in gruppe]
        med = [z["median"] for z in zs]
        aus.append({"alpha": float(np.mean([z["alpha"] for z in zs])), "gruppe": gruppe, "mediane": med, "verhaeltnis": max(med) / min(med),
                    "unsicher": any(z["ki_hi"] / z["ki_lo"] > UNSICHER for z in zs)})
    return aus


def gleiches_m(t: dict, m: int) -> dict:
    """Bei gleichem M, aber verschiedenem N: die Mediane und ihr Verhältnis größter zu kleinster."""
    med = {n: zeile(reihe_n(t, n), m)["median"] for n in C.N_TABELLE if str(m) in t["n"][str(n)]}
    return {"m": m, "mediane": med, "verhaeltnis": max(med.values()) / min(med.values())}


def verdict_alpha(gruppen: list[dict], gleiche: list[dict]) -> tuple[str, str]:
    g = "; ".join(f"≈ {komma(x['alpha'])}: {komma(x['verhaeltnis'])}" for x in gruppen)
    h = "; ".join(f"M = {x['m']}: {komma(x['verhaeltnis'])}" for x in gleiche)
    schlecht = max(gruppen, key=lambda x: x["verhaeltnis"])
    ab = [x for x in gruppen if x["alpha"] >= 0.6]
    unsicher = [x for x in gruppen if x["unsicher"]]
    text = (f"Größter geteilt durch kleinsten Median der drei Gruppengrößen (51, 101, 201), nach 2^M / N geordnet: {g}. "
            f"Am schlechtesten stimmen die drei bei kleinem 2^M / N überein (≈ {komma(schlecht['alpha'])}: {komma(schlecht['verhaeltnis'])}); "
            f"ab 2^M / N ≈ {komma(min(x['alpha'] for x in ab))} ist das Verhältnis höchstens {komma(max(x['verhaeltnis'] for x in ab))}. "
            f"Bei gleichem Gedächtnis und verschiedenem N ist es dagegen {h}.")
    if unsicher:
        text += (f" Bei 2^M / N ≈ {ms_text_alpha(unsicher)} streut ein Median so stark (95-%-Bereich mehr als {prozent(UNSICHER - 1)} breit), dass das Verhältnis dort unsicher ist.")
    return "info", text


def ms_text_alpha(gruppen: list[dict]) -> str:
    w = [komma(x["alpha"]) for x in gruppen]
    return w[0] if len(w) == 1 else ", ".join(w[:-1]) + " und " + w[-1]


def zufall_vergleich(echt: list[dict], zuf: list[dict]) -> dict:
    """Mediane der Schieflage mit echtem Verlauf und mit zufällig gezogener Lage, je M; relative Abweichung. „Belastbar“: die 95-%-Bereiche der beiden Mediane überlappen nicht."""
    abw = [(e["m"], (z["median"] - e["median"]) / e["median"]) for e, z in zip(echt, zuf)]
    belastbar = [e["m"] for e, z in zip(echt, zuf) if z["ki_lo"] > e["ki_hi"] or e["ki_lo"] > z["ki_hi"]]
    klein = [m for m, a in abw if abs(a) < 0.10]
    gross = max(abw, key=lambda x: abs(x[1]))
    return {"abw": abw, "klein": klein, "gross": gross, "anzahl": len(abw), "belastbar": belastbar}


def verdict_zufall(v: dict) -> tuple[str, str]:
    a = dict(v["abw"])
    text = (f"Mit zufällig gezogener Lage weicht der Median der Schieflage in {len(v['klein'])} von {v['anzahl']} Werten von M um weniger als 10 % vom echten Verlauf ab. ")
    if v["belastbar"]:
        text += ("Belastbar (die 95-%-Bereiche der beiden Mediane überlappen nicht) ist der Unterschied nur bei M = "
                 + ms_text(v["belastbar"]) + f" ({', '.join(('+' if a[m] > 0 else '−') + prozent(abs(a[m]), 1) for m in sorted(v['belastbar']))}).")
    else:
        text += "Bei jedem M überlappen die 95-%-Bereiche der beiden Mediane: kein Unterschied ist belastbar."
    unsicher = [m for m, x in v["abw"] if abs(x) >= 0.10 and m not in v["belastbar"]]
    if unsicher:
        text += f" Bei M = {ms_text(unsicher)} ist die Abweichung zwar größer als 10 %, aber nicht belastbar, weil die Zufalls-Seeds dort stark streuen."
    return "info", text


def strategien_vergleich(t: dict) -> dict:
    """Mediane der Schieflage bei S = 2, 3, 4 je M (nur die M, die für alle drei gerechnet wurden)."""
    rs = {s: reihe_s(t, s) for s in (2, 3, 4)}
    ms = [r["m"] for r in rs[2]]
    med = {m: [zeile(rs[s], m)["median"] for s in (2, 3, 4)] for m in ms}
    waechst = [m for m, v in med.items() if v[0] < v[1] < v[2]]
    return {"med": med, "waechst": waechst}


def verdict_strategien(v: dict) -> tuple[str, str]:
    ms = list(v["med"])
    rest = [m for m in ms if m not in v["waechst"]]
    text = f"Der Median der Schieflage wächst von 2 über 3 zu 4 Strategien bei M = {ms_text(v['waechst'])}."
    if rest:
        tiefer = [m for m in rest if v["med"][m][1] < v["med"][m][0] and v["med"][m][2] < v["med"][m][0]]
        text += (f" Bei M = {ms_text(rest)} wächst er nicht in allen drei Schritten "
                 f"({'; '.join(f'M = {m}: ' + ', '.join(komma(x) for x in v['med'][m]) for m in rest)})")
        text += f"; bei M = {ms_text(tiefer)} liegen 3 und 4 Strategien sogar unter 2." if tiefer else "."
    return "info", text


def tiefste_quote(t: dict) -> dict:
    """Kleinste Median-Gewinnquote über alle Reihen mit mehr als 2 Strategien (N = 101): (S, M, Quote)."""
    tief = min(((s, r["m"], r["quote"]) for s in (3, 4) for r in reihe_s(t, s)), key=lambda x: x[2])
    return {"s": tief[0], "m": tief[1], "quote": tief[2]}


def einzelne(rs: list[dict], n: int, tief: dict | None = None) -> dict:
    """Gewinnquoten: Mittel (Median über Seeds), schlechteste und beste Person je M, und die des Münzwurfs; `tief`: schlechteste Reihe mit mehr Strategien."""
    q0 = muenz_quote(n)
    beste = max(rs, key=lambda r: r["quote"])
    schlechteste = min(rs, key=lambda r: r["quote"])
    ueber = [r["m"] for r in rs if r["quote"] > q0]
    return {"muenze": q0, "beste": beste, "schlechteste": schlechteste, "ueber": ueber, "tief": tief}


def punkte(x: float) -> str:
    """Prozentpunkte mit Komma: 0,0213 -> „2,1 Prozentpunkte“."""
    return f"{komma(100 * x, 1)} Prozentpunkte"


def verdict_einzelne(e: dict) -> tuple[str, str]:
    b, s = e["beste"], e["schlechteste"]
    text = (f"Bei 101 Personen und 2 Strategien liegt die mittlere Gewinnquote (Median über die Seeds) beim Münzwurf bei {prozent(e['muenze'], 1)}. Im Spiel ist sie am höchsten bei "
            f"M = {b['m']} ({prozent(b['quote'], 1)}, {punkte(b['quote'] - e['muenze'])} darüber) und am niedrigsten bei M = {s['m']} ({prozent(s['quote'], 1)}, "
            f"{punkte(e['muenze'] - s['quote'])} darunter); über dem Münzwurf liegt sie bei M = {ms_text(e['ueber'])}. Der Gewinn im Mittel ist also klein: die Seiten werden "
            "ausgeglichener, aber es gewinnt nicht plötzlich eine große Mehrheit.")
    if e.get("tief"):
        td = e["tief"]
        text += (f" Mit mehr Strategien kann die mittlere Gewinnquote deutlich tiefer liegen: {prozent(td['quote'], 1)} bei M = {td['m']} und {td['s']} Strategien "
                 f"({punkte(e['muenze'] - td['quote'])} unter dem Münzwurf).")
    return "info", text


def einlauf_zeilen(t: dict) -> list[dict]:
    """Prüfung des Einlaufs: Median der Schieflage mit der Einlauflänge der App und mit dem Vierfachen; Abweichung relativ zur App-Länge."""
    aus = []
    for z in t["einlauf"]:
        a, b = float(np.median(z["regel"])), float(np.median(z["lang"]))
        aus.append({"N": z["N"], "M": z["M"], "S": z["S"], "regel": a, "lang": b, "abw": (b - a) / a})
    return aus


def ohne_einlauf_zeilen(t: dict) -> list[dict]:
    """Gegenprobe ganz ohne Einlauf: Median der Schieflage ohne und mit der Einlauflänge der App, Abweichung relativ zur App-Länge."""
    aus = []
    for z in t["ohne"]:
        regel = next(r["regel"] for r in t["einlauf"] if (r["N"], r["M"], r["S"]) == (z["N"], z["M"], z["S"]))
        a, b = float(np.median(regel)), float(np.median(z["ohne"]))
        aus.append({"N": z["N"], "M": z["M"], "S": z["S"], "regel": a, "ohne": b, "abw": (b - a) / a})
    return aus


def verdict_einlauf(lang: list[dict], ohne: list[dict]) -> tuple[str, str]:
    gross = max(lang, key=lambda z: abs(z["abw"]))
    og = max(ohne, key=lambda z: abs(z["abw"]))
    std = next((z for z in ohne if (z["N"], z["M"], z["S"]) == (C.DEFAULT_N, C.DEFAULT_M, C.DEFAULT_S)), None)
    niedriger = sum(z["abw"] < 0 for z in lang)
    text = (f"Mit dem Vierfachen des Einlaufs ändert sich der Median der Schieflage in den {len(lang)} geprüften Fällen um höchstens {prozent(abs(gross['abw']), 1)} "
            f"(am meisten bei N = {gross['N']}, M = {gross['M']}, S = {gross['S']}); in {niedriger} von {len(lang)} Fällen liegt er dabei etwas niedriger, der Wert der App also eher etwas zu hoch. "
            f"Ganz ohne Einlauf wäre der Median in den {len(ohne)} geprüften Fällen um bis zu {prozent(abs(og['abw']), 1)} höher (am meisten bei N = {og['N']}, M = {og['M']}, S = {og['S']}); "
            "ein Einlauf ist also nötig.")
    if std:
        text += f" Bei der Voreinstellung (M = {std['M']}) wären es {'+' if std['abw'] > 0 else '−'}{prozent(abs(std['abw']), 1)}."
    mess = f"{C.MESS_MIN:,}".replace(",", " ")
    return "info", text + f" Die Messlänge ist mindestens {C.MESS_FAKTOR} Runden je Lage und mindestens {mess} Runden; ob das genügt, wurde nicht getrennt geprüft."
