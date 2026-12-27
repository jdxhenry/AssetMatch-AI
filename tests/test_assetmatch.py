import pandas as pd
import pytest

from assetmatch.matching import candidate_pairs, pair_features, train_and_evaluate
from assetmatch.review_store import get_decisions, save_decision
from assetmatch.schema import normalize_records
from assetmatch.synthetic import generate_synthetic_inventory


def test_normalization_handles_aliases_and_common_variants():
    records = normalize_records(
        pd.DataFrame(
            [
                {
                    "computer_name": "DELL-LAT-5420-001.example.com",
                    "serial": "demo-123",
                    "vendor": "Dell Inc.",
                    "product_name": "Latitude 5420",
                }
            ]
        ),
        source_override="Lansweeper",
    )

    row = records.iloc[0]
    assert row["hostname_normalized"] == "delllat5420001"
    assert row["serial_normalized"] == "DEMO123"
    assert row["manufacturer_normalized"] == "dell"


def test_conflicting_serial_is_not_treated_as_an_exact_match():
    records = normalize_records(
        pd.DataFrame(
            [
                {"source": "A", "hostname": "same-device", "serial_number": "SERIAL-1", "model": "Model X"},
                {"source": "B", "hostname": "same-device", "serial_number": "SERIAL-2", "model": "Model X"},
            ]
        )
    )

    pairs = candidate_pairs(records)
    assert (0, 1) in pairs
    features = pair_features(records.iloc[0], records.iloc[1], pairs[(0, 1)])
    assert features["serial_conflict"] == 1.0
    assert features["serial_exact"] == 0.0


def test_synthetic_inventory_is_reproducible_and_contains_known_duplicates():
    first = generate_synthetic_inventory(asset_count=8, seed=9)
    second = generate_synthetic_inventory(asset_count=8, seed=9)

    pd.testing.assert_frame_equal(first, second)
    assert first.groupby("ground_truth_id").size().min() >= 2
    assert first["source"].nunique() >= 2


def test_training_evaluation_holds_out_assets_and_returns_metrics():
    classifier, metrics = train_and_evaluate(seed=7)

    assert classifier.classes_.tolist() == [0, 1]
    assert metrics["training_assets"] + metrics["test_assets"] == 120
    assert len(metrics["confusion_matrix"]) == 2
    assert 0.0 <= metrics["candidate_recall"] <= 1.0
    assert metrics["test_true_pairs"] > 0


def test_normalization_rejects_empty_identity_rows():
    with pytest.raises(ValueError, match="Every row"):
        normalize_records(pd.DataFrame([{"source": "SCCM", "hostname": "", "model": ""}]))


def test_review_decisions_persist_and_update(tmp_path, monkeypatch):
    monkeypatch.setenv("ASSETMATCH_DB_PATH", str(tmp_path / "reviews.sqlite3"))

    save_decision("pair-1", "confirmed", 0.91)
    save_decision("pair-1", "rejected", 0.42)

    decisions = get_decisions()
    assert len(decisions) == 1
    assert decisions.iloc[0]["decision"] == "rejected"
    assert decisions.iloc[0]["score"] == pytest.approx(0.42)
