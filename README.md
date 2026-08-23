# 📡 SURECast

**Disruption-Aware Demand Forecasting** — an action design research prototype built for ECIS.

SURECast is a Streamlit application that helps supply chain planners build demand forecasts for disrupted SKUs. It combines historical-analogue retrieval, LLM-generated scenario forecasts (via Gemini), a structured planner-elicitation dialogue, and textbook inventory formulas into a single workflow — then persists every session to a local forecast library.

> Research prototype. Not for production use.

## How it works

1. **Signal Entry** — the planner describes a disruption (type, magnitude, affected SKU, free-text context). SURECast computes the SKU's recent demand statistics and retrieves the most similar historical disruptions via TF-IDF + cosine similarity.
2. **Scenario Dialogue** — Gemini generates three 30-day demand scenarios (Optimistic / Base Case / Pessimistic), grounded in the retrieved analogues and demand baseline. It then asks the planner targeted elicitation questions, incorporates the planner's domain knowledge, and revises the scenarios accordingly.
3. **Commitment** — the planner selects a scenario and service level; SURECast computes safety stock, reorder point, and order-up-to level, and Gemini produces a commitment summary with key assumptions, risk flags, and a review trigger.
4. **Forecast Library** — every committed forecast is saved to SQLite and browsable with its full scenario, dialogue, inventory, and retrieval history.

## Features

- **Historical analogue retrieval** — TF-IDF + cosine similarity search over a library of 20 synthetic historical disruptions (`modules/retrieval.py`).
- **Demand characterization** — rolling mean, coefficient of variation, and seasonality index computed from 5 years of synthetic daily demand (`modules/demand_characterization.py`).
- **LLM scenario generation & revision** — three-scenario forecasts via the Gemini API, revised through a structured dialogue loop (`modules/scenario_generation.py`, `modules/prompts.py`).
- **Inventory parameter calculation** — transparent safety stock / reorder point / order-up-to formulas (Silver, Pyke & Thomas, 2017), see `modules/inventory.py`.
- **Persistent forecast library** — SQLite-backed record of every completed forecast session (`modules/database.py`).

## Project structure

```
surecast/
├── app.py                          # Streamlit entry point & navigation
├── modules/
│   ├── demand_characterization.py  # Demand stats from synthetic_demand.csv
│   ├── retrieval.py                # TF-IDF retrieval of similar disruptions
│   ├── scenario_generation.py      # Gemini API calls (generate/elicit/revise/commit)
│   ├── inventory.py                # Safety stock / ROP / order-up-to formulas
│   ├── prompts.py                  # All LLM prompt templates
│   └── database.py                 # SQLite persistence
├── pages/
│   ├── signal_entry.py             # Step 1: disruption input + scenario trigger
│   ├── scenario_dialogue.py        # Steps 2–4: elicitation, revision, commitment
│   └── forecast_library.py         # Browse saved forecast records
├── data/
│   ├── generate_data.py            # Synthetic data generator
│   ├── synthetic_demand.csv        # 5 years of daily demand, 5 SKUs
│   └── disruptions.csv             # 20 historical disruption events
├── database/
│   └── forecast_records.db         # SQLite database (created on first run)
└── requirements.txt
```

## Setup

Requires Python 3.11+.

```bash
git clone git@github.com:hiyashbansal/surecast_indoswiss.git
cd surecast

python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt
```

## Running

```bash
streamlit run app.py
```

Then open the sidebar and enter a **Gemini API key** (get a free key at [aistudio.google.com](https://aistudio.google.com)) — required for scenario generation, elicitation, revision, and commitment. The key is kept in-session only and is never persisted.

To regenerate the synthetic demand and disruption data:

```bash
python data/generate_data.py
```

## Tech stack

- [Streamlit](https://streamlit.io) — UI
- [google-genai](https://pypi.org/project/google-genai/) — Gemini API client (model: `gemini-flash-latest`)
- [scikit-learn](https://scikit-learn.org) — TF-IDF retrieval
- [pandas](https://pandas.pydata.org) / [numpy](https://numpy.org) — data handling
- [Plotly](https://plotly.com/python/) — charts
- SQLite — forecast record persistence
