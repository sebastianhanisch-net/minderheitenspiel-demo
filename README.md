# Minderheitenspiel – klüger als der Münzwurf? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-minderheitenspiel-demo.streamlit.app/)**

Ergänzung zur Reihe **Koordinationsspiele: von Gleichwahl bis Kaskade** für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Dort wollen alle
dasselbe wählen; hier will jede Person das Gegenteil der Mehrheit: Viele Personen wählen ohne Absprache eine von zwei Seiten (etwa zwei Strecken zur Arbeit), und
**die kleinere Seite gewinnt**. Gerechnet wird das Minderheitenspiel nach Challet und Zhang (1997). Die Demo fragt: **Verteilen sich Leute ohne Absprache besser als per Münzwurf?**
Hauptregler ist das **Gedächtnis M**: wie viele der letzten Gewinnerseiten die Personen für ihre Entscheidung heranziehen.

## Warum dieses Problem

Wer eine Strecke wählt, die alle wählen, verliert; wer ausweicht, gewinnt. Ohne Absprache bleibt nur die Erfahrung der letzten Tage. Die Frage ist, ob solche Erfahrungsregeln
die Seiten ausgleichen, so dass mehr Personen gewinnen, oder ob sie die Personen im Gleichschritt auf dieselbe Seite schicken. Der Vergleich ist der Münzwurf: jede Person wirft eine
faire Münze. Dafür ist die Schieflage (unten) genau 1.

## Befunde und Korrekturen gegenüber der Vormessung

Die Vormessung (`minderheitenspiel-planung/vormessung`) hatte andere Zufallsfolgen, ein anderes Maß (Varianz statt mittlerer quadrierter Differenz), 40 Zufalls-Seeds und eine andere Lauflänge. Die fünf
Aussagen der Vormessung bestätigen sich in der Richtung; einzelne Mediane liegen anders (M = 4: 1,70 in der Vormessung gegen 1,56 hier, M = 5: 0,37 gegen 0,28); bei M = 5 streut die Schieflage zwischen Zufalls-Seeds
am stärksten, der Median ist dort unsicher. Mit diesen Einschränkungen gegenüber der Vormessung:

* **Mehr Strategien schaden nicht überall:** bei M = 8 liegen 3 und 4 Strategien leicht unter 2 (Tabelle unten). Die Vormessung hatte nur „bei kleinem und mittlerem M“ behauptet.
* **Der wahre Verlauf ist fast egal, aber nicht ganz:** Mit zufällig gezogener Lage weicht der Median der Schieflage in 9 von 10 Werten von M um weniger als 10 % vom echten Verlauf ab. Belastbar (die 95-%-Bereiche der beiden Mediane überlappen nicht) ist der Unterschied nur bei M = 7 bis 10 (+9,4 %, +8,8 %, +7,2 %, +3,7 %). Bei M = 5 ist die Abweichung zwar größer als 10 %, aber nicht belastbar, weil die Zufalls-Seeds dort stark streuen.
* **Andere Lauflänge:** die Vormessung rechnete Einlauf max(2000, 100 · 2^M) und Messung max(4000, 100 · 2^M) Runden; die App rechnet Einlauf max(30 000, 30 · 2^M) und Messung max(10 000, 30 · 2^M). Bis M = 7 sind die Läufe der App also länger, ab M = 8 kürzer. Was das für die Werte heißt, steht unter „Prüfung des Einlaufs“.
* **Mehr Zufalls-Seeds:** 100 statt 40 je Zeile, dazu ein 95-%-Bereich des Medians (Rangbereich ohne Verteilungsannahme, bei 100 Seeds der 40. bis 61. Wert), damit sich Rauschen von Unterschieden trennen lässt.

## Modell

* **Spiel:** N Personen (ungerade), je Runde wählt jede Person eine Seite, +1 oder −1. Die kleinere Seite gewinnt; A ist die Differenz der Seiten und immer ungerade.
* **Strategien:** jede Person hat S zufällige Tabellen. Eine Tabelle nennt zu jeder der 2^M Lagen (den letzten M Gewinnerseiten) eine Seite. Sie ist einmal gezogen und bleibt fest.
* **Wahl:** jede Person spielt die Strategie mit den meisten Punkten (Gleichstand: Münze, in jeder Runde neu). Nach jeder Runde bekommt **jede** Strategie, auch die nicht gespielte,
  einen Punkt, wenn sie auf die Gewinnerseite gezeigt hätte, sonst einen Minuspunkt. Die Punkte starten bei null.
