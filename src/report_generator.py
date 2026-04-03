# -*- coding: utf-8 -*-
"""
HTML 报告生成器 - 使用 Jinja2 模板生成可视化自查分析报告
"""

import os
from datetime import datetime
from typing import Dict, List
from src.mapper import build_violation_matrix

try:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    JINJA2_AVAILABLE = True
except ImportError:
    JINJA2_AVAILABLE = False


def build_summary_stats(mapped_results: List[Dict]) -> Dict:
    """汇总统计数据"""
    total = len(mapped_results)
    if total == 0:
        return {"total": 0, "avg_confidence": 0.0, "type_count": 0}

    matrix = build_violation_matrix(mapped_results)

    confidences = [
        r.get("confidence_score", 0) for r in mapped_results
        if r.get("confidence_score", 0) > 0
    ]
    avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

    # 找最高频违规类型
    type_counts = matrix["total_by_type"]
    top_violation = max(type_counts.keys(), key=lambda k: type_counts[k]) if type_counts else None

    return {
        "total": total,
        "avg_confidence": round(avg_confidence, 2),
        "type_count": len(type_counts),
        "top_violation": top_violation,
        "total_by_type": type_counts,
        "total_by_level": matrix["total_by_level"],
    }


def generate_pie_chart_data(mapped_results: List[Dict]) -> List[Dict]:
    """生成饼图数据列表（供 Jinja2 模板使用）"""
    matrix = build_violation_matrix(mapped_results)
    type_counts = matrix["total_by_type"]

    # 定义饼图颜色
    colors = {
        "过度检查": "#4A90D9",
        "过度用药": "#50C878",
        "虚构服务": "#FF6B6B",
        "串换项目": "#9B59B6",
        "分解收费": "#F39C12",
        "超标准收费": "#1ABC9C",
        "挂床住院": "#E74C3C",
        "冒名就医": "#C0392B",
    }

    data = []
    for vtype, count in sorted(type_counts.items(), key=lambda x: -x[1]):
        data.append({
            "label": vtype,
            "value": count,
            "color": colors.get(vtype, "#95A5A6"),
        })

    return data


def generate_bar_chart_data(mapped_results: List[Dict]) -> List[Dict]:
    """生成柱状图数据（Top10高频违规手段）"""
    matrix = build_violation_matrix(mapped_results)
    type_counts = matrix["total_by_type"]

    # 排序并取Top10
    sorted_types = sorted(type_counts.items(), key=lambda x: -x[1])[:10]

    bar_colors = {
        "过度检查": "#4A90D9",
        "过度用药": "#50C878",
        "虚构服务": "#FF6B6B",
        "串换项目": "#9B59B6",
        "分解收费": "#F39C12",
        "超标准收费": "#1ABC9C",
        "挂床住院": "#E74C3C",
        "冒名就医": "#C0392B",
    }

    return [
        {"label": vtype, "value": count, "color": bar_colors.get(vtype, "#95A5A6")}
        for vtype, count in sorted_types
    ]


def get_template_path() -> str:
    """获取模板文件路径"""
    # 相对于当前模块的 templates 目录
    current_dir = os.path.dirname(os.path.abspath(__file__))
    template_path = os.path.join(current_dir, "..", "templates")
    return os.path.normpath(template_path)


def render_with_jinja2(stats: Dict, pie_data: List[Dict], bar_data: List[Dict],
                       checklist: List[Dict], output_path: str) -> bool:
    """
    使用 Jinja2 模板渲染报告

    Returns:
        True if successful, False otherwise
    """
    if not JINJA2_AVAILABLE:
        return False

    try:
        template_dir = get_template_path()
        env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(['html', 'xml'])
        )

        template = env.get_template("report_template.html")

        # 准备表格数据（已排序）
        type_rows = sorted(
            stats["total_by_type"].items(),
            key=lambda x: -x[1]
        )
        level_rows = sorted(
            stats["total_by_level"].items(),
            key=lambda x: -x[1]
        )

        # 优先级颜色
        priority_colors = {"极高": "#C0392B", "高": "#E74C3C", "中": "#F39C12", "低": "#27AE60"}

        html_content = template.render(
            generate_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            stats=stats,
            pie_data=pie_data,
            bar_data=bar_data,
            type_rows=type_rows,
            level_rows=level_rows,
            checklist=checklist,
            priority_colors=priority_colors,
        )

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        return True
    except Exception as e:
        print(f"Jinja2 渲染失败: {e}")
        return False


