"""
prompts.py – All LLM prompt templates for SURECast.
Each template returns a string. LLM responses MUST be valid JSON.
"""

SYSTEM_CONTEXT = """You are SURECast, an expert supply chain analyst AI.
Your role is to help planners build disruption-aware demand forecasts.
You reason carefully about supply chain dynamics, historical analogues, and demand behaviour.
ALWAYS respond with valid JSON only. No prose outside the JSON structure."""


def BRIEF_PROMPT(
    disruption_type: str,
    magnitude: float,
    sku: str,
    context: str,
    retrieved_events: list[dict],
    demand_stats: dict,
) -> str:
    events_text = "\n".join(
        f"- [{e['type']}] {e['description']} | Impact: {e['impact_pct']}% | "
        f"Recovery: {e['recovery_days']} days ({e['recovery_type']}) | "
        f"Residual: {e['residual_shift']:+.0%} | Outcome: {e['outcome_summary']}"
        for e in retrieved_events
    )

    return f"""
You are a supply chain forecasting expert.

CURRENT DISRUPTION:
- Type: {disruption_type}
- Magnitude: {magnitude} (scale 0-1, where 1 = maximum severity)
- Affected SKU: {sku}
- Planner context: {context}

DEMAND BASELINE (last 30 days):
- Mean daily demand: {demand_stats['mean']:.1f} units
- Coefficient of variation: {demand_stats['cv']:.2%}
- Seasonality index: {demand_stats['seasonality_index']:.2f}

TOP 3 SIMILAR HISTORICAL DISRUPTIONS:
{events_text}

TASK: Generate three 30-day demand forecast scenarios (Optimistic, Base Case, Pessimistic).

For each scenario produce a daily demand array for exactly 30 days.
Base the scenarios on the historical analogues and the demand baseline.

Respond ONLY with this exact JSON structure (no prose, no markdown fences):
{{
  "scenarios": {{
    "optimistic": {{
      "label": "Optimistic",
      "rationale": "2-3 sentence explanation grounded in historical analogues",
      "impact_pct": <float, e.g. 15 means +15% above baseline>,
      "recovery_type": "sharp|gradual|none",
      "recovery_days": <int>,
      "residual_shift": <float, e.g. 0.05 means +5% permanent>,
      "daily_demand": [<30 floats>]
    }},
    "base_case": {{
      "label": "Base Case",
      "rationale": "2-3 sentence explanation",
      "impact_pct": <float>,
      "recovery_type": "sharp|gradual|none",
      "recovery_days": <int>,
      "residual_shift": <float>,
      "daily_demand": [<30 floats>]
    }},
    "pessimistic": {{
      "label": "Pessimistic",
      "rationale": "2-3 sentence explanation",
      "impact_pct": <float>,
      "recovery_type": "sharp|gradual|none",
      "recovery_days": <int>,
      "residual_shift": <float>,
      "daily_demand": [<30 floats>]
    }}
  }},
  "key_uncertainties": ["uncertainty 1", "uncertainty 2", "uncertainty 3"],
  "elicitation_questions": [
    "Targeted question 1 to reduce forecast uncertainty",
    "Targeted question 2",
    "Targeted question 3"
  ]
}}
"""


def ELICIT_PROMPT(
    initial_scenarios: dict,
    dialogue_history: list[dict],
    demand_stats: dict,
) -> str:
    history_text = "\n".join(
        f"{m['role'].upper()}: {m['content']}" for m in dialogue_history
    )

    return f"""
You are a supply chain forecasting expert conducting a structured elicitation dialogue.

DEMAND BASELINE:
- Mean daily demand: {demand_stats['mean']:.1f} units
- CV: {demand_stats['cv']:.2%}

INITIAL SCENARIOS SUMMARY:
- Optimistic impact: {initial_scenarios['optimistic']['impact_pct']:+.1f}% | Recovery: {initial_scenarios['optimistic']['recovery_days']} days
- Base Case impact: {initial_scenarios['base_case']['impact_pct']:+.1f}% | Recovery: {initial_scenarios['base_case']['recovery_days']} days
- Pessimistic impact: {initial_scenarios['pessimistic']['impact_pct']:+.1f}% | Recovery: {initial_scenarios['pessimistic']['recovery_days']} days

DIALOGUE SO FAR:
{history_text}

TASK: Based on the planner's latest response, identify what new information has been revealed
and generate 1-2 follow-up questions to further reduce uncertainty.

Respond ONLY with this JSON:
{{
  "acknowledgement": "Brief acknowledgement of what the planner shared (1 sentence)",
  "key_insight": "What this reveals about the disruption severity/recovery (1-2 sentences)",
  "follow_up_questions": [
    "Question 1 (specific, answerable)",
    "Question 2 (specific, answerable)"
  ],
  "ready_to_revise": <true|false>
}}
"""


