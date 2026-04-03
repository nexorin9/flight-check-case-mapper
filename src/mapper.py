# -*- coding: utf-8 -*-
"""
分类映射器 - 将提取结果映射到标准违规分类
"""

import re
from typing import Dict, List, Tuple
from src.classifier import VIOLATION_TYPES


def match_keywords(text: str, keywords: List[str]) -> Tuple[int, List[str]]:
    """
    对文本进行关键词匹配打分

    Returns:
        (匹配得分, 命中的关键词列表)
    """
    matched = []
    for kw in keywords:
        if re.search(kw, text):
            matched.append(kw)
    return len(matched), matched


def map_violation_type(record: Dict) -> Dict:
    """
    对单条记录进行违规类型映射

    Args:
        record: 包含 violation_text 和提取结果的字典

    Returns:
        dict: 含 best_match_type、confidence_score、matched_keywords
    """
    violation_text = record.get("violation_text", "")
    extracted_keywords = record.get("violation_keywords", [])

    best_match_type = None
    best_score = 0
    best_matched_keywords = []

    for vtype, info in VIOLATION_TYPES.items():
        # 直接从文本匹配
        score_from_text, matched_text = match_keywords(
            violation_text, info["keywords"]
        )
        # 从提取的关键词匹配
        score_from_extracted = sum(
            1 for kw in extracted_keywords if kw in " ".join(info["keywords"])
        )

        total_score = score_from_text * 2 + score_from_extracted

        if total_score > best_score:
            best_score = total_score
            best_match_type = vtype
            best_matched_keywords = list(set(matched_text))

    # 计算置信度（归一化到 0-1）
    confidence = min(best_score / 5.0, 1.0) if best_score > 0 else 0.0

    return {
        "best_match_type": best_match_type,
        "confidence_score": confidence,
        "matched_keywords": best_matched_keywords,
    }


def build_violation_matrix(mapped_results: List[Dict]) -> Dict:
    """
    将所有映射结果聚合，生成违规类型×医院级别的矩阵

    Returns:
        dict: {
            "matrix": {违规类型: {医院级别: 数量}},
            "total_by_type": {违规类型: 总数},
            "total_by_level": {医院级别: 总数},
            "total": 总数
        }
    """
    matrix = {}
    total_by_type = {}
    total_by_level = {}
    total = 0

    for record in mapped_results:
        vtype = record.get("best_match_type", "未知")
        level = record.get("hospital_level", "未知")

        # 初始化
        if vtype not in matrix:
            matrix[vtype] = {}
        if vtype not in total_by_type:
            total_by_type[vtype] = 0
        if level not in total_by_level:
            total_by_level[level] = 0

        # 计数
        matrix[vtype][level] = matrix[vtype].get(level, 0) + 1
        total_by_type[vtype] += 1
        total_by_level[level] += 1
        total += 1

    return {
        "matrix": matrix,
        "total_by_type": total_by_type,
        "total_by_level": total_by_level,
        "total": total,
    }


def map_batch(reports: List[Dict]) -> List[Dict]:
    """
    批量映射

    Args:
        reports: 提取结果列表（来自 extractor.extract_batch）

    Returns:
        list: 映射结果列表
    """
    return [map_violation_type(record) for record in reports]
