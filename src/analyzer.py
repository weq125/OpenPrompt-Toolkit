from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd

from src.cleaner import REQUIRED_COLUMNS, STANDARD_COLUMNS
from src.evaluator import REQUIRED_RESULT_COLUMNS
from src.utils import load_table_file, normalize_text, save_json


def _series_to_text(series: pd.Series) -> pd.Series:
    return series.apply(normalize_text)


def _round(value: float, digits: int = 4) -> float:
    return round(float(value), digits)


def _length_summary(values: pd.Series) -> dict[str, float]:
    lengths = values.map(len)
    if lengths.empty:
        return {
            "min": 0.0,
            "max": 0.0,
            "mean": 0.0,
            "median": 0.0,
            "empty_count": 0.0,
        }
    return {
        "min": _round(lengths.min()),
        "max": _round(lengths.max()),
        "mean": _round(lengths.mean()),
        "median": _round(lengths.median()),
        "empty_count": _round((lengths == 0).sum()),
    }


def _top_values(values: pd.Series, limit: int = 10) -> list[dict[str, Any]]:
    counter = Counter(_series_to_text(values))
    rows = []
    for value, count in counter.most_common(limit):
        rows.append({"value": value, "count": int(count)})
    return rows


def validate_dataset_columns(dataframe: pd.DataFrame) -> list[str]:
    issues: list[str] = []
    missing_required = [column for column in REQUIRED_COLUMNS if column not in dataframe.columns]
    if missing_required:
        issues.append(f"missing required columns: {', '.join(missing_required)}")
    unknown_columns = [
        column
        for column in dataframe.columns
        if column not in set(STANDARD_COLUMNS + ["input_length", "expected_length"])
    ]
    if unknown_columns:
        issues.append(f"unknown columns: {', '.join(unknown_columns)}")
    return issues


def validate_result_columns(dataframe: pd.DataFrame) -> list[str]:
    missing_required = [column for column in REQUIRED_RESULT_COLUMNS if column not in dataframe.columns]
    if missing_required:
        return [f"missing required columns: {', '.join(missing_required)}"]
    return []


def analyze_dataset(dataframe: pd.DataFrame) -> dict[str, Any]:
    working = dataframe.copy()
    issues = validate_dataset_columns(working)

    for column in REQUIRED_COLUMNS:
        if column not in working.columns:
            working[column] = ""
    if "category" not in working.columns:
        working["category"] = ""

    for column in STANDARD_COLUMNS:
        working[column] = _series_to_text(working[column])

    duplicate_mask = working.duplicated(
        subset=["input_text", "expected_output", "category"],
        keep=False,
    )
    empty_required: dict[str, int] = {}
    for column in REQUIRED_COLUMNS:
        empty_required[column] = int((working[column] == "").sum())
        if empty_required[column] > 0:
            issues.append(f"{column} has {empty_required[column]} empty values")

    id_duplicates = int(working["id"].duplicated(keep=False).sum())
    if id_duplicates > 0:
        issues.append(f"id has {id_duplicates} duplicated rows")

    duplicate_rows = int(duplicate_mask.sum())
    if duplicate_rows > 0:
        issues.append(f"dataset has {duplicate_rows} duplicate content rows")

    return {
        "row_count": int(len(working)),
        "column_count": int(len(working.columns)),
        "columns": list(working.columns),
        "issues": issues,
        "empty_required": empty_required,
        "duplicate_content_rows": duplicate_rows,
        "duplicate_id_rows": id_duplicates,
        "category_distribution": _top_values(working["category"], limit=20),
        "input_length": _length_summary(working["input_text"]),
        "expected_length": _length_summary(working["expected_output"]),
    }


