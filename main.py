from __future__ import annotations

import argparse
import sys
from pathlib import Path

from config.settings import DEFAULT_TEMPLATE_FILE, ensure_project_dirs
from src.cleaner import clean_dataset_file
from src.analyzer import analyze_file, format_analysis_report
from src.comparator import compare_result_files
from src.evaluator import evaluate_result_file
from src.runner import run_experiment
from src.sampler import sample_dataset_file
from src.template_manager import TemplateManager
from src.utils import (
    console,
    print_comparison_summary,
    print_evaluation_summary,
    print_template_details,
    print_template_list,
)


def build_parser() -> argparse.ArgumentParser:
    """构建命令行参数解析器。"""
    parser = argparse.ArgumentParser(
        description="OpenPrompt Toolkit 命令行工具：用于清洗数据、管理模板、运行实验和评测结果。"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    clean_parser = subparsers.add_parser("clean", help="清洗数据集并输出新的 CSV 文件。")
    clean_parser.add_argument("--input", required=True, type=Path, help="原始数据文件路径，支持 CSV 或 JSON。")
    clean_parser.add_argument("--output", required=True, type=Path, help="清洗后 CSV 输出路径。")

    template_parser = subparsers.add_parser("template", help="提示词模板管理命令。")
    template_parser.add_argument("--store", default=DEFAULT_TEMPLATE_FILE, type=Path, help="模板存储 JSON 文件路径。")
    template_subparsers = template_parser.add_subparsers(dest="template_command", required=True)

    template_list_parser = template_subparsers.add_parser("list", help="列出全部模板。")
    template_list_parser.add_argument("--store", default=DEFAULT_TEMPLATE_FILE, type=Path, help="模板存储 JSON 文件路径。")

    template_show_parser = template_subparsers.add_parser("show", help="查看单个模板详情。")
    template_show_parser.add_argument("--name", required=True, help="要查看的模板名称。")
    template_show_parser.add_argument("--store", default=DEFAULT_TEMPLATE_FILE, type=Path, help="模板存储 JSON 文件路径。")

    template_add_parser = template_subparsers.add_parser("add", help="新增提示词模板。")
    template_add_parser.add_argument("--name", help="模板名称。")
    template_add_parser.add_argument("--template-text", help="模板内容，支持使用 {input_text}、{category} 等占位符。")
    template_add_parser.add_argument("--description", default="", help="模板说明。")
    template_add_parser.add_argument("--store", default=DEFAULT_TEMPLATE_FILE, type=Path, help="模板存储 JSON 文件路径。")

    template_delete_parser = template_subparsers.add_parser("delete", help="删除提示词模板。")
    template_delete_parser.add_argument("--name", required=True, help="要删除的模板名称。")
    template_delete_parser.add_argument("--yes", action="store_true", help="跳过删除确认。")
    template_delete_parser.add_argument("--store", default=DEFAULT_TEMPLATE_FILE, type=Path, help="模板存储 JSON 文件路径。")

    run_parser = subparsers.add_parser("run", help="使用指定模板批量运行实验。")
    run_parser.add_argument("--data", required=True, type=Path, help="清洗后的数据集路径，支持 CSV 或 JSON。")
    run_parser.add_argument("--template", required=True, help="要使用的模板名称。")
    run_parser.add_argument("--output", required=True, type=Path, help="实验结果输出路径，支持 CSV 或 JSON。")
    run_parser.add_argument("--store", default=DEFAULT_TEMPLATE_FILE, type=Path, help="模板存储 JSON 文件路径。")

    evaluate_parser = subparsers.add_parser("evaluate", help="评测实验结果并生成报告。")
    evaluate_parser.add_argument("--input", required=True, type=Path, help="实验结果文件路径，支持 CSV 或 JSON。")
    evaluate_parser.add_argument("--report", required=True, type=Path, help="JSON 格式评测报告输出路径。")

    compare_parser = subparsers.add_parser("compare", help="比较两个实验结果文件。")
    compare_parser.add_argument("--a", required=True, type=Path, help="实验结果文件 A。")
    compare_parser.add_argument("--b", required=True, type=Path, help="实验结果文件 B。")

    analyze_parser = subparsers.add_parser("analyze", help="分析数据集或实验结果质量。")
    analyze_parser.add_argument("--input", required=True, type=Path, help="输入文件路径，支持 CSV 或 JSON。")
    analyze_parser.add_argument("--kind", default="auto", choices=["auto", "dataset", "results"], help="分析类型。")
    analyze_parser.add_argument("--report", type=Path, help="可选 JSON 报告输出路径。")

    sample_parser = subparsers.add_parser("sample", help="从数据集中抽样生成新的 CSV/JSON 文件。")
    sample_parser.add_argument("--input", required=True, type=Path, help="输入数据集路径。")
    sample_parser.add_argument("--output", required=True, type=Path, help="抽样结果输出路径。")
    sample_parser.add_argument("--mode", default="random", choices=["random", "stratified", "balanced"], help="抽样模式。")
    sample_parser.add_argument("--size", default=0, type=int, help="随机抽样行数。")
    sample_parser.add_argument("--fraction", type=float, help="随机抽样比例。")
    sample_parser.add_argument("--label-column", help="分层抽样使用的标签列。")
    sample_parser.add_argument("--per-label", default=1, type=int, help="每个标签抽取的行数。")
    sample_parser.add_argument("--seed", type=int, help="随机种子。")
    sample_parser.add_argument("--allow-smaller", action="store_true", help="允许小类别返回少于 per-label 的行数。")

    return parser


def handle_clean(args: argparse.Namespace) -> None:
    """执行数据清洗命令。"""
    summary = clean_dataset_file(input_path=args.input, output_path=args.output)
    console.print(f"清洗完成，输出文件：{args.output}")
    for key, value in summary.items():
        console.print(f"- {key}: {value}")


def handle_template(args: argparse.Namespace) -> None:
    """执行模板管理命令。"""
    manager = TemplateManager(args.store)

    if args.template_command == "list":
        print_template_list(manager.list_templates())
        return

    if args.template_command == "show":
        print_template_details(manager.get_template(args.name))
        return

    if args.template_command == "add":
        name = args.name or input("请输入模板名称: ").strip()
        template_text = args.template_text or input("请输入模板内容: ").strip()
        manager.add_template(name=name, template_text=template_text, description=args.description)
        console.print(f"模板已添加：{name}")
        return

    if args.template_command == "delete":
        if not args.yes:
            answer = input(f"确认删除模板 {args.name} 吗？输入 y 确认: ").strip().lower()
            if answer != "y":
                console.print("已取消删除。")
                return
        manager.delete_template(args.name)
        console.print(f"模板已删除：{args.name}")
        return

    raise ValueError(f"不支持的模板命令：{args.template_command}")


def handle_run(args: argparse.Namespace) -> None:
    """执行批量实验命令。"""
    result_df = run_experiment(
        data_path=args.data,
        template_name=args.template,
        output_path=args.output,
        template_store=args.store,
    )
    console.print(f"实验运行完成，共生成 {len(result_df)} 条记录。")
    console.print(f"结果文件：{args.output}")


def handle_evaluate(args: argparse.Namespace) -> None:
    """执行评测命令。"""
    report_data = evaluate_result_file(input_path=args.input, report_path=args.report)
    print_evaluation_summary(report_data)
    console.print(f"评测报告已保存到：{args.report}")


def handle_compare(args: argparse.Namespace) -> None:
    """执行对比命令。"""
    comparison = compare_result_files(file_a=args.a, file_b=args.b)
    print_comparison_summary(comparison)


def handle_analyze(args: argparse.Namespace) -> None:
    """执行数据质量分析命令。"""
    report = analyze_file(input_path=args.input, kind=args.kind, report_path=args.report)
    console.print(format_analysis_report(report))
    if args.report is not None:
        console.print(f"分析报告已保存到：{args.report}")


def handle_sample(args: argparse.Namespace) -> None:
    """执行数据抽样命令。"""
    summary = sample_dataset_file(
        input_path=args.input,
        output_path=args.output,
        mode=args.mode,
        size=args.size,
        fraction=args.fraction,
        label_column=args.label_column,
        per_label=args.per_label,
        seed=args.seed,
        allow_smaller=args.allow_smaller,
    )
    console.print(f"抽样完成，输出文件：{args.output}")
    for key, value in summary.items():
        console.print(f"- {key}: {value}")


def main() -> int:
    """程序入口。"""
    ensure_project_dirs()
    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.command == "clean":
            handle_clean(args)
        elif args.command == "template":
            handle_template(args)
        elif args.command == "run":
            handle_run(args)
        elif args.command == "evaluate":
            handle_evaluate(args)
        elif args.command == "compare":
            handle_compare(args)
        elif args.command == "analyze":
            handle_analyze(args)
        elif args.command == "sample":
            handle_sample(args)
        else:
            parser.error(f"未知命令：{args.command}")
    except Exception as exc:
        console.print(f"错误：{exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
