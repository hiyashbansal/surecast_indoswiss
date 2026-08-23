"""
pages/forecast_library.py – View all saved forecast records.
No st.metric or st.container(border=True).
"""

from __future__ import annotations
import streamlit as st
import plotly.graph_objects as go
from modules.database import load_all_records

SCENARIO_COLORS = {
    "optimistic": "#22c55e",
    "base_case": "#3b82f6",
    "pessimistic": "#ef4444",
}


def render():
    st.title("📚 Forecast Library")
    st.caption("All completed forecast sessions stored in SQLite.")

    records = load_all_records()
    if not records:
        st.info("No forecasts saved yet. Complete a full scenario dialogue to create records.")
        return

    st.markdown(f"**Total Records: {len(records)}**")
    st.divider()

    for rec in records:
        ts = rec.get("timestamp", "Unknown")[:19].replace("T", " ")
        label = rec.get("selected_scenario_label", "—").replace("_", " ").title()
        sku = rec.get("sku", "?")
        dtype = rec.get("disruption_type", "?").replace("_", " ").title()
        mag = rec.get("magnitude", 0)

        header = f"🗓 {ts} | {sku} | {dtype} (mag {mag:.2f}) | Selected: **{label}**"

        with st.expander(header):
            tabs = st.tabs(["📋 Summary", "📊 Scenarios", "💬 Dialogue", "📦 Inventory", "🔍 Retrieved"])

            with tabs[0]:
                commitment = rec.get("commitment") or {}
                if commitment:
                    st.info(commitment.get("commitment_narrative", "N/A"))
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**Assumptions:**")
                        for a in commitment.get("key_assumptions", []):
                            st.markdown(f"- {a}")
                    with col2:
                        st.markdown("**Risk Flags:**")
                        for r in commitment.get("risk_flags", []):
                            st.markdown(f"- ⚠️ {r}")
                    st.markdown(
                        f"**Confidence:** {commitment.get('confidence_level','?')} — "
                        f"{commitment.get('confidence_rationale','')}"
                    )
                else:
                    st.write("No commitment data.")

            with tabs[1]:
                scenarios = rec.get("revised_scenarios") or rec.get("initial_scenarios") or {}
                if scenarios:
                    _mini_scenario_chart(scenarios)
                    for key in ["optimistic", "base_case", "pessimistic"]:
                        s = scenarios.get(key, {})
                        if s:
                            color = SCENARIO_COLORS.get(key, "#6b7280")
                            st.markdown(
                                f"**<span style='color:{color}'>{s.get('label', key)}</span>**: "
                                f"{s.get('impact_pct', 0):+.1f}% impact, "
                                f"{s.get('recovery_days', '?')} day recovery, "
                                f"{s.get('residual_shift', 0):+.1%} residual — "
                                f"{s.get('rationale', '')}",
                                unsafe_allow_html=True,
                            )
                else:
                    st.write("No scenario data.")

            with tabs[2]:
                history = rec.get("dialogue_history") or []
                if history:
                    for msg in history:
                        role = msg.get("role", "user")
                        icon = "🤖" if role == "assistant" else "👤"
                        st.markdown(f"**{icon} {role.title()}:** {msg['content']}")
                        st.divider()
                else:
                    st.write("No dialogue recorded.")

            with tabs[3]:
                inv = rec.get("inventory_params") or {}
                if inv:
                    st.markdown(f"""
| Parameter | Value |
|-----------|-------|
| Mean Demand | **{inv.get('mean_demand', 0):.1f} units/day** |
| Safety Stock | **{inv.get('safety_stock', 0):.0f} units** |
| Reorder Point | **{inv.get('reorder_point', 0):.0f} units** |
| Order-Up-To | **{inv.get('order_up_to', 0):.0f} units** |
| Service Level | **{inv.get('service_level', 0):.0%}** |
| Lead Time | **{inv.get('lead_time_days', '?')} days** |
""")
                else:
                    st.write("No inventory data.")

            with tabs[4]:
                retrieved = rec.get("retrieved_events") or []
                for ev in retrieved:
                    st.markdown(
                        f"**{ev.get('id','?')}** — {ev.get('description','')}  \n"
                        f"Similarity: {ev.get('similarity_score', 0):.2%} | "
                        f"Impact: {ev.get('impact_pct', 0):+d}% | "
                        f"Recovery: {ev.get('recovery_days','?')} days"
                    )


def _mini_scenario_chart(scenarios: dict):
    fig = go.Figure()
    days = list(range(1, 31))
    for key, color in SCENARIO_COLORS.items():
        s = scenarios.get(key, {})
        if "daily_demand" in s:
            fig.add_trace(go.Scatter(
                x=days, y=s["daily_demand"],
                name=s.get("label", key.title()),
                line=dict(color=color, width=2),
            ))
    fig.update_layout(
        height=200, margin=dict(l=0, r=0, t=10, b=0),
        legend=dict(orientation="h", y=1.15),
        xaxis_title="Day", yaxis_title="Units",
    )
    st.plotly_chart(fig, use_container_width=True)
