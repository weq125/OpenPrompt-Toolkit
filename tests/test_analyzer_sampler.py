from pathlib import Path

import pandas as pd

from src.analyzer import analyze_dataset, analyze_results, infer_file_kind
from src.sampler import (
    balanced_downsample,
    bootstrap_sample,
    k_fold_indices,
    random_sample,
    stratified_sample,
    stratified_train_test_split,
)


def make_dataset() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"id": "1", "input_text": "first", "expected_output": "yes", "category": "a"},
            {"id": "2", "input_text": "second", "expected_output": "yes", "category": "a"},
            {"id": "3", "input_text": "third", "expected_output": "no", "category": "b"},
            {"id": "4", "input_text": "fourth", "expected_output": "no", "category": "b"},
            {"id": "5", "input_text": "fifth", "expected_output": "maybe", "category": "b"},
        ]
    )


def test_analyze_dataset_reports_distribution() -> None:
    report = analyze_dataset(make_dataset())

    assert report["row_count"] == 5
    assert report["duplicate_content_rows"] == 0
    assert report["input_length"]["mean"] > 0
    assert report["category_distribution"][0]["value"] == "b"


def test_analyze_dataset_flags_empty_required_values() -> None:
    dataframe = make_dataset()
    dataframe.loc[0, "input_text"] = ""

    report = analyze_dataset(dataframe)

    assert report["empty_required"]["input_text"] == 1
    assert any("input_text" in issue for issue in report["issues"])


def test_analyze_results_reports_exact_match_rate() -> None:
    dataframe = pd.DataFrame(
        [
            {
                "sample_id": "1",
                "template_name": "basic",
                "prompt_text": "p1",
                "model_output": "yes",
                "expected_output": "yes",
                "timestamp": "2026-01-01T00:00:00",
            },
            {
                "sample_id": "2",
                "template_name": "basic",
                "prompt_text": "p2",
                "model_output": "no",
                "expected_output": "yes",
                "timestamp": "2026-01-01T00:00:01",
            },
        ]
    )

    report = analyze_results(dataframe)

    assert report["exact_match_count"] == 1
    assert report["exact_match_rate"] == 0.5
    assert report["template_distribution"][0]["value"] == "basic"


def test_infer_file_kind() -> None:
    assert infer_file_kind(make_dataset()) == "dataset"

    result = pd.DataFrame(
        columns=[
            "sample_id",
            "template_name",
            "prompt_text",
            "model_output",
            "expected_output",
            "timestamp",
        ]
    )
    assert infer_file_kind(result) == "results"


def test_random_sample_is_reproducible() -> None:
    first = random_sample(make_dataset(), size=2, seed=42)
    second = random_sample(make_dataset(), size=2, seed=42)

    assert first["id"].tolist() == second["id"].tolist()
    assert len(first) == 2


def test_stratified_sample_returns_per_label_rows() -> None:
    sampled = stratified_sample(make_dataset(), label_column="category", per_label=2, seed=3)

    assert len(sampled) == 4
    assert sampled.groupby("category").size().to_dict() == {"a": 2, "b": 2}


def test_balanced_downsample_matches_minority_class() -> None:
    balanced = balanced_downsample(make_dataset(), label_column="category", seed=2)

    assert balanced.groupby("category").size().to_dict() == {"a": 2, "b": 2}


def test_stratified_train_test_split() -> None:
    train, test = stratified_train_test_split(
        make_dataset(),
        label_column="category",
        test_per_label=1,
        seed=1,
    )

    assert test.groupby("category").size().to_dict() == {"a": 1, "b": 1}
    assert len(train) == 3


def test_k_fold_indices() -> None:
    folds = k_fold_indices(5, 3)

    assert folds == [[0, 3], [1, 4], [2]]


def test_bootstrap_sample_uses_replacement() -> None:
    sampled = bootstrap_sample(make_dataset(), size=8, seed=7)

    assert len(sampled) == 8
    assert set(sampled.columns) == set(make_dataset().columns)

