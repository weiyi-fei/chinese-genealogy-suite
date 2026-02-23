#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能建议系统
根据已有信息提供智能建议和自动完成
"""

import re
from datetime import datetime
from collections import Counter


class SmartSuggestionEngine:
    """智能建议引擎"""
    
    def __init__(self, db):
        self.db = db
        self.name_patterns = []
        self.location_patterns = []
        self.biography_patterns = []
        self.age_patterns = {}
        
        # 初始化模式识别
        self.analyze_existing_data()
    
    def analyze_existing_data(self):
        """分析现有数据，建立模式"""
        persons = self.db.get_all_persons()
        
        # 分析姓名模式
        names = [p['name'] for p in persons if p['name']]
        self.extract_name_patterns(names)
        
        # 分析地址模式
        locations = [p['location'] for p in persons if p.get('location')]
        self.location_patterns = list(set(locations))
        
        # 分析生平事迹模式
        biographies = [p['biography'] for p in persons if p.get('biography')]
        self.extract_biography_patterns(biographies)
        
        # 分析年龄模式
        self.analyze_age_patterns(persons)
    
    def extract_name_patterns(self, names):
        """提取姓名模式"""
        # 提取姓氏
        surnames = []
        for name in names:
            if len(name) >= 2:
                # 假设前1-2个字符是姓氏
                if len(name) == 2:
                    surnames.append(name[0])
                else:
                    # 常见复姓
                    if name[:2] in ['欧阳', '司马', '上官', '诸葛', '东方', '西门', '南宫', '北海']:
                        surnames.append(name[:2])
                    else:
                        surnames.append(name[0])
        
        # 统计最常见的姓氏
        surname_counts = Counter(surnames)
        self.common_surnames = [surname for surname, count in surname_counts.most_common(5)]
        
        # 提取名字模式
        self.extract_given_name_patterns(names)
    
    def extract_given_name_patterns(self, names):
        """提取名字模式"""
        # 分析辈分字
        generation_chars = []
        for name in names:
            if len(name) >= 3:
                generation_chars.append(name[1])  # 第二个字通常是辈分字
        
        generation_counts = Counter(generation_chars)
        self.common_generation_chars = [char for char, count in generation_counts.most_common(10)]
    
    def extract_biography_patterns(self, biographies):
        """提取生平事迹模式"""
        # 常见描述词汇
        common_words = []
        for bio in biographies:
            # 简单的词汇提取
            words = re.findall(r'[\u4e00-\u9fff]{2,4}', bio)
            common_words.extend(words)
        
        word_counts = Counter(common_words)
        self.common_bio_words = [word for word, count in word_counts.most_common(20)]
    
    def analyze_age_patterns(self, persons):
        """分析年龄模式"""
        ages_by_generation = {}
        
        for person in persons:
            level = person.get('tree_level', 0)
            birth_year = person.get('birth_year')
            
            if birth_year and level > 0:
                age = datetime.now().year - birth_year
                if level not in ages_by_generation:
                    ages_by_generation[level] = []
                ages_by_generation[level].append(age)
        
        # 计算每代的平均年龄
        for level, ages in ages_by_generation.items():
            if ages:
                avg_age = sum(ages) / len(ages)
                self.age_patterns[level] = {
                    'average': avg_age,
                    'min': min(ages),
                    'max': max(ages)
                }
    
    def suggest_name(self, level, parent_name=None):
        """建议姓名"""
        suggestions = []
        
        # 基于姓氏的建议
        if parent_name and self.common_surnames:
            parent_surname = parent_name[0] if len(parent_name) > 0 else ""
            if parent_surname in self.common_surnames:
                # 使用相同姓氏
                for gen_char in self.common_generation_chars[:3]:
                    suggestions.append(f"{parent_surname}{gen_char}X")
        
        # 基于层级的建议
        if level > 0:
            level_names = [
                "长子", "次子", "三子", "四子", "五子",
                "长女", "次女", "三女", "四女", "五女"
            ]
            suggestions.extend(level_names[:5])
        
        return suggestions[:5]  # 返回最多5个建议
    
    def suggest_birth_year(self, level, parent_birth_year=None):
        """建议出生年份"""
        suggestions = []
        
        # 基于父母年龄的建议
        if parent_birth_year:
            # 假设生育年龄在20-40岁之间
            child_birth_start = parent_birth_year + 20
            child_birth_end = parent_birth_year + 40
            
            # 建议几个可能的年份
            for age_diff in [25, 30, 35]:
                suggested_year = parent_birth_year + age_diff
                if 1900 <= suggested_year <= datetime.now().year:
                    suggestions.append(suggested_year)
        
        # 基于同代人年龄的建议
        if level in self.age_patterns:
            pattern = self.age_patterns[level]
            avg_birth_year = datetime.now().year - pattern['average']
            suggestions.append(int(avg_birth_year))
        
        return list(set(suggestions))[:3]  # 去重并返回最多3个建议
    
    def suggest_location(self, family_locations=None):
        """建议生活地"""
        suggestions = []
        
        # 优先建议家族常见地址
        if family_locations:
            suggestions.extend(family_locations[:3])
        
        # 添加数据库中的常见地址
        suggestions.extend(self.location_patterns[:5])
        
        # 去重
        return list(dict.fromkeys(suggestions))[:5]
    
    def suggest_biography_keywords(self, existing_bio=""):
        """建议生平事迹关键词"""
        suggestions = []
        
        # 基于现有描述建议补充词汇
        if existing_bio:
            # 如果已有描述，建议相关词汇
            if "勤劳" in existing_bio:
                suggestions.extend(["朴实", "善良", "节俭"])
            if "教师" in existing_bio or "老师" in existing_bio:
                suggestions.extend(["教书育人", "桃李满天下", "学识渊博"])
            if "医生" in existing_bio:
                suggestions.extend(["救死扶伤", "医术精湛", "仁心仁术"])
        
        # 添加通用的积极描述
        suggestions.extend(self.common_bio_words[:10])
        
        return list(dict.fromkeys(suggestions))[:8]
    
    def validate_date_logic(self, birth_year, death_year, parent_birth_year=None):
        """验证日期逻辑合理性"""
        issues = []
        
        if birth_year and death_year:
            if death_year <= birth_year:
                issues.append("逝世年份不能早于或等于出生年份")
            
            age = death_year - birth_year
            if age > 150:
                issues.append("年龄超过150岁，请检查日期")
            elif age < 0:
                issues.append("年龄为负数，请检查日期")
        
        if birth_year and parent_birth_year:
            parent_age_at_birth = birth_year - parent_birth_year
            if parent_age_at_birth < 15:
                issues.append("父母生育年龄过小（小于15岁）")
            elif parent_age_at_birth > 60:
                issues.append("父母生育年龄过大（大于60岁）")
        
        if birth_year:
            current_year = datetime.now().year
            if birth_year > current_year:
                issues.append("出生年份不能晚于当前年份")
            elif birth_year < 1800:
                issues.append("出生年份过早（早于1800年）")
        
        return issues
    
    def suggest_relationships(self, person_gender, level, siblings=None):
        """建议关系设置"""
        suggestions = []
        
        # 基于性别和层级建议可能的关系
        if level > 1:  # 不是第一代
            if person_gender == "男":
                suggestions.append("考虑添加妻子")
                suggestions.append("如有子女，可添加子女节点")
            elif person_gender == "女":
                suggestions.append("考虑添加丈夫")
                suggestions.append("如有子女，可添加子女节点")
        
        # 基于兄弟姐妹情况的建议
        if siblings:
            sibling_genders = [s.get('gender') for s in siblings if s.get('gender')]
            if len(sibling_genders) == len([g for g in sibling_genders if g == '男']):
                suggestions.append("考虑是否有姐妹")
            elif len(sibling_genders) == len([g for g in sibling_genders if g == '女']):
                suggestions.append("考虑是否有兄弟")
        
        return suggestions
    
    def get_smart_suggestions_for_person(self, person_data, context=None):
        """为特定人物获取智能建议"""
        suggestions = {
            'name': [],
            'birth_year': [],
            'location': [],
            'biography': [],
            'relationships': [],
            'validation_issues': []
        }
        
        level = person_data.get('level', 0)
        gender = person_data.get('gender')
        birth_year = person_data.get('birth_year')
        death_year = person_data.get('death_year')
        existing_bio = person_data.get('biography', '')
        
        # 获取上下文信息
        parent_name = context.get('parent_name') if context else None
        parent_birth_year = context.get('parent_birth_year') if context else None
        family_locations = context.get('family_locations', []) if context else []
        siblings = context.get('siblings', []) if context else []
        
        # 生成各种建议
        suggestions['name'] = self.suggest_name(level, parent_name)
        suggestions['birth_year'] = self.suggest_birth_year(level, parent_birth_year)
        suggestions['location'] = self.suggest_location(family_locations)
        suggestions['biography'] = self.suggest_biography_keywords(existing_bio)
        suggestions['relationships'] = self.suggest_relationships(gender, level, siblings)
        
        # 验证数据合理性
        suggestions['validation_issues'] = self.validate_date_logic(
            birth_year, death_year, parent_birth_year
        )
        
        return suggestions


def create_suggestion_tooltip(widget, suggestions, suggestion_type):
    """为控件创建建议提示"""
    if not suggestions:
        return
    
    tooltip_text = f"{suggestion_type}建议:\n"
    for i, suggestion in enumerate(suggestions[:5], 1):
        tooltip_text += f"{i}. {suggestion}\n"
    
    # 这里可以实现工具提示功能
    # 由于tkinter的工具提示需要额外实现，这里只是预留接口
    pass


if __name__ == "__main__":
    # 测试智能建议系统
    from database import FamilyTreeDB
    
    db = FamilyTreeDB("test_suggestions.db")
    engine = SmartSuggestionEngine(db)
    
    # 测试建议功能
    person_data = {
        'level': 2,
        'gender': '男',
        'birth_year': 1980
    }
    
    context = {
        'parent_name': '张大明',
        'parent_birth_year': 1950,
        'family_locations': ['北京市', '上海市']
    }
    
    suggestions = engine.get_smart_suggestions_for_person(person_data, context)
    
    print("智能建议测试结果：")
    for key, value in suggestions.items():
        if value:
            print(f"{key}: {value}")
    
    print("\n智能建议系统测试完成")