* **Schieflage:** ⟨A²⟩ / N im Mittel über die Messrunden. Beim Münzwurf ist sie genau 1 (Erwartungswert). Kleiner als 1: die Seiten sind im quadratischen Mittel ausgeglichener, in der Regel gewinnen dann auch mehr Personen (⟨A²⟩ und die Zahl der Gewinner können in einzelnen Läufen gegenläufig sein, dann aber nur knapp). Größer als 1: die Seiten sind häufiger stark ungleich besetzt.
* **Gewinner je Runde:** (N − |A|) / 2 Personen stehen auf der kleineren Seite. Beim Münzwurf ist ihr Anteil 1/2 − C(N−1, (N−1)/2) / 2^N, exakt (bei N = 101: 46,0 %).
* **Kenngröße α = 2^M / N:** Zahl der möglichen Lagen geteilt durch die Zahl der Personen.
* **Zufällige Lage (Schalter):** statt der echten letzten Gewinnerseiten wird in jeder Runde eine Lage gezogen, dieselbe für alle Personen und Strategien.

## Methodik

* **Zufall:** nur SplitMix64 (`mnh_rng.py`, Zählerform: das n-te Wort hängt nur vom Zufalls-Seed und n ab), in getrennten Abschnitten für Strategien, Startlage, zufällige Lage, Gleichstände und Münzwurf. Der Knopf „Neu würfeln“ der App wählt den Zufalls-Seed mit `random.randint` (nicht reproduzierbar; der Zufalls-Seed steht danach in der Adresszeile). Die Zufallsfolge und die Rechnung mit Ganzzahlen
  sind plattformunabhängig; die Messreihen wurden nur unter Windows gerechnet (Linux-Lauf: offen, `--check` mit Toleranz 1e-9).
* **Rechenkern:** für 2 Strategien wird je Person nur die Punktedifferenz der beiden Strategien geführt, je Runde ein Schritt über alle Personen in numpy; für 3 und 4 Strategien die Punkte
  selbst, Gleichstände zwischen Strategien entscheidet je Strategie eine 16-Bit-Zufallszahl. Es gibt keine neue Abhängigkeit (kein numba).
* **Lauflänge:** Einlauf max(30000, 30 · 2^M) Runden (nicht gezählt), danach Messung max(10000, 30 · 2^M) Runden. Gemessen wird immer in einem Lauf je Zufalls-Seed.
* **Messreihen:** je Zeile 100 Zufalls-Seeds (1 bis 100), angegeben ist der **Median** und das Band vom 10. bis 90. Perzentil über die Seeds
  (`tools/mnh_make_tables.py`, `mnh_tables.json`).
* **Zeiten** (ein Rechner, ein Kern, einzelne Läufe streuen; keine Aussage der Tests): Standardlauf (M = 6, 101 Personen, 2 Strategien: 40 000 Runden) etwa 0,7 s; M = 10 mit 101 Personen etwa 1,3 s; größte Einstellung (M = 10, 201 Personen, 4 Strategien: 61 440 Runden) bei gleichzeitiger Last durch andere Prozesse 3,7 bis 6,5 s. Die Messreihen (7 100 Läufe) rechnen auf 8 Prozessen je nach Last 21 bis 31 Minuten.

## Befunde (gemessen, keine Behauptungen)

Die Tabellen stammen aus `mnh_tables.json`; `tests/test_claims.py` vergleicht sie und einige Kernaussagen mit der README. 101 Personen, 2 Strategien, echter Verlauf, Median über 100 Zufalls-Seeds,
Münzwurf: Schieflage 1 und Gewinnquote 46,0 %.

**1. Gedächtnis (Schieflage, Münzwurf = 1):**

