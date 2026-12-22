"""Zufall: SplitMix64 blockweise gegen die Zahl-für-Zahl-Fassung, und die Anordnung der Bits."""

import numpy as np

import mnh_rng as R

MASK = (1 << 64) - 1


def folge(seed, n):
    s, aus = seed, []
    for _ in range(n):
        s = (s + 0x9E3779B97F4A7C15) & MASK
        z = ((s ^ (s >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        aus.append(z ^ (z >> 31))
    return aus


def test_blockfolge_ist_splitmix64_zahl_fuer_zahl():
    for seed in (0, 1, 2026, MASK, 999999):
        assert R.block(seed, 5, 40).tolist() == folge(seed, 45)[5:]


def test_abschnitte_liegen_weit_auseinander():
    starts = [R.STRATEGIEN, R.STARTLAGE, R.ZUFALLSLAGE, R.GLEICHSTAND, R.MUENZE]
    assert all(b - a >= 1 << 40 for a, b in zip(starts, starts[1:]))


def test_bits_niedrigstes_zuerst_und_viertel():
    w = np.array([0b101, 1 << 63], dtype=np.uint64)
    b = R.bits(w)
    assert b[:4].tolist() == [1, 0, 1, 0] and b[63] == 0 and b[127] == 1 and b.shape == (128,)
    v = R.viertel(np.array([0x0004_0003_0002_0001], dtype=np.uint64))
    assert v.tolist() == [1, 2, 3, 4]
