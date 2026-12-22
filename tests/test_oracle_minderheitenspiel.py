"""Orakel (DEMO-PLAYBOOK §12): das Minderheitenspiel ein zweites Mal, Runde für Runde und Person für Person in reinem Python.

Das Orakel benutzt weder numpy noch mnh_rng noch mnh_algorithm: Zufallszahlen kommen aus einer eigenen SplitMix64-Fassung mit Python-Ganzzahlen,
die Punkte jeder Strategie werden einzeln geführt (nicht als Differenz), der Gleichstand wird an der dokumentierten Stelle der Folge gelesen.
Verglichen werden die Differenzen A jeder Runde und die Zahl der Siege jeder Person, bitgleich."""

from fractions import Fraction
from math import comb

import numpy as np
import pytest

import mnh_algorithm as A

MASK = (1 << 64) - 1
GAMMA = 0x9E3779B97F4A7C15
STRATEGIEN, STARTLAGE, ZUFALLSLAGE, GLEICHSTAND, MUENZE = 0, 1 << 40, 2 << 40, 3 << 40, 4 << 40


def wort(seed: int, k: int) -> int:
    """Die k-te Zahl (ab 0) der SplitMix64-Folge zum Zufalls-Seed."""
    z = (seed + (k + 1) * GAMMA) & MASK
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
    return z ^ (z >> 31)


def bit(seed: int, abschnitt: int, k: int) -> int:
    return (wort(seed, abschnitt + k // 64) >> (k % 64)) & 1


def orakel(N, M, S, seed, zufall, einlauf, messung):
    P = 1 << M
    tab = [[[2 * bit(seed, STRATEGIEN, (i * S + s) * P + mu) - 1 for mu in range(P)] for s in range(S)] for i in range(N)]   # tab[i][s][mu]
    mu = wort(seed, STARTLAGE) % P
    punkte = [[0] * S for _ in range(N)]
    A_, siege = [], [0] * N
    for t in range(einlauf + messung):
        if zufall:
            mu = wort(seed, ZUFALLSLAGE + t) % P
        wahl = []
        for i in range(N):
            if S == 2:
                muenze = 2 * bit(seed, GLEICHSTAND + t * ((N + 63) // 64), i) - 1
                if punkte[i][1] > punkte[i][0] or (punkte[i][1] == punkte[i][0] and muenze == 1):
                    best = 1
                else:
                    best = 0
            else:
                w = (N * S + 3) // 4
                schluessel = []
                for s in range(S):
                    f = i * S + s
                    zahl = (wort(seed, GLEICHSTAND + t * w + f // 4) >> (16 * (f % 4))) & 0xFFFF
                    schluessel.append(punkte[i][s] + zahl / 65536)
                best = max(range(S), key=lambda s: (schluessel[s], -s))
            wahl.append(tab[i][best][mu])
        a = sum(wahl)
        mino = 1 if a < 0 else -1
        for i in range(N):
            for s in range(S):
                punkte[i][s] += tab[i][s][mu] * mino
        if t >= einlauf:
            A_.append(a)
            for i in range(N):
                siege[i] += wahl[i] == mino
        mu = ((mu << 1) | (mino > 0)) & (P - 1)
    return A_, siege


@pytest.mark.parametrize("N,M,S,zufall", [(11, 3, 2, False), (11, 3, 2, True), (15, 2, 3, False), (9, 4, 4, False), (13, 1, 2, False), (7, 5, 3, True)])
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_spiel_stimmt_mit_dem_orakel_ueberein(N, M, S, zufall, seed):
    lauf = A.spiele(N, M, S, seed, zufall, einlauf=150, messung=400)
    a, siege = orakel(N, M, S, seed, zufall, 150, 400)
    assert lauf.A.tolist() == a
    assert lauf.siege.tolist() == siege


def test_ueber_mehrere_zufallsbloecke_hinweg():
    """Blockgrenzen (BLOCK = 256 Runden) und mehr als 64 Personen (zwei Zufallswörter je Runde bei S = 2): Orakel und Kern stimmen überein."""
    for N, S in ((71, 2), (21, 3)):
        lauf = A.spiele(N, 2, S, 5, False, einlauf=300, messung=300)
        a, siege = orakel(N, 2, S, 5, False, 300, 300)
        assert (lauf.A.tolist(), lauf.siege.tolist()) == (a, siege)


def test_muenzwurf_gegen_orakel():
    runden, N, seed = 50, 71, 4
    w = (N + 63) // 64
    erwartet = [2 * sum(bit(seed, MUENZE + t * w, i) for i in range(N)) - N for t in range(runden)]
    assert A.muenzwurf(N, seed, runden).tolist() == erwartet


def test_zahlenfolge_des_orakels_ist_splitmix64():
    """Bekannter Wert: erste SplitMix64-Zahl zum Seed 0 (Referenzimplementierung von Vigna)."""
    assert wort(0, 0) == 0xE220A8397B1DCDAF


def test_erwartete_gewinner_beim_muenzwurf_exakt():
    """Geschlossene Formel gegen Summe über die Binomialverteilung (Brüche): Anteil der Gewinner = 1/2 − C(N−1, (N−1)/2) / 2^N."""
    for N in (3, 11, 51, 101):
        summe = sum(Fraction(comb(N, k), 2**N) * Fraction(N - abs(2 * k - N), 2) for k in range(N + 1))
        assert summe / N == Fraction(1, 2) - Fraction(comb(N - 1, (N - 1) // 2), 2**N)