| M | 2^M / N | Schieflage (Median) | 10. bis 90. Perzentil | Seeds besser als Münzwurf | mittlere Gewinnquote (Median) | schlechteste bis beste Person (Median) |
|---|---|---|---|---|---|---|
| 1 | 0,02 | 8,73 | 5,65 bis 10,98 | 0 von 100 | 38,3 % | 24,7 % bis 50,0 % |
| 2 | 0,04 | 5,59 | 3,93 bis 7,23 | 0 von 100 | 40,4 % | 30,0 % bis 50,0 % |
| 3 | 0,08 | 3,11 | 2,42 bis 3,70 | 0 von 100 | 42,8 % | 35,5 % bis 50,0 % |
| 4 | 0,16 | 1,56 | 1,04 bis 2,04 | 8 von 100 | 44,9 % | 40,9 % bis 49,2 % |
| 5 | 0,32 | 0,28 | 0,11 bis 0,66 | 100 von 100 | 47,9 % | 43,3 % bis 50,1 % |
| 6 | 0,63 | 0,23 | 0,19 bis 0,26 | 100 von 100 | 48,1 % | 41,3 % bis 54,4 % |
| 7 | 1,27 | 0,39 | 0,34 bis 0,45 | 100 von 100 | 47,6 % | 41,7 % bis 53,6 % |
| 8 | 2,53 | 0,57 | 0,52 bis 0,62 | 100 von 100 | 47,1 % | 42,7 % bis 52,2 % |
| 9 | 5,07 | 0,74 | 0,69 bis 0,78 | 100 von 100 | 46,6 % | 43,5 % bis 50,6 % |
| 10 | 10,14 | 0,86 | 0,83 bis 0,90 | 100 von 100 | 46,3 % | 44,2 % bis 48,9 % |

Bei 101 Personen und 2 Strategien (Median über 100 Zufalls-Seeds) ist die Schieflage bei M = 1 bis 4 größer als beim Münzwurf (am größten bei M = 1: 8,73), bei M = 5 bis 10 kleiner. Am kleinsten ist sie bei M = 6 (0,23). An der Grenze (M = 4) liegt der Median über 1, doch in 8 von 100 Seeds ist die Schieflage kleiner als 1. Am stärksten streuen die Zufalls-Seeds bei M = 5, gemessen am Verhältnis von 90. zu 10. Perzentil (10. bis 90. Perzentil: 0,11 bis 0,66); dort ist auch der Median unsicher (95-%-Bereich 0,16 bis 0,40). Bei 101 Personen und 2 Strategien ist kleines Gedächtnis also **schlechter als Würfeln**, mittleres **deutlich besser**, und sehr großes nähert sich dem Münzwurf wieder an, ohne ihn bei M = 10 zu erreichen („klein“ und „groß“ hängen an 2^M / N, siehe 2.).

**2. Es zählt vor allem 2^M / N** (S = 2, echter Verlauf, Median der Schieflage je Gruppengröße):

| 2^M / N (Mittel der drei Gruppen) | 51 Personen | 101 Personen | 201 Personen | größter durch kleinsten |
|---|---|---|---|---|
| 0,08 | M = 2: 2,80 | M = 3: 3,11 | M = 4: 3,57 | 1,28 |
| 0,16 | M = 3: 1,42 | M = 4: 1,56 | M = 5: 1,66 | 1,16 |
| 0,32 | M = 4: 0,28 | M = 5: 0,28 | M = 6: 0,32 | 1,17 |
| 0,63 | M = 5: 0,23 | M = 6: 0,23 | M = 7: 0,23 | 1,02 |
| 1,27 | M = 6: 0,40 | M = 7: 0,39 | M = 8: 0,40 | 1,04 |
| 5,06 | M = 8: 0,74 | M = 9: 0,74 | M = 10: 0,75 | 1,02 |

Bei gleichem Gedächtnis, aber verschiedener Gruppengröße (Median der Schieflage für 51, 101 und 201 Personen):

| M | 51 | 101 | 201 | größter durch kleinsten |
|---|---|---|---|---|
| M = 6 | 0,40 | 0,23 | 0,32 | 1,75 |
| M = 7 | 0,57 | 0,39 | 0,23 | 2,51 |
| M = 8 | 0,74 | 0,57 | 0,40 | 1,83 |

Größter geteilt durch kleinsten Median der drei Gruppengrößen (51, 101, 201), nach 2^M / N geordnet: ≈ 0,08: 1,28; ≈ 0,16: 1,16; ≈ 0,32: 1,17; ≈ 0,63: 1,02; ≈ 1,27: 1,04; ≈ 5,06: 1,02. Am schlechtesten stimmen die drei bei kleinem 2^M / N überein (≈ 0,08: 1,28); ab 2^M / N ≈ 0,63 ist das Verhältnis höchstens 1,04. Bei gleichem Gedächtnis und verschiedenem N ist es dagegen M = 6: 1,75; M = 7: 2,51; M = 8: 1,83. Bei 2^M / N ≈ 0,32 streut ein Median so stark (95-%-Bereich mehr als 25 % breit), dass das Verhältnis dort unsicher ist. Die Aussage gilt für 2 Strategien und echten Verlauf; bei kleinem 2^M / N stimmen die drei Gruppengrößen nur ungefähr überein.