def generate_report(mapped_results: List[Dict], checklist: List[Dict], output_path: str):
    """
    生成 HTML 报告（对外接口）

    Args:
        mapped_results: 映射后的分析结果
        checklist: 自查清单
        output_path: 输出 HTML 文件路径
    """
    stats = build_summary_stats(mapped_results)
    pie_data = generate_pie_chart_data(mapped_results)
    bar_data = generate_bar_chart_data(mapped_results)

    # 尝试使用 Jinja2 模板渲染
    if JINJA2_AVAILABLE:
        success = render_with_jinja2(stats, pie_data, bar_data, checklist, output_path)
        if success:
            return

    # Jinja2 不可用或渲染失败时，使用内联 HTML（兼容方案）
    generate_html_report_inline(stats, pie_data, bar_data, checklist, output_path)


def generate_html_report_inline(stats: Dict, pie_data: List[Dict], bar_data: List[Dict],
                                checklist: List[Dict], output_path: str):
    """生成 HTML 报告（内联模板方式，Jinja2 不可用时的兼容方案）"""
    import json

    # 优先级颜色
    priority_colors = {"极高": "#C0392B", "高": "#E74C3C", "中": "#F39C12", "低": "#27AE60"}

    # 构建违规类型表格行
    type_rows = ""
    for vtype, count in sorted(stats["total_by_type"].items(), key=lambda x: -x[1]):
        pct = round(count / stats["total"] * 100, 1) if stats["total"] > 0 else 0
        type_rows += f"""
        <tr>
            <td>{vtype}</td>
            <td>{count}</td>
            <td>{pct}%</td>
        </tr>
        """

    # 构建医院级别表格行
    level_rows = ""
    for level, count in sorted(stats["total_by_level"].items(), key=lambda x: -x[1]):
        pct = round(count / stats["total"] * 100, 1) if stats["total"] > 0 else 0
        level_rows += f"""
        <tr>
            <td>{level}</td>
            <td>{count}</td>
            <td>{pct}%</td>
        </tr>
        """

    # 构建自查清单行
    checklist_rows = ""
    for item in checklist:
        pcolor = priority_colors.get(item["priority"], "#95A5A6")
        priority_class = 'priority-high' if item["priority"] in ("高", "极高") else 'priority-medium' if item["priority"] == "中" else 'priority-low'
        check_items_html = ""
        for ci in item["check_items"]:
            check_items_html += f"""
            <li><strong>{ci['field']}</strong>：{ci['method']}
                <br><em>阈值：{ci['threshold']}</em></li>
            """
        checklist_rows += f"""
        <tr class="{priority_class}" style="border-left: 4px solid {pcolor}">
            <td><span class="priority-tag {priority_class}">{item['priority']}</span></td>
            <td>{item['violation_type']}（匹配{item.get('matched_count', 0)}条）</td>
            <td>{item['risk_description']}</td>
            <td><ul class="check-items">{check_items_html}</ul></td>
        </tr>
        """

    pie_chart_data_json = json.dumps(pie_data)
    bar_chart_data_json = json.dumps(bar_data)

    html_content = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>飞检案例自查分析报告</title>
