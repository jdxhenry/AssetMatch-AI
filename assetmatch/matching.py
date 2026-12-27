"""Candidate retrieval, pair scoring, and held-out synthetic evaluation."""

from __future__ import annotations

import itertools
import random
from difflib import SequenceMatcher
from typing import Any

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.neighbors import NearestNeighbors

from assetmatch.synthetic import generate_synthetic_inventory

FEATURE_COLUMNS = [
    "hostname_similarity",
    "serial_exact",
    "serial_conflict",
    "manufacturer_similarity",
    "model_similarity",
    "os_similarity",
    "device_type_similarity",
    "cosine_similarity",
]


def _description(row: pd.Series) -> str:
    fields = ("hostname", "manufacturer", "model", "operating_system", "device_type")
    return " ".join(str(row.get(field, "") or "") for field in fields).strip()


def _similarity(left: Any, right: Any) -> float:
    a, b = str(left or ""), str(right or "")
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def candidate_pairs(records: pd.DataFrame, neighbors: int = 5) -> dict[tuple[int, int], float]:
    """Retrieve cross-source candidates using TF-IDF cosine neighbors and serial blocks."""
    if len(records) < 2:
        return {}
    texts = records.apply(_description, axis=1).tolist()
    matrix = TfidfVectorizer(
        analyzer="char",
        ngram_range=(2, 4),
        min_df=1,
        sublinear_tf=True,
    ).fit_transform(texts)
    count = min(max(2, neighbors + 1), len(records))
    model = NearestNeighbors(metric="cosine", algorithm="brute", n_neighbors=count)
    model.fit(matrix)
    distances, indices = model.kneighbors(matrix)

    pairs: dict[tuple[int, int], float] = {}
    for left_index, (row_distances, row_indices) in enumerate(zip(distances, indices)):
        for distance, right_index in zip(row_distances, row_indices):
            right_index = int(right_index)
            if left_index == right_index:
                continue
            left_source = str(records.iloc[left_index].get("source", ""))
            right_source = str(records.iloc[right_index].get("source", ""))
            if not left_source or left_source == right_source:
                continue
            pair = tuple(sorted((left_index, right_index)))
            pairs[pair] = max(pairs.get(pair, 0.0), float(1.0 - distance))

    if "serial_normalized" in records.columns:
        serial_groups = records.loc[records["serial_normalized"].ne("")].groupby("serial_normalized").groups
        for indices_for_serial in serial_groups.values():
            for left_index, right_index in itertools.combinations(indices_for_serial, 2):
                if records.iloc[left_index]["source"] != records.iloc[right_index]["source"]:
                    pairs.setdefault(tuple(sorted((left_index, right_index))), 1.0)
    return pairs


def pair_features(
    left: pd.Series,
    right: pd.Series,
    cosine_similarity: float = 0.0,
) -> dict[str, float]:
    """Extract interpretable pair-level features; missing values add no similarity."""
    left_serial = str(left.get("serial_normalized", "") or "")
    right_serial = str(right.get("serial_normalized", "") or "")
    return {
        "hostname_similarity": _similarity(
            left.get("hostname_normalized", ""), right.get("hostname_normalized", "")
        ),
        "serial_exact": float(bool(left_serial and right_serial and left_serial == right_serial)),
        "serial_conflict": float(bool(left_serial and right_serial and left_serial != right_serial)),
        "manufacturer_similarity": _similarity(
            left.get("manufacturer_normalized", ""), right.get("manufacturer_normalized", "")
        ),
        "model_similarity": _similarity(
            left.get("model_normalized", ""), right.get("model_normalized", "")
        ),
        "os_similarity": _similarity(
            left.get("operating_system_normalized", ""),
            right.get("operating_system_normalized", ""),
        ),
        "device_type_similarity": _similarity(
            left.get("device_type_normalized", ""), right.get("device_type_normalized", "")
        ),
        "cosine_similarity": float(cosine_similarity),
    }