**3. Echter Verlauf oder zufällige Lage?** (101 Personen, 2 Strategien):

| M | echter Verlauf (Median, 95-%-Bereich) | zufällige Lage (Median, 95-%-Bereich) | Abweichung | belastbar |
|---|---|---|---|---|
| 1 | 8,73 (7,96 bis 9,13) | 8,43 (8,08 bis 8,86) | −3,4 % | nein |
| 2 | 5,59 (5,19 bis 5,88) | 5,75 (5,44 bis 5,88) | +2,8 % | nein |
| 3 | 3,11 (2,94 bis 3,24) | 3,20 (3,13 bis 3,26) | +2,6 % | nein |
| 4 | 1,56 (1,43 bis 1,63) | 1,53 (1,50 bis 1,61) | −1,6 % | nein |
| 5 | 0,28 (0,16 bis 0,40) | 0,31 (0,21 bis 0,42) | +13,3 % | nein |
| 6 | 0,23 (0,22 bis 0,23) | 0,23 (0,22 bis 0,23) | +0,3 % | nein |
| 7 | 0,39 (0,38 bis 0,40) | 0,42 (0,41 bis 0,43) | +9,4 % | ja |
| 8 | 0,57 (0,57 bis 0,58) | 0,62 (0,61 bis 0,64) | +8,8 % | ja |
| 9 | 0,74 (0,73 bis 0,75) | 0,79 (0,79 bis 0,80) | +7,2 % | ja |
| 10 | 0,86 (0,86 bis 0,87) | 0,90 (0,89 bis 0,90) | +3,7 % | ja |

Mit zufällig gezogener Lage weicht der Median der Schieflage in 9 von 10 Werten von M um weniger als 10 % vom echten Verlauf ab. Belastbar (die 95-%-Bereiche der beiden Mediane überlappen nicht) ist der Unterschied nur bei M = 7 bis 10 (+9,4 %, +8,8 %, +7,2 %, +3,7 %). Bei M = 5 ist die Abweichung zwar größer als 10 %, aber nicht belastbar, weil die Zufalls-Seeds dort stark streuen.

**4. Mehr Strategien** (101 Personen, Median der Schieflage):

| M | 2 Strategien | 3 Strategien | 4 Strategien |
|---|---|---|---|
| 2 | 5,59 | 12,55 | 18,78 |
| 4 | 1,56 | 4,40 | 6,65 |
| 6 | 0,23 | 0,82 | 1,69 |
| 8 | 0,57 | 0,55 | 0,56 |

Der Median der Schieflage wächst von 2 über 3 zu 4 Strategien bei M = 2, 4 und 6. Bei M = 8 wächst er nicht in allen drei Schritten (M = 8: 0,57, 0,55, 0,56); bei M = 8 liegen 3 und 4 Strategien sogar unter 2.

**5. Was haben die Einzelnen davon?** Bei 101 Personen und 2 Strategien liegt die mittlere Gewinnquote (Median über die Seeds) beim Münzwurf bei 46,0 %. Im Spiel ist sie am höchsten bei M = 6 (48,1 %, 2,1 Prozentpunkte darüber) und am niedrigsten bei M = 1 (38,3 %, 7,7 Prozentpunkte darunter); über dem Münzwurf liegt sie bei M = 5 bis 10. Der Gewinn im Mittel ist also klein: die Seiten werden ausgeglichener, aber es gewinnt nicht plötzlich eine große Mehrheit. Mit mehr Strategien kann die mittlere Gewinnquote deutlich tiefer liegen: 33,3 % bei M = 2 und 4 Strategien (12,7 Prozentpunkte unter dem Münzwurf). Die Spanne zwischen der schlechtesten und der besten Person ist auch bei bestem Gedächtnis groß (M = 6: 41,3 % bis 54,4 %, Median über die Seeds).

## Prüfung des Einlaufs

