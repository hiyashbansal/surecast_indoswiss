"""
scenario_generation.py – Calls Gemini API to generate/revise forecast scenarios.
Uses the new google-genai SDK.
"""

from __future__ import annotations

import json
import re
import time
from google import genai
from google.genai import types

from modules.prompts import (
    SYSTEM_CONTEXT,
    BRIEF_PROMPT,
    ELICIT_PROMPT,
    REVISE_PROMPT,
    COMMIT_PROMPT,
)

MODEL = "gemini-flash-latest"


def _get_client(api_key: str):
    return genai.Client(api_key=api_key)


def _clean_json(text: str) -> str:
    """Strip markdown fences if Gemini wraps response in ```json ... ```"""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def _call(client, prompt: str, retries: int = 3) -> dict:
    for attempt in range(retries):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_CONTEXT,
                    temperature=0.4,
                    max_output_tokens=8192,
                ),
            )
            raw = response.text
            cleaned = _clean_json(raw)
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            if attempt == retries - 1:
                raise ValueError(
                    f"Gemini returned non-JSON after {retries} attempts: {e}\nRaw: {raw[:500]}"
                )
            time.sleep(1)
        except Exception as e:
            if attempt == retries - 1:
                raise
            time.sleep(2)


# ── Public API ───────────────────────────────────────────────────────────────

def generate_initial_scenarios(
    api_key: str,
    disruption_type: str,
    magnitude: float,
    sku: str,
    context: str,
    retrieved_events: list[dict],
    demand_stats: dict,
) -> dict:
    client = _get_client(api_key)
    prompt = BRIEF_PROMPT(
        disruption_type, magnitude, sku, context, retrieved_events, demand_stats
    )
    result = _call(client, prompt)
    for key in ["optimistic", "base_case", "pessimistic"]:
        s = result["scenarios"][key]
        s["daily_demand"] = _pad_or_trim(s["daily_demand"], demand_stats["mean"])
    return result


def run_elicitation(
    api_key: str,
    initial_scenarios: dict,
    dialogue_history: list[dict],
    demand_stats: dict,
) -> dict:
    client = _get_client(api_key)
    prompt = ELICIT_PROMPT(initial_scenarios, dialogue_history, demand_stats)
    return _call(client, prompt)


def revise_scenarios(
    api_key: str,
    initial_scenarios: dict,
    dialogue_history: list[dict],
    demand_stats: dict,
    disruption_info: dict,
) -> dict:
    client = _get_client(api_key)
    prompt = REVISE_PROMPT(
        initial_scenarios, dialogue_history, demand_stats, disruption_info
    )
    result = _call(client, prompt)
    for key in ["optimistic", "base_case", "pessimistic"]:
        s = result["revised_scenarios"][key]
        s["daily_demand"] = _pad_or_trim(s["daily_demand"], demand_stats["mean"])
    return result


def generate_commitment(
    api_key: str,
    selected_scenario_label: str,
    selected_scenario: dict,
    inventory_params: dict,
    demand_stats: dict,
    disruption_info: dict,
) -> dict:
    client = _get_client(api_key)
    prompt = COMMIT_PROMPT(
        selected_scenario_label,
        selected_scenario,
        inventory_params,
        demand_stats,
        disruption_info,
    )
    return _call(client, prompt)


def _pad_or_trim(arr: list, fill_value: float, length: int = 30) -> list:
    arr = [float(x) for x in arr]
    if len(arr) >= length:
        return arr[:length]
    return arr + [fill_value] * (length - len(arr))
