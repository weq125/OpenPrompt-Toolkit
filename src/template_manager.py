from __future__ import annotations

from pathlib import Path

from src.schemas import PromptTemplate
from src.utils import current_timestamp, load_json, save_json


class TemplateManager:
    """用于管理提示词模板的读写和增删查。"""

    def __init__(self, store_path: Path) -> None:
        self.store_path = Path(store_path)
        if not self.store_path.exists():
            save_json(self.store_path, [])

    def _load_raw_templates(self) -> list[dict]:
        data = load_json(self.store_path)
        if not isinstance(data, list):
            raise ValueError("模板文件格式错误，必须是列表。")
        return data

    def list_templates(self) -> list[PromptTemplate]:
        """返回全部模板对象列表。"""
        return [PromptTemplate(**item) for item in self._load_raw_templates()]

    def get_template(self, name: str) -> PromptTemplate:
        """按名称获取模板。"""
        for item in self._load_raw_templates():
            if item["name"] == name:
                return PromptTemplate(**item)
        raise ValueError(f"模板不存在：{name}")

    def add_template(self, name: str, template_text: str, description: str = "") -> PromptTemplate:
        """新增模板并保存到 JSON 文件。"""
        name = name.strip()
        template_text = template_text.strip()

        if not name:
            raise ValueError("模板名称不能为空。")
        if not template_text:
            raise ValueError("模板内容不能为空。")

        templates = self._load_raw_templates()
        if any(item["name"] == name for item in templates):
            raise ValueError(f"模板已存在：{name}")

        new_template = PromptTemplate(
            name=name,
            template_text=template_text,
            description=description.strip(),
            created_at=current_timestamp(),
        )
        templates.append(new_template.to_dict())
        save_json(self.store_path, templates)
        return new_template

    def delete_template(self, name: str) -> None:
        """删除指定名称的模板。"""
        templates = self._load_raw_templates()
        filtered = [item for item in templates if item["name"] != name]
        if len(filtered) == len(templates):
            raise ValueError(f"模板不存在：{name}")
        save_json(self.store_path, filtered)
