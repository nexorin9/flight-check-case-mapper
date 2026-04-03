# -*- coding: utf-8 -*-
"""
checklist_generator.py 单元测试
"""

import sys
import os

# 添加项目路径以便导入 src 模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.checklist_generator import (
    CHECKLIST_TEMPLATES,
    generate_checklist,
    generate_full_checklist,
)


class TestChecklistTemplates:
    """测试自查清单模板"""

    def test_templates_exist(self):
        """验证所有主要违规类型都有模板"""
        expected_types = [
            "过度检查",
            "过度用药",
            "虚构服务",
            "串换项目",
            "分解收费",
            "超标准收费",
            "挂床住院",
            "冒名就医",
        ]
        for vtype in expected_types:
            assert vtype in CHECKLIST_TEMPLATES, f"Missing template for {vtype}"

    def test_template_structure(self):
        """测试模板结构"""
        for vtype, template in CHECKLIST_TEMPLATES.items():
            assert "priority" in template
            assert template["priority"] in ["极高", "高", "中", "低"]
            assert "risk_description" in template
            assert "check_items" in template
            assert isinstance(template["check_items"], list)

    def test_high_priority_types(self):
        """测试高优先级类型"""
        high_priority = ["虚构服务", "挂床住院", "冒名就医"]
        for vtype in high_priority:
            assert CHECKLIST_TEMPLATES[vtype]["priority"] == "极高"


class TestGenerateChecklist:
    """测试单类型自查清单生成"""

    def test_generate_over_examination(self):
        """测试过度检查清单"""
        checklist = generate_checklist("过度检查", [{"id": 1}, {"id": 2}])

        assert checklist["violation_type"] == "过度检查"
        assert checklist["priority"] == "高"
        assert "risk_description" in checklist
        assert len(checklist["check_items"]) > 0
        assert checklist["matched_count"] == 2

    def test_generate_over_medication(self):
        """测试过度用药清单"""
        checklist = generate_checklist("过度用药", [{"id": 1}])

        assert checklist["violation_type"] == "过度用药"
        assert checklist["priority"] == "高"
        assert checklist["matched_count"] == 1

    def test_generate_fictional_service(self):
        """测试虚构服务清单（极高优先级）"""
        checklist = generate_checklist("虚构服务", [{"id": 1}])

        assert checklist["violation_type"] == "虚构服务"
        assert checklist["priority"] == "极高"
        assert checklist["matched_count"] == 1

    def test_generate_unknown_type(self):
        """测试未知违规类型"""
        checklist = generate_checklist("未知类型", [{"id": 1}])

        assert checklist["violation_type"] == "未知类型"
        assert checklist["priority"] == "中"  # 默认中优先级
        assert checklist["matched_count"] == 1

    def test_checklist_items_structure(self):
        """测试自查项目结构"""
        checklist = generate_checklist("过度检查", [])
        for item in checklist["check_items"]:
            assert "field" in item
            assert "method" in item
            assert "threshold" in item


class TestGenerateFullChecklist:
    """测试完整自查清单生成"""

    def test_full_checklist_empty(self):
        """测试空输入"""
        result = generate_full_checklist([])
        assert result == []

    def test_full_checklist_single_type(self):
        """测试单类型"""
        records = [
            {"best_match_type": "过度检查"},
            {"best_match_type": "过度检查"},
        ]
        result = generate_full_checklist(records)
        assert len(result) == 1
        assert result[0]["violation_type"] == "过度检查"

    def test_full_checklist_multiple_types(self):
        """测试多类型"""
        records = [
            {"best_match_type": "过度检查"},
            {"best_match_type": "过度用药"},
            {"best_match_type": "虚构服务"},
        ]
        result = generate_full_checklist(records)
        assert len(result) == 3

    def test_full_checklist_priority_order(self):
        """测试优先级排序（极高 > 高 > 中 > 低）"""
        records = [
            {"best_match_type": "过度检查"},  # 高
            {"best_match_type": "挂床住院"},  # 极高
            {"best_match_type": "分解收费"},  # 中
        ]
        result = generate_full_checklist(records)

        priorities = [r["priority"] for r in result]
        # 极高应该在最前面
        assert result[0]["violation_type"] == "挂床住院"
        assert result[0]["priority"] == "极高"
        # 高排第二
        assert result[1]["violation_type"] == "过度检查"
        assert result[1]["priority"] == "高"
        # 中排第三
        assert result[2]["violation_type"] == "分解收费"
        assert result[2]["priority"] == "中"

    def test_full_checklist_sorted_by_priority_value(self):
        """测试按优先级值排序"""
        records = [
            {"best_match_type": "过度用药"},   # 高
            {"best_match_type": "超标准收费"}, # 中
            {"best_match_type": "冒名就医"},   # 极高
            {"best_match_type": "串换项目"},   # 高
        ]
        result = generate_full_checklist(records)

        # 极高优先
        assert result[0]["priority"] == "极高"
        # 高优先级应该在一起
        high_indices = [i for i, r in enumerate(result) if r["priority"] == "高"]
        assert len(high_indices) == 2
        # 中优先级在最后
        assert result[-1]["priority"] == "中"


class TestIntegration:
    """集成测试"""

    def test_checklist_with_real_mapped_data(self):
        """测试使用真实映射数据的场景"""
        # 模拟从 mapper 得到的映射结果
        mapped_results = [
            {
                "id": 1,
                "best_match_type": "过度检查",
                "violation_text": "存在重复检查行为",
                "matched_keywords": ["重复检查"],
            },
            {
                "id": 2,
                "best_match_type": "虚构服务",
                "violation_text": "存在虚记服务",
                "matched_keywords": ["虚记"],
            },
            {
                "id": 3,
                "best_match_type": "虚构服务",
                "violation_text": "存在伪造病历",
                "matched_keywords": ["伪造"],
            },
        ]

        checklist = generate_full_checklist(mapped_results)

        # 应该有两种类型
        types = [c["violation_type"] for c in checklist]
        assert "过度检查" in types
        assert "虚构服务" in types

        # 虚构服务应该排第一（极高优先级）
        assert checklist[0]["violation_type"] == "虚构服务"
        assert checklist[0]["matched_count"] == 2

        # 过度检查排第二
        idx = next(i for i, c in enumerate(checklist) if c["violation_type"] == "过度检查")
        assert checklist[idx]["matched_count"] == 1


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
