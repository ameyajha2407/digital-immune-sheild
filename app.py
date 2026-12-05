"""
Digital Immune Shield: Streamlit dashboard.

Run with:  streamlit run app.py
"""

import altair as alt
import pandas as pd
import streamlit as st

from immune.data_generator import ATTACK_NAMES, FEATURES
from immune.shield import CAUGHT, RESULT_BLOCKED, DigitalImmuneShield

st.set_page_config(page_title="Digital Immune Shield", page_icon="🛡️", layout="wide")

# Colours for the scatter chart.
CATEGORY_COLORS = {
    "Normal": "#2ca02c",  # green
    "Attack caught": "#d62728",  # red
    "Attack missed": "#ff7f0e",  # orange
    "False alarm": "#9467bd",  # purple: a normal event wrongly flagged
}
ATTACK_BATCH = 20  # events sent per attack button press
NORMAL_BATCH = 50  # events sent per "normal traffic" press


# Build a brand-new shield from the current sidebar settings and keep it in the session.
def new_shield(n_detectors, self_threshold, seed):
    st.session_state.shield = DigitalImmuneShield(
        n_detectors=n_detectors, self_threshold=self_threshold, seed=seed
    )


# Put each logged event into one of the chart's colour groups.
def chart_category(row):
    is_attack = row["label"] != "normal"
    flagged = row["result"] in CAUGHT or row["result"] == RESULT_BLOCKED
    if is_attack:
        return "Attack caught" if flagged else "Attack missed"
    return "False alarm" if flagged else "Normal"


# Format a 0..1 rate as a percentage, or a dash when there is no data yet.
def pct(value):
    return "–" if value is None else f"{value:.0%}"


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("⚙️ Immune system settings")
    n_detectors = st.slider("Number of detectors (T-cells)", 10, 1000, 200, step=10)
    self_threshold = st.slider("Self threshold", 0.01, 0.30, 0.10, step=0.01,
                               help="How far a detector must stay from healthy traffic.")
    use_seed = st.checkbox("Use fixed random seed (repeatable demo)", value=True)
    seed = int(st.number_input("Seed", value=42, step=1, disabled=not use_seed)) if use_seed else None

    if st.button("🧬 Train immune system", type="primary", width="stretch"):
        new_shield(n_detectors, self_threshold, seed)
        st.session_state.shield.train()
        st.toast("Trained: it just learned what normal looks like.")

    if st.button("♻️ Reset everything", width="stretch"):
        st.session_state.pop("shield", None)
        st.rerun()

if "shield" not in st.session_state:
    new_shield(n_detectors, self_threshold, seed)
shield = st.session_state.shield

# ---------------------------------------------------------------- header
st.title("🛡️ Digital Immune Shield")
st.caption("An Artificial Immune System (Negative Selection) protecting a simulated network.")

st.info(
    "**How it works, in plain English.** Your body's T-cells are trained in the thymus: "
    "any cell that attacks your own healthy cells is destroyed, so only cells that react to "
    "germs survive. Here, random **detectors** are created and every one that reacts to "
    "**normal network traffic** is deleted. The survivors flag anything unusual as an attack, "
    "the system **remembers** it (memory cells) so it is caught faster next time, and the "
    "attacker's IP is **blocked**, like a fever quarantining an infection."
)

if not shield.is_trained:
    st.warning("👈 Click **Train immune system** in the sidebar to begin.")

# ---------------------------------------------------------------- action buttons
cols = st.columns(5)
actions = [("🔑 Password guessing", "password_guessing"),
           ("🌊 Traffic flood", "traffic_flood"),
           ("🔍 Port scan", "port_scan")]
for col, (text, attack) in zip(cols, actions):
    if col.button(text, disabled=not shield.is_trained, width="stretch"):
        shield.run_attack(attack, ATTACK_BATCH)
if cols[3].button("✅ Send normal traffic", disabled=not shield.is_trained, width="stretch"):
    shield.send_normal(NORMAL_BATCH)
if cols[4].button("🔓 Reset blocklist", disabled=not shield.is_trained, width="stretch"):
    shield.blocklist.reset()

