"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets."""

# Regler. Kosten am Maximum (N = 201, M = 10, S = 4): 2 · 30 · 2^10 = 61 440 Runden, je Runde eine Handvoll numpy-Aufrufe über N · S Zahlen (Zeiten: README).
N_MIN, N_MAX, N_STEP, DEFAULT_N = 21, 201, 10, 101      # ungerade Zahlen: 21, 31, ..., 201 (bei gerader Zahl gäbe es Gleichstände der Seiten)
M_MIN, M_MAX, DEFAULT_M = 1, 10, 6                      # Gedächtnis: so viele der letzten Gewinnerseiten kennt jede Strategie
S_MIN, S_MAX, DEFAULT_S = 2, 4, 2                       # Strategien je Person
SEED_MAX, DEFAULT_SEED = 999999, 7

# Länge eines Laufs: Einlauf (nicht gezählt) und Messung, je nach Zahl der Lagen P = 2^M: je Lage mindestens 30 Runden. Die Untergrenzen tragen die
# kleinen M, bei denen das System langsam einläuft (M = 5 bei N = 101). Wie genau das ist, steht in README und Tabelle (Prüfung des Einlaufs).
EINLAUF_MIN, EINLAUF_FAKTOR = 30000, 30
MESS_MIN, MESS_FAKTOR = 10000, 30
ZEIT_RUNDEN = 200                                       # so viele Runden zeigt das Bild des Verlaufs

# Feste Messreihen (tools/mnh_make_tables.py)
SWEEP_SEEDS = tuple(range(1, 101))                      # 100 Zufalls-Seeds je Zeile
EINLAUF_SEEDS = tuple(range(1, 101))                    # Einlauf-Prüfung: 100 Zufalls-Seeds
N_TABELLE = (51, 101, 201)
M_JE_N = {51: tuple(range(2, 9)), 101: tuple(range(1, 11)), 201: tuple(range(3, 11))}
S_TABELLE = (3, 4)
M_JE_S = (2, 4, 6, 8)
EINLAUF_PRUEFUNG = ((101, 2, 2), (101, 3, 2), (101, 4, 2), (101, 5, 2), (101, 6, 2), (101, 8, 2), (101, 10, 2), (101, 7, 4), (51, 4, 2), (201, 6, 2), (201, 8, 2))   # (N, M, S)
EINLAUF_VERLAENGERUNG = 4                               # Gegenprobe mit dem Vierfachen des Einlaufs
EINLAUF_OHNE = ((101, 5, 2), (101, 6, 2), (101, 8, 2), (101, 10, 2), (101, 7, 4), (201, 8, 2))   # Gegenprobe ganz ohne Einlauf (N, M, S); jeder Fall steht auch in EINLAUF_PRUEFUNG
ALPHA_GRUPPEN = (((51, 2), (101, 3), (201, 4)), ((51, 3), (101, 4), (201, 5)), ((51, 4), (101, 5), (201, 6)), ((51, 5), (101, 6), (201, 7)),
                 ((51, 6), (101, 7), (201, 8)), ((51, 8), (101, 9), (201, 10)))   # (N, M) mit fast gleichem 2^M / N
GLEICH = 0.10                                           # Schieflage innerhalb von ±10 % des Münzwurfs (= 1) gilt als gleichauf

COLOR_SPIEL = "#2F6B65"
COLOR_MUENZE = "#c0504d"
COLOR_BAND = "rgba(47,107,101,0.18)"
COLOR_N = {51: "#7b5aa6", 101: "#2F6B65", 201: "#B8860B"}
COLOR_S = {2: "#2F6B65", 3: "#4c78a8", 4: "#a0522d"}

PRESET_STANDARD = "Voreinstellung (Gedächtnis 6)"
PRESET_WENIG = "Zu wenig Gedächtnis (2)"
PRESET_VIEL = "Sehr viel Gedächtnis (10)"
PRESET_STRATEGIEN = "Vier Strategien je Person"
PRESET_ZUFALL = "Zufällige Lage statt Verlauf"


def _preset(m=DEFAULT_M, n=DEFAULT_N, s=DEFAULT_S, zufall=False, seed=DEFAULT_SEED):
    return {"m": m, "n": n, "s": s, "zufall": zufall, "seed": seed}


PRESETS = {
    PRESET_STANDARD: _preset(),
    PRESET_WENIG: _preset(m=2),
    PRESET_VIEL: _preset(m=10),
    PRESET_STRATEGIEN: _preset(s=4),
    PRESET_ZUFALL: _preset(zufall=True),
}
PRESET_HELP = {
    PRESET_STANDARD: "101 Personen, jede kennt die letzten 6 Gewinnerseiten und hat 2 Strategien. In den Messreihen unten ist das einer der besten Werte.",
    PRESET_WENIG: "Wer sich nur die letzten 2 Tage merkt, wählt sehr gleichförmig: Die Seiten sind viel stärker ungleich besetzt als beim Münzwurf.",
    PRESET_VIEL: "Mit 10 Tagen Gedächtnis nähert sich das Ergebnis dem Münzwurf wieder an. Rechnet etwas länger.",
    PRESET_STRATEGIEN: "Jede Person hat 4 statt 2 Strategien zur Auswahl. Mehr Auswahl macht es hier schlechter.",
    PRESET_ZUFALL: "Statt der echten letzten Gewinnerseiten bekommt jede Strategie eine zufällig gezogene Lage vorgelegt. Das Ergebnis ist ähnlich.",
}