Der Einlauf ist eine Annahme, keine Selbstverständlichkeit: zu kurz gerechnet, stünde die Schieflage eines noch nicht eingelaufenen Spiels in der Tabelle. Geprüft wurde mit
100 Zufalls-Seeds (1 bis 100, Median der Schieflage; eine frühere Fassung mit 20 Seeds zeigte bei M = 5 und 101 Personen eine Abweichung von 13 %, die sich als Rauschen der wenigen Seeds herausstellte) mit dem Vierfachen des Einlaufs, jeweils gegen die Länge der App:

| N | M | S | Einlauf der App | vierfacher Einlauf | Abweichung |
|---|---|---|---|---|---|
| 101 | 2 | 2 | 5,591 | 5,537 | −1,0 % |
| 101 | 3 | 2 | 3,114 | 3,070 | −1,4 % |
| 101 | 4 | 2 | 1,557 | 1,525 | −2,1 % |
| 101 | 5 | 2 | 0,277 | 0,269 | −3,1 % |
| 101 | 6 | 2 | 0,225 | 0,219 | −2,9 % |
| 101 | 8 | 2 | 0,574 | 0,567 | −1,1 % |
| 101 | 10 | 2 | 0,865 | 0,861 | −0,4 % |
| 101 | 7 | 4 | 0,565 | 0,537 | −5,0 % |
| 51 | 4 | 2 | 0,276 | 0,288 | +4,1 % |
| 201 | 6 | 2 | 0,322 | 0,327 | +1,5 % |
| 201 | 8 | 2 | 0,403 | 0,401 | −0,5 % |

Und ganz ohne Einlauf:

| N | M | S | Einlauf der App | ohne Einlauf | Abweichung |
|---|---|---|---|---|---|
| 101 | 5 | 2 | 0,277 | 0,313 | +12,7 % |
| 101 | 6 | 2 | 0,225 | 0,266 | +18,0 % |
| 101 | 8 | 2 | 0,574 | 0,614 | +7,0 % |
| 101 | 10 | 2 | 0,865 | 0,867 | +0,3 % |
| 101 | 7 | 4 | 0,565 | 0,703 | +24,4 % |
| 201 | 8 | 2 | 0,403 | 0,478 | +18,7 % |

Mit dem Vierfachen des Einlaufs ändert sich der Median der Schieflage in den 11 geprüften Fällen um höchstens 5,0 % (am meisten bei N = 101, M = 7, S = 4); in 9 von 11 Fällen liegt er dabei etwas niedriger, der Wert der App also eher etwas zu hoch. Ganz ohne Einlauf wäre der Median in den 6 geprüften Fällen um bis zu 24,4 % höher (am meisten bei N = 101, M = 7, S = 4); ein Einlauf ist also nötig. Bei der Voreinstellung (M = 6) wären es +18,0 %. Die Messlänge ist mindestens 30 Runden je Lage und mindestens 10 000 Runden; ob das genügt, wurde nicht getrennt geprüft. Das gilt für diese Fälle, nicht für alle Einstellungen.

## Ehrliche Grenzen

* Nachgerechnet wird das Modell von Challet und Zhang, keine Verkehrsprognose: alle sehen dieselbe Vorgeschichte, die Strategien sind zufällig und fest, niemand lernt neue.
* Die Punkte für nicht gespielte Strategien tun so, als hätte die Strategie das Ergebnis nicht verändert; Menschen schätzen ihre eigene Wirkung anders ein.
* Ein Zufalls-Seed ist nur ein Fall: bei M = 5 (101 Personen) streuen die Zufalls-Seeds am stärksten (10. bis 90. Perzentil: 0,11 bis 0,66); dort ist auch der Median über 100 Seeds unsicher (95-%-Bereich 0,16 bis 0,40). Aussagen gelten für den Median, nicht für jeden Lauf.
* **Der Gewinn im Mittel ist klein:** bei 101 Personen und 2 Strategien liegt der Median der mittleren Gewinnquote höchstens 2,1 Prozentpunkte über dem Münzwurf (48,1 % gegen 46,0 %),
  nach unten bis 7,7 Prozentpunkte darunter (M = 1); mit mehr Strategien noch tiefer (33,3 % bei M = 2 und 4 Strategien). Einzelne Läufe und einzelne Personen liegen weiter auseinander. Der große Unterschied liegt in der Schieflage.
