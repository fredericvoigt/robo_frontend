import random
import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ==============================
# Grundkonfiguration
# ==============================
st.set_page_config(page_title="Stock Simulation UI", layout="wide")
st.title("Stock Simulation – Provisorisches Frontend")

# ------------------------------
# Konfiguration / leicht anpassbar
# ------------------------------
# <- hier kannst du deine Ticker später einfach ändern
TICKERS = ["AAPL", "MSFT", "GOOG", "TSLA", "AMZN", "META", "NFLX"]


# ==============================
# Hilfsfunktionen
# ==============================
def get_to_test_and_labeled():
    """Liest aus der Session, welche Aktien 'to test' sind
    und welche (nicht 'to test') welches Label haben."""
    to_test_tickers = []
    labeled_tickers = {}

    for t in TICKERS:
        is_to_test = st.session_state.get(f"to_test_{t}", False)
        if is_to_test:
            to_test_tickers.append(t)
        else:
            # Nur relevant, wenn nicht "to test"
            label_value = st.session_state.get(f"label_{t}", None)
            labeled_tickers[t] = label_value

    return to_test_tickers, labeled_tickers


def all_required_labels_set(labeled_dict):
    """Check: alle Nicht-'to test'-Aktien haben Steigt/Fällt-Label."""
    for _, lbl in labeled_dict.items():
        if lbl not in ("Steigt", "Fällt"):
            return False
    return True


def confidence_score(num_estimated, frac_correct, total_tickers):
    """
    Dummy-Confidence-Formel:
    - steigt mit Anzahl geschätzter Aktien (Coverage)
    - steigt mit Anteil richtig geschätzter Aktien
    - liegt grob im Bereich [0.4, 1.0]
    """
    if total_tickers <= 0:
        return 0.4
    coverage = num_estimated / total_tickers  # 0..1
    base = coverage * frac_correct           # 0..1
    # leicht konkav, damit man den Abfall/Anstieg gut sieht
    score = 0.4 + 0.6 * (base ** 0.5)
    return score


# ==============================
# 1) Zeithorizont-Reiter
# ==============================
st.subheader("Zeithorizont")

timeframe = st.radio(
    "Zeitrahmen auswählen",
    options=["1min", "60min", "interday"],
    index=1,  # 60min vorselektiert
    horizontal=True,
)

st.write(f"Aktueller Zeithorizont: **{timeframe}**")

st.markdown("---")

# ==============================
# 2) Slider für Anzahl Zeitschritte (5–20, Schrittweite 1)
# ==============================
st.subheader("Historische Zeitschritte")

num_steps = st.slider(
    "Anzahl der letzten Zeitschritte",
    min_value=5,
    max_value=20,
    value=10,
    step=1,
    help="Bestimmt die Länge der angezeigten Zeitreihen (Random-Returns zwischen -1 und 1).",
)

# Container für die 3D-Confidence-Visualisierung (soll direkt unter dem Slider stehen)
confidence_container = st.container()

st.markdown("---")

# ==============================
# 3) Alle Aktien in einer großen Liste
#    Links: Verlauf; Rechts: To test + Label
# ==============================
st.subheader("Aktienübersicht")

st.caption(
    "Links siehst du die Dummy-Returns der letzten Zeitschritte (zufällig, -1 bis 1). "
    "Rechts kannst du entweder **'To test'** wählen oder ein Label **'Steigt' / 'Fällt'** vergeben."
)

for ticker in TICKERS:
    st.markdown(f"### {ticker}")

    col_chart, col_controls = st.columns([3, 2], gap="large")

    # ---- Links: Kursverlauf (Random-Returns) ----
    with col_chart:
        returns = [random.uniform(-1, 1) for _ in range(num_steps)]
        st.line_chart(returns, height=150)
        st.caption(f"{ticker} – letzte {num_steps} zufällige Returns (Demo).")

    # ---- Rechts: To test + Label ----
    with col_controls:
        to_test = st.checkbox(
            "To test",
            key=f"to_test_{ticker}",
            help="Wenn aktiv, wird diese Aktie nur beobachtet und nicht gelabelt.",
        )

        st.radio(
            "Entwicklung:",
            options=["Steigt", "Fällt"],
            key=f"label_{ticker}",
            horizontal=True,
            disabled=to_test,  # ausgegraut, wenn 'to test'
        )

    st.markdown("---")

# ==============================
# 4) 3D-Confidence: Score vs. Anzahl geschätzter Aktien vs. Anteil richtig
# ==============================
to_test_tickers, labeled_tickers = get_to_test_and_labeled()
num_to_test_current = len(to_test_tickers)
total_tickers = len(TICKERS)
num_estimated_current = total_tickers - num_to_test_current  # x-Achse-Aktuell

