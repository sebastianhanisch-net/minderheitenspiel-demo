"""Zufall nur über SplitMix64 (Zähler-Form): die Zahlen start..start+n-1 der Folge eines Zufalls-Seeds, blockweise in numpy.

Dieselben Folgen wie die SplitMix64-Klasse der anderen Demos, auf Windows und Linux bitgleich (nur Ganzzahlarithmetik). Getrennte
Verwendungen (Strategien, Startlage, Gleichstände, Münzwurf) liegen in weit auseinanderliegenden Abschnitten derselben Folge."""

import numpy as np

GAMMA = np.uint64(0x9E3779B97F4A7C15)
MASK = (1 << 64) - 1

# Abschnitte der Folge (Startzähler). Ein Lauf braucht je Abschnitt weit weniger als 2^40 Zahlen.
STRATEGIEN = 0
STARTLAGE = 1 << 40
ZUFALLSLAGE = 2 << 40
GLEICHSTAND = 3 << 40
MUENZE = 4 << 40


def block(seed: int, start: int, n: int) -> np.ndarray:
    """Die Zahlen start..start+n-1 der Folge zu `seed` (uint64)."""
    k = np.arange(start + 1, start + n + 1, dtype=np.uint64)
    z = np.uint64(seed & MASK) + k * GAMMA
    z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    return z ^ (z >> np.uint64(31))


def bits(worte: np.ndarray) -> np.ndarray:
    """Die Bits der 64-Bit-Zahlen als 0/1 (uint8), niedrigstes Bit zuerst, entlang der letzten Achse."""
    roh = worte.astype("<u8", copy=False).view(np.uint8)
    return np.unpackbits(roh, axis=-1, bitorder="little")


def viertel(worte: np.ndarray) -> np.ndarray:
    """Jede 64-Bit-Zahl als vier 16-Bit-Zahlen (niedrigste zuerst), entlang der letzten Achse."""
    return worte.astype("<u8", copy=False).view("<u2")
