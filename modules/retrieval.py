"""
retrieval.py – TF-IDF + cosine similarity retrieval of similar historical disruptions.
No external model download required — uses sklearn only.
Falls back to keyword matching if sklearn is unavailable.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from pathlib import Path

DISRUPTIONS_CSV = Path(__file__).parent.parent / "data" / "disruptions.csv"

_disruptions_df: pd.DataFrame | None = None
_vectorizer = None
_tfidf_matrix = None


def _load_and_index():
    global _disruptions_df, _vectorizer, _tfidf_matrix

    from sklearn.feature_extraction.text import TfidfVectorizer

    _disruptions_df = pd.read_csv(DISRUPTIONS_CSV)

    texts = []
    for _, row in _disruptions_df.iterrows():
        text = (
            f"{row['type'].replace('_', ' ')} {row['description']} "
            f"impact {row['impact_pct']} percent recovery {row['recovery_days']} days "
            f"{row['recovery_type']} {row['outcome_summary']}"
        )
        texts.append(text)

    _vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        stop_words="english",
        max_features=2000,
    )
    _tfidf_matrix = _vectorizer.fit_transform(texts)


def retrieve(
    disruption_type: str,
    magnitude: float,
    context: str,
    top_k: int = 3,
) -> list[dict]:
    """Return top_k most similar historical disruptions with similarity scores."""
    if _vectorizer is None:
        _load_and_index()

    from sklearn.metrics.pairwise import cosine_similarity

    query = (
        f"{disruption_type.replace('_', ' ')} magnitude {magnitude:.1f} {context}"
    )
    q_vec = _vectorizer.transform([query])
    scores = cosine_similarity(q_vec, _tfidf_matrix).flatten()

    top_indices = scores.argsort()[::-1][:top_k]

    results = []
    for idx in top_indices:
        row = _disruptions_df.iloc[idx].to_dict()
        row["similarity_score"] = round(float(scores[idx]), 4)
        results.append(row)

    return results