# Grid für die Surface
x_vals = list(range(0, total_tickers + 1))       # Anzahl geschätzter Aktien (0..N)
y_vals = [i / 20 for i in range(0, 21)]          # Anteil richtig (0..1 in 0.05er-Schritten)

Z = []  # Confidence-Werte
for frac_correct in y_vals:
    row = []
    for num_est in x_vals:
        row.append(confidence_score(num_est, frac_correct, total_tickers))
    Z.append(row)

# Linie für aktuelle Anzahl geschätzter Aktien:
line_y = y_vals
line_x = [num_estimated_current] * len(line_y)
line_z = [
    confidence_score(num_estimated_current, frac_correct, total_tickers)
    for frac_correct in line_y
]

with confidence_container:
    st.subheader("Confidence-Surface: Anzahl geschätzter Aktien × Anteil richtig → Score")

    surface = go.Surface(
        x=x_vals,
        y=y_vals,
        z=Z,
        colorscale="Viridis",
        opacity=0.9,
        showscale=True,
        colorbar=dict(title="Confidence"),
    )

    line = go.Scatter3d(
        x=line_x,
        y=line_y,
        z=line_z,
        mode="lines+markers",
        line=dict(width=6, color="red"),
        marker=dict(size=4, color="red"),
        name="Aktuelle Einstellung",
    )

    fig = go.Figure(data=[surface, line])

    fig.update_layout(
        scene=dict(
            xaxis_title="Anzahl geschätzter Aktien (nicht 'to test')",
            yaxis_title="Anteil richtig geschätzter Aktien",
            zaxis_title="Confidence-Score",
            xaxis=dict(nticks=total_tickers + 1),
            yaxis=dict(range=[0, 1]),
            zaxis=dict(range=[0.4, 1.0]),
        ),
        margin=dict(l=0, r=0, t=0, b=0),
        height=500,
    )

    st.plotly_chart(fig, use_container_width=True)

    st.caption(
        f"Aktuell hast du **{num_to_test_current}** Aktien in 'to test' und somit "
        f"**{num_estimated_current}** geschätzte Aktien. Die rote Kurve ist die "
        "Schnittlinie dieser Einstellung durch die Surface: Sie zeigt dir, wie der "
        "Confidence-Score verläuft, wenn sich der Anteil richtig geschätzter Aktien "
        "von 0 bis 100 % verändert."
    )

st.markdown("---")

# ==============================
# 5) Simulationsstart + Echte Werte anzeigen
# ==============================
st.subheader("Simulation starten")

all_labeled = all_required_labels_set(labeled_tickers)

if labeled_tickers and not all_labeled:
    st.warning(
        "Bitte für **alle Aktien, die nicht 'to test' sind**, ein Label "
        "**'Steigt'** oder **'Fällt'** auswählen, bevor du die Simulation startest."
    )

# Zwei Buttons nebeneinander
col_btn1, col_btn2 = st.columns(2)

with col_btn1:
    start_clicked = st.button("Simulationsstart")

with col_btn2:
    show_real_values_clicked = st.button("Echte Werte anzeigen")
    # aktuell noch ohne Funktion – kannst du später füllen
    # if show_real_values_clicked:
    #     pass

if start_clicked:
    if not all_labeled:
        st.error(
            "Simulation kann noch nicht gestartet werden: "
            "Es fehlen Labels für eine oder mehrere Nicht-'to test'-Aktien."
        )
    else:
        st.success("Simulation gestartet (Platzhalter). 🎉")

        # --- bisherige Infos ---
        st.write("Aktien in **'to test'**:", to_test_tickers)
        st.write("Labels für die übrigen Aktien:", labeled_tickers)

        # --- Simulierter "wahrer Trend" für alle 'to test'-Aktien ---
        if to_test_tickers:
            st.subheader("Simulierter wahrer Trend für 'To test'-Aktien")

            true_trends = {}
            for t in to_test_tickers:
                trend = random.choice(["Steigt", "Fällt"])
                true_trends[t] = trend
                # optional in Session speichern, falls du später noch auswerten willst
                st.session_state[f"true_trend_{t}"] = trend

            for t, trend in true_trends.items():
                if trend == "Steigt":
                    icon = "🟢⬆️"
                else:
                    icon = "🔴⬇️"
                    # could also consider neutrals later

                st.markdown(f"**{t}**: {icon} &nbsp; _wahrer Trend:_ **{trend}**")

        else:
            st.info("Es sind keine Aktien in 'to test'. Es gibt keine wahren Trends zu enthüllen.")

        st.info("Hier können wir später noch Auswertungen anhängen (Trefferquoten, PnL, etc.).")

st.markdown("---")
st.caption("Provisorisches Frontend – alles in Python mit Streamlit & Plotly.")
