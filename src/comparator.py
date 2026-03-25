from __future__ import annotations

from pathlib import Path
from typing import Any

from src.evaluator import evaluate_result_file


def _pick_better_label(metric_a: float, metric_b: float, label_a: str, label_b: str) -> str:
    """返回某项指标更优的一方。"""
    if metric_a > metric_b:
        return label_a
    if metric_b > metric_a:
        return label_b
    return "平局"


def compare_result_files(file_a: Path, file_b: Path) -> dict[str, Any]:
    """比较两个实验结果文件的核心指标。"""
    report_a = evaluate_result_file(file_a)
    report_b = evaluate_result_file(file_b)

    comparison = {
        "file_a": str(file_a),
        "file_b": str(file_b),
        "a_metrics": report_a,
        "b_metrics": report_b,
        "better_similarity": _pick_better_label(
            report_a["average_similarity"],
            report_b["average_similarity"],
            "A",
            "B",
        ),
        "better_exact_match": _pick_better_label(
            report_a["exact_match_rate"],
            report_b["exact_match_rate"],
            "A",
            "B",
        ),
    }
    return comparison
