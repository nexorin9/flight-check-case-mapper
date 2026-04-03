# -*- coding: utf-8 -*-
"""
extractor.py 单元测试
"""

import sys
import os

# 添加项目路径以便导入 src 模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.extractor import (
    extract_amount,
    extract_hospital_level,
    extract_region,
    extract_violation_keywords,
    extract_department,
    extract_date,
    extract_from_text,
    extract_batch,
)


class TestExtractAmount:
    """测试金额提取"""

    def test_extract_wan_yuan(self):
        """测试提取万元单位"""
        assert extract_amount("违规金额 50 万元") == 50.0
        assert extract_amount("涉案金额123万") == 123.0
        assert extract_amount("收取费用30万元") == 30.0

    def test_extract_yuan(self):
        """测试提取元单位（应转换为万元）"""
        assert extract_amount("违规金额 50000 元") == 5.0
        assert extract_amount("涉案12345元") == 1.2345

    def test_extract_no_amount(self):
        """测试无金额情况"""
        assert extract_amount("这是一段没有金额的文本") is None

    def test_extract_decimal(self):
        """测试小数金额"""
        assert extract_amount("涉案金额12.5万元") == 12.5
        assert extract_amount("收取1234.5元") == 0.12345


class TestExtractHospitalLevel:
    """测试医院级别提取"""

    def test_extract_sanji_jia(self):
        """测试三级甲等"""
        assert extract_hospital_level("某三级甲等医院") == "三级甲等"
        assert extract_hospital_level("三甲医院") == "三级甲等"

    def test_extract_sanji_yi(self):
        """测试三级乙等"""
        assert extract_hospital_level("三级乙等医院") == "三级乙等"
        assert extract_hospital_level("三乙医院") == "三级乙等"

    def test_extract_erji_jia(self):
        """测试二级甲等"""
        assert extract_hospital_level("二级甲等医院") == "二级甲等"
        assert extract_hospital_level("二甲医院") == "二级甲等"

    def test_extract_no_level(self):
        """测试无医院级别"""
        assert extract_hospital_level("某医院") is None


class TestExtractRegion:
    """测试地区提取"""

    def test_extract_province_city(self):
        """测试省市提取"""
        result = extract_region("北京市医院")
        assert result is not None
        assert "北京" in result

    def test_extract_no_region(self):
        """测试无地区"""
        assert extract_region("医院") is None


class TestExtractViolationKeywords:
    """测试违规关键词提取"""

    def test_extract_single_keyword(self):
        """测试单个关键词"""
        keywords = extract_violation_keywords("存在过度检查行为")
        assert "过度检查" in keywords

    def test_extract_multiple_keywords(self):
        """测试多个关键词"""
        keywords = extract_violation_keywords("存在过度检查和过度用药问题")
        assert "过度检查" in keywords
        assert "过度用药" in keywords

    def test_extract_no_keywords(self):
        """测试无关键词"""
        keywords = extract_violation_keywords("这是一段正常文本")
        assert len(keywords) == 0


class TestExtractDepartment:
    """测试科室提取"""

    def test_extract_single_department(self):
        """测试单个科室"""
        departments = extract_department("患者在内科就诊")
        assert "内科" in departments

    def test_extract_multiple_departments(self):
        """测试多个科室"""
        departments = extract_department("患者先在心内科就诊，后转呼吸科")
        assert "心内科" in departments
        assert "呼吸科" in departments

    def test_extract_no_department(self):
        """测试无科室"""
        departments = extract_department("患者在门诊就诊")
        assert len(departments) == 0


class TestExtractDate:
    """测试日期提取"""

    def test_extract_chinese_date(self):
        """测试中文日期格式"""
        assert extract_date("2023年5月10日") == "2023-5-10"

    def test_extract_dash_date(self):
        """测试横线日期格式"""
        assert extract_date("2023-05-10") == "2023-05-10"

    def test_extract_slash_date(self):
        """测试斜杠日期格式（会被规范化为横线格式）"""
        assert extract_date("2023/05/10") == "2023-05-10"

    def test_extract_no_date(self):
        """测试无日期"""
        assert extract_date("这是一段没有日期的文本") is None


class TestExtractFromText:
    """测试完整提取函数"""

    def test_extract_complete(self):
        """测试完整字段提取"""
        text = "某三甲医院在内科存在过度检查行为，违规金额50万元"
        result = extract_from_text(text)

        assert result["amount"] == 50.0
        assert result["hospital_level"] == "三级甲等"
        assert "过度检查" in result["violation_keywords"]
        assert "内科" in result["departments"]


class TestExtractBatch:
    """测试批量提取"""

    def test_batch_empty(self):
        """测试空列表"""
        assert extract_batch([]) == []

    def test_batch_single(self):
        """测试单条记录"""
        reports = [
            {"violation_text": "某三甲医院过度检查，金额100万元"}
        ]
        results = extract_batch(reports)
        assert len(results) == 1
        assert results[0]["amount"] == 100.0

    def test_batch_multiple(self):
        """测试多条记录"""
        reports = [
            {"violation_text": "三甲医院过度检查，金额100万元"},
            {"violation_text": "二甲医院过度用药，金额50万元"},
        ]
        results = extract_batch(reports)
        assert len(results) == 2
        assert results[0]["amount"] == 100.0
        assert results[1]["amount"] == 50.0


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
