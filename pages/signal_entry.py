"""
pages/signal_entry.py – Step 1: Disruption signal input and scenario generation trigger.
Avoids st.metric and st.container(border=True).
"""

import streamlit as st
import plotly.graph_objects as go

from modules.demand_characterization import characterize, get_sku_list
from modules.retrieval import retrieve
from modules.scenario_generation import generate_initial_scenarios

DISRUPTION_TYPES = [
    "supplier_failure", "demand_spike", "demand_drop", "logistics_disruption",
]
TYPE_LABELS = {
    "supplier_failure": "🏭 Supplier Failure",
    "demand_spike": "📈 Demand Spike",
    "demand_drop": "📉 Demand Drop",
    "logistics_disruption": "🚢 Logistics Disruption",
}


def render():
    st.title("📡 Signal Entry")
    st.caption("Enter disruption details to generate demand scenarios.")

    api_key = st.session_state.get("gemini_api_key", "")
    if not api_key:
        st.warning("⚠️ Set your Gemini API key in the sidebar to enable LLM features.")

    with st.form("signal_form"):
        col1, col2 = st.columns(2)
        with col1:
            disruption_type = st.selectbox(
                "Disruption Type", DISRUPTION_TYPES,
                format_func=lambda x: TYPE_LABELS[x],
            )
            sku = st.selectbox("Affected SKU", get_sku_list())
        with col2:
            magnitude = st.slider(
                "Disruption Magnitude", min_value=0.1, max_value=1.0,
                value=0.5, step=0.05,
                help="0.1 = minor disruption, 1.0 = catastrophic",
            )
            lead_time = st.number_input(
                "Lead Time (days)", min_value=1, max_value=60, value=7
            )
        context = st.text_area(
            "Contextual Notes",
            placeholder="Describe what you know: supplier name, affected region, market conditions…",
            height=100,
        )
        submitted = st.form_submit_button(
            "🚀 Generate Scenarios", type="primary", use_container_width=True
        )

    if submitted:
        if not api_key:
            st.error("Gemini API key required. Add it in the sidebar.")
            return

        for key in ["disruption_info", "demand_stats", "retrieved_events",
                    "initial_scenarios", "elicitation_questions", "key_uncertainties",
                    "dialogue_history", "revised_scenarios", "selected_scenario",
                    "commitment", "dialogue_step"]:
            st.session_state.pop(key, None)

        st.session_state["disruption_info"] = {
            "type": disruption_type, "magnitude": magnitude,
            "sku": sku, "context": context, "lead_time": lead_time,
        }
        st.session_state["dialogue_history"] = []

        with st.spinner("Computing demand characteristics…"):
            try:
                demand_stats = characterize(sku)
                st.session_state["demand_stats"] = demand_stats
            except Exception as e:
                st.error(f"Demand characterization error: {e}")
                return

        with st.spinner("Retrieving historical analogues…"):
            try:
                retrieved = retrieve(disruption_type, magnitude, context or disruption_type)
                st.session_state["retrieved_events"] = retrieved
            except Exception as e:
                st.error(f"Retrieval error: {e}")
                return

        with st.spinner("Calling Gemini to generate scenarios… (10–20 seconds)"):
            try:
                result = generate_initial_scenarios(
                    api_key=api_key,
                    disruption_type=disruption_type,
                    magnitude=magnitude,
                    sku=sku,
                    context=context,
                    retrieved_events=retrieved,
                    demand_stats=demand_stats,
                )
                st.session_state["initial_scenarios"] = result["scenarios"]
                st.session_state["elicitation_questions"] = result.get("elicitation_questions", [])
                st.session_state["key_uncertainties"] = result.get("key_uncertainties", [])
            except Exception as e:
                st.error(f"Gemini API error: {e}")
                return

        st.rerun()

    # ── Display demand dashboard ───────────────────────────────────────────────
    if "demand_stats" in st.session_state:
        _show_demand_dashboard(st.session_state["demand_stats"])
    else:
        try:
            _show_demand_dashboard(characterize(get_sku_list()[0]))
        except Exception:
            pass

    # ── Display retrieved analogues ────────────────────────────────────────────
    if "retrieved_events" in st.session_state:
        st.subheader("🔍 Retrieved Historical Analogues")
        _show_retrieved(st.session_state["retrieved_events"])

    # ── Success message ────────────────────────────────────────────────────────
    if "initial_scenarios" in st.session_state:
        st.success("✅ Scenarios generated! Go to **Scenario Dialogue** in the sidebar.")
        if st.session_state.get("key_uncertainties"):
            st.markdown("**Key Uncertainties:**")
            for u in st.session_state["key_uncertainties"]:
                st.markdown(f"- {u}")


def _show_demand_dashboard(stats: dict):
    st.subheader(f"📊 Demand Profile — {stats['sku']}")

    st.markdown(f"""
| Metric | Value |
|--------|-------|
| Mean Daily Demand | **{stats['mean']:.1f} units** |
| Std Dev | **{stats['std']:.1f}** |
| Coeff. of Variation | **{stats['cv']:.1%}** |
| Seasonality Index | **{stats['seasonality_index']:.2f}** |
""")

    rdf = stats["rolling_df"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=rdf["date"], y=rdf["demand"],
        name="Daily Demand",
        line=dict(color="#a8c5da", width=1), opacity=0.6,
    ))
    fig.add_trace(go.Scatter(
        x=rdf["date"], y=rdf["rolling_mean"],
        name="30-day Rolling Mean",
        line=dict(color="#2563eb", width=2),
    ))
    fig.update_layout(
        height=250, margin=dict(l=0, r=0, t=20, b=0),
        legend=dict(orientation="h", y=1.1),
        xaxis_title=None, yaxis_title="Units",
    )
    st.plotly_chart(fig, use_container_width=True)


def _show_retrieved(events: list[dict]):
    TYPE_COLORS = {
        "supplier_failure": "#ef4444",
        "demand_spike": "#22c55e",
        "demand_drop": "#f97316",
        "logistics_disruption": "#8b5cf6",
    }
    for ev in events:
        score_pct = int(ev["similarity_score"] * 100)
        color = TYPE_COLORS.get(ev["type"], "#6b7280")
        label = TYPE_LABELS.get(ev["type"], ev["type"])
        st.markdown(
            f"<div style='border:1px solid {color};border-radius:8px;padding:14px;margin-bottom:10px'>"
            f"<b>{ev['id']}</b> · <span style='color:{color}'>{label}</span> · {ev['date']} · SKU {ev['sku']}<br>"
            f"<span style='font-size:0.9em'>{ev['description']}</span><br>"
            f"<span style='font-size:0.85em;color:#888'>📋 {ev['outcome_summary']}</span><br><br>"
            f"<b>Similarity:</b> {score_pct}% &nbsp;|&nbsp; "
            f"<b>Impact:</b> {ev['impact_pct']:+d}% &nbsp;|&nbsp; "
            f"<b>Recovery:</b> {ev['recovery_days']}d"
            f"</div>",
            unsafe_allow_html=True,
        )
