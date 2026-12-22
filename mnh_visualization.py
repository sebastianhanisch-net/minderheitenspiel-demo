"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import math

import plotly.graph_objects as go

import mnh_constants as C

LOG_TICKS = [0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50]


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=340):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def _log_y(fig, werte, titel="Schieflage (Münzwurf = 1)"):
    """Logarithmische y-Achse; der Bereich folgt den gezeigten Werten (und der Münzwurflinie bei 1), damit kein Punkt, auch nicht „Ihr Lauf“, außerhalb liegt."""
    lo, hi = min(list(werte) + [1.0]) * 0.8, max(list(werte) + [1.0]) * 1.25
    ticks = [t for t in LOG_TICKS if lo <= t <= hi]
    fig.update_yaxes(type="log", tickvals=ticks, ticktext=[str(t).replace(".", ",") for t in ticks], title_text=titel, range=[math.log10(lo), math.log10(hi)])


def build_verlauf(zeit, muenze, n):
    """Differenz der beiden Seiten in den letzten Runden: Spiel gegen Münzwurf (beide Werte gerundet auf ganze Personen)."""
    x = list(range(1, len(zeit) + 1))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=list(muenze), mode="lines", line=dict(color=C.COLOR_MUENZE, width=1.5), name="Münzwurf",
                             hovertemplate="Runde %{x}: %{y}<extra>Münzwurf</extra>"))
    fig.add_trace(go.Scatter(x=x, y=list(zeit), mode="lines", line=dict(color=C.COLOR_SPIEL, width=1.8), name="Spiel mit Strategien",
                             hovertemplate="Runde %{x}: %{y}<extra>Spiel</extra>"))
    fig.update_xaxes(title_text=f"die letzten {len(zeit)} Runden")
    fig.update_yaxes(title_text="Seite A minus Seite B (Personen)", range=[-n, n], zeroline=True)
    return _base(fig)


def build_verteilung(verteilung, muenze, n):
    """Wie oft standen k Personen auf der einen Seite? Spiel (Balken) gegen Münzwurf (Linie, exakt)."""
    ks = list(range(n + 1))
    fig = go.Figure()
    fig.add_trace(go.Bar(x=ks, y=[100 * v for v in verteilung], marker_color=C.COLOR_SPIEL, name="Spiel mit Strategien",
                         hovertemplate="%{x} Personen: %{y:.2f} % der Runden<extra>Spiel</extra>"))
    fig.add_trace(go.Scatter(x=ks, y=[100 * v for v in muenze], mode="lines", line=dict(color=C.COLOR_MUENZE, width=2.5), name="Münzwurf (exakt)",
                             hovertemplate="%{x} Personen: %{y:.2f} %<extra>Münzwurf</extra>"))
    fig.update_xaxes(title_text="Personen auf Seite A")
    fig.update_yaxes(title_text="Anteil der Runden (%)")
    return _base(fig)


def _band(fig, rs, farbe, name):
    xs = [r["m"] for r in rs]
    fig.add_trace(go.Scatter(x=xs + xs[::-1], y=[r["p90"] for r in rs] + [r["p10"] for r in rs][::-1], fill="toself", fillcolor=farbe.replace(")", ",0.16)").replace("rgb", "rgba"),
                             line=dict(width=0), hoverinfo="skip", showlegend=False))
    return xs


def _farbe(hexfarbe: str) -> str:
    h = hexfarbe.lstrip("#")
    return f"rgb({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)})"


def build_gedaechtnis(rs, lauf_m=None, lauf_vola=None):
    """Median der Schieflage über das Gedächtnis M, Band 10 bis 90 % der Zufalls-Seeds, Münzwurf als Linie bei 1; optional der Lauf der App."""
    fig = go.Figure()
    xs = _band(fig, rs, _farbe(C.COLOR_SPIEL), "Band")
    fig.add_trace(go.Scatter(x=xs, y=[r["median"] for r in rs], mode="lines+markers", line=dict(color=C.COLOR_SPIEL, width=3), name="Median (Band: 10 bis 90 %)",
                             hovertemplate="M = %{x}: %{y:.2f}<extra></extra>"))
    fig.add_hline(y=1, line=dict(color=C.COLOR_MUENZE, dash="dash"), annotation_text="Münzwurf", annotation_position="top left")
    if lauf_m is not None:
        fig.add_trace(go.Scatter(x=[lauf_m], y=[lauf_vola], mode="markers", marker=dict(color="#000000", size=11, symbol="diamond"), name="Ihr Lauf",
                                 hovertemplate="M = %{x}: %{y:.2f}<extra>Ihr Lauf</extra>"))
    fig.update_xaxes(title_text="Gedächtnis M (letzte Gewinnerseiten)", dtick=1)
    _log_y(fig, [r["p10"] for r in rs] + [r["p90"] for r in rs] + ([lauf_vola] if lauf_m is not None else []))
    return _base(fig)