def REVISE_PROMPT(
    initial_scenarios: dict,
    dialogue_history: list[dict],
    demand_stats: dict,
    disruption_info: dict,
) -> str:
    history_text = "\n".join(
        f"{m['role'].upper()}: {m['content']}" for m in dialogue_history
    )

    return f"""
You are a supply chain forecasting expert revising scenarios after planner dialogue.

DISRUPTION:
- Type: {disruption_info['type']}
- Magnitude: {disruption_info['magnitude']}
- SKU: {disruption_info['sku']}

DEMAND BASELINE:
- Mean daily demand: {demand_stats['mean']:.1f} units
- CV: {demand_stats['cv']:.2%}

INITIAL SCENARIOS:
- Optimistic: {initial_scenarios['optimistic']['impact_pct']:+.1f}% impact, {initial_scenarios['optimistic']['recovery_days']} days recovery
- Base Case: {initial_scenarios['base_case']['impact_pct']:+.1f}% impact, {initial_scenarios['base_case']['recovery_days']} days recovery
- Pessimistic: {initial_scenarios['pessimistic']['impact_pct']:+.1f}% impact, {initial_scenarios['pessimistic']['recovery_days']} days recovery

FULL DIALOGUE:
{history_text}

TASK: Revise all three scenarios incorporating the planner's domain knowledge.
Each revised scenario's daily_demand array must have exactly 30 values.
Show how the revision differs from the initial scenario.

Respond ONLY with this JSON:
{{
  "revised_scenarios": {{
    "optimistic": {{
      "label": "Optimistic",
      "rationale": "Explanation of revision vs. initial",
      "impact_pct": <float>,
      "recovery_type": "sharp|gradual|none",
      "recovery_days": <int>,
      "residual_shift": <float>,
      "daily_demand": [<30 floats>],
      "change_summary": "What changed from initial and why"
    }},
    "base_case": {{
      "label": "Base Case",
      "rationale": "Explanation",
      "impact_pct": <float>,
      "recovery_type": "sharp|gradual|none",
      "recovery_days": <int>,
      "residual_shift": <float>,
      "daily_demand": [<30 floats>],
      "change_summary": "What changed"
    }},
    "pessimistic": {{
      "label": "Pessimistic",
      "rationale": "Explanation",
      "impact_pct": <float>,
      "recovery_type": "sharp|gradual|none",
      "recovery_days": <int>,
      "residual_shift": <float>,
      "daily_demand": [<30 floats>],
      "change_summary": "What changed"
    }}
  }},
  "revision_summary": "Overall narrative of what changed and why (2-3 sentences)"
}}
"""


def COMMIT_PROMPT(
    selected_scenario_label: str,
    selected_scenario: dict,
    inventory_params: dict,
    demand_stats: dict,
    disruption_info: dict,
) -> str:
    return f"""
You are a supply chain forecasting expert finalising a forecast commitment.

DISRUPTION: {disruption_info['type']} on {disruption_info['sku']} (magnitude {disruption_info['magnitude']})

SELECTED SCENARIO: {selected_scenario_label}
- Impact: {selected_scenario['impact_pct']:+.1f}%
- Recovery: {selected_scenario['recovery_days']} days ({selected_scenario['recovery_type']})
- Residual shift: {selected_scenario['residual_shift']:+.1%}

COMPUTED INVENTORY PARAMETERS:
- Mean demand: {inventory_params['mean_demand']:.1f} units/day
- Safety stock: {inventory_params['safety_stock']:.0f} units
- Reorder point: {inventory_params['reorder_point']:.0f} units
- Order-up-to level: {inventory_params['order_up_to']:.0f} units

TASK: Generate a concise forecast commitment summary for the planner's records.

Respond ONLY with this JSON:
{{
  "commitment_narrative": "3-4 sentence executive summary of the forecast decision",
  "key_assumptions": ["assumption 1", "assumption 2", "assumption 3"],
  "risk_flags": ["risk 1", "risk 2"],
  "recommended_review_trigger": "Description of event that should trigger forecast revision",
  "confidence_level": "Low|Medium|High",
  "confidence_rationale": "1-2 sentence explanation of confidence level"
}}
"""
