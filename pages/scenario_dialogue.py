"""
pages/scenario_dialogue.py – 4-step structured dialogue workflow.
Avoids st.metric and st.container(border=True) which render as blank boxes.
"""

from __future__ import annotations

import streamlit as st
import plotly.graph_objects as go

from modules.scenario_generation import run_elicitation, revise_scenarios, generate_commitment
from modules.inventory import compute_inventory_params
from modules.database import save_record

SCENARIO_COLORS = {
    "optimistic": "#22c55e",
    "base_case": "#3b82f6",
    "pessimistic": "#ef4444",
}


def render():
    st.title("💬 Scenario Dialogue")

    if "initial_scenarios" not in st.session_state:
        st.info("Please complete Signal Entry first to generate scenarios.")
        return

    step = st.session_state.get("dialogue_step", 1)
    api_key = st.session_state.get("gemini_api_key", "")
    demand_stats = st.session_state["demand_stats"]
    disruption_info = st.session_state["disruption_info"]
    initial = st.session_state["initial_scenarios"]

    # ── Step progress ──────────────────────────────────────────────────────────
    st.markdown(f"""
| Step | Status |
|------|--------|
| 1 — Initial Scenarios | {"✅ Done" if step > 1 else "▶️ Current"} |
| 2 — Elicitation | {"✅ Done" if step > 2 else ("▶️ Current" if step == 2 else "⬜ Pending")} |
| 3 — Revised Scenarios | {"✅ Done" if step > 3 else ("▶️ Current" if step == 3 else "⬜ Pending")} |
| 4 — Commitment | {"✅ Done" if step >= 4 else "⬜ Pending"} |
""")

    st.divider()

    # ── STEP 1: Initial scenarios ──────────────────────────────────────────────
    st.subheader("Step 1 — Initial Scenarios")
    scenarios_to_show = st.session_state.get("revised_scenarios") or initial
    _render_scenario_cards(scenarios_to_show)
    _render_scenario_chart(scenarios_to_show, demand_stats["mean"])

    if st.session_state.get("key_uncertainties"):
        st.markdown("**Key Uncertainties:**")
        for u in st.session_state["key_uncertainties"]:
            st.markdown(f"- {u}")

    if step == 1:
        if st.button("▶️ Proceed to Elicitation", type="primary"):
            st.session_state["dialogue_step"] = 2
            st.rerun()
        return

    # ── STEP 2: Elicitation dialogue ───────────────────────────────────────────
    st.divider()
    st.subheader("Step 2 — Planner Elicitation")

    history = st.session_state.get("dialogue_history", [])

    for msg in history:
        if msg["role"] == "assistant":
            with st.chat_message("assistant", avatar="🤖"):
                st.markdown(msg["content"])
        else:
            with st.chat_message("user", avatar="👤"):
                st.markdown(msg["content"])

    if not history and st.session_state.get("elicitation_questions"):
        with st.chat_message("assistant", avatar="🤖"):
            st.markdown("**I have a few questions to refine these scenarios:**")
            for q in st.session_state["elicitation_questions"]:
                st.markdown(f"- {q}")

    user_input = st.chat_input("Share your domain knowledge about this disruption…")
    if user_input:
        st.session_state["dialogue_history"].append({"role": "user", "content": user_input})
        with st.spinner("Analysing your input…"):
            try:
                elicit_result = run_elicitation(
                    api_key=api_key,
                    initial_scenarios=initial,
                    dialogue_history=st.session_state["dialogue_history"],
                    demand_stats=demand_stats,
                )
                ack = elicit_result.get("acknowledgement", "")
                insight = elicit_result.get("key_insight", "")
                questions = elicit_result.get("follow_up_questions", [])
                ready = elicit_result.get("ready_to_revise", False)

                response_text = f"{ack}\n\n{insight}"
                if questions and not ready:
                    response_text += "\n\n**Follow-up questions:**\n" + "\n".join(
                        f"- {q}" for q in questions
                    )

                st.session_state["dialogue_history"].append(
                    {"role": "assistant", "content": response_text}
                )
                st.session_state["ready_to_revise"] = ready
                st.rerun()
            except Exception as e:
                st.error(f"Elicitation error: {e}")

    # ── STEP 3: Revision ───────────────────────────────────────────────────────
    st.divider()
    st.subheader("Step 3 — Revised Scenarios")

    if st.button("🔄 Revise Scenarios with Dialogue", type="primary"):
        with st.spinner("Revising scenarios based on your input…"):
            try:
                revised = revise_scenarios(
                    api_key=api_key,
                    initial_scenarios=initial,
                    dialogue_history=st.session_state.get("dialogue_history", []),
                    demand_stats=demand_stats,
                    disruption_info=disruption_info,
                )
                st.session_state["revised_scenarios"] = revised["revised_scenarios"]
                st.session_state["revision_summary"] = revised.get("revision_summary", "")
                st.session_state["dialogue_step"] = 3
                st.rerun()
            except Exception as e:
                st.error(f"Revision error: {e}")

    if st.session_state.get("revised_scenarios"):
        if st.session_state.get("revision_summary"):
            st.info(f"📝 {st.session_state['revision_summary']}")
        _render_scenario_cards(st.session_state["revised_scenarios"], show_changes=True)
        _render_scenario_chart(st.session_state["revised_scenarios"], demand_stats["mean"])

    # ── STEP 4: Commitment ─────────────────────────────────────────────────────
    st.divider()
    st.subheader("Step 4 — Scenario Commitment")

    active_scenarios = st.session_state.get("revised_scenarios") or initial

    choice = st.radio(
        "Select Forecast Scenario",
        ["optimistic", "base_case", "pessimistic"],
        format_func=lambda x: {
            "optimistic": "✅ Optimistic",
            "base_case": "⚖️ Base Case",
            "pessimistic": "⚠️ Pessimistic",
        }[x],
        horizontal=True,
    )

    lead_time = disruption_info.get("lead_time", 7)
    service_level = st.selectbox(
        "Service Level",
        [0.90, 0.95, 0.97, 0.99],
        index=1,
        format_func=lambda x: f"{x:.0%}",
    )

    selected = active_scenarios[choice]
    inv = compute_inventory_params(
        selected["daily_demand"],
        lead_time_days=lead_time,
        service_level=service_level,
    )
    st.session_state["inventory_params"] = inv

    st.markdown("**Computed Inventory Parameters:**")
    st.markdown(f"""
| Parameter | Formula | Value |
|-----------|---------|-------|
| Mean Demand | avg of 30-day forecast | **{inv['mean_demand']:.1f} units/day** |
| Std Dev | std of 30-day forecast | **{inv['std_demand']:.2f}** |
| Safety Stock | z × σ × √(L+R) | **{inv['safety_stock']:.0f} units** |
| Reorder Point | d̄ × L + SS | **{inv['reorder_point']:.0f} units** |
| Order-Up-To | d̄ × (L+R) + SS | **{inv['order_up_to']:.0f} units** |

*z = {inv['z_score']} ({inv['service_level']:.0%} service level), L = {inv['lead_time_days']}d lead time, R = {inv['review_period_days']}d review period*
""")

    if st.button("🎯 Commit Forecast & Save", type="primary", use_container_width=True):
        with st.spinner("Generating commitment summary…"):
            try:
                commitment = generate_commitment(
                    api_key=api_key,
                    selected_scenario_label=choice,
                    selected_scenario=selected,
                    inventory_params=inv,
                    demand_stats=demand_stats,
                    disruption_info=disruption_info,
                )
                st.session_state["commitment"] = commitment
                st.session_state["selected_scenario_label"] = choice
                st.session_state["selected_scenario"] = selected
                st.session_state["dialogue_step"] = 4

                record = {
                    "sku": disruption_info["sku"],
                    "disruption_type": disruption_info["type"],
                    "magnitude": disruption_info["magnitude"],
                    "context": disruption_info.get("context", ""),
                    "retrieved_events": st.session_state.get("retrieved_events"),
                    "initial_scenarios": initial,
                    "dialogue_history": st.session_state.get("dialogue_history", []),
                    "revised_scenarios": st.session_state.get("revised_scenarios"),
                    "selected_scenario_label": choice,
                    "selected_scenario": selected,
                    "inventory_params": inv,
                    "commitment": commitment,
                }
                record_id = save_record(record)
                st.session_state["saved_record_id"] = record_id
                st.rerun()
            except Exception as e:
                st.error(f"Commit error: {e}")

    if step >= 4 and st.session_state.get("commitment"):
        commitment = st.session_state["commitment"]
        st.success(f"✅ Forecast saved — Record #{st.session_state.get('saved_record_id', '?')}")
        st.subheader("Forecast Commitment Summary")
        st.info(commitment.get("commitment_narrative", ""))

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Key Assumptions:**")
            for a in commitment.get("key_assumptions", []):
                st.markdown(f"- {a}")
        with col2:
            st.markdown("**Risk Flags:**")
            for r in commitment.get("risk_flags", []):
                st.markdown(f"- ⚠️ {r}")

        st.markdown(
            f"**Confidence:** {commitment.get('confidence_level', 'N/A')} — "
            f"{commitment.get('confidence_rationale', '')}"
        )
        st.markdown(f"**Review Trigger:** {commitment.get('recommended_review_trigger', '')}")


