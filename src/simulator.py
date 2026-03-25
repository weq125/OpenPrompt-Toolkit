from __future__ import annotations

import ast
import operator
import re

from src.utils import normalize_text


class LocalPromptSimulator:
    """本地模拟响应器，用规则生成稳定输出。"""

    _operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
    }

    _knowledge_map = {
        "法国的首都是哪里": "Paris",
        "中国的首都是哪里": "北京",
        "python 是什么": "一种编程语言",
        "苹果通常是什么颜色": "红色",
        "苹果是什么颜色": "红色",
        "地球有几颗天然卫星": "1",
        "地球有几颗卫星": "1",
        "猫属于什么动物": "哺乳动物",
        "猫是一种什么动物": "哺乳动物",
    }

    _translation_map = {
        "hello": "你好",
        "good morning": "早上好",
        "apple": "苹果",
    }

    def generate_response(self, prompt_text: str, input_text: str, category: str = "") -> str:
        """根据提示词内容和输入文本生成稳定的模拟输出。"""
        base_answer = self._generate_base_answer(input_text=input_text, category=category)
        prompt_text = normalize_text(prompt_text)

        if "分步骤" in prompt_text or "步骤" in prompt_text:
            return f"步骤1：理解问题。步骤2：组织答案。最终答案：{base_answer}"
        if "关键词" in prompt_text:
            keywords = "、".join(self._extract_keywords(input_text))
            return f"关键词：{keywords}；答案：{base_answer}"
        if "只输出答案" in prompt_text or "直接回答" in prompt_text or "简洁" in prompt_text:
            return base_answer
        return f"回答：{base_answer}"

    def _generate_base_answer(self, input_text: str, category: str = "") -> str:
        """根据输入文本生成基础答案。"""
        cleaned_text = normalize_text(input_text)
        lowered = cleaned_text.lower()

        calculation = self._solve_math_expression(cleaned_text)
        if calculation is not None:
            return calculation

        if "translate to chinese" in lowered or "翻译" in cleaned_text:
            for word, translated in self._translation_map.items():
                if word in lowered:
                    return translated

        if cleaned_text.startswith("请总结：") or cleaned_text.startswith("总结："):
            return cleaned_text.split("：", maxsplit=1)[-1].strip()

        for question, answer in self._knowledge_map.items():
            if question in lowered:
                return answer

        if category == "summary":
            return cleaned_text[:30]
        return self._fallback_answer(cleaned_text)

    def _fallback_answer(self, text: str) -> str:
        """提供通用回退答案。"""
        sentences = re.split(r"[。！？!?]", text)
        for sentence in sentences:
            sentence = sentence.strip("：: \n\t")
            if sentence:
                return sentence[:30]
        return "无法确定"

    def _extract_keywords(self, text: str) -> list[str]:
        """简单提取关键词。"""
        text = normalize_text(text)
        fragments = re.split(r"[\s，。！？、:：,]+", text)
        keywords = [item for item in fragments if len(item) >= 2]
        return keywords[:3] or ["无关键词"]

    def _solve_math_expression(self, text: str) -> str | None:
        """解析并计算简单四则运算表达式。"""
        match = re.search(r"(-?\d+(?:\s*[\+\-\*/]\s*-?\d+)+)", text)
        if not match:
            return None
        expression = match.group(1)
        try:
            result = self._safe_eval(expression)
        except (ValueError, ZeroDivisionError):
            return None

        if isinstance(result, float) and result.is_integer():
            result = int(result)
        return str(result)

    def _safe_eval(self, expression: str) -> float:
        """安全计算简单四则运算表达式。"""
        node = ast.parse(expression, mode="eval").body
        return float(self._evaluate_node(node))

    def _evaluate_node(self, node: ast.AST) -> float:
        """递归计算 AST 节点。"""
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in self._operators:
            left = self._evaluate_node(node.left)
            right = self._evaluate_node(node.right)
            return float(self._operators[type(node.op)](left, right))
        raise ValueError("表达式包含不支持的运算。")
