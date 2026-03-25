from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.utils import load_table_file, normalize_text, save_table_file

REQUIRED_COLUMNS = ["id", "input_text", "expected_output"]
STANDARD_COLUMNS = ["id", "input_text", "expected_output", "category"]


def read_dataset(input_path: Path) -> pd.DataFrame:
    """读取原始数据并统一字段格式。"""
    dataframe = load_table_file(input_path)
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in dataframe.columns]
    if missing_columns:
        raise ValueError(f"数据缺少必需字段：{missing_columns}")

    normalized = dataframe.copy()
    if "category" not in normalized.columns:
        normalized["category"] = ""
    normalized = normalized[STANDARD_COLUMNS]
    return normalized


def clean_dataframe(dataframe: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """清洗数据集并返回清洗后的 DataFrame 和统计信息。"""
    cleaned = dataframe.copy()

    for column in STANDARD_COLUMNS:
        cleaned[column] = cleaned[column].apply(normalize_text)

    original_count = len(cleaned)
    cleaned = cleaned[
        (cleaned["id"] != "")
        & (cleaned["input_text"] != "")
        & (cleaned["expected_output"] != "")
    ].copy()
    after_empty_count = len(cleaned)

    cleaned = cleaned.drop_duplicates(
        subset=["input_text", "expected_output", "category"], keep="first"
    ).copy()
    after_dedup_count = len(cleaned)

    cleaned["input_length"] = cleaned["input_text"].map(len)
    cleaned["expected_length"] = cleaned["expected_output"].map(len)

    summary = {
        "original_rows": original_count,
        "removed_empty_rows": original_count - after_empty_count,
        "removed_duplicate_rows": after_empty_count - after_dedup_count,
        "cleaned_rows": len(cleaned),
        "avg_input_length": round(float(cleaned["input_length"].mean()) if not cleaned.empty else 0.0, 2),
        "avg_expected_length": round(float(cleaned["expected_length"].mean()) if not cleaned.empty else 0.0, 2),
    }
    return cleaned, summary


def clean_dataset_file(input_path: Path, output_path: Path) -> dict[str, Any]:
    """读取、清洗并保存数据集，返回清洗摘要。"""
    dataset = read_dataset(input_path)
    cleaned, summary = clean_dataframe(dataset)

    if output_path.suffix.lower() != ".csv":
        raise ValueError("清洗结果请保存为 CSV 文件。")

    save_table_file(output_path, cleaned)
    return summary

