from __future__ import annotations

from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

import pandas as pd

from src.schemas import EvaluationReport
from src.utils import current_timestamp, load_table_file, normalize_text, save_json

REQUIRED_RESULT_COLUMNS = [
    "sample_id",
    "template_name",
    "prompt_text",
    "model_output",
    "expected_output",
    "timestamp",
]


def evaluate_dataframe(dataframe: pd.DataFrame, run_file: str = "") -> dict[str, Any]:
    """计算实验结果评测指标。"""
    missing_columns = [column for column in REQUIRED_RESULT_COLUMNS if column not in dataframe.columns]
    if missing_columns:
        raise ValueError(f"实验结果缺少必需字段：{missing_columns}")

    working = dataframe.copy()
    working["model_output"] = working["model_output"].apply(normalize_text)
    working["expected_output"] = working["expected_output"].apply(normalize_text)
    working["exact_match"] = working.apply(
        lambda row: row["model_output"] == row["expected_output"], axis=1
    )
    working["similarity"] = working.apply(
        lambda row: SequenceMatcher(None, row["model_output"], row["expected_output"]).ratio(),
        axis=1,
    )
    working["output_length"] = working["model_output"].map(len)

    report = EvaluationReport(
        run_file=run_file,
        sample_count=int(len(working)),
        exact_match_rate=float(working["exact_match"].mean()) if not working.empty else 0.0,
        average_similarity=float(working["similarity"].mean()) if not working.empty else 0.0,
        average_output_length=float(working["output_length"].mean()) if not working.empty else 0.0,
        generated_at=current_timestamp(),
    )
    return report.to_dict()


def evaluate_result_file(input_path: Path, report_path: Path | None = None) -> dict[str, Any]:
    """读取结果文件并生成评测报告。"""
    dataframe = load_table_file(input_path)
    report = evaluate_dataframe(dataframe, run_file=str(input_path))
    if report_path is not None:
        save_json(report_path, report)
    return report