# ---------------------------------------------------------------- metric cards
m = shield.metrics()
c = st.columns(6)
c[0].metric("Detectors created", m["detectors_created"],
            help=f"{m['candidates_rejected']} of {m['candidates_tried']} random candidates were "
                 f"deleted for reacting to normal traffic. Training took {m['training_seconds']} s.")
c[1].metric("Attacks caught", m["attacks_caught"],
            help=f"Plus {m['attack_events_blocked']} attack events dropped by the blocklist.")
c[2].metric("Memory cells", m["memory_cells"])
c[3].metric("Blocked IPs", m["blocked_ips"])
c[4].metric("Detection rate", pct(m["detection_rate"]),
            help="Inspected attack events that were flagged.")
c[5].metric("False positive rate", pct(m["false_positive_rate"]),
            help="Inspected normal events that were wrongly flagged.")

log = shield.log_frame()

# ---------------------------------------------------------------- scatter chart
left, right = st.columns([3, 2])
with left:
    st.subheader("Live network map")
    a1, a2 = st.columns(2)
    x_feat = a1.selectbox("X axis", FEATURES, index=1)
    y_feat = a2.selectbox("Y axis", FEATURES, index=3)
    if log.empty:
        st.caption("No traffic yet. Send some normal traffic or launch an attack.")
    else:
        plot = log.copy()
        plot["category"] = plot.apply(chart_category, axis=1)
        chart = (
            alt.Chart(plot)
            .mark_circle(size=70, opacity=0.8)
            .encode(
                x=alt.X(x_feat, scale=alt.Scale(domain=[0, 1])),
                y=alt.Y(y_feat, scale=alt.Scale(domain=[0, 1])),
                color=alt.Color(
                    "category:N",
                    title="Event",
                    scale=alt.Scale(domain=list(CATEGORY_COLORS),
                                    range=list(CATEGORY_COLORS.values())),
                ),
                tooltip=["time", "source_ip", "label", "result", x_feat, y_feat],
            )
            .properties(height=420)
        )
        st.altair_chart(chart, width="stretch")

# ---------------------------------------------------------------- memory demo
with right:
    st.subheader("🧠 Immune memory demo")
    demo = shield.memory_demo_table()
    if demo.empty:
        st.caption("Run the **same attack twice** to compare first detection (full detector "
                   "patrol) with repeat detection (memory recall). Each run comes from a new "
                   "attacker IP, so the blocklist can't help; only memory can.")
    else:
        for _, row in demo.iterrows():
            st.markdown(f"**{row['Attack']}**")
            repeat_path = [k for k in row.index if k.startswith("Repeat (run")][0]
            table = pd.DataFrame({
                "": ["First time", "Repeat"],
                "Path": [row["First run: path"], row[repeat_path]],
                "Comparisons": [row["First run: comparisons"], row["Repeat: comparisons"]],
                "Time (ms)": [row["First run: time (ms)"], row["Repeat: time (ms)"]],
            })
            st.dataframe(table, hide_index=True, width="stretch")
            st.caption(f"Caught with {row['Fewer comparisons']} fewer comparisons because it remembered.")

    st.subheader("🚫 Blocklist")
    st.write(", ".join(shield.blocklist.ips) if len(shield.blocklist) else "Nobody blocked yet.")

# ---------------------------------------------------------------- event log
st.subheader("📜 Event log (last 50 events)")
if log.empty:
    st.caption("Empty.")
else:
    view = log[["time", "source_ip", "label", "result", "comparisons", "time_ms", "detail"]]
    view = view.assign(label=view["label"].map(lambda v: ATTACK_NAMES.get(v, v)))
    st.dataframe(view.tail(50).iloc[::-1], hide_index=True, width="stretch")

# ---------------------------------------------------------------- export
st.subheader("⬇️ Export for the report")
e1, e2 = st.columns(2)
e1.download_button("Download event log (CSV)", log.to_csv(index=False),
                   file_name="event_log.csv", mime="text/csv", disabled=log.empty)
metrics_csv = pd.DataFrame(list(m.items()), columns=["metric", "value"]).to_csv(index=False)
e2.download_button("Download metrics (CSV)", metrics_csv,
                   file_name="metrics.csv", mime="text/csv")

