from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class PromptTemplate:
    """提示词模板数据结构。"""

    name: str
    template_text: str
    description: str = ""
    created_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        """将模板对象转换为字典。"""
        return asdict(self)


@dataclass
class ExperimentRecord:
    """实验结果记录。"""

    sample_id: str
    template_name: str
    prompt_text: str
    model_output: str
    expected_output: str
    timestamp: str
    category: str = ""

    def to_dict(self) -> dict[str, Any]:
        """将实验记录转换为字典。"""
        return asdict(self)


@dataclass
class EvaluationReport:
    """评测报告数据结构。"""

    run_file: str
    sample_count: int
    exact_match_rate: float
    average_similarity: float
    average_output_length: float
    generated_at: str

    def to_dict(self) -> dict[str, Any]:
        """将评测报告转换为字典。"""
        return asdict(self)

