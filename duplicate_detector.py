#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
人物重复检测和删除工具
用于检测数据库中的重复人物记录，并提供界面进行人工确认删除
"""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from datetime import datetime
import difflib
import re
from typing import List, Dict, Tuple, Set


class DuplicateDetector:
    """重复人物检测器"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.duplicate_groups = []
        
    def detect_duplicates(self) -> List[List[Dict]]:
        """
        检测重复人物
        返回重复人物分组列表
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # 获取所有人物信息
        cursor.execute('''
            SELECT p.*, 
                   COUNT(r.id) as relationship_count
            FROM persons p
            LEFT JOIN relationships r ON p.id = r.person_id OR p.id = r.related_person_id
            GROUP BY p.id
            ORDER BY p.name, p.birth_year
        ''')
        
        persons = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        # 过滤掉配偶身份的人物（通常以"氏"结尾或包含"李氏"、"韦氏"等）
        spouse_patterns = [
            r'.*氏$',  # 以"氏"结尾
            r'李.*氏',  # 李氏系列
            r'韦.*氏',  # 韦氏系列
            r'王.*氏',  # 王氏系列
            r'张.*氏',  # 张氏系列
            r'陈.*氏',  # 陈氏系列
            r'刘.*氏',  # 刘氏系列
            r'赵.*氏',  # 赵氏系列
            r'孙.*氏',  # 孙氏系列
            r'周.*氏',  # 周氏系列
        ]
        
        # 排除配偶身份的人物
        non_spouse_persons = []
        spouse_persons = []
        
        for person in persons:
            is_spouse = False
            for pattern in spouse_patterns:
                if re.match(pattern, person['name']):
                    is_spouse = True
                    break
            
            if is_spouse:
                spouse_persons.append(person)
            else:
                non_spouse_persons.append(person)
        
        print(f"检测到 {len(spouse_persons)} 个配偶身份人物，已排除查重")
        
        # 使用多种算法检测重复
        name_duplicates = self._find_duplicates_by_name(non_spouse_persons)
        similarity_duplicates = self._find_duplicates_by_similarity(non_spouse_persons)
        birth_duplicates = self._find_duplicates_by_birth_info(non_spouse_persons)
        
        duplicate_groups = name_duplicates + similarity_duplicates + birth_duplicates
        
        # 合并重叠的重复组
        self.duplicate_groups = self._merge_duplicate_groups(duplicate_groups)
        
        return self.duplicate_groups
    
    def _find_duplicates_by_name(self, persons: List[Dict]) -> List[List[Dict]]:
        """按姓名、代数和父亲完全匹配检测重复（同代同名同父亲）"""
        name_level_father_groups = {}
        duplicates = []
        
        # 获取所有关系信息
        all_relationships = self.get_all_relationships()
        
        for person in persons:
            name = person['name'].strip()
            level = person['tree_level'] or 0  # 获取代数
            
            # 查找父亲
            father_name = None
            for rel in all_relationships:
                if rel['person_id'] == person['id'] and rel['relationship_type'] == '父亲':
                    father_name = rel['related_name']
                    break
            
            # 使用姓名、代数和父亲作为键
            key = (name, level, father_name)
            
            if key in name_level_father_groups:
                name_level_father_groups[key].append(person)
            else:
                name_level_father_groups[key] = [person]
        
        # 找出有重复的组（同代同名同父亲）
        for key, group in name_level_father_groups.items():
            if len(group) > 1:
                duplicates.append(group)
        
        return duplicates
    
    def _find_duplicates_by_similarity(self, persons: List[Dict]) -> List[List[Dict]]:
        """按姓名相似度、代数和父亲检测重复（同代同父相似姓名）"""
        duplicates = []
        processed_ids = set()
        
        # 获取所有关系信息
        all_relationships = self.get_all_relationships()
        
        for i, person1 in enumerate(persons):
            if person1['id'] in processed_ids:
                continue
                
            similar_group = [person1]
            processed_ids.add(person1['id'])
            level1 = person1['tree_level'] or 0
            
            # 获取person1的父亲
            father1_name = None
            for rel in all_relationships:
                if rel['person_id'] == person1['id'] and rel['relationship_type'] == '父亲':
                    father1_name = rel['related_name']
                    break
            
            for j, person2 in enumerate(persons[i+1:], i+1):
                if person2['id'] in processed_ids:
                    continue
                    
                level2 = person2['tree_level'] or 0
                
                # 只比较同代的人物
                if level1 != level2:
                    continue
                
                # 获取person2的父亲
                father2_name = None
                for rel in all_relationships:
                    if rel['person_id'] == person2['id'] and rel['relationship_type'] == '父亲':
                        father2_name = rel['related_name']
                        break
                
                # 只比较同父亲的人物
                if father1_name != father2_name:
                    continue
                    
                # 计算姓名相似度
                similarity = difflib.SequenceMatcher(
                    None, 
                    person1['name'].strip(), 
                    person2['name'].strip()
                ).ratio()
                
                # 相似度阈值（降低以提高检测率）
                if similarity >= 0.7:
                    similar_group.append(person2)
                    processed_ids.add(person2['id'])
            
            if len(similar_group) > 1:
                duplicates.append(similar_group)
        
        return duplicates
    
    def _find_duplicates_by_birth_info(self, persons: List[Dict]) -> List[List[Dict]]:
        """按出生信息、代数和父亲检测重复（同代同父同出生信息）"""
        duplicates = []
        processed_ids = set()
        
        # 获取所有关系信息
        all_relationships = self.get_all_relationships()
        
        for i, person1 in enumerate(persons):
            if person1['id'] in processed_ids:
                continue
                
            birth_group = [person1]
            processed_ids.add(person1['id'])
            level1 = person1['tree_level'] or 0
            
            # 只对有出生年份的记录进行比较
            if not person1['birth_year']:
                continue
            
            # 获取person1的父亲
            father1_name = None
            for rel in all_relationships:
                if rel['person_id'] == person1['id'] and rel['relationship_type'] == '父亲':
                    father1_name = rel['related_name']
                    break
            
            for j, person2 in enumerate(persons[i+1:], i+1):
                if person2['id'] in processed_ids:
                    continue
                    
                level2 = person2['tree_level'] or 0
                
                # 只比较同代的人物
                if level1 != level2:
                    continue
                    
                if not person2['birth_year']:
                    continue
                
                # 获取person2的父亲
                father2_name = None
                for rel in all_relationships:
                    if rel['person_id'] == person2['id'] and rel['relationship_type'] == '父亲':
                        father2_name = rel['related_name']
                        break
                
                # 只比较同父亲的人物
                if father1_name != father2_name:
                    continue
                
                # 比较出生年份和月份
                birth_year_match = person1['birth_year'] == person2['birth_year']
                birth_month_match = (
                    person1['birth_month'] == person2['birth_month'] or
                    person1['birth_month'] is None or 
                    person2['birth_month'] is None
                )
                
                # 如果出生年份相同且姓名相似，认为是重复
                if birth_year_match and birth_month_match:
                    name_similarity = difflib.SequenceMatcher(
                        None, 
                        person1['name'].strip(), 
                        person2['name'].strip()
                    ).ratio()
                    
                    if name_similarity >= 0.6:  # 降低阈值，因为出生信息相同
                        birth_group.append(person2)
                        processed_ids.add(person2['id'])
            
            if len(birth_group) > 1:
                duplicates.append(birth_group)
        
        return duplicates
    
    def _merge_duplicate_groups(self, duplicate_groups: List[List[Dict]]) -> List[List[Dict]]:
        """合并重叠的重复组"""
        if not duplicate_groups:
            return []
        
        # 使用更简单的合并策略：只合并真正重叠的组
        merged_groups = []
        processed_person_ids = set()
        
        for group in duplicate_groups:
            group_person_ids = {person['id'] for person in group}
            
            # 查找是否有重叠的组
            merged_with_existing = False
            for i, existing_group in enumerate(merged_groups):
                existing_person_ids = {person['id'] for person in existing_group}
                
                # 如果有任何重叠，合并这两个组
                if group_person_ids.intersection(existing_person_ids):
                    # 合并组：添加新组中不在现有组中的人物
                    for person in group:
                        if person['id'] not in existing_person_ids:
                            merged_groups[i].append(person)
                    merged_with_existing = True
                    break
            
            # 如果没有合并到现有组，添加为新组
            if not merged_with_existing:
                merged_groups.append(group.copy())
        
        return merged_groups
    
    def delete_person(self, person_id: int) -> bool:
        """删除指定的人物及其关系"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 删除相关关系
            cursor.execute('DELETE FROM relationships WHERE person_id = ? OR related_person_id = ?', 
                          (person_id, person_id))
            
            # 删除人物
            cursor.execute('DELETE FROM persons WHERE id = ?', (person_id,))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            print(f"删除人物失败: {e}")
            return False
    
    def get_person_relationships(self, person_id: int) -> List[Dict]:
        """获取人物的所有关系"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT r.*, p.name as related_name, p.gender as related_gender
            FROM relationships r
            JOIN persons p ON r.related_person_id = p.id
            WHERE r.person_id = ?
        ''', (person_id,))
        
        relationships = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return relationships
    
    def get_all_relationships(self) -> List[Dict]:
        """获取所有关系信息"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT r.*, p1.name as person_name, p2.name as related_name
            FROM relationships r
            JOIN persons p1 ON r.person_id = p1.id
            JOIN persons p2 ON r.related_person_id = p2.id
        ''')
        
        relationships = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return relationships


class DuplicateDetectorGUI:
    """重复检测图形界面"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.detector = DuplicateDetector(db_path)
        self.current_group_index = 0
        self.duplicate_groups = []
        
        self.root = tk.Tk()
        self.root.title("人物重复检测工具")
        self.root.geometry("1400x900")
        self.root.minsize(1200, 800)  # 设置最小尺寸
        
        self.setup_ui()
        
    def setup_ui(self):
        """设置用户界面"""
        # 配置样式
        style = ttk.Style()
        style.configure("Title.TLabel", font=("Arial", 12, "bold"))
        
        # 主框架
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # 顶部控制面板
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(control_frame, text="开始检测重复", 
                  command=self.start_detection).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(control_frame, text="刷新检测", 
                  command=self.refresh_detection).pack(side=tk.LEFT, padx=(0, 10))
        
        # 统计信息
        self.stats_label = ttk.Label(control_frame, text="")
        self.stats_label.pack(side=tk.LEFT, padx=(20, 0))
        
        # 分组导航
        nav_frame = ttk.Frame(main_frame)
        nav_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(nav_frame, text="重复组:").pack(side=tk.LEFT)
        
        ttk.Button(nav_frame, text="上一个", 
                  command=self.prev_group).pack(side=tk.LEFT, padx=(10, 5))
        
        ttk.Button(nav_frame, text="下一个", 
                  command=self.next_group).pack(side=tk.LEFT, padx=(5, 10))
        
        self.group_label = ttk.Label(nav_frame, text="")
        self.group_label.pack(side=tk.LEFT, padx=(10, 0))
        
        # 主要内容区域
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True)
        
        # 左侧：人物列表
        left_frame = ttk.LabelFrame(content_frame, text="重复人物列表")
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # 创建Treeview显示人物信息
        columns = ('ID', '姓名', '性别', '代数', '出生年份', '居住地', '关系数')
        self.person_tree = ttk.Treeview(left_frame, columns=columns, show='headings', height=12)
        
        # 设置列宽度，让界面更宽敞
        column_widths = {'ID': 60, '姓名': 120, '性别': 60, '代数': 60, '出生年份': 100, '居住地': 150, '关系数': 80}
        for col in columns:
            self.person_tree.heading(col, text=col)
            self.person_tree.column(col, width=column_widths.get(col, 100))
        
        # 设置行高，让文字显示完整
        style = ttk.Style()
        
        # 使用更大的字体来增加行高
        try:
            # 设置字体大小（更大的字体会自动增加行高）
            style.configure("Treeview", font=("Arial", 16))
            style.configure("Treeview.Heading", font=("Arial", 16, "bold"))
            
            # 尝试设置行高
            style.configure("Treeview", rowheight=80)
            
            print("字体和行高设置成功")
            
        except Exception as e:
            print(f"样式设置警告: {e}")
            
        # 尝试直接设置Treeview属性
        try:
            # 设置字体大小
            self.person_tree.configure(font=("Arial", 16))
        except Exception as e:
            print(f"直接设置字体失败: {e}")
        
        # 滚动条
        scrollbar_y = ttk.Scrollbar(left_frame, orient=tk.VERTICAL, command=self.person_tree.yview)
        self.person_tree.configure(yscrollcommand=scrollbar_y.set)
        
        self.person_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 绑定选择事件
        self.person_tree.bind('<<TreeviewSelect>>', self.on_person_select)
        
        # 右侧：详细信息
        right_frame = ttk.LabelFrame(content_frame, text="人物详细信息")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        # 详细信息显示
        self.detail_text = scrolledtext.ScrolledText(right_frame, height=20, wrap=tk.WORD, font=("Arial", 10))
        self.detail_text.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 操作按钮
        button_frame = ttk.Frame(right_frame)
        button_frame.pack(fill=tk.X, pady=(5, 0))
        
        # 使用更大的按钮
        btn_style = ttk.Style()
        btn_style.configure("Action.TButton", padding=(10, 5))
        
        ttk.Button(button_frame, text="删除选中人物", style="Action.TButton",
                  command=self.delete_selected_person).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="保留选中人物", style="Action.TButton",
                  command=self.keep_selected_person).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="查看关系", style="Action.TButton",
                  command=self.show_relationships).pack(side=tk.LEFT)
        
    def start_detection(self):
        """开始检测重复"""
        try:
            self.duplicate_groups = self.detector.detect_duplicates()
            self.current_group_index = 0
            
            if self.duplicate_groups:
                self.update_stats()
                self.show_current_group()
                messagebox.showinfo("检测完成", f"检测到 {len(self.duplicate_groups)} 个重复组")
            else:
                messagebox.showinfo("检测完成", "未发现重复人物")
                
        except Exception as e:
            messagebox.showerror("检测失败", f"检测过程中发生错误: {e}")
    
    def refresh_detection(self):
        """刷新检测结果"""
        self.start_detection()
    
    def update_stats(self):
        """更新统计信息"""
        total_duplicates = sum(len(group) for group in self.duplicate_groups)
        self.stats_label.config(text=f"发现 {len(self.duplicate_groups)} 个重复组，共 {total_duplicates} 个重复人物")
    
    def show_current_group(self):
        """显示当前重复组"""
        if not self.duplicate_groups or self.current_group_index >= len(self.duplicate_groups):
            return
        
        group = self.duplicate_groups[self.current_group_index]
        self.group_label.config(text=f"第 {self.current_group_index + 1} 组 (共 {len(group)} 人)")
        
        # 清空并填充人物列表
        for item in self.person_tree.get_children():
            self.person_tree.delete(item)
        
        for person in group:
            # 获取关系数量
            relationships = self.detector.get_person_relationships(person['id'])
            rel_count = len(relationships)
            
            self.person_tree.insert('', tk.END, values=(
                person['id'],
                person['name'],
                person['gender'] or '',
                person['tree_level'] or 0,
                person['birth_year'] or '',
                person['location'] or '',
                rel_count
            ))
    
    def prev_group(self):
        """显示上一个重复组"""
        if self.current_group_index > 0:
            self.current_group_index -= 1
            self.show_current_group()
    
    def next_group(self):
        """显示下一个重复组"""
        if self.current_group_index < len(self.duplicate_groups) - 1:
            self.current_group_index += 1
            self.show_current_group()
    
    def on_person_select(self, event):
        """人物选择事件"""
        selection = self.person_tree.selection()
        if not selection:
            return
        
        item = selection[0]
        person_id = int(self.person_tree.item(item)['values'][0])
        
        # 获取人物详细信息
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM persons WHERE id = ?', (person_id,))
        person = dict(cursor.fetchone())
        
        conn.close()
        
        # 显示详细信息
        self.show_person_details(person)
    
    def show_person_details(self, person: Dict):
        """显示人物详细信息"""
        # 获取人物关系信息
        relationships = self.detector.get_person_relationships(person['id'])
        
        # 获取所有关系信息
        all_relationships = self.detector.get_all_relationships()
        
        # 查找父节点
        parents = []
        children = []
        spouses = []
        
        for rel in all_relationships:
            if rel['person_id'] == person['id']:
                # 当前人物是关系中的主人物
                if rel['relationship_type'] in ['父亲', '母亲']:
                    parents.append(f"{rel['relationship_type']}: {rel['related_name']}")
                elif rel['relationship_type'] in ['儿子', '女儿']:
                    children.append(f"{rel['relationship_type']}: {rel['related_name']}")
                elif rel['relationship_type'] == '配偶':
                    spouses.append(f"配偶: {rel['related_name']}")
            elif rel['related_person_id'] == person['id']:
                # 当前人物是关系中的关联人物
                if rel['relationship_type'] in ['儿子', '女儿']:
                    # 如果当前人物是某人的儿子/女儿，那么某人就是当前人物的父母
                    parents.append(f"{'父亲' if rel['relationship_type'] == '儿子' else '母亲'}: {rel['person_name']}")
                elif rel['relationship_type'] in ['父亲', '母亲']:
                    # 如果当前人物是某人的父亲/母亲，那么某人就是当前人物的子女
                    children.append(f"{'儿子' if rel['relationship_type'] == '父亲' else '女儿'}: {rel['person_name']}")
                elif rel['relationship_type'] == '配偶':
                    spouses.append(f"配偶: {rel['person_name']}")
        
        # 构建详细信息
        details = f"""
人物ID: {person['id']}
姓名: {person['name']}
性别: {person['gender'] or '未知'}
代数: {person['tree_level']}
出生日期: {person['birth_year'] or '未知'}年{person['birth_month'] or ''}月{person['birth_day'] or ''}日
死亡日期: {person['death_year'] or '未知'}年{person['death_month'] or ''}月{person['death_day'] or ''}日
居住地: {person['location'] or '未知'}
生平介绍: {person['biography'] or '无'}
是否才俊: {'是' if person['talented'] else '否'}

=== 家庭关系 ===
"""
        
        # 添加父节点信息
        if parents:
            details += "父节点:\n"
            for parent in parents:
                details += f"  - {parent}\n"
        else:
            details += "父节点: 无记录\n"
        
        # 添加配偶信息
        if spouses:
            details += "配偶:\n"
            for spouse in spouses:
                details += f"  - {spouse}\n"
        else:
            details += "配偶: 无记录\n"
        
        # 添加子节点信息
        if children:
            details += "子节点:\n"
            for child in children:
                details += f"  - {child}\n"
        else:
            details += "子节点: 无记录\n"
        
        details += f"""
=== 系统信息 ===
创建时间: {person['created_at']}
更新时间: {person['updated_at']}
"""
        
        self.detail_text.delete(1.0, tk.END)
        self.detail_text.insert(1.0, details)
    
    def delete_selected_person(self):
        """删除选中的人物"""
        selection = self.person_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要删除的人物")
            return
        
        item = selection[0]
        person_id = int(self.person_tree.item(item)['values'][0])
        person_name = self.person_tree.item(item)['values'][1]
        
        # 确认删除
        if messagebox.askyesno("确认删除", f"确定要删除人物 '{person_name}' (ID: {person_id}) 吗？\n此操作将同时删除该人物的所有关系记录。"):
            if self.detector.delete_person(person_id):
                messagebox.showinfo("删除成功", f"人物 '{person_name}' 已删除")
                self.refresh_detection()  # 刷新检测结果
            else:
                messagebox.showerror("删除失败", "删除人物时发生错误")
    
    def keep_selected_person(self):
        """保留选中的人物（从当前重复组中移除）"""
        selection = self.person_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要保留的人物")
            return
        
        item = selection[0]
        person_id = int(self.person_tree.item(item)['values'][0])
        person_name = self.person_tree.item(item)['values'][1]
        
        # 从当前重复组中移除该人物
        current_group = self.duplicate_groups[self.current_group_index]
        self.duplicate_groups[self.current_group_index] = [
            p for p in current_group if p['id'] != person_id
        ]
        
        # 如果组中只剩下一个人，移除整个组
        if len(self.duplicate_groups[self.current_group_index]) <= 1:
            self.duplicate_groups.pop(self.current_group_index)
            if self.current_group_index >= len(self.duplicate_groups):
                self.current_group_index = max(0, len(self.duplicate_groups) - 1)
        
        messagebox.showinfo("操作完成", f"人物 '{person_name}' 已标记为保留")
        self.update_stats()
        self.show_current_group()
    
    def show_relationships(self):
        """显示选中人物的关系"""
        selection = self.person_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要查看关系的人物")
            return
        
        item = selection[0]
        person_id = int(self.person_tree.item(item)['values'][0])
        person_name = self.person_tree.item(item)['values'][1]
        
        relationships = self.detector.get_person_relationships(person_id)
        
        if not relationships:
            messagebox.showinfo("关系信息", f"人物 '{person_name}' 没有关系记录")
            return
        
        # 创建关系显示窗口
        rel_window = tk.Toplevel(self.root)
        rel_window.title(f"{person_name} 的关系")
        rel_window.geometry("700x500")
        rel_window.minsize(600, 400)  # 设置最小尺寸
        
        rel_text = scrolledtext.ScrolledText(rel_window, wrap=tk.WORD)
        rel_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        rel_info = f"{person_name} 的关系记录:\n\n"
        for rel in relationships:
            rel_info += f"关系类型: {rel['relationship_type']}\n"
            rel_info += f"关联人物: {rel['related_name']} ({rel['related_gender']})\n"
            rel_info += f"记录ID: {rel['id']}\n"
            rel_info += "-" * 30 + "\n"
        
        rel_text.insert(1.0, rel_info)
        rel_text.config(state=tk.DISABLED)
    
    def run(self):
        """运行界面"""
        self.root.mainloop()


def main():
    """主函数"""
    import sys
    import os
    
    # 获取数据库路径
    if len(sys.argv) > 1:
        db_path = sys.argv[1]
    else:
        db_path = "family_tree.db"
    
    if not os.path.exists(db_path):
        print(f"数据库文件不存在: {db_path}")
        return
    
    # 启动GUI
    app = DuplicateDetectorGUI(db_path)
    app.run()


if __name__ == "__main__":
    main()
