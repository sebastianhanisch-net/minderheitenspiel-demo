"""Minderheitenspiel – klüger als der Münzwurf? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Viele Personen wählen ohne Absprache eine von zwei Seiten, die kleinere Seite gewinnt (Modell nach Challet und Zhang 1997). Die Demo fragt, ob sich
Personen mit einfachen Erfahrungsregeln besser verteilen als per Münzwurf, und wie viel Gedächtnis dafür gut ist.

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import mnh_constants as C
import mnh_evaluation as ev
from mnh_layout import dunkles_design, kopf_css
from mnh_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from mnh_visualization import build_alpha, build_gedaechtnis, build_strategien, build_verlauf, build_verteilung, build_zufall

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Minderheitenspiel – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner="Das Spiel läuft …", max_entries=16)
def _lauf(settings):
    return ev.analyse(settings)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in mnh_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🚪 Minderheitenspiel – klüger als der Münzwurf?")
st.markdown(
    """
Jeden Tag wählen viele Personen **ohne Absprache** eine von zwei Seiten, etwa zwei Strecken zur Arbeit. **Wer auf der kleineren Seite steht, gewinnt.**
Die Frage dieser Demo: **Verteilen sich die Personen besser als per Münzwurf, wenn jede nach den Erfahrungen der letzten Tage entscheidet?**
Hauptregler ist das **Gedächtnis**: wie viele der letzten Gewinnerseiten die Personen für ihre Entscheidung heranziehen.

Wer zuerst ohne Fachwörter lesen will, öffnet **💬 In einfachen Worten**. Weiter unten: **Messreihen über viele Zufalls-Seeds** (🔬), **🚧 Wo die Annahmen enden** und **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/minderheitenspiel-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Stellen Sie sich zwei Strecken zur Arbeit vor. Jeden Morgen wählt jede Person eine davon, ohne sich abzusprechen, und wer auf der **leereren** Strecke fährt, hat gewonnen. Jede Person hat ein paar einfache Regeln der Art: Wenn zuletzt diese Seite gewonnen hat, nimm jene. Sie folgt der Regel, die sich bisher am besten bewährt hat.