def analyze_results(dataframe: pd.DataFrame) -> dict[str, Any]:
    working = dataframe.copy()
    issues = validate_result_columns(working)

    for column in REQUIRED_RESULT_COLUMNS:
        if column not in working.columns:
            working[column] = ""

    for column in REQUIRED_RESULT_COLUMNS:
        working[column] = _series_to_text(working[column])

    exact_matches = working["model_output"] == working["expected_output"]
    empty_outputs = working["model_output"] == ""
    missing_expected = working["expected_output"] == ""
    prompt_duplicates = working.duplicated(subset=["prompt_text"], keep=False)

    if int(empty_outputs.sum()) > 0:
        issues.append(f"model_output has {int(empty_outputs.sum())} empty values")
    if int(missing_expected.sum()) > 0:
        issues.append(f"expected_output has {int(missing_expected.sum())} empty values")
    if int(prompt_duplicates.sum()) > 0:
        issues.append(f"prompt_text has {int(prompt_duplicates.sum())} duplicated rows")

    output_lengths = working["model_output"].map(len)
    expected_lengths = working["expected_output"].map(len)
    length_delta = (output_lengths - expected_lengths).abs()

    return {
        "row_count": int(len(working)),
        "issues": issues,
        "exact_match_count": int(exact_matches.sum()),
        "exact_match_rate": _round(exact_matches.mean() if len(working) else 0.0),
        "empty_output_count": int(empty_outputs.sum()),
        "duplicate_prompt_rows": int(prompt_duplicates.sum()),
        "template_distribution": _top_values(working["template_name"], limit=20),
        "output_length": _length_summary(working["model_output"]),
        "expected_length": _length_summary(working["expected_output"]),
        "average_length_delta": _round(length_delta.mean() if len(working) else 0.0),
    }


def analyze_file(
    input_path: Path,
    *,
    kind: str = "auto",
    report_path: Path | None = None,
) -> dict[str, Any]:
    dataframe = load_table_file(input_path)
    resolved_kind = infer_file_kind(dataframe, requested=kind)
    if resolved_kind == "dataset":
        report = analyze_dataset(dataframe)
    elif resolved_kind == "results":
        report = analyze_results(dataframe)
    else:
        raise ValueError(f"unsupported analysis kind: {kind}")

    report["kind"] = resolved_kind
    report["input_file"] = str(input_path)
    if report_path is not None:
        save_json(report_path, report)
    return report


def infer_file_kind(dataframe: pd.DataFrame, *, requested: str = "auto") -> str:
    if requested in {"dataset", "results"}:
        return requested
    if requested != "auto":
        raise ValueError("kind must be one of: auto, dataset, results")

    columns = set(dataframe.columns)
    if set(REQUIRED_RESULT_COLUMNS).issubset(columns):
        return "results"
    if set(REQUIRED_COLUMNS).issubset(columns):
        return "dataset"
    raise ValueError("could not infer file kind from columns")


def format_analysis_report(report: dict[str, Any]) -> str:
    lines = [
        f"kind: {report.get('kind', '-')}",
        f"input_file: {report.get('input_file', '-')}",
        f"row_count: {report.get('row_count', 0)}",
    ]

    issues = report.get("issues", [])
    if issues:
        lines.append("issues:")
        for issue in issues:
            lines.append(f"- {issue}")
    else:
        lines.append("issues: none")

    if report.get("kind") == "dataset":
        lines.extend(_format_dataset_section(report))
    elif report.get("kind") == "results":
        lines.extend(_format_results_section(report))
    return "\n".join(lines)


def _format_dataset_section(report: dict[str, Any]) -> list[str]:
    input_length = report.get("input_length", {})
    expected_length = report.get("expected_length", {})
    return [
        f"duplicate_content_rows: {report.get('duplicate_content_rows', 0)}",
        f"duplicate_id_rows: {report.get('duplicate_id_rows', 0)}",
        f"avg_input_length: {input_length.get('mean', 0.0)}",
        f"avg_expected_length: {expected_length.get('mean', 0.0)}",
        "category_distribution:",
        *_format_distribution(report.get("category_distribution", [])),
    ]


def _format_results_section(report: dict[str, Any]) -> list[str]:
    output_length = report.get("output_length", {})
    return [
        f"exact_match_count: {report.get('exact_match_count', 0)}",
        f"exact_match_rate: {report.get('exact_match_rate', 0.0):.2%}",
        f"empty_output_count: {report.get('empty_output_count', 0)}",
        f"avg_output_length: {output_length.get('mean', 0.0)}",
        f"average_length_delta: {report.get('average_length_delta', 0.0)}",
        "template_distribution:",
        *_format_distribution(report.get("template_distribution", [])),
    ]


def _format_distribution(rows: list[dict[str, Any]]) -> list[str]:
    if not rows:
        return ["- none"]
    return [f"- {row['value'] or '(empty)'}: {row['count']}" for row in rows]

