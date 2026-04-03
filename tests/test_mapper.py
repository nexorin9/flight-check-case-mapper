# -*- coding: utf-8 -*-
"""
mapper.py 单元测试
"""

import sys
import os

# 添加项目路径以便导入 src 模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.mapper import (
    match_keywords,
    map_violation_type,
    build_violation_matrix,
    map_batch,
)
from src.extractor import extract_batch


class TestMatchKeywords:
    """测试关键词匹配"""

    def test_match_single_keyword(self):
        """测试单个关键词匹配"""
        text = "存在过度检查行为"
        score, matched = match_keywords(text, ["过度检查", "过度用药"])
        assert score == 1
        assert "过度检查" in matched

    def test_match_multiple_keywords(self):
        """测试多个关键词匹配"""
        text = "存在过度检查和过度用药问题"
        score, matched = match_keywords(text, ["过度检查", "过度用药"])
        assert score == 2
        assert "过度检查" in matched
        assert "过度用药" in matched

    def test_match_no_match(self):
        """测试无匹配"""
        text = "这是一段正常文本"
        score, matched = match_keywords(text, ["过度检查", "过度用药"])
        assert score == 0
        assert len(matched) == 0


class TestMapViolationType:
    """测试违规类型映射"""

    def test_map_over_examination(self):
        """测试映射过度检查"""
        record = {
            "violation_text": "某医院存在重复检查、无指征检查等过度检查行为",
            "violation_keywords": ["过度检查", "重复检查"],
        }
        result = map_violation_type(record)
        assert result["best_match_type"] == "过度检查"
        assert result["confidence_score"] > 0
        assert len(result["matched_keywords"]) > 0

    def test_map_over_medication(self):
        """测试映射过度用药"""
        record = {
            "violation_text": "存在超说明书用药、大处方等过度用药行为",
            "violation_keywords": ["过度用药", "超说明书用药"],
        }
        result = map_violation_type(record)
        assert result["best_match_type"] == "过度用药"
        assert result["confidence_score"] > 0

    def test_map_fictional_service(self):
        """测试映射虚构服务"""
        record = {
            "violation_text": "存在虚记医疗服务、伪造病历等虚构服务行为",
            "violation_keywords": ["虚构服务", "虚记"],
        }
        result = map_violation_type(record)
        assert result["best_match_type"] == "虚构服务"

    def test_map_no_keywords(self):
        """测试无关键词时的映射"""
        record = {
            "violation_text": "某医院存在问题",
            "violation_keywords": [],
        }
        result = map_violation_type(record)
        # 无关键词时可能匹配到置信度为0或较低的类型
        assert "best_match_type" in result


class TestBuildViolationMatrix:
    """测试违规矩阵构建"""

    def test_matrix_empty(self):
        """测试空列表"""
        result = build_violation_matrix([])
        assert result["matrix"] == {}
        assert result["total"] == 0

    def test_matrix_single_record(self):
        """测试单条记录"""
        records = [
            {
                "best_match_type": "过度检查",
                "hospital_level": "三级甲等",
            }
        ]
        result = build_violation_matrix(records)
        assert result["matrix"]["过度检查"]["三级甲等"] == 1
        assert result["total_by_type"]["过度检查"] == 1
        assert result["total_by_level"]["三级甲等"] == 1
        assert result["total"] == 1

    def test_matrix_multiple_records(self):
        """测试多条记录"""
        records = [
            {"best_match_type": "过度检查", "hospital_level": "三级甲等"},
            {"best_match_type": "过度用药", "hospital_level": "三级甲等"},
            {"best_match_type": "过度检查", "hospital_level": "二级甲等"},
        ]
        result = build_violation_matrix(records)
        assert result["matrix"]["过度检查"]["三级甲等"] == 1
        assert result["matrix"]["过度检查"]["二级甲等"] == 1
        assert result["matrix"]["过度用药"]["三级甲等"] == 1
        assert result["total_by_type"]["过度检查"] == 2
        assert result["total_by_type"]["过度用药"] == 1
        assert result["total_by_level"]["三级甲等"] == 2
        assert result["total_by_level"]["二级甲等"] == 1
        assert result["total"] == 3


class TestMapBatch:
    """测试批量映射"""

    def test_batch_empty(self):
        """测试空列表"""
        assert map_batch([]) == []

    def test_batch_single(self):
        """测试单条记录映射"""
        records = [
            {
                "violation_text": "存在过度检查行为",
                "violation_keywords": ["过度检查"],
            }
        ]
        results = map_batch(records)
        assert len(results) == 1
        assert results[0]["best_match_type"] == "过度检查"

    def test_batch_multiple(self):
        """测试多条记录映射"""
        records = [
            {"violation_text": "过度检查", "violation_keywords": ["过度检查"]},
            {"violation_text": "过度用药", "violation_keywords": ["过度用药"]},
        ]
        results = map_batch(records)
        assert len(results) == 2


class TestEndToEnd:
    """端到端测试：extractor -> mapper"""

    def test_extractor_to_mapper_pipeline(self):
        """测试完整管道：提取 -> 映射"""
        reports = [
            {
                "id": 1,
                "violation_text": "某三甲医院存在重复检查、超标准收费等违规行为，金额100万元",
            },
            {
                "id": 2,
                "violation_text": "某二甲医院存在虚记服务、伪造病历等虚构服务行为",
            },
        ]

        # 提取
        extracted = extract_batch(reports)
        assert len(extracted) == 2

        # 映射
        mapped = map_batch(extracted)
        assert len(mapped) == 2
        assert all("best_match_type" in r for r in mapped)

        # 构建矩阵
        matrix = build_violation_matrix(mapped)
        assert matrix["total"] == 2


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
