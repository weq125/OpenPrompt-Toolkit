from pathlib import Path

import pandas as pd

from src.cleaner import clean_dataset_file, read_dataset


def test_clean_dataset_file_removes_empty_and_duplicates(tmp_path: Path) -> None:
    raw_file = tmp_path / "raw.csv"
    raw_file.write_text(
        "\n".join(
            [
                "id,input_text,expected_output,category",
                "1, 你好 , 世界 ,greet",
                "2, 你好 , 世界 ,greet",
                "3,,缺失输入,greet",
                "4,Python 是什么？, 一种编程语言 ,fact",
            ]
        ),
        encoding="utf-8",
    )
    output_file = tmp_path / "cleaned.csv"

    summary = clean_dataset_file(raw_file, output_file)
    cleaned = pd.read_csv(output_file)

    assert summary["original_rows"] == 4
    assert summary["removed_empty_rows"] == 1
    assert summary["removed_duplicate_rows"] == 1
    assert summary["cleaned_rows"] == 2
    assert cleaned.loc[0, "input_text"] == "你好"
    assert "input_length" in cleaned.columns
    assert "expected_length" in cleaned.columns


def test_read_dataset_supports_missing_optional_category(tmp_path: Path) -> None:
    raw_file = tmp_path / "raw.json"
    raw_file.write_text(
        '[{"id":"1","input_text":"A","expected_output":"B"}]',
        encoding="utf-8",
    )

    dataset = read_dataset(raw_file)

    assert list(dataset.columns) == ["id", "input_text", "expected_output", "category"]
    assert dataset.loc[0, "category"] == ""
