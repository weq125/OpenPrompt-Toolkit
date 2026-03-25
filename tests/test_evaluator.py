from pathlib import Path

import pandas as pd

from src.comparator import compare_result_files
from src.evaluator import evaluate_result_file


def test_evaluate_result_file_returns_expected_metrics(tmp_path: Path) -> None:
    result_file = tmp_path / "result.csv"
    dataframe = pd.DataFrame(
        [
            {
                "sample_id": "1",
                "template_name": "qa_basic",
                "prompt_text": "请回答：1+1",
                "model_output": "2",
                "expected_output": "2",
                "timestamp": "2026-03-25T10:00:00",
            },
            {
                "sample_id": "2",
                "template_name": "qa_basic",
                "prompt_text": "请回答：法国首都",
                "model_output": "Paris",
                "expected_output": "London",
                "timestamp": "2026-03-25T10:00:01",
            },
        ]
    )
    dataframe.to_csv(result_file, index=False)

    report = evaluate_result_file(result_file)

    assert report["sample_count"] == 2
    assert report["exact_match_rate"] == 0.5
    assert report["average_output_length"] > 0


def test_compare_result_files_selects_better_run(tmp_path: Path) -> None:
    file_a = tmp_path / "a.csv"
    file_b = tmp_path / "b.csv"

    pd.DataFrame(
        [
            {
                "sample_id": "1",
                "template_name": "qa_basic",
                "prompt_text": "p1",
                "model_output": "正确答案",
                "expected_output": "正确答案",
                "timestamp": "2026-03-25T10:00:00",
            }
        ]
    ).to_csv(file_a, index=False)

    pd.DataFrame(
        [
            {
                "sample_id": "1",
                "template_name": "qa_basic",
                "prompt_text": "p1",
                "model_output": "错误答案",
                "expected_output": "正确答案",
                "timestamp": "2026-03-25T10:00:00",
            }
        ]
    ).to_csv(file_b, index=False)

    comparison = compare_result_files(file_a, file_b)

    assert comparison["better_exact_match"] == "A"
    assert comparison["better_similarity"] == "A"
