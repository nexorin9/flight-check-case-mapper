# -*- coding: utf-8 -*-
"""
Python 主分析管道 - 整合所有模块，完成从数据导入到报告生成的全流程
"""

import argparse
import json
import os
import sys
from typing import Dict, List

# 导入项目模块
from src.extractor import extract_batch
from src.mapper import map_batch, build_violation_matrix
from src.checklist_generator import generate_full_checklist
from src.report_generator import generate_report


def load_reports(json_path: str) -> List[Dict]:
    """
    加载 JSON 格式的通报数据

    Args:
        json_path: JSON 文件路径

    Returns:
        list: 通报数据列表
    """
    if not os.path.exists(json_path):
        raise FileNotFoundError(f"文件不存在: {json_path}")

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 支持单条 dict 或 dict[] 数组
    if isinstance(data, dict):
        return [data]
    elif isinstance(data, list):
        return data
    else:
        raise ValueError("JSON 格式错误：期望 dict 或 dict[]")


def main_pipeline(import_path: str, output_dir: str) -> Dict:
    """
    完整分析管道

    流程：读取 JSON 通报数据 → NLP 提取 → 分类映射 → 生成自查清单 → 生成 HTML 报告

    Args:
        import_path: 导入的 JSON 数据文件路径
        output_dir: 输出目录路径

    Returns:
        dict: 分析结果摘要
    """
    print(f"[管道开始] 加载数据: {import_path}")

    # Step 1: 加载数据
    reports = load_reports(import_path)
    print(f"[Step 1/4] 加载完成，共 {len(reports)} 条通报记录")

    # Step 2: NLP 提取
    print("[Step 2/4] 执行 NLP 字段提取...")
    extracted_results = extract_batch(reports)
    print(f"[Step 2/4] 提取完成，提取到 {len(extracted_results)} 条结果")

    # Step 3: 分类映射
    print("[Step 3/4] 执行违规类型分类映射...")
    mapped_results = map_batch(extracted_results)

    # 构建违规矩阵
    matrix = build_violation_matrix(mapped_results)
    print(f"[Step 3/4] 映射完成，共识别 {matrix['total']} 条违规记录")
    print(f"         涉及 {len(matrix['total_by_type'])} 种违规类型")

    # Step 4: 生成自查清单
    print("[Step 4/4] 生成自查清单...")
    checklist = generate_full_checklist(mapped_results)
    print(f"[Step 4/4] 自查清单生成完成，共 {len(checklist)} 项")

    # Step 5: 生成 HTML 报告
    print("[额外] 生成 HTML 可视化报告...")
    os.makedirs(output_dir, exist_ok=True)
    report_path = os.path.join(output_dir, "report.html")
    generate_report(mapped_results, checklist, report_path)
    print(f"[额外] HTML 报告已生成: {report_path}")

    # 输出摘要
    summary = {
        "total_reports": len(reports),
        "total_violations": matrix["total"],
        "violation_types": list(matrix["total_by_type"].keys()),
        "checklist_items": len(checklist),
        "report_path": report_path,
    }

    return summary


def print_summary(summary: Dict):
    """打印分析结果摘要"""
    print("\n" + "=" * 50)
    print("分析完成！摘要如下：")
    print("=" * 50)
    print(f"通报记录总数: {summary['total_reports']}")
    print(f"识别违规记录数: {summary['total_violations']}")
    # Filter out None values and display
    violation_types = [v for v in summary['violation_types'] if v]
    print(f"涉及违规类型: {', '.join(violation_types) if violation_types else '无'}")
    print(f"自查清单项目数: {summary['checklist_items']}")
    print(f"HTML 报告路径: {summary['report_path']}")
    print("=" * 50)