* Gemessen wurden die Gruppengrößen 51, 101 und 201, mit je anderen M (51: M = 2 bis 8, 101: M = 1 bis 10, 201: M = 3 bis 10), und höchstens 4 Strategien; 3 und 4 Strategien nur bei 101 Personen und M = 2, 4, 6, 8. Die Aussage „es zählt vor allem 2^M / N“ ist für diese drei Größen, 2 Strategien und echten Verlauf gemessen und stimmt dort ab 2^M / N ≈ 0,6 gut (Tabelle 2), bei kleinerem nur ungefähr.
* Der Einlauf ist nur an den in der Tabelle genannten Fällen geprüft.
* Laufzeit am Reglermaximum: siehe „Zeiten“ unter Methodik.

## Verifikation

* **Orakel** (`tests/test_oracle_minderheitenspiel.py`): das Spiel ein zweites Mal in reinem Python, Person für Person, mit eigener SplitMix64-Fassung und einzeln geführten Punkten je Strategie; verglichen werden
  alle Differenzen A und die Siege jeder Person, bitgleich, für 2, 3 und 4 Strategien, echten Verlauf und zufällige Lage, über Blockgrenzen und mehr als 64 Personen.
  Dazu der Münzwurf und die Gewinnquote des Münzwurfs gegen die Summe über die Binomialverteilung (Brüche).
* **Handrechnung** (`tests/test_algorithm.py`): drei Personen mit festen Strategien, Invarianten (A ungerade, Gewinnerzahl (N − |A|)/2), Randfälle (N = 1, gerades N, M = 1, M = 12), Blockgrößen.
* **Zufall** (`tests/test_rng.py`): SplitMix64 blockweise gegen Zahl für Zahl.
* **Verdikte, Presets, Layout, Abbildungen, AppTest, Footer, Laufzeit-Importe**; `tests/test_claims.py` vergleicht die Tabellen der Befunde und Kernaussagen mit `mnh_tables.json` und rechnet Stichproben neu. Zahlen im Fließtext stammen aus denselben Auswertungsfunktionen wie die App (`mnh_evaluation.py`, getestet in `tests/test_verdicts.py`).
* **Messreihen neu rechnen:** `python tools/mnh_make_tables.py --check` (21 bis 31 Minuten auf 8 Prozessen, je nach Last).
* 128 Tests; keine Mutationstests.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `mnh_algorithm.py` | Kern: das Spiel, Einlauf- und Messlänge, Kennzahlen, Münzwurf |
| `mnh_rng.py` | SplitMix64 blockweise |
| `mnh_evaluation.py` | Auswertung eines Laufs, exakter Münzwurf, Verdikte, Auswertung der Messreihen |
| `mnh_tables.json` | feste Messreihen |
| `tools/mnh_make_tables.py` | Messreihen rechnen und prüfen |
| `mnh_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `mnh_constants.py`, `mnh_presets.py`, `mnh_layout.py` | Regler, Presets, Permalink, fester Kopf |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `tests/` | Tests |

## Bewusst nicht umgesetzt

Lernen oder Evolution der Strategien, mehr als zwei Seiten, die El-Farol-Variante mit Schwelle, Gruppengrößen über 201, mehr als 4 Strategien, die Phasenübergang-Theorie im Detail,
PDF-Export.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly und NumPy.

## Literatur

Nur die Kurzfassungen (arXiv-Seiten) gelesen, nicht die Volltexte; die Zahlen dieser README sind eigene Messungen, keine der Arbeiten.

* D. Challet, Y.-C. Zhang: „Emergence of Cooperation and Organization in an Evolutionary Game“, arXiv:adap-org/9708006 (1997), doi 10.1016/S0378-4371(97)00419-6. Das Spiel.
* R. Savit, R. Manuca, R. Riolo: „Adaptive Competition, Market Efficiency, Phase Transitions and Spin-Glasses“, arXiv:adap-org/9712006 (1997). Untersucht nach der Kurzfassung einen Übergang
  in Abhängigkeit von der Größe des Strategienpools; die kritische Größe wächst mit N.
* A. Cavagna: „Irrelevance of memory in the minority game“, Phys. Rev. E 59, R3783 (1999), arXiv:cond-mat/9812215. Berichtet nach der Kurzfassung, dass die Merkmale des Spiels nicht am Gedächtnis hängen, solange alle dieselbe
  Information sehen; vergleichbar mit Befund 3, aber hier nicht mit den Methoden der Arbeit nachgerechnet.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Koordinationsspiele: von Gleichwahl bis Kaskade](https://sebastianhanisch.net/konzepte-koordinationsspiele.html).