def _labelled_candidate_frame(records: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    candidates = candidate_pairs(records)
    feature_rows: list[dict[str, float]] = []
    labels: list[int] = []
    ground_truth = records["ground_truth_id"].astype(str).tolist()

    for (left_index, right_index), cosine in candidates.items():
        left, right = records.iloc[left_index], records.iloc[right_index]
        feature_rows.append(pair_features(left, right, cosine))
        labels.append(int(ground_truth[left_index] == ground_truth[right_index]))

    all_true_pairs = sum(
        1
        for left_index, right_index in itertools.combinations(range(len(records)), 2)
        if ground_truth[left_index] == ground_truth[right_index]
        and records.iloc[left_index]["source"] != records.iloc[right_index]["source"]
    )
    return pd.DataFrame(feature_rows, columns=FEATURE_COLUMNS).assign(label=labels), all_true_pairs


def train_and_evaluate(seed: int = 41) -> tuple[LogisticRegression, dict[str, Any]]:
    """Train on one set of synthetic asset identities and evaluate on held-out identities."""
    records = generate_synthetic_inventory(asset_count=120, seed=seed)
    asset_ids = records["ground_truth_id"].drop_duplicates().tolist()
    rng = random.Random(seed)
    rng.shuffle(asset_ids)
    split_at = max(1, int(len(asset_ids) * 0.75))
    train_ids, test_ids = set(asset_ids[:split_at]), set(asset_ids[split_at:])

    training = records[records["ground_truth_id"].isin(train_ids)].reset_index(drop=True)
    testing = records[records["ground_truth_id"].isin(test_ids)].reset_index(drop=True)
    train_pairs, _ = _labelled_candidate_frame(training)
    test_pairs, all_true_test_pairs = _labelled_candidate_frame(testing)
    if train_pairs.empty or train_pairs["label"].nunique() < 2:
        raise ValueError("Synthetic training data did not produce both positive and negative pairs.")

    classifier = LogisticRegression(class_weight="balanced", max_iter=1000, random_state=seed)
    classifier.fit(train_pairs[FEATURE_COLUMNS], train_pairs["label"])

    if test_pairs.empty:
        predictions = np.array([], dtype=int)
        labels = np.array([], dtype=int)
    else:
        labels = test_pairs["label"].to_numpy(dtype=int)
        predictions = classifier.predict(test_pairs[FEATURE_COLUMNS])

    retrieved_true = int(test_pairs["label"].sum()) if not test_pairs.empty else 0
    baseline_predictions = (
        test_pairs["serial_exact"].to_numpy(dtype=int) if not test_pairs.empty else np.array([], dtype=int)
    )
    baseline_false_positives = int(
        ((baseline_predictions == 1) & (labels == 0)).sum()
    )
    metrics = {
        "precision": float(precision_score(labels, predictions, zero_division=0)),
        "recall": float(recall_score(labels, predictions, zero_division=0)),
        "f1": float(f1_score(labels, predictions, zero_division=0)),
        "confusion_matrix": confusion_matrix(labels, predictions, labels=[0, 1]).tolist(),
        "false_positives": int(((predictions == 1) & (labels == 0)).sum()),
        "exact_serial_baseline": {
            "precision": float(precision_score(labels, baseline_predictions, zero_division=0)),
            "recall": float(recall_score(labels, baseline_predictions, zero_division=0)),
            "f1": float(f1_score(labels, baseline_predictions, zero_division=0)),
            "confusion_matrix": confusion_matrix(
                labels, baseline_predictions, labels=[0, 1]
            ).tolist(),
            "false_positives": baseline_false_positives,
        },
        "candidate_recall": float(retrieved_true / all_true_test_pairs) if all_true_test_pairs else 0.0,
        "test_candidate_pairs": int(len(test_pairs)),
        "test_true_pairs": int(all_true_test_pairs),
        "training_assets": len(train_ids),
        "test_assets": len(test_ids),
    }
    return classifier, metrics


def score_inventory(
    records: pd.DataFrame,
    classifier: LogisticRegression | None = None,
    threshold: float = 0.5,
    neighbors: int = 5,
) -> pd.DataFrame:
    """Score retrieved pairs and attach evidence without making automatic merges."""
    if classifier is None:
        classifier, _ = train_and_evaluate()
    candidates = candidate_pairs(records, neighbors=neighbors)
    rows: list[dict[str, Any]] = []
    for (left_index, right_index), cosine in candidates.items():
        left, right = records.iloc[left_index], records.iloc[right_index]
        features = pair_features(left, right, cosine)
        probability = float(classifier.predict_proba(pd.DataFrame([features])[FEATURE_COLUMNS])[0, 1])
        rows.append(
            {
                "pair_key": "::".join(
                    sorted(
                        (
                            f"{left.get('source', '')}:{left.get('record_id', left_index)}",
                            f"{right.get('source', '')}:{right.get('record_id', right_index)}",
                        )
                    )
                ),
                "record_a": str(left.get("record_id", left_index)),
                "source_a": str(left.get("source", "")),
                "hostname_a": str(left.get("hostname", "")),
                "serial_a": str(left.get("serial_number", "")),
                "manufacturer_a": str(left.get("manufacturer", "")),
                "model_a": str(left.get("model", "")),
                "record_b": str(right.get("record_id", right_index)),
                "source_b": str(right.get("source", "")),
                "hostname_b": str(right.get("hostname", "")),
                "serial_b": str(right.get("serial_number", "")),
                "manufacturer_b": str(right.get("manufacturer", "")),
                "model_b": str(right.get("model", "")),
                "match_probability": probability,
                "recommendation": "Review match" if probability >= threshold else "Low confidence",
                "serial_conflict": bool(features["serial_conflict"]),
                "exact_serial_match": bool(features["serial_exact"]),
                **features,
            }
        )
    return pd.DataFrame(rows).sort_values(
        ["match_probability", "exact_serial_match"], ascending=[False, False]
    ).reset_index(drop=True) if rows else pd.DataFrame()
