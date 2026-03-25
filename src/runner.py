from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.cleaner import read_dataset
from src.schemas import ExperimentRecord
from src.simulator import LocalPromptSimulator
from src.template_manager import TemplateManager
from src.utils import current_timestamp, safe_format, save_table_file


def run_experiment(data_path: Path, template_name: str, output_path: Path, template_store: Path) -> pd.DataFrame:
    """批量运行提示词实验并保存结果。"""
    dataset = read_dataset(data_path)
    template = TemplateManager(template_store).get_template(template_name)
    simulator = LocalPromptSimulator()

    records: list[dict] = []
    for row in dataset.to_dict(orient="records"):
        prompt_text = safe_format(template.template_text, row)
        model_output = simulator.generate_response(
            prompt_text=prompt_text,
            input_text=row["input_text"],
            category=row.get("category", ""),
        )
        record = ExperimentRecord(
            sample_id=str(row["id"]),
            template_name=template.name,
            prompt_text=prompt_text,
            model_output=model_output,
            expected_output=str(row["expected_output"]).strip(),
            timestamp=current_timestamp(),
            category=str(row.get("category", "")).strip(),
        )
        records.append(record.to_dict())

    result_df = pd.DataFrame(records)
    save_table_file(output_path, result_df)
    return result_df