<style>
    :root {{
        --primary-blue: #1a5fb4;
        --secondary-blue: #3584e4;
        --accent-blue: #62a0ea;
        --light-blue: #e8f0fe;
        --dark-blue: #0d47a1;
        --text-dark: #1a1a2e;
        --text-gray: #5c6370;
        --bg-gray: #f6f8fa;
        --border-color: #d0d7de;
        --priority-high: #c0392b;
        --priority-medium: #e67e22;
        --priority-low: #27ae60;
    }}
    * {{ box-sizing: border-box; }}
    body {{ font-family: 'Microsoft YaHei', 'PingFang SC', 'Hiragino Sans GB', Arial, sans-serif; margin: 0; padding: 20px; background: var(--bg-gray); color: var(--text-dark); line-height: 1.6; }}
    .container {{ max-width: 1200px; margin: 0 auto; background: white; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.08); border: 1px solid var(--border-color); padding: 40px; }}
    h1 {{ color: var(--primary-blue); font-size: 26px; border-bottom: 3px solid var(--secondary-blue); padding-bottom: 15px; margin: 0 0 25px 0; }}
    h2 {{ color: var(--primary-blue); font-size: 18px; margin-top: 35px; padding-bottom: 8px; border-bottom: 1px solid var(--border-color); }}
    .report-meta {{ color: var(--text-gray); font-size: 13px; margin-bottom: 25px; }}
    .stats-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 15px; margin: 25px 0; }}
    .stat-card {{ background: linear-gradient(135deg, var(--primary-blue) 0%, var(--secondary-blue) 100%); color: white; padding: 22px 15px; border-radius: 6px; text-align: center; box-shadow: 0 2px 6px rgba(26,95,180,0.25); }}
    .stat-card.green {{ background: linear-gradient(135deg, #1e8449 0%, #27ae60 100%); box-shadow: 0 2px 6px rgba(39,174,96,0.25); }}
    .stat-card.orange {{ background: linear-gradient(135deg, #d35400 0%, var(--priority-medium) 100%); box-shadow: 0 2px 6px rgba(230,126,34,0.25); }}
    .stat-card.blue {{ background: linear-gradient(135deg, var(--secondary-blue) 0%, var(--accent-blue) 100%); box-shadow: 0 2px 6px rgba(98,160,234,0.25); }}
    .stat-value {{ font-size: 30px; font-weight: bold; margin-bottom: 5px; }}
    .stat-label {{ font-size: 13px; opacity: 0.9; }}
    .charts-row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 25px; margin: 25px 0; }}
    .chart-box {{ background: var(--light-blue); border-radius: 8px; padding: 20px; border: 1px solid rgba(26,95,180,0.1); }}
    .chart-title {{ font-weight: bold; color: var(--primary-blue); margin-bottom: 15px; font-size: 15px; }}
    .chart-container {{ display: flex; justify-content: center; align-items: center; }}
    table {{ width: 100%; border-collapse: collapse; margin: 18px 0; font-size: 14px; }}
    th {{ background: var(--primary-blue); color: white; padding: 12px 10px; text-align: left; font-weight: 500; }}
    td {{ padding: 12px 10px; border-bottom: 1px solid #e8eaed; }}
    tr:hover {{ background: var(--light-blue); }}
    tr:nth-child(even) {{ background: #fafbfc; }}
    tr:nth-child(even):hover {{ background: var(--light-blue); }}
    .priority-tag {{ color: white; padding: 3px 10px; border-radius: 4px; font-size: 12px; font-weight: 500; display: inline-block; }}
    .priority-high {{ background: var(--priority-high); }}
    .priority-medium {{ background: var(--priority-medium); }}
    .priority-low {{ background: var(--priority-low); }}
    .checklist-table td {{ vertical-align: top; }}
    .checklist-table tr {{ border-left: 4px solid transparent; }}
    .checklist-table tr.priority-high {{ border-left-color: var(--priority-high); }}
    .checklist-table tr.priority-medium {{ border-left-color: var(--priority-medium); }}
    .checklist-table tr.priority-low {{ border-left-color: var(--priority-low); }}
    .check-items {{ margin: 0; padding-left: 18px; }}
    .check-items li {{ margin-bottom: 6px; color: var(--text-dark); }}
    .check-items li strong {{ color: var(--primary-blue); }}
    .check-items em {{ color: var(--text-gray); font-size: 12px; }}
    footer {{ margin-top: 40px; padding-top: 20px; border-top: 1px solid var(--border-color); text-align: center; color: var(--text-gray); font-size: 12px; }}
    footer .tool-name {{ color: var(--secondary-blue); font-weight: 500; }}
    footer .disclaimer {{ margin-top: 8px; font-size: 11px; color: #888; }}
    @media (max-width: 768px) {{
        .container {{ padding: 20px; }}
        .stats-grid {{ grid-template-columns: repeat(2, 1fr); }}
        .charts-row {{ grid-template-columns: 1fr; }}
    }}
</style>
</head>
<body>
<div class="container">
    <h1>飞检案例逆向自查分析报告</h1>
    <p class="report-meta">生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>

    <div class="stats-grid">
        <div class="stat-card">
            <div class="stat-value">{stats['total']}</div>
            <div class="stat-label">通报案例总数</div>
        </div>
        <div class="stat-card green">
            <div class="stat-value">{stats['type_count']}</div>
            <div class="stat-label">涉及违规类型数</div>
        </div>
        <div class="stat-card orange">
            <div class="stat-value">{stats['avg_confidence']}</div>
            <div class="stat-label">平均匹配置信度</div>
        </div>
        <div class="stat-card blue">
            <div class="stat-value">{stats.get('top_violation', 'N/A')}</div>
            <div class="stat-label">最高频违规类型</div>
        </div>
    </div>

    <div class="charts-row">
        <div class="chart-box">
            <div class="chart-title">违规类型分布</div>
            <div class="chart-container">
                <svg id="pieChart" width="280" height="280" viewBox="0 0 280 280"></svg>
            </div>
        </div>
        <div class="chart-box">
            <div class="chart-title">高频违规 Top10</div>
            <div class="chart-container">
                <canvas id="barChart" width="400" height="280"></canvas>
            </div>
        </div>
    </div>

    <h2>违规类型统计</h2>
    <table>
        <thead><tr><th>违规类型</th><th>案例数</th><th>占比</th></tr></thead>
        <tbody>{type_rows}</tbody>
    </table>

    <h2>医院级别分布</h2>
    <table>
        <thead><tr><th>医院级别</th><th>案例数</th><th>占比</th></tr></thead>
        <tbody>{level_rows}</tbody>
    </table>

    <h2>自查重点清单（按优先级排序）</h2>
    <table class="checklist-table">
        <thead><tr><th>优先级</th><th>违规类型</th><th>风险说明</th><th>自查要点</th></tr></thead>
        <tbody>{checklist_rows}</tbody>
    </table>

    <footer>
        <p>本报告由 <span class="tool-name">飞检案例逆向自查映射器</span> 自动生成</p>
        <p class="disclaimer">仅供内部合规自查参考，不作为法律依据</p>
    </footer>
</div>

<script>
    // SVG 饼图
    var pieData = {pie_chart_data_json};
    var svg = document.getElementById('pieChart');
    var total = pieData.reduce(function(s, d) {{ return s + d.value; }}, 0);
    var cx = 140, cy = 140, radius = 100;

    var startAngle = 0;
    pieData.forEach(function(d) {{
        var sliceAngle = (d.value / total) * 2 * Math.PI;
        var endAngle = startAngle + sliceAngle;

        var x1 = cx + radius * Math.cos(startAngle);
        var y1 = cy + radius * Math.sin(startAngle);
        var x2 = cx + radius * Math.cos(endAngle);
        var y2 = cy + radius * Math.sin(endAngle);
        var largeArc = sliceAngle > Math.PI ? 1 : 0;

        var path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('d', 'M ' + cx + ' ' + cy + ' L ' + x1 + ' ' + y1 + ' A ' + radius + ' ' + radius + ' 0 ' + largeArc + ' 1 ' + x2 + ' ' + y2 + ' Z');
        path.setAttribute('fill', d.color);
        path.setAttribute('stroke', 'white');
        path.setAttribute('stroke-width', '2');
        svg.appendChild(path);

        if (d.value > 0) {{
            var midAngle = startAngle + sliceAngle / 2;
            var labelX = cx + (radius + 30) * Math.cos(midAngle);
            var labelY = cy + (radius + 30) * Math.sin(midAngle);

            var text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
            text.setAttribute('x', labelX);
            text.setAttribute('y', labelY);
            text.setAttribute('text-anchor', 'middle');
            text.setAttribute('dominant-baseline', 'middle');
            text.setAttribute('font-size', '11');
            text.setAttribute('font-family', 'Microsoft YaHei, sans-serif');
            text.setAttribute('fill', '#333');
            text.textContent = d.label + '(' + d.value + ')';
            svg.appendChild(text);
        }}

        startAngle = endAngle;
    }});

    // Canvas 柱状图（Top10 高频违规）
    var barData = {bar_chart_data_json};
    var ctxBar = document.getElementById('barChart').getContext('2d');
    var maxVal = Math.max.apply(null, barData.map(function(d) {{ return d.value; }}));
    var barWidth = Math.min(30, Math.floor((400 - 40) / barData.length) - 8);
    var gap = 8;
    var startX = 20;
    var chartHeight = 220;
    var baseY = 250;

    ctxBar.font = '10px Microsoft YaHei';

    barData.forEach(function(d, i) {{
        var barHeight = (d.value / maxVal) * chartHeight;
        var x = startX + i * (barWidth + gap);
        var y = baseY - barHeight;

        ctxBar.fillStyle = d.color;
        ctxBar.fillRect(x, y, barWidth, barHeight);

        ctxBar.fillStyle = '#333';
        ctxBar.textAlign = 'center';
        ctxBar.fillText(d.value, x + barWidth / 2, y - 5);

        ctxBar.save();
        ctxBar.translate(x + barWidth / 2, baseY + 15);
        ctxBar.rotate(-Math.PI / 4);
        ctxBar.textAlign = 'right';
        ctxBar.fillText(d.label.substring(0, 4), 0, 0);
        ctxBar.restore();
    }});
</script>
</body>
</html>"""

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)


# 保留原有函数名作为别名
generate_html_report = generate_report