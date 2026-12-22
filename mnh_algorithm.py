"""Kern: das Minderheitenspiel (Challet/Zhang 1997) Runde für Runde.

N Personen (ungerade) wählen je Runde eine von zwei Seiten (+1 oder -1); wer auf der kleineren Seite steht, hat gewonnen. Jede Person hat S
Strategien: Tabellen, die zu jeder der P = 2^M Lagen (die letzten M Gewinnerseiten) eine Seite nennen. Gespielt wird die Strategie mit den
meisten Punkten; nach jeder Runde bekommt **jede** Strategie einen Punkt, wenn sie auf die Gewinnerseite gezeigt hätte, sonst verliert sie einen.
Gleichstand zwischen Strategien entscheidet der Zufall, in jeder Runde neu.

Für S = 2 wird nur die Punktedifferenz der beiden Strategien geführt (schneller, dieselben Wahlen); für S > 2 die Punkte selbst.
Gleichstände bei S > 2: je Strategie eine 16-Bit-Zufallszahl, die größte gewinnt (zwei gleiche Zahlen, Wahrscheinlichkeit 2^-16 je Paar,
entscheidet die kleinere Nummer)."""

from dataclasses import dataclass

import numpy as np

import mnh_constants as C
import mnh_rng as R

BLOCK = 256         # Runden je Block Zufallszahlen


@dataclass(frozen=True)
class Lauf:
    A: np.ndarray          # Differenz der Seiten (Anzahl +1 minus Anzahl -1) je gemessener Runde
    siege: np.ndarray      # je Person: gewonnene Runden in der Messung
    einlauf: int
    messung: int


