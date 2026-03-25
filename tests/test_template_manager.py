from pathlib import Path

import pytest

from src.template_manager import TemplateManager


def test_template_manager_add_get_delete(tmp_path: Path) -> None:
    store = tmp_path / "templates.json"
    manager = TemplateManager(store)

    manager.add_template(
        name="demo_template",
        template_text="请回答：{input_text}",
        description="演示模板",
    )

    templates = manager.list_templates()
    assert len(templates) == 1
    assert templates[0].name == "demo_template"

    template = manager.get_template("demo_template")
    assert template.template_text == "请回答：{input_text}"

    manager.delete_template("demo_template")
    assert manager.list_templates() == []


def test_template_manager_rejects_duplicate_name(tmp_path: Path) -> None:
    store = tmp_path / "templates.json"
    manager = TemplateManager(store)
    manager.add_template(name="dup", template_text="{input_text}")

    with pytest.raises(ValueError):
        manager.add_template(name="dup", template_text="新的模板")