def build_alpha(rn, lauf_alpha=None, lauf_vola=None):
    """Median der Schieflage über α = 2^M / N für drei Gruppengrößen; Münzwurf bei 1; optional der Lauf der App."""
    fig = go.Figure()
    for n, rs in rn.items():
        fig.add_trace(go.Scatter(x=[r["alpha"] for r in rs], y=[r["median"] for r in rs], mode="lines+markers", line=dict(color=C.COLOR_N[n], width=2.5), name=f"{n} Personen",
                                 customdata=[r["m"] for r in rs], hovertemplate="M = %{customdata}, α = %{x:.2f}: %{y:.2f}<extra>" + f"{n} Personen</extra>"))
    fig.add_hline(y=1, line=dict(color=C.COLOR_MUENZE, dash="dash"), annotation_text="Münzwurf", annotation_position="top left")
    if lauf_alpha is not None:
        fig.add_trace(go.Scatter(x=[lauf_alpha], y=[lauf_vola], mode="markers", marker=dict(color="#000000", size=11, symbol="diamond"), name="Ihr Lauf",
                                 hovertemplate="α = %{x:.2f}: %{y:.2f}<extra>Ihr Lauf</extra>"))
    fig.update_xaxes(type="log", title_text="α = 2^M / N (Lagen je Person)", tickvals=[0.03, 0.1, 0.3, 1, 3, 10],
                     ticktext=["0,03", "0,1", "0,3", "1", "3", "10"])
    _log_y(fig, [r["median"] for rs in rn.values() for r in rs] + ([lauf_vola] if lauf_alpha is not None else []))
    return _base(fig)


def build_zufall(echt, zuf):
    """Median der Schieflage über M: echter Verlauf gegen zufällig gezogene Lage (N = 101, 2 Strategien)."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[r["m"] for r in echt], y=[r["median"] for r in echt], mode="lines+markers", line=dict(color=C.COLOR_SPIEL, width=3), name="echter Verlauf",
                             hovertemplate="M = %{x}: %{y:.2f}<extra>echter Verlauf</extra>"))
    fig.add_trace(go.Scatter(x=[r["m"] for r in zuf], y=[r["median"] for r in zuf], mode="lines+markers", line=dict(color="#4c78a8", width=2, dash="dot"), name="zufällige Lage",
                             hovertemplate="M = %{x}: %{y:.2f}<extra>zufällige Lage</extra>"))
    fig.add_hline(y=1, line=dict(color=C.COLOR_MUENZE, dash="dash"), annotation_text="Münzwurf", annotation_position="top left")
    fig.update_xaxes(title_text="Gedächtnis M", dtick=1)
    _log_y(fig, [r["median"] for r in echt] + [r["median"] for r in zuf])
    return _base(fig)


def build_strategien(rs_je_s):
    """Median der Schieflage über M für 2, 3 und 4 Strategien je Person (N = 101)."""
    fig = go.Figure()
    for s, rs in rs_je_s.items():
        fig.add_trace(go.Scatter(x=[r["m"] for r in rs], y=[r["median"] for r in rs], mode="lines+markers", line=dict(color=C.COLOR_S[s], width=2.5), name=f"{s} Strategien",
                                 hovertemplate="M = %{x}: %{y:.2f}<extra>" + f"{s} Strategien</extra>"))
    fig.add_hline(y=1, line=dict(color=C.COLOR_MUENZE, dash="dash"), annotation_text="Münzwurf", annotation_position="top left")
    fig.update_xaxes(title_text="Gedächtnis M", dtick=2)
    _log_y(fig, [r["median"] for rs in rs_je_s.values() for r in rs])
    return _base(fig)
