"""
database.py – SQLite persistence for forecast records.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "database" / "forecast_records.db"


def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(DB_PATH))
    con.row_factory = sqlite3.Row
    return con


def init_db() -> None:
    with _conn() as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS forecast_records (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp   TEXT    NOT NULL,
                sku         TEXT    NOT NULL,
                disruption_type TEXT NOT NULL,
                magnitude   REAL    NOT NULL,
                context     TEXT,
                retrieved_events    TEXT,
                initial_scenarios   TEXT,
                dialogue_history    TEXT,
                revised_scenarios   TEXT,
                selected_scenario_label TEXT,
                selected_scenario   TEXT,
                inventory_params    TEXT,
                commitment          TEXT
            )
            """
        )


def save_record(record: dict) -> int:
    init_db()

    def j(x):
        return json.dumps(x) if x is not None else None

    with _conn() as con:
        cur = con.execute(
            """
            INSERT INTO forecast_records (
                timestamp, sku, disruption_type, magnitude, context,
                retrieved_events, initial_scenarios, dialogue_history,
                revised_scenarios, selected_scenario_label, selected_scenario,
                inventory_params, commitment
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                datetime.utcnow().isoformat(),
                record.get("sku", ""),
                record.get("disruption_type", ""),
                float(record.get("magnitude", 0)),
                record.get("context", ""),
                j(record.get("retrieved_events")),
                j(record.get("initial_scenarios")),
                j(record.get("dialogue_history")),
                j(record.get("revised_scenarios")),
                record.get("selected_scenario_label", ""),
                j(record.get("selected_scenario")),
                j(record.get("inventory_params")),
                j(record.get("commitment")),
            ),
        )
        return cur.lastrowid


def load_all_records() -> list[dict]:
    init_db()
    with _conn() as con:
        rows = con.execute(
            "SELECT * FROM forecast_records ORDER BY id DESC"
        ).fetchall()

    results = []
    for row in rows:
        d = dict(row)
        for key in [
            "retrieved_events",
            "initial_scenarios",
            "dialogue_history",
            "revised_scenarios",
            "selected_scenario",
            "inventory_params",
            "commitment",
        ]:
            if d[key]:
                try:
                    d[key] = json.loads(d[key])
                except Exception:
                    pass
        results.append(d)
    return results
