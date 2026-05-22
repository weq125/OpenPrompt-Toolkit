from __future__ import annotations

import random
from pathlib import Path
from typing import Any

import pandas as pd

from src.cleaner import read_dataset
from src.utils import save_table_file


def label_column_for(dataframe: pd.DataFrame, requested: str | None = None) -> str:
    if requested:
        if requested not in dataframe.columns:
            raise ValueError(f"label column does not exist: {requested}")
        return requested
    if "category" in dataframe.columns:
        return "category"
    if "expected_output" in dataframe.columns:
        return "expected_output"
    raise ValueError("could not infer label column")


def _validate_sample_args(size: int, per_label: int | None, fraction: float | None) -> None:
    if size < 0:
        raise ValueError("size must be non-negative")
    if per_label is not None and per_label < 0:
        raise ValueError("per_label must be non-negative")
    if fraction is not None and not 0 < fraction <= 1:
        raise ValueError("fraction must be in the range (0, 1]")
    selected = sum(value is not None for value in [per_label, fraction])
    if size and selected:
        raise ValueError("use only one of size, per_label, or fraction")
    if not size and not selected:
        raise ValueError("one of size, per_label, or fraction is required")


def random_sample(
    dataframe: pd.DataFrame,
    *,
    size: int = 0,
    fraction: float | None = None,
    seed: int | None = None,
) -> pd.DataFrame:
    if size < 0:
        raise ValueError("size must be non-negative")
    if fraction is not None and not 0 < fraction <= 1:
        raise ValueError("fraction must be in the range (0, 1]")
    if size and fraction is not None:
        raise ValueError("use size or fraction, not both")
    if dataframe.empty:
        return dataframe.copy()
    if fraction is not None:
        return dataframe.sample(frac=fraction, random_state=seed).reset_index(drop=True)
    if size > len(dataframe):
        raise ValueError("size cannot exceed dataframe length")
    return dataframe.sample(n=size, random_state=seed).reset_index(drop=True)


def stratified_sample(
    dataframe: pd.DataFrame,
    *,
    label_column: str | None = None,
    per_label: int = 1,
    seed: int | None = None,
    allow_smaller: bool = False,
) -> pd.DataFrame:
    label_column = label_column_for(dataframe, label_column)
    if per_label < 0:
        raise ValueError("per_label must be non-negative")

    parts: list[pd.DataFrame] = []
    for label, group in dataframe.groupby(label_column, dropna=False, sort=True):
        if len(group) < per_label and not allow_smaller:
            raise ValueError(
                f"label {label!r} has {len(group)} rows, "
                f"but {per_label} rows were requested"
            )
        take = min(per_label, len(group))
        parts.append(group.sample(n=take, random_state=seed))

    if not parts:
        return dataframe.head(0).copy()
    sampled = pd.concat(parts, ignore_index=True)
    return sampled.sample(frac=1, random_state=seed).reset_index(drop=True)


def balanced_downsample(
    dataframe: pd.DataFrame,
    *,
    label_column: str | None = None,
    seed: int | None = None,
) -> pd.DataFrame:
    label_column = label_column_for(dataframe, label_column)
    if dataframe.empty:
        return dataframe.copy()
    counts = dataframe.groupby(label_column, dropna=False).size()
    target = int(counts.min())
    return stratified_sample(
        dataframe,
        label_column=label_column,
        per_label=target,
        seed=seed,
        allow_smaller=True,
    )


def train_test_split(
    dataframe: pd.DataFrame,
    *,
    test_size: int = 0,
    test_fraction: float | None = None,
    seed: int | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    if test_size < 0:
        raise ValueError("test_size must be non-negative")
    if test_fraction is not None and not 0 < test_fraction < 1:
        raise ValueError("test_fraction must be in the range (0, 1)")
    if test_size and test_fraction is not None:
        raise ValueError("use test_size or test_fraction, not both")
    if test_fraction is not None:
        test_size = int(round(len(dataframe) * test_fraction))
    if test_size > len(dataframe):
        raise ValueError("test_size cannot exceed dataframe length")

    shuffled = dataframe.sample(frac=1, random_state=seed).reset_index(drop=True)
    test = shuffled.head(test_size).reset_index(drop=True)
    train = shuffled.iloc[test_size:].reset_index(drop=True)
    return train, test


def stratified_train_test_split(
    dataframe: pd.DataFrame,
    *,
    label_column: str | None = None,
    test_per_label: int = 1,
    seed: int | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    label_column = label_column_for(dataframe, label_column)
    if test_per_label < 0:
        raise ValueError("test_per_label must be non-negative")

    train_parts: list[pd.DataFrame] = []
    test_parts: list[pd.DataFrame] = []
    for label, group in dataframe.groupby(label_column, dropna=False, sort=True):
        if test_per_label > len(group):
            raise ValueError(
                f"label {label!r} has {len(group)} rows, "
                f"but {test_per_label} test rows were requested"
            )
        shuffled = group.sample(frac=1, random_state=seed)
        test_parts.append(shuffled.head(test_per_label))
        train_parts.append(shuffled.iloc[test_per_label:])

    train = pd.concat(train_parts, ignore_index=True) if train_parts else dataframe.head(0)
    test = pd.concat(test_parts, ignore_index=True) if test_parts else dataframe.head(0)
    return (
        train.sample(frac=1, random_state=seed).reset_index(drop=True),
        test.sample(frac=1, random_state=seed).reset_index(drop=True),
    )


def sample_dataset_file(
    input_path: Path,
    output_path: Path,
    *,
    mode: str = "random",
    size: int = 0,
    fraction: float | None = None,
    label_column: str | None = None,
    per_label: int = 1,
    seed: int | None = None,
    allow_smaller: bool = False,
) -> dict[str, Any]:
    dataframe = read_dataset(input_path)
    if mode == "random":
        sampled = random_sample(dataframe, size=size, fraction=fraction, seed=seed)
    elif mode == "stratified":
        sampled = stratified_sample(
            dataframe,
            label_column=label_column,
            per_label=per_label,
            seed=seed,
            allow_smaller=allow_smaller,
        )
    elif mode == "balanced":
        sampled = balanced_downsample(dataframe, label_column=label_column, seed=seed)
    else:
        raise ValueError("mode must be one of: random, stratified, balanced")

    save_table_file(output_path, sampled)
    return {
        "input_file": str(input_path),
        "output_file": str(output_path),
        "mode": mode,
        "input_rows": int(len(dataframe)),
        "sampled_rows": int(len(sampled)),
        "seed": seed,
    }


def k_fold_indices(size: int, folds: int) -> list[list[int]]:
    if size < 0:
        raise ValueError("size must be non-negative")
    if folds <= 1:
        raise ValueError("folds must be greater than one")
    if size and folds > size:
        raise ValueError("folds cannot exceed size")

    buckets: list[list[int]] = [[] for _ in range(folds)]
    for index in range(size):
        buckets[index % folds].append(index)
    return buckets


def bootstrap_sample(dataframe: pd.DataFrame, *, size: int | None = None, seed: int | None = None) -> pd.DataFrame:
    if dataframe.empty:
        return dataframe.copy()
    rng = random.Random(seed)
    target_size = len(dataframe) if size is None else size
    if target_size < 0:
        raise ValueError("size must be non-negative")
    indices = [rng.randrange(len(dataframe)) for _ in range(target_size)]
    return dataframe.iloc[indices].reset_index(drop=True)

