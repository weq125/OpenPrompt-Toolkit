from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from src.schemas import PromptTemplate

try:
    from rich.console import Console
    from rich.table import Table
except ImportError:
    Console = None
    Table = None


class SimpleConsole:
    """在 rich 不可用时提供兼容输出。"""

    def print(self, message: Any) -> None:
        print(message)


console = Console() if Console is not None else SimpleConsole()


def current_timestamp() -> str:
    """返回 ISO 格式时间戳。"""
    return datetime.now().isoformat(timespec="seconds")


def ensure_parent_dir(path: Path) -> None:
    """确保目标文件的父目录存在。"""
    path.parent.mkdir(parents=True, exist_ok=True)


def load_json(path: Path) -> Any:
    """读取 JSON 文件内容。"""
    if not path.exists():
        raise FileNotFoundError(f"文件不存在：{path}")
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path: Path, data: Any) -> None:
    """保存 JSON 数据到文件。"""
    ensure_parent_dir(path)
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def load_table_file(path: Path) -> pd.DataFrame:
    """读取 CSV 或 JSON 表格文件。"""
    if not path.exists():
        raise FileNotFoundError(f"文件不存在：{path}")
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path)
    if suffix == ".json":
        return pd.read_json(path)
    raise ValueError(f"不支持的文件格式：{suffix}")


def save_table_file(path: Path, dataframe: pd.DataFrame) -> None:
    """保存 DataFrame 到 CSV 或 JSON 文件。"""
    ensure_parent_dir(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        dataframe.to_csv(path, index=False, encoding="utf-8-sig")
        return
    if suffix == ".json":
        save_json(path, dataframe.to_dict(orient="records"))
        return
    raise ValueError(f"不支持的文件格式：{suffix}")


def normalize_text(text: Any) -> str:
    """将任意输入转换为去首尾空格后的字符串。"""
    if text is None:
        return ""
    if pd.isna(text):
        return ""
    return str(text).strip()


def safe_format(template_text: str, values: dict[str, Any]) -> str:
    """使用安全字典格式化模板，缺失字段自动替换为空字符串。"""

    class SafeDict(dict):
        def __missing__(self, key: str) -> str:
            return ""

    normalized_values = {key: normalize_text(value) for key, value in values.items()}
    return template_text.format_map(SafeDict(normalized_values))


def print_template_list(templates: list[PromptTemplate]) -> None:
    """在终端打印模板列表。"""
    if Table is not None:
        table = Table(title="提示词模板列表")
        table.add_column("名称", style="cyan")
        table.add_column("描述", style="green")
        table.add_column("创建时间", style="magenta")
        for template in templates:
            table.add_row(template.name, template.description or "-", template.created_at or "-")
        console.print(table)
        return

    console.print("提示词模板列表")
    for template in templates:
        console.print(f"- {template.name} | {template.description or '-'} | {template.created_at or '-'}")


def print_template_details(template: PromptTemplate) -> None:
    """在终端打印模板详情。"""
    if Table is not None:
        table = Table(title=f"模板详情：{template.name}")
        table.add_column("字段", style="cyan")
        table.add_column("内容", style="green")
        table.add_row("name", template.name)
        table.add_row("description", template.description or "-")
        table.add_row("created_at", template.created_at or "-")
        table.add_row("template_text", template.template_text)
        console.print(table)
        return

    console.print(f"name: {template.name}")
    console.print(f"description: {template.description or '-'}")
    console.print(f"created_at: {template.created_at or '-'}")
    console.print(f"template_text: {template.template_text}")


def print_evaluation_summary(report: dict[str, Any]) -> None:
    """打印评测摘要。"""
    if Table is not None:
        table = Table(title="实验评测摘要")
        table.add_column("指标", style="cyan")
        table.add_column("数值", style="green")
        table.add_row("结果文件", str(report["run_file"]))
        table.add_row("样本数", str(report["sample_count"]))
        table.add_row("完全匹配率", f'{report["exact_match_rate"]:.2%}')
        table.add_row("平均相似度", f'{report["average_similarity"]:.4f}')
        table.add_row("平均输出长度", f'{report["average_output_length"]:.2f}')
        table.add_row("生成时间", report["generated_at"])
        console.print(table)
        return

    console.print("实验评测摘要")
    console.print(f"- 结果文件: {report['run_file']}")
    console.print(f"- 样本数: {report['sample_count']}")
    console.print(f"- 完全匹配率: {report['exact_match_rate']:.2%}")
    console.print(f"- 平均相似度: {report['average_similarity']:.4f}")
    console.print(f"- 平均输出长度: {report['average_output_length']:.2f}")
    console.print(f"- 生成时间: {report['generated_at']}")


def print_comparison_summary(comparison: dict[str, Any]) -> None:
    """打印实验结果对比摘要。"""
    if Table is not None:
        table = Table(title="实验结果对比")
        table.add_column("项目", style="cyan")
        table.add_column("A", style="green")
        table.add_column("B", style="magenta")
        table.add_row("文件", comparison["file_a"], comparison["file_b"])
        table.add_row("完全匹配率", f'{comparison["a_metrics"]["exact_match_rate"]:.2%}', f'{comparison["b_metrics"]["exact_match_rate"]:.2%}')
        table.add_row("平均相似度", f'{comparison["a_metrics"]["average_similarity"]:.4f}', f'{comparison["b_metrics"]["average_similarity"]:.4f}')
        table.add_row("平均输出长度", f'{comparison["a_metrics"]["average_output_length"]:.2f}', f'{comparison["b_metrics"]["average_output_length"]:.2f}')
        console.print(table)
    else:
        console.print("实验结果对比")
        console.print(f"- 文件A: {comparison['file_a']}")
        console.print(f"- 文件B: {comparison['file_b']}")
        console.print(f"- A 完全匹配率: {comparison['a_metrics']['exact_match_rate']:.2%}")
        console.print(f"- B 完全匹配率: {comparison['b_metrics']['exact_match_rate']:.2%}")
        console.print(f"- A 平均相似度: {comparison['a_metrics']['average_similarity']:.4f}")
        console.print(f"- B 平均相似度: {comparison['b_metrics']['average_similarity']:.4f}")
        console.print(f"- A 平均输出长度: {comparison['a_metrics']['average_output_length']:.2f}")
        console.print(f"- B 平均输出长度: {comparison['b_metrics']['average_output_length']:.2f}")

    console.print(f"完全匹配率更高：{comparison['better_exact_match']}")
    console.print(f"平均相似度更高：{comparison['better_similarity']}")