def _render_scenario_cards(scenarios: dict, show_changes: bool = False):
    cols = st.columns(3)
    for col, (key, color) in zip(cols, SCENARIO_COLORS.items()):
        s = scenarios.get(key, {})
        with col:
            st.markdown(
                f"<div style='border:1px solid {color};border-radius:8px;padding:16px;margin-bottom:8px'>"
                f"<h4 style='color:{color};margin:0 0 12px 0'>{s.get('label', key.title())}</h4>"
                f"<p style='margin:4px 0'><b>Demand Impact:</b> {s.get('impact_pct', 0):+.1f}%</p>"
                f"<p style='margin:4px 0'><b>Recovery:</b> {s.get('recovery_days', '?')} days ({s.get('recovery_type', '?')})</p>"
                f"<p style='margin:4px 0'><b>Residual Shift:</b> {s.get('residual_shift', 0):+.1%}</p>"
                f"<p style='margin:12px 0 0 0;font-size:0.85em;color:#888'>{s.get('rationale', '')}</p>"
                + (f"<p style='margin:8px 0 0 0;font-size:0.85em;color:#aaa'>🔄 {s['change_summary']}</p>" if show_changes and s.get('change_summary') else "")
                + "</div>",
                unsafe_allow_html=True,
            )


def _render_scenario_chart(scenarios: dict, baseline_mean: float):
    fig = go.Figure()
    days = list(range(1, 31))

    fig.add_trace(go.Scatter(
        x=days, y=[baseline_mean] * 30,
        name="Baseline",
        line=dict(color="#9ca3af", width=1, dash="dash"),
    ))

    for key, color in SCENARIO_COLORS.items():
        s = scenarios.get(key, {})
        if "daily_demand" in s:
            fig.add_trace(go.Scatter(
                x=days, y=s["daily_demand"],
                name=s.get("label", key.title()),
                line=dict(color=color, width=2),
            ))

    fig.update_layout(
        title="30-Day Demand Forecast by Scenario",
        xaxis_title="Day",
        yaxis_title="Demand (units)",
        height=320,
        margin=dict(l=0, r=0, t=40, b=0),
        legend=dict(orientation="h", y=1.12),
    )
    st.plotly_chart(fig, use_container_width=True)
