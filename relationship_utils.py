#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
关系工具函数
用于子女关系的识别与排序标签生成
"""

from typing import Optional

CHINESE_ORDINALS = {
    1: "长",
    2: "次",
    3: "三",
    4: "四",
    5: "五",
    6: "六",
    7: "七",
    8: "八",
    9: "九",
    10: "十"
}


def is_child_relationship(rel_type: str) -> bool:
    """判断关系类型是否表示子女"""
    if not rel_type:
        return False
    rel_type = str(rel_type)
    if rel_type in {"儿子", "女儿"}:
        return True
    if rel_type.endswith("子"):
        return True
    if rel_type.endswith("女"):
        return True
    if rel_type.endswith("儿") and "女" in rel_type:
        return True
    return False


def normalize_child_relation(rel_type: str) -> str:
    """将子女关系归一化到儿子/女儿"""
    if not rel_type:
        return rel_type
    if rel_type.endswith("女") or ("女" in rel_type and rel_type.endswith("儿")):
        return "女儿"
    if rel_type.endswith("子") or rel_type == "儿子":
        return "儿子"
    return rel_type


def child_relation_label(index: int, total: int, gender: Optional[str]) -> str:
    """根据顺序生成子女关系标签"""
    if index < 1:
        index = 1
    if total < index:
        total = index
    prefix = _get_child_prefix(index, total)
    if gender == "女":
        suffix = "女"
    else:
        suffix = "子"
    # 历史数据可能仍需“女儿”字样
    if suffix == "女" and prefix == "":
        return "女儿"
    return f"{prefix}{suffix}"


def _get_child_prefix(index: int, total: int) -> str:
    """计算顺序前缀"""
    if index == 1:
        return "长"
    if index == 2:
        return "次"
    # 只有子女数较多时才区分“幼”
    if total >= 5 and index == total:
        return "幼"
    return CHINESE_ORDINALS.get(index, f"第{index}")