def strategien(N: int, M: int, S: int, seed: int) -> np.ndarray:
    """Tabellen der Form (P, N, S) mit Einträgen -1 und +1."""
    P = 1 << M
    anzahl = N * S * P
    werte = R.bits(R.block(seed, R.STRATEGIEN, (anzahl + 63) // 64))[:anzahl]
    tab = werte.astype(np.int8).reshape(N, S, P) * 2 - 1
    return np.moveaxis(tab, 2, 0).astype(np.int8)


def startlage(M: int, seed: int) -> int:
    return int(R.block(seed, R.STARTLAGE, 1)[0]) % (1 << M)


def zufallslagen(M: int, seed: int, start: int, n: int) -> np.ndarray:
    return (R.block(seed, R.ZUFALLSLAGE + start, n) % np.uint64(1 << M)).astype(np.int64)


def worte_je_runde(N: int, S: int) -> int:
    """64-Bit-Zahlen je Runde für die Gleichstände: ein Bit je Person (S = 2), sonst 16 Bit je Strategie."""
    return (N + 63) // 64 if S == 2 else (N * S + 3) // 4


def _muenzen(N: int, seed: int, start: int, n: int) -> np.ndarray:
    """Je Runde und Person +1.0 oder -1.0 (entscheidet Gleichstände bei S = 2)."""
    w = worte_je_runde(N, 2)
    z = R.block(seed, R.GLEICHSTAND + start * w, n * w).reshape(n, w)
    return R.bits(z)[:, :N] * 2.0 - 1.0


def _wuerfel(N: int, S: int, seed: int, start: int, n: int) -> np.ndarray:
    """Je Runde, Person und Strategie eine Zahl k / 65536 mit 16-Bit-Zahl k, also in [0, 1) (entscheidet Gleichstände bei S > 2)."""
    w = worte_je_runde(N, S)
    z = R.block(seed, R.GLEICHSTAND + start * w, n * w).reshape(n, w)
    return (R.viertel(z)[:, : N * S].astype(np.float64) / 65536.0).reshape(n, N, S)


class _Zwei:
    """Zustand für S = 2: K = Punkte der zweiten minus Punkte der ersten Strategie (float32: nur ganze Zahlen weit unter 2^24)."""

    def __init__(self, tab: np.ndarray, seed: int):
        self.N = tab.shape[1]
        self.seed = seed
        a0, a1 = tab[:, :, 0].astype(np.float32), tab[:, :, 1].astype(np.float32)
        self.om = (a1 + a0) / 2                 # gemeinsamer Anteil beider Strategien
        self.xi = (a1 - a0) / 2                 # Unterschied: die Wahl ist om + sigma * xi
        self.basis = [int(v) for v in self.om.sum(axis=1)]
        self.xi_zeile = list(self.xi)
        self.xi2 = list(2.0 * self.xi)
        self.K = np.zeros(self.N, dtype=np.float32)

    def block(self, t0: int, mus: np.ndarray, zufall: bool, mu: int, maske: int):
        """Spielt len(mus) Runden. Liefert die Differenzen A, die Wahlen (Runden x Personen) und die Lage danach."""
        n = len(mus)
        muenze = _muenzen(self.N, self.seed, t0, n)
        sigma = np.empty((n, self.N), dtype=np.float32)
        K, basis, xi_zeile, xi2 = self.K, self.basis, self.xi_zeile, self.xi2
        add, subtract, copysign = np.add, np.subtract, np.copysign
        one = np.float32(1.0)
        A = [0] * n
        lagen = mus.tolist()
        for j in range(n):
            if not zufall:
                lagen[j] = mu
            m = lagen[j]
            zeile = sigma[j]
            add(K, muenze[j], out=zeile)        # K ist gerade, die Münze ±1: nie null
            copysign(one, zeile, out=zeile)
            a = basis[m] + int(xi_zeile[m].dot(zeile))
            A[j] = a
            if a < 0:                           # die Seite +1 ist die kleinere
                add(K, xi2[m], out=K)
                mu = ((mu << 1) | 1) & maske
            else:
                subtract(K, xi2[m], out=K)
                mu = (mu << 1) & maske
        lagen = np.array(lagen, dtype=np.int64)
        wahl = self.om[lagen] + sigma * self.xi[lagen]
        return np.array(A, dtype=np.int64), wahl, mu


class _Viele:
    """Zustand für S > 2: Punkte je Person und Strategie (float64, nur ganze Zahlen); die Zufallszahl (kleiner als 1) entscheidet nur Gleichstände."""

    def __init__(self, tab: np.ndarray, seed: int):
        P, N, S = tab.shape
        self.N, self.S, self.seed = N, S, seed
        self.tab = tab.reshape(P, N * S)
        self.zeile = list(self.tab)
        self.punkte = np.zeros((N, S))
        self.versatz = np.arange(N, dtype=np.int64) * S

    def block(self, t0: int, mus: np.ndarray, zufall: bool, mu: int, maske: int):
        n = len(mus)
        wuerfel = _wuerfel(self.N, self.S, self.seed, t0, n)
        gewaehlt = np.empty((n, self.N), dtype=np.int64)
        punkte, zeile, versatz = self.punkte, self.zeile, self.versatz
        flach = punkte.reshape(-1)
        add, subtract = np.add, np.subtract
        schlussel = np.empty_like(punkte)
        A = [0] * n
        lagen = mus.tolist()
        for j in range(n):
            if not zufall:
                lagen[j] = mu
            m = lagen[j]
            stelle = gewaehlt[j]
            add(punkte, wuerfel[j], out=schlussel)
            add(schlussel.argmax(axis=1), versatz, out=stelle)
            a = int(zeile[m].take(stelle).sum(dtype=np.int64))
            A[j] = a
            if a < 0:
                add(flach, zeile[m], out=flach)
                mu = ((mu << 1) | 1) & maske
            else:
                subtract(flach, zeile[m], out=flach)
                mu = (mu << 1) & maske
        lagen = np.array(lagen, dtype=np.int64)
        wahl = self.tab[lagen[:, None], gewaehlt]
        return np.array(A, dtype=np.int64), wahl, mu


def spiele(N: int, M: int, S: int, seed: int, zufallslage: bool = False, *, einlauf: int, messung: int,
           tabelle: np.ndarray | None = None, start: int | None = None) -> Lauf:
    """Ein Lauf: `einlauf` Runden ohne Zählen, danach `messung` Runden. `zufallslage`: die Lage wird je Runde gezogen statt aus dem
    echten Verlauf gebildet. `tabelle` (Form (2^M, N, S), Einträge ±1) und `start` (Lage vor der ersten Runde) ersetzen die aus dem Zufalls-Seed
    gezogenen Strategien und Startlage; gedacht für Handbeispiele in den Tests."""
    if N < 1 or N % 2 == 0:
        raise ValueError("N muss ungerade sein (sonst gibt es keine Minderheit)")
    if M < 1 or S < 2:
        raise ValueError("M >= 1 und S >= 2")
    tab = strategien(N, M, S, seed) if tabelle is None else np.asarray(tabelle, dtype=np.int8)
    zustand = _Zwei(tab, seed) if S == 2 else _Viele(tab, seed)
    maske = (1 << M) - 1
    mu = startlage(M, seed) if start is None else start
    A = np.empty(messung, dtype=np.int64)
    siege = np.zeros(N, dtype=np.int64)
    t = 0
    while t < einlauf + messung:
        ende = einlauf if t < einlauf else einlauf + messung
        n = min(BLOCK, ende - t)
        mus = zufallslagen(M, seed, t, n) if zufallslage else np.zeros(n, dtype=np.int64)
        a, wahl, mu = zustand.block(t, mus, zufallslage, mu, maske)
        if t >= einlauf:
            A[t - einlauf : t - einlauf + n] = a
            gewinner = np.where(a < 0, 1, -1)
            siege += (wahl == gewinner[:, None]).sum(axis=0)
        t += n
    return Lauf(A, siege, einlauf, messung)


def muenzwurf(N: int, seed: int, runden: int) -> np.ndarray:
    """Vergleich: N Personen werfen je Runde eine faire Münze. Liefert die Differenz A je Runde."""
    w = (N + 63) // 64
    z = R.block(seed, R.MUENZE, runden * w).reshape(runden, w)
    return 2 * R.bits(z)[:, :N].sum(axis=1, dtype=np.int64) - N


def einlauf_runden(M: int) -> int:
    """Runden ohne Zählen: je Lage mindestens EINLAUF_FAKTOR Runden, mindestens EINLAUF_MIN."""
    return max(C.EINLAUF_MIN, C.EINLAUF_FAKTOR * (1 << M))


def mess_runden(M: int) -> int:
    return max(C.MESS_MIN, C.MESS_FAKTOR * (1 << M))


def kennzahlen(lauf: Lauf, N: int) -> dict:
    """Schieflage <A²>/N (Münzwurf: 1), Gewinnquote (mittlerer Anteil der Personen auf der kleineren Seite) und Spanne der Einzelnen."""
    A = lauf.A.astype(np.float64)
    quote = lauf.siege / lauf.messung
    return {"vola": float(np.mean(A * A) / N), "quote": float(quote.mean()), "quote_min": float(quote.min()), "quote_max": float(quote.max())}