Die Demo vergleicht das mit dem Münzwurf und zeigt, dass es auf das Gedächtnis ankommt: Bei 101 Personen mit je zwei solchen Regelsätzen werden mit sehr kurzem Gedächtnis die beiden Seiten viel ungleicher als beim Würfeln, mit mittlerem deutlich ausgeglichener. Gerechnet wird ein Modell, keine Verkehrsprognose.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/minderheitenspiel-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert das Minderheitenspiel", expanded=True):
    st.markdown(
        """
1. **N Personen** (eine ungerade Zahl, damit es nie unentschieden steht) wählen gleichzeitig Seite A oder Seite B. Die Seite mit **weniger** Personen gewinnt.
2. Jede Person hat **S Strategien**. Eine Strategie ist eine feste Tabelle: „Wenn die letzten *M* Gewinnerseiten so waren, wähle Seite A (oder B)“.
   Die Tabellen werden einmal zufällig gezogen (Zufalls-Seed) und ändern sich nie. **M ist das Gedächtnis.**
3. Jede Person spielt die Strategie mit den meisten Punkten. Nach jedem Tag bekommt **jede** Strategie einen Punkt, wenn sie die Gewinnerseite gezeigt hätte,
   sonst einen Minuspunkt, auch die nicht gespielten. Bei Punktgleichstand entscheidet eine Münze.
4. **Vergleich Münzwurf:** Würfelt jede Person, ist die Differenz der beiden Seiten im Mittel so groß, dass die **Schieflage 1** ist
   (mittlere quadrierte Differenz geteilt durch N). **Kleiner als 1** heißt: die Seiten sind im quadratischen Mittel ausgeglichener, in der Regel gewinnen dann auch mehr Personen. **Größer als 1:** die Seiten sind häufiger stark ungleich besetzt.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    m = st.slider("Gedächtnis M (letzte Gewinnerseiten)", *bounds("m_slider"), key="m_slider",
                  help="Wie viele der letzten Gewinnerseiten jede Strategie kennt. Es gibt 2^M mögliche Lagen, zu jeder nennt die Strategie eine Seite.")
    st.markdown("**Weitere Einstellungen**")
    n = st.slider("Personen N (ungerade)", *bounds("n_slider"), key="n_slider", step=C.N_STEP,
                  help="Wie viele Personen mitspielen. Es sind nur ungerade Zahlen möglich: bei gerader Zahl könnte es unentschieden stehen.")
    s = st.slider("Strategien je Person S", *bounds("s_slider"), key="s_slider", help="Wie viele zufällige Strategien jede Person zur Auswahl hat.")
    zufall = st.toggle("Lage zufällig ziehen statt echtem Verlauf", key="zufall_toggle",
                       help="Aus: die Strategien bekommen die tatsächlich letzten Gewinnerseiten. An: in jeder Runde wird eine Lage gezogen, dieselbe für alle.")
    seed = st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neu würfeln", width="stretch", on_click=randomize_seed)

sync_query_params({"m_slider": int(m), "n_slider": int(n), "s_slider": int(s), "zufall_toggle": bool(zufall), "seed_input": int(seed)})

settings = ev.Settings(int(m), int(n), int(s), bool(zufall), int(seed))
e = _lauf(settings)
q0 = ev.muenz_quote(settings.n)

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
c1, c2, c3 = st.columns(3)
# Delta immer als „mein Wert minus Referenz“; die Farbe regelt delta_color (Vorzeichen-Falle, DEMO-PLAYBOOK §2).
c1.metric("Schieflage (Münzwurf = 1)", ev.komma(e.vola), delta=f"{ev.komma(e.vola - 1)} gegen Münzwurf", delta_color="inverse",
          help="Mittlere quadrierte Differenz der beiden Seiten, geteilt durch die Zahl der Personen. Kleiner ist meist besser: die Seiten sind im quadratischen Mittel ausgeglichener.")
c2.metric("Gewinner je Runde", ev.komma(e.gewinner, 1), delta=f"{ev.komma(e.gewinner - settings.n * q0, 1)} gegen Münzwurf", delta_color="normal",
          help=f"Im Mittel so viele Personen stehen auf der kleineren Seite. Beim Münzwurf: {ev.komma(settings.n * q0, 1)}. Mehr als {(settings.n - 1) // 2} ist unmöglich.")
c3.metric("Gewinnquote der Einzelnen", f"{ev.prozent(e.quote_min, 0)} bis {ev.prozent(e.quote_max, 0)}",
          help=f"Anteil der Runden, die die schlechteste und die beste Person gewonnen hat. Im Mittel: {ev.prozent(e.quote, 1)}; beim Münzwurf: {ev.prozent(q0, 1)}.")
st.caption(f"Gerechnet: {e.einlauf} Runden Einlauf (nicht gezählt), danach {e.runden} Runden Messung, ein Zufalls-Seed. Im Einlauf soll sich das Spiel auf seinen Dauerzustand einstellen (an einzelnen Fällen geprüft, siehe „Wo die Annahmen enden“).")

b1, b2 = st.columns(2)
with b1:
    st.markdown("**Differenz der beiden Seiten, letzte Runden**")
    st.plotly_chart(build_verlauf(e.zeit, e.muenze, settings.n), width="stretch", key="verlauf_chart")
    st.caption("0 heißt: beide Seiten gleich groß (bei ungerader Zahl nie ganz erreichbar, ±1 ist der beste Wert). Der Münzwurf nutzt dieselbe Personenzahl, aber eine Münze je Person.")
with b2:
    st.markdown("**Wie oft standen wie viele Personen auf Seite A?**")
    st.plotly_chart(build_verteilung(e.verteilung, ev.muenz_verteilung(settings.n), settings.n), width="stretch", key="verteilung_chart")
    st.caption("Je schmaler und höher der Berg um die Mitte, desto ausgeglichener die Seiten. Die rote Linie ist der Münzwurf, exakt aus der Binomialverteilung.")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Verteilen sich Leute ohne Absprache besser als per Münzwurf?")
art, text = ev.verdict_lauf(e.vola, e.quote, q0, settings.m, settings.n)
getattr(st, art)(text)

st.markdown("---")

# --- Messreihen ----------------------------------------------------------------------------------------------------------------------------

t = ev.tabellen()
einst = t["einstellung"]
seeds = einst["seeds"]
st.caption(f"Die Messreihen unten sind fest gerechnet ({seeds} Zufalls-Seeds je Zeile, Lauflänge wie oben; die Prüfung des Einlaufs unten ausgenommen) und hängen nicht von den Reglern ab. Nur „Ihr Lauf“ wird eingezeichnet.")

r101 = ev.reihe_n(t, 101)
st.subheader("🔬 Wie viel Gedächtnis ist gut?")
markiert = settings.n == 101 and settings.s == 2 and not settings.zufall
st.plotly_chart(build_gedaechtnis(r101, settings.m if markiert else None, e.vola if markiert else None), width="stretch", key="gedaechtnis_chart")
st.dataframe(
    [{"M": r["m"], "2^M / N": ev.komma(r["alpha"]), "Schieflage (Median)": ev.komma(r["median"]),
      "10 bis 90 %": f"{ev.komma(r['p10'])} bis {ev.komma(r['p90'])}", "Seeds besser als Münzwurf": f"{r['besser']} von {r['seeds']}"} for r in r101],
    width="stretch", hide_index=True, key="gedaechtnis_tabelle")
art, text = ev.verdict_gedaechtnis(r101)
getattr(st, art)(text)
st.caption("Der schwarze Rhombus ist Ihr Lauf, wenn er zur Reihe passt (101 Personen, 2 Strategien, echter Verlauf); er ist ein einzelner Zufalls-Seed und liegt oft neben dem Median.")

st.markdown("---")

st.subheader("🔬 Es zählt vor allem 2^M / N, nicht M allein")
rn = {n_: ev.reihe_n(t, n_) for n_ in C.N_TABELLE}
alpha_markiert = settings.s == 2 and not settings.zufall
st.plotly_chart(build_alpha(rn, (1 << settings.m) / settings.n if alpha_markiert else None, e.vola if alpha_markiert else None), width="stretch", key="alpha_chart")
gruppen = ev.alpha_gruppen(t)
gleiche = [ev.gleiches_m(t, m_) for m_ in (6, 7, 8)]
st.dataframe(
    [{"2^M / N": ev.komma(g["alpha"]), **{f"{n_} Personen": f"M = {m_}: {ev.komma(med)}" for (n_, m_), med in zip(g["gruppe"], g["mediane"])},
      "größter durch kleinsten": ev.komma(g["verhaeltnis"])} for g in gruppen],
    width="stretch", hide_index=True, key="alpha_tabelle")
art, text = ev.verdict_alpha(gruppen, gleiche)
getattr(st, art)(text)

st.markdown("---")

st.subheader("🔬 Muss man sich wirklich erinnern?")
echt, zuf = r101, ev.reihe_zufall(t)
st.plotly_chart(build_zufall(echt, zuf), width="stretch", key="zufall_chart")
vz = ev.zufall_vergleich(echt, zuf)
art, text = ev.verdict_zufall(vz)
getattr(st, art)(text)
st.caption("Zufällige Lage heißt: in jeder Runde wird statt der echten letzten Gewinnerseiten eine Lage gezogen, dieselbe für alle Personen und Strategien. Die vorgelegte Lage hat dann nichts mehr mit dem Spielverlauf zu tun; die Punkte der Strategien zählen weiter die echten Ergebnisse.")

st.markdown("---")

st.subheader("🔬 Mehr Strategien: besser oder schlechter?")
rs_je_s = {s_: ev.reihe_s(t, s_) for s_ in (2, 3, 4)}
st.plotly_chart(build_strategien(rs_je_s), width="stretch", key="strategien_chart")
sv = ev.strategien_vergleich(t)
st.dataframe(
    [{"M": m_, **{f"{s_} Strategien": ev.komma(x) for s_, x in zip((2, 3, 4), werte)}} for m_, werte in sv["med"].items()],
    width="stretch", hide_index=True, key="strategien_tabelle")
art, text = ev.verdict_strategien(sv)
getattr(st, art)(text)

st.markdown("---")

st.subheader("🔬 Was haben die Einzelnen davon?")
ez = ev.einzelne(r101, 101, ev.tiefste_quote(t))
st.dataframe(
    [{"M": r["m"], "mittlere Gewinnquote": ev.prozent(r["quote"], 1), "schlechteste Person": ev.prozent(r["q_min"], 1), "beste Person": ev.prozent(r["q_max"], 1)} for r in r101],
    width="stretch", hide_index=True, key="einzelne_tabelle")
art, text = ev.verdict_einzelne(ez)
getattr(st, art)(text)
st.caption(f"101 Personen, 2 Strategien, Median über {seeds} Zufalls-Seeds. Münzwurf: {ev.prozent(ez['muenze'], 1)}.")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
streut = max(r101, key=lambda r: r['p90'] / r['p10'])
ez_zeilen, ohne_zeilen = ev.einlauf_zeilen(t), ev.ohne_einlauf_zeilen(t)
_, einlauf_text = ev.verdict_einlauf(ez_zeilen, ohne_zeilen)
st.markdown(
    f"""
| Annahme | Was das bedeutet |
|---|---|
| **Das Modell ist keine Verkehrsprognose** | Gerechnet wird das Minderheitenspiel nach Challet und Zhang (1997). Im Modell kennt jede Person nur die letzten Gewinnerseiten und ändert ihre Strategien nie; ob echte Pendler anders handeln, sagt dieses Modell nicht. |
| **Alle sehen dieselbe Vorgeschichte** | Jede Strategie bekommt dieselbe Lage der letzten M Gewinnerseiten. Das gemeinsame Wissen ist Teil des Ergebnisses. |
| **Strategien sind fest und zufällig** | Niemand lernt neue Strategien, und die Tabellen sind zufällig, nicht klug entworfen. |
| **Punkte für jede Strategie, auch die nicht gespielte** | Dabei wird so getan, als hätte die Strategie das Ergebnis nicht verändert. Das gehört zum Modell, ist aber nicht, wie Menschen ihre eigene Wirkung einschätzen. |
| **Ein Zufalls-Seed ist nur ein Fall** | Bei M = {streut['m']} (101 Personen) streut die Schieflage zwischen Zufalls-Seeds am stärksten (10. bis 90. Perzentil: {ev.komma(streut['p10'])} bis {ev.komma(streut['p90'])}); dort ist auch der Median über {seeds} Seeds unsicher. Aussagen gelten für den Median, nicht für jeden Lauf. |
| **Der Einlauf ist endlich** | {einlauf_text} |
| **Der Gewinn im Mittel ist klein** | Bei 101 Personen und 2 Strategien liegt die mittlere Gewinnquote höchstens {ev.punkte(ez['beste']['quote'] - ez['muenze'])} über dem Münzwurf; die beste Person kommt bei M = {ez['beste']['m']} im Median auf {ev.prozent(ez['beste']['q_max'], 1)}. Groß ist der Unterschied in der Schieflage und nach unten bei zu wenig Gedächtnis oder mehr Strategien. |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/minderheitenspiel-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind $N$ Personen (ungerade), je $S$ Strategien und das Gedächtnis $M$; gesucht ist, wie schief die beiden Seiten im Dauerzustand sind.

| Symbol | Bedeutung |
|---|---|
| $N$, $M$, $S$ | Zahl der Personen, Gedächtnis, Strategien je Person |
| $\mu_t \in \{0,\dots,2^M-1\}$ | Lage vor Runde $t$: die letzten $M$ Gewinnerseiten als Zahl |
| $f_{i,s}(\mu) \in \{-1,+1\}$ | Seite, die Strategie $s$ der Person $i$ in der Lage $\mu$ wählt (zufällig gezogen, fest) |
| $U_{i,s}(t)$ | Punkte der Strategie $s$ der Person $i$ vor Runde $t$ |
| $A_t$ | Personen auf Seite $+1$ minus Personen auf Seite $-1$ in Runde $t$ |
| $w_t$ | Gewinnerseite in Runde $t$ |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/minderheitenspiel-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Runde $t$.** Person $i$ spielt $s_i(t) = \arg\max_s U_{i,s}(t)$ (bei Gleichstand entscheidet eine Münze) und wählt $a_i(t) = f_{i,s_i(t)}(\mu_t)$. Dann ist
$A_t = \sum_i a_i(t)$ (ungerade, wegen ungerader $N$), die kleinere Seite gewinnt: $w_t = -\operatorname{sign}(A_t)$.

**Punkte:** $U_{i,s}(t+1) = U_{i,s}(t) + f_{i,s}(\mu_t)\,w_t$ für **jede** Strategie. **Lage:** $\mu_{t+1}$ entsteht aus $\mu_t$, indem $w_t$ als neues letztes Bit angehängt und das älteste gestrichen wird.

**Schieflage.** $\dfrac{\langle A^2\rangle}{N}$, gemittelt über die Messrunden. Würfeln alle, sind die $a_i$ unabhängig und $\pm 1$ gleich wahrscheinlich, also $\langle A^2\rangle = N$ und die Schieflage genau $1$.

**Gewinner.** In Runde $t$ stehen $(N-|A_t|)/2$ Personen auf der kleineren Seite. Beim Münzwurf ist der Anteil der Gewinner $\tfrac12 - \binom{N-1}{(N-1)/2}\,2^{-N}$.

**Kenngröße.** $\alpha = 2^M/N$: Lagen je Person der Gruppe. Die Messreihen oben zeigen für 2 Strategien und echten Verlauf, dass die Schieflage vor allem von $\alpha$ abhängt (für drei Gruppengrößen; bei kleinem $\alpha$ nur ungefähr).

**Literatur** (nur Kurzfassungen, nicht die Volltexte gelesen).
D. Challet, Y.-C. Zhang: „Emergence of Cooperation and Organization in an Evolutionary Game“, arXiv:adap-org/9708006 (1997), doi 10.1016/S0378-4371(97)00419-6.
R. Savit, R. Manuca, R. Riolo: „Adaptive Competition, Market Efficiency, Phase Transitions and Spin-Glasses“, arXiv:adap-org/9712006 (1997).
A. Cavagna: „Irrelevance of memory in the minority game“, Phys. Rev. E 59, R3783 (1999), arXiv:cond-mat/9812215.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Koordinationsspiele: von Gleichwahl bis Kaskade](https://sebastianhanisch.net/konzepte-koordinationsspiele.html)."
)
