"""Rechnet die festen Messreihen neu und schreibt mnh_tables.json.

    python tools/mnh_make_tables.py            # neu rechnen und schreiben
    python tools/mnh_make_tables.py --check    # neu rechnen und mit der Datei vergleichen (nichts schreiben)
    python tools/mnh_make_tables.py --workers 4

Je Zeile (N, M, S, Lage) ein Lauf für jeden der 40 Zufalls-Seeds in `SWEEP_SEEDS`, mit der Lauflänge der App (`einlauf_runden`, `mess_runden`).
Je Lauf gespeichert: Schieflage <A²>/N, mittlere Gewinnquote, kleinste und größte Gewinnquote einer Person. Dazu die Prüfung des Einlaufs
(Läufe mit dem Vierfachen des Einlaufs, 20 Zufalls-Seeds). Alles Ganzzahlarithmetik und exakt darstellbare Zahlen: auf Windows und Linux bitgleich."""

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import mnh_algorithm as A  # noqa: E402
import mnh_constants as C  # noqa: E402

TABELLEN = ROOT / "mnh_tables.json"


def zeile(auftrag) -> list:
    """Ein Lauf: (N, M, S, zufallslage, seed, einlauf_faktor) -> [Schieflage, Quote, kleinste Quote, größte Quote]. Der Faktor 0 heißt: kein Einlauf."""
    N, M, S, zufall, seed, faktor = auftrag
    lauf = A.spiele(N, M, S, seed, zufall, einlauf=faktor * A.einlauf_runden(M), messung=A.mess_runden(M))
    k = A.kennzahlen(lauf, N)
    return [round(k["vola"], 9), round(k["quote"], 9), round(k["quote_min"], 9), round(k["quote_max"], 9)]


def aufgaben() -> list:
    """Alle Läufe als (Schlüssel, Auftrag); der Schlüssel sagt, wohin das Ergebnis gehört."""
    auf = []
    for N, ms in C.M_JE_N.items():
        for M in ms:
            auf += [(("n", N, M), (N, M, 2, False, s, 1)) for s in C.SWEEP_SEEDS]
    for M in C.M_JE_N[101]:
        auf += [(("zufall", 101, M), (101, M, 2, True, s, 1)) for s in C.SWEEP_SEEDS]
    for S in C.S_TABELLE:
        for M in C.M_JE_S:
            auf += [(("s", S, M), (101, M, S, False, s, 1)) for s in C.SWEEP_SEEDS]
    for N, M, S in C.EINLAUF_PRUEFUNG:
        auf += [(("einlauf", N, M, S, "regel"), (N, M, S, False, s, 1)) for s in C.EINLAUF_SEEDS]
        auf += [(("einlauf", N, M, S, "lang"), (N, M, S, False, s, C.EINLAUF_VERLAENGERUNG)) for s in C.EINLAUF_SEEDS]
    for N, M, S in C.EINLAUF_OHNE:
        auf += [(("einlauf", N, M, S, "ohne"), (N, M, S, False, s, 0)) for s in C.EINLAUF_SEEDS]
    return auf


def kosten(auftrag) -> int:
    N, M, S, _, _, faktor = auftrag
    return (faktor * A.einlauf_runden(M) + A.mess_runden(M)) * N * S


def rechne(workers: int) -> dict:
    t0 = time.time()
    auf = sorted(aufgaben(), key=lambda a: -kosten(a[1]))        # teuerste zuerst: gleichmäßigere Auslastung
    with ProcessPoolExecutor(max_workers=workers) as pool:
        erg = list(pool.map(zeile, [a for _, a in auf], chunksize=1))
    roh: dict = {}
    for (schluessel, auftrag), z in zip(auf, erg):
        roh.setdefault(schluessel, {})[auftrag[4]] = z
    geordnet = {k: [roh[k][s] for s in sorted(roh[k])] for k in roh}
    aus = {"einstellung": {"einlauf_min": C.EINLAUF_MIN, "einlauf_faktor": C.EINLAUF_FAKTOR, "mess_min": C.MESS_MIN, "mess_faktor": C.MESS_FAKTOR,
                           "seeds": len(C.SWEEP_SEEDS), "einlauf_verlaengerung": C.EINLAUF_VERLAENGERUNG, "einlauf_seeds": len(C.EINLAUF_SEEDS)},
           "n": {}, "zufall": {}, "s": {}, "einlauf": []}
    for N, ms in C.M_JE_N.items():
        aus["n"][str(N)] = {str(M): geordnet[("n", N, M)] for M in ms}
    aus["zufall"]["101"] = {str(M): geordnet[("zufall", 101, M)] for M in C.M_JE_N[101]}
    for S in C.S_TABELLE:
        aus["s"][str(S)] = {str(M): geordnet[("s", S, M)] for M in C.M_JE_S}
    for N, M, S in C.EINLAUF_PRUEFUNG:
        aus["einlauf"].append({"N": N, "M": M, "S": S, "regel": [z[0] for z in geordnet[("einlauf", N, M, S, "regel")]],
                               "lang": [z[0] for z in geordnet[("einlauf", N, M, S, "lang")]]})
    aus["ohne"] = [{"N": N, "M": M, "S": S, "regel": [z[0] for z in geordnet[("einlauf", N, M, S, "regel")]] if ("einlauf", N, M, S, "regel") in geordnet else None,
                    "ohne": [z[0] for z in geordnet[("einlauf", N, M, S, "ohne")]]} for N, M, S in C.EINLAUF_OHNE]
    print(f"{len(auf)} Läufe in {time.time() - t0:.0f} s", flush=True)
    return aus


def abweichungen(neu, alt, pfad="", rel=1e-9) -> list:
    if isinstance(neu, dict) and isinstance(alt, dict):
        if set(neu) != set(alt):
            return [f"{pfad}: Schlüssel {sorted(set(neu) ^ set(alt))}"]
        return [f for k in neu for f in abweichungen(neu[k], alt[k], f"{pfad}/{k}", rel)]
    if isinstance(neu, list) and isinstance(alt, list):
        if len(neu) != len(alt):
            return [f"{pfad}: Länge {len(neu)} statt {len(alt)}"]
        return [f for i, (a, b) in enumerate(zip(neu, alt)) for f in abweichungen(a, b, f"{pfad}/{i}", rel)]
    if isinstance(neu, float) and isinstance(alt, (int, float)):
        return [] if abs(neu - alt) <= rel * max(1.0, abs(alt)) else [f"{pfad}: {neu} statt {alt}"]
    return [] if neu == alt else [f"{pfad}: {neu} statt {alt}"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    neu = json.loads(json.dumps(rechne(args.workers)))
    if args.check:
        alt = json.loads(TABELLEN.read_text(encoding="utf-8"))
        fehler = abweichungen(neu, alt)
        print("\n".join(fehler[:20]))
        print(f"GESAMT: {len(fehler)} Abweichungen")
        return 1 if fehler else 0
    TABELLEN.write_text(json.dumps(neu, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print(f"geschrieben: {TABELLEN.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