def report_pipeline(json_path: str, output_dir: str = "./output",
                    checklist_only: bool = False, output_format: str = "html") -> Dict:
    """
    报告生成管道

    流程：读取 JSON 通报数据 → NLP 提取 → 分类映射 → 生成自查清单 → 输出报告

    Args:
        json_path: JSON 数据文件路径
        output_dir: 输出目录路径
        checklist_only: 是否仅输出自查清单（JSON到stdout）
        output_format: 输出格式 html 或 json

    Returns:
        dict: 分析结果摘要
    """
    print(f"[报告管道开始] 加载数据: {json_path}")

    # Step 1: 加载数据
    reports = load_reports(json_path)
    print(f"[Step 1/3] 加载完成，共 {len(reports)} 条通报记录")

    # Step 2: NLP 提取
    print("[Step 2/3] 执行 NLP 字段提取...")
    extracted_results = extract_batch(reports)
    print(f"[Step 2/3] 提取完成，提取到 {len(extracted_results)} 条结果")

    # Step 3: 分类映射
    print("[Step 3/3] 执行违规类型分类映射...")
    mapped_results = map_batch(extracted_results)

    # 构建违规矩阵
    matrix = build_violation_matrix(mapped_results)
    print(f"[Step 3/3] 映射完成，共识别 {matrix['total']} 条违规记录")

    # 生成自查清单
    checklist = generate_full_checklist(mapped_results)
    print(f"[自查清单] 生成完成，共 {len(checklist)} 项")

    # 根据选项输出
    if checklist_only:
        # 仅输出自查清单到 stdout
        print("\n" + "=" * 50)
        print("自查清单元数据：")
        print("=" * 50)
        for item in checklist:
            print(f"\n【{item['priority']}】{item['violation_type']}")
            print(f"  风险说明：{item['risk_description']}")
            print(f"  匹配条数：{item.get('matched_count', 0)}")
            for ci in item['check_items']:
                print(f"  - 字段：{ci['field']} | 方法：{ci['method']} | 阈值：{ci['threshold']}")
        print("\n" + "=" * 50)
        print("完整 JSON 输出：")
        print("=" * 50)
        print(json.dumps(checklist, ensure_ascii=False, indent=2))
        return {"checklist": checklist, "count": len(checklist)}
    elif output_format == "json":
        # 输出完整分析结果为 JSON 到 stdout
        os.makedirs(output_dir, exist_ok=True)
        result = {
            "summary": {
                "total_reports": len(reports),
                "total_violations": matrix["total"],
                "violation_types": list(matrix["total_by_type"].keys()),
                "checklist_items": len(checklist),
            },
            "matrix": matrix,
            "mapped_results": mapped_results,
            "checklist": checklist,
        }
        output_path = os.path.join(output_dir, "analysis_result.json")
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"[输出] 完整分析结果已保存到: {output_path}")
        print("\n" + json.dumps(result["summary"], ensure_ascii=False, indent=2))
        return result
    else:
        # 生成 HTML 报告
        os.makedirs(output_dir, exist_ok=True)
        report_path = os.path.join(output_dir, "report.html")
        generate_report(mapped_results, checklist, report_path)
        print(f"[HTML报告] 已生成: {report_path}")
        summary = {
            "total_reports": len(reports),
            "total_violations": matrix["total"],
            "violation_types": list(matrix["total_by_type"].keys()),
            "checklist_items": len(checklist),
            "report_path": report_path,
        }
        return summary


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(
        description="飞检案例逆向自查映射器 - Python 分析管道",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法：
  python -m src.pipeline import data/sample_inspection_reports.json --output ./output
  python -m src.pipeline report data/sample_inspection_reports.json --output ./output
  python -m src.pipeline report data/sample_inspection_reports.json --checklist
  python -m src.pipeline report data/sample_inspection_reports.json --format json --output ./output
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # import 子命令
    import_parser = subparsers.add_parser("import", help="导入并分析通报数据")
    import_parser.add_argument("json_path", help="JSON 数据文件路径")
    import_parser.add_argument("--output", "-o", default="./output", help="输出目录路径")

    # report 子命令
    report_parser = subparsers.add_parser("report", help="生成报告或输出自查清单")
    report_parser.add_argument("json_path", nargs="?", default=None,
                               help="JSON 数据文件路径（默认使用 data/user_reports.json）")
    report_parser.add_argument("--output", "-o", default="./output", help="输出目录路径")
    report_parser.add_argument("--checklist", action="store_true",
                               help="仅输出自查清单（JSON格式到stdout）")
    report_parser.add_argument("--format", "-f", choices=["html", "json"],
                               default="html", help="输出格式：html 或 json（默认html）")

    args = parser.parse_args()

    if args.command == "import":
        try:
            summary = main_pipeline(args.json_path, args.output)
            print_summary(summary)
        except FileNotFoundError as e:
            print(f"[错误] {e}")
            sys.exit(1)
        except ValueError as e:
            print(f"[错误] {e}")
            sys.exit(1)
        except Exception as e:
            print(f"[错误] 分析过程中发生异常: {e}")
            sys.exit(1)
    elif args.command == "report":
        try:
            # 如果未指定 json_path，使用默认路径
            json_path = args.json_path
            if not json_path:
                json_path = os.path.join("data", "user_reports.json")
            json_path = os.path.abspath(json_path)

            result = report_pipeline(
                json_path,
                output_dir=args.output,
                checklist_only=args.checklist,
                output_format=args.format
            )

            if not args.checklist and args.format != "json":
                print("\n" + "=" * 50)
                print("报告生成完成！")
                print("=" * 50)
                print(f"报告路径: {result.get('report_path', 'N/A')}")
        except FileNotFoundError as e:
            print(f"[错误] {e}")
            sys.exit(1)
        except ValueError as e:
            print(f"[错误] {e}")
            sys.exit(1)
        except Exception as e:
            print(f"[错误] 报告生成过程中发生异常: {e}")
            sys.exit(1)
    else:
        # 无子命令时，显示帮助
        parser.print_help()


if __name__ == "__main__":
    main()