# -*- coding: utf-8 -*-
"""
自查清单生成器 - 将违规分类转化为可操作的自查清单
"""

from typing import Dict, List
from src.classifier import VIOLATION_TYPES


# 每种违规类型的自查优先级与重点
CHECKLIST_TEMPLATES = {
    "过度检查": {
        "priority": "高",
        "risk_description": "检验检查费用占比异常，可能存在重复检查或无指征检查风险",
        "check_items": [
            {
                "field": "检验检查项目数量",
                "method": "统计近6个月出院患者人均检查项目数，与同级别医院均值对比",
                "threshold": "超过同级别医院均值20%以上需重点关注",
            },
            {
                "field": "检查费用占比",
                "method": "统计检查收入占医疗收入比例，按科室拆分",
                "threshold": "占比超过30%需复核",
            },
            {
                "field": "同患者同项目重复检查",
                "method": "筛查同一患者短期内（如7天内）相同检查项目",
                "threshold": "重复次数超过2次需复核",
            },
        ],
    },
    "过度用药": {
        "priority": "高",
        "risk_description": "药品费用占比过高或处方金额异常，可能存在大处方和辅助用药滥用",
        "check_items": [
            {
                "field": "药品费用占比",
                "method": "统计住院患者药品收入占医疗收入比例，按科室拆分",
                "threshold": "超过30%需重点关注",
            },
            {
                "field": "处方金额",
                "method": "统计门诊/住院处方平均金额，筛查超均值2倍以上的处方",
                "threshold": "单张处方金额超过500元需复核",
            },
            {
                "field": "抗菌药物使用强度",
                "method": "统计DDDs（约定日剂量），按科室排名",
                "threshold": "超过40DDDs/百人天需复核",
            },
            {
                "field": "辅助用药金额占比",
                "method": "统计辅助用药（重点监控药品）金额占药品总金额比例",
                "threshold": "超过15%需重点关注",
            },
        ],
    },
    "虚构服务": {
        "priority": "极高",
        "risk_description": "涉嫌虚记服务或伪造病历，属于严重违规行为",
        "check_items": [
            {
                "field": "计费时间与诊疗时间一致性",
                "method": "比对收费明细与病程记录时间，筛查时间矛盾",
                "threshold": "发现1例即需彻查",
            },
            {
                "field": "病历记载与收费明细一致性",
                "method": "人工抽查或系统抽查，核对收费项目与病历描述是否吻合",
                "threshold": "不一致率超过5%需全面自查",
            },
            {
                "field": "在床患者数与实际在院人数",
                "method": "夜间查房记录与在院人数系统数据比对",
                "threshold": "差异率超过10%需彻查",
            },
        ],
    },
    "串换项目": {
        "priority": "高",
        "risk_description": "将自费项目串换为医保可报销项目，或将低价项目串换为高价项目",
        "check_items": [
            {
                "field": "收费项目与实际实施项目一致性",
                "method": "抽查病历，核对实施的诊疗项目与计费项目是否一致",
                "threshold": "发现1例串换即需彻查",
            },
            {
                "field": "耗材与项目对应关系",
                "method": "核查耗材出库记录与计费项目匹配情况",
                "threshold": "不匹配率超过5%需全面自查",
            },
        ],
    },
    "分解收费": {
        "priority": "中",
        "risk_description": "将一个诊疗项目分解为多个项目收费，增加医保支出",
        "check_items": [
            {
                "field": "同类项目收费次数",
                "method": "筛查同一患者同一天相同类别项目收费超过常规次数",
                "threshold": "超过3次需复核",
            },
            {
                "field": "收费项目数量与实际诊疗次数",
                "method": "统计每日平均计费项目数，与实际诊疗操作次数比对",
                "threshold": "比值超过2倍需关注",
            },
        ],
    },
    "超标准收费": {
        "priority": "中",
        "risk_description": "超过政府定价或医保支付标准收取费用",
        "check_items": [
            {
                "field": "收费项目标准比对",
                "method": "建立医疗服务价格项目库，系统比对收费与标准",
                "threshold": "超出标准即需整改",
            },
            {
                "field": "医保支付标准执行情况",
                "method": "核查DRG/DIP付费标准与实际收费差额",
                "threshold": "超标金额占比超过5%需全面自查",
            },
        ],
    },
    "挂床住院": {
        "priority": "极高",
        "risk_description": "患者未实际住院或在住院期间离开医院，仍计入住院人次",
        "check_items": [
            {
                "field": "住院天数与实际在院天数",
                "method": "核查长住院患者（住院天数超过30天）的在床记录",
                "threshold": "发现1例空床计费即需彻查",
            },
            {
                "field": "体温记录完整性",
                "method": "核查住院患者体温记录完整性，筛查伪造或缺失",
                "threshold": "缺失率超过20%需重点关注",
            },
            {
                "field": "夜间在床情况",
                "method": "突击查房或系统记录比对，核查夜间在床情况",
                "threshold": "发现1例即需彻查",
            },
        ],
    },
    "冒名就医": {
        "priority": "极高",
        "risk_description": "使用他人医保凭证就医，属于严重欺诈行为",
        "check_items": [
            {
                "field": "患者身份信息核验",
                "method": "核查挂号、入院、出院各环节身份核验签字记录",
                "threshold": "核验缺失率超过10%需全面自查",
            },
            {
                "field": "人卡比对",
                "method": "核查住院患者人卡一致性，抽查病历签名与持卡人一致性",
                "threshold": "发现1例即需彻查",
            },
        ],
    },
}


def generate_checklist(violation_type: str, matched_data: List[Dict]) -> Dict:
    """
    为指定违规类型生成自查清单

    Args:
        violation_type: 违规类型名称
        matched_data: 匹配到该类型的数据列表

    Returns:
        dict: {
            priority: '高/中/低',
            check_items: [{field, method, threshold}],
            risk_description: '风险说明'
        }
    """
    template = CHECKLIST_TEMPLATES.get(
        violation_type,
        {
            "priority": "中",
            "risk_description": "需进一步核实违规类型",
            "check_items": [],
        },
    )
    return {
        "violation_type": violation_type,
        "priority": template["priority"],
        "risk_description": template["risk_description"],
        "check_items": template["check_items"],
        "matched_count": len(matched_data),
    }


def generate_full_checklist(all_mapped: List[Dict]) -> List[Dict]:
    """
    汇总所有违规类型，输出优先级排序的完整自查清单

    Args:
        all_mapped: 所有映射后的记录列表

    Returns:
        list: 按优先级（极高>高>中>低）排序的自查清单列表
    """
    priority_order = {"极高": 0, "高": 1, "中": 2, "低": 3}

    # 按违规类型分组
    grouped = {}
    for record in all_mapped:
        vtype = record.get("best_match_type", "未知")
        if vtype not in grouped:
            grouped[vtype] = []
        grouped[vtype].append(record)

    # 生成各类别的自查清单
    checklists = []
    for vtype, records in grouped.items():
        checklist = generate_checklist(vtype, records)
        checklists.append(checklist)

    # 按优先级排序
    checklists.sort(key=lambda x: priority_order.get(x["priority"], 9))

    return checklists
