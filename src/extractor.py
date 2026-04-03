# -*- coding: utf-8 -*-
"""
NLP 提取器 - 从飞检通报文本中提取关键字段
"""

import re
from typing import Dict, List, Optional


def extract_amount(text: str) -> Optional[float]:
    """从文本提取违规金额（单位：万元）"""
    # 匹配 X万元、X万、X元、XXX元
    patterns = [
        r"(\d+(?:\.\d+)?)\s*万元",
        r"(\d+(?:\.\d+)?)\s*万",
        r"(\d+(?:\.\d+)?)\s*元",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            value = float(match.group(1))
            if "万元" not in pattern and "万" not in pattern:
                value = value / 10000  # 转换为万元
            return value
    return None


def extract_hospital_level(text: str) -> Optional[str]:
    """提取医院级别（三甲/三乙/二甲等）"""
    patterns = [
        r"(三级甲等|三甲)",
        r"(三级乙等|三乙)",
        r"(二级甲等|二甲)",
        r"(二级乙等|二乙)",
        r"(一级医院|一甲)",
        r"(三级|二级|一级)",
    ]
    labels = [
        "三级甲等", "三级乙等", "二级甲等", "二级乙等", "一级医院", "医院"
    ]
    for pattern, label in zip(patterns, labels):
        if re.search(pattern, text):
            return label
    return None


def extract_region(text: str) -> Optional[str]:
    """提取地区信息"""
    # 匹配省份/城市
    match = re.search(r"([\u4e00-\u9fa5]{2,6}省)?([\u4e00-\u9fa5]{2,6}市)?", text)
    if match:
        parts = [p for p in match.groups() if p]
        if parts:
            return "".join(parts)
    return None


def extract_violation_keywords(text: str) -> List[str]:
    """提取违规关键词组合"""
    keywords = []
    patterns = [
        r"过度检查",
        r"过度用药",
        r"虚构服务",
        r"串换项目",
        r"分解收费",
        r"超标准收费",
        r"挂床住院",
        r"冒名就医",
        r"虚记",
        r"伪造",
        r"重复检查",
        r"无指征",
        r"超说明书",
        r"大处方",
        r"辅助用药",
        r"分解",
        r"套用",
        r"超标准",
        r"挂床",
        r"冒名",
    ]
    for p in patterns:
        if re.search(p, text):
            keywords.append(p)
    return keywords


def extract_department(text: str) -> List[str]:
    """提取科室信息"""
    departments = [
        "内科", "外科", "儿科", "妇科", "产科", "骨科", "神经科", "心内科",
        "呼吸科", "消化科", "肾内科", "血液科", "内分泌科", "免疫科",
        "肿瘤科", "眼科", "耳鼻喉科", "口腔科", "皮肤科", "精神科",
        "康复科", "中医科", "中西医结合科", "医学影像科", "检验科",
        "病理科", "药剂科", "麻醉科", "手术室", "急诊科", "ICU", "CCU",
    ]
    found = []
    for dept in departments:
        if dept in text:
            found.append(dept)
    return found


def extract_date(text: str) -> Optional[str]:
    """提取日期"""
    patterns = [
        r"(\d{4})年(\d{1,2})月(\d{1,2})日",
        r"(\d{4})-(\d{1,2})-(\d{1,2})",
        r"(\d{4})/(\d{1,2})/(\d{1,2})",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return "-".join(match.groups())
    return None


def extract_from_text(text: str) -> Dict:
    """
    从单条通报文本中提取所有关键字段

    Returns:
        dict: 包含提取的字段，字段名同通报数据 JSON schema
    """
    return {
        "amount": extract_amount(text),
        "hospital_level": extract_hospital_level(text),
        "region": extract_region(text),
        "violation_keywords": extract_violation_keywords(text),
        "departments": extract_department(text),
        "date": extract_date(text),
    }


def extract_batch(reports: List[Dict]) -> List[Dict]:
    """
    批量处理多条通报

    Args:
        reports: 通报字典列表，每条应含 violation_text 字段

    Returns:
        list: 每条通报的提取结果列表
    """
    results = []
    for report in reports:
        violation_text = report.get("violation_text", "")
        extracted = extract_from_text(violation_text)
        # 合并原始数据与提取结果
        result = {**report, **extracted}
        results.append(result)
    return results
