#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
族谱思维导图主程序
实现类似Freeplane的思维导图界面
"""

import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, messagebox, simpledialog, filedialog
import math
import json
import os
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from database import FamilyTreeDB
from data_entry_form import PersonForm
from batch_operations import BatchEditDialog
from config_manager import get_config_manager, DeploymentConfigDialog
from config_launcher import get_config_launcher
from relationship_utils import is_child_relationship

try:
    from templates import FamilyTemplateDialog, apply_template_to_canvas
    TEMPLATES_AVAILABLE = True
except ImportError:
    FamilyTemplateDialog = None
    apply_template_to_canvas = None
TEMPLATES_AVAILABLE = False


def _find_ghostscript_exec() -> Optional[str]:
    """在常见名称中查找可用的 Ghostscript 可执行文件。"""
    for name in ("gs", "gswin64c", "gswin32c", "gswin64", "gswin32"):
        path = shutil.which(name)
        if path:
            return path
    return None

# 笔顺/字体路径默认值（用于导出线条字）
DEFAULT_GRAPHICS_TXT = Path(__file__).resolve().parent / "th3100lx" / "makemeahanzi-master" / "graphics.txt"
DEFAULT_KVG_ROOT = Path(__file__).resolve().parent / "th3100lx" / "kanjivg-master"
GRID_MIN_Y = -124.0
GRID_HEIGHT = 1024.0
LETTER_SPACING_RATIO = 0.05
ASCII_SPACING_RATIO = 0.02
LINE_SPACING_RATIO = 0.2

# 笔顺数据缓存
_MAH_DB_CACHE: Dict[Path, Dict[str, dict]] = {}
_KVG_INDEX_CACHE: Dict[Path, Dict[str, List[str]]] = {}
_KVG_MEDIANS_CACHE: Dict[Tuple[Path, str], List[List[Tuple[float, float]]]] = {}


class TreeNode:
    """树节点类"""
    def __init__(self, person_id=None, name="新节点", level=0, parent=None):
        self.person_id = person_id
        self.name = name
        self.level = level
        self.parent = parent
        self.children = []
        self.x = 0
        self.y = 0
        
        # 从配置中加载节点尺寸
        try:
            from config_manager import get_config_manager
            config_manager = get_config_manager()
            node_config = config_manager.get_node_config()
            self.width = node_config.get("width", 100)
            self.height = node_config.get("height", 30)
            self.min_width = node_config.get("min_width", 80)
            self.min_height = node_config.get("min_height", 30)
            self.text_padding = node_config.get("padding", 10)
        except Exception as e:
            print(f"加载节点配置失败: {e}")
            # 使用默认值
            self.width = 100
            self.height = 30
            self.min_width = 80
            self.min_height = 30
            self.text_padding = 10  # 文字边距
        self.expanded = True
        self.canvas_id = None
        self.text_id = None
        self.toggle_btn_id = None
        self.subtree_height = 50  # 子树总高度，用于布局计算
        self.collapsed = False  # 节点是否被收起
        
        # 配偶信息（支持多位配偶）
        self.spouses = []  # 存储配偶信息：[{'id': spouse_id, 'name': spouse_name}, ...]
        
        # 村落信息（用于连线颜色）
        self.village_color = None  # 村落颜色
        
        # 从配置中获取节点颜色（添加错误处理）
        try:
            from config_manager import get_config_manager
            config_manager = get_config_manager()
            self.colors = config_manager.config["appearance"]["colors"]["node_colors"]
            self.color = self.colors[level % len(self.colors)]
        except Exception as e:
            print(f"加载节点颜色配置失败: {e}")
            # 使用默认颜色
            self.colors = ["#FFE6E6", "#E6F3FF", "#E6FFE6", "#FFF0E6", "#F0E6FF"]
            self.color = self.colors[level % len(self.colors)]
    
    def add_child(self, child, index=None):
        """添加子节点，可指定插入位置"""
        child.parent = self
        child.level = self.level + 1
        palette_size = len(child.colors) if hasattr(child, "colors") and child.colors else 5
        child.color = child.colors[child.level % palette_size] if palette_size else child.color
        if index is None or index >= len(self.children):
            self.children.append(child)
        else:
            self.children.insert(max(0, index), child)
        return child
    
    def remove_child(self, child):
        """移除子节点"""
        if child in self.children:
            self.children.remove(child)
    
    def get_siblings(self):
        """获取兄弟节点"""
        if self.parent:
            return [child for child in self.parent.children if child != self]
        return []
    
    def get_next_sibling(self):
        """获取下一个兄弟节点"""
        if self.parent:
            siblings = self.parent.children
            try:
                index = siblings.index(self)
                if index < len(siblings) - 1:
                    return siblings[index + 1]
            except ValueError:
                pass
        return None
    
    def get_prev_sibling(self):
        """获取上一个兄弟节点"""
        if self.parent:
            siblings = self.parent.children
            try:
                index = siblings.index(self)
                if index > 0:
                    return siblings[index - 1]
            except ValueError:
                pass
        return None
    
    def add_spouse(self, spouse_id, spouse_name):
        """添加配偶信息"""
        # 检查是否已存在
        for spouse in self.spouses:
            if spouse['id'] == spouse_id:
                return  # 已存在，不重复添加
        
        self.spouses.append({'id': spouse_id, 'name': spouse_name})
        # 调整节点大小以容纳多位配偶信息（改为使用配置项 spouse_extra_height）
        cfg = get_config_manager().get_node_config()
        spouse_extra = cfg.get('spouse_extra_height', 20)
        self.height = 30 + len(self.spouses) * spouse_extra
        # 使用与单人节点一致的宽度计算逻辑
        self.width = max(self.min_width, len(max([self.name] + [s['name'] for s in self.spouses], key=len)) * 8)
    
    def remove_spouse(self, spouse_id):
        """移除配偶"""
        self.spouses = [s for s in self.spouses if s['id'] != spouse_id]
        # 重新调整节点大小
        if self.spouses:
            cfg = get_config_manager().get_node_config()
            spouse_extra = cfg.get('spouse_extra_height', 20)
            self.height = 30 + len(self.spouses) * spouse_extra
            # 使用与单人节点一致的宽度计算逻辑
            self.width = max(self.min_width, len(max([self.name] + [s['name'] for s in self.spouses], key=len)) * 8)
        else:
            self.height = 30
            self.width = 100
    
    def get_display_text(self):
        """获取节点显示文本"""
        if self.spouses:
            text_lines = [self.name]
            for spouse in self.spouses:
                text_lines.append(spouse['name'])
            return '\n'.join(text_lines)
        else:
            return self.name
    
    def has_spouse(self):
        """检查是否有配偶"""
        return len(self.spouses) > 0
    
    def calculate_optimal_size(self, font_family="Microsoft YaHei", font_size=10):
        """根据字体计算最优节点尺寸"""
        display_text = self.get_display_text()
        
        # 估算文字宽度（考虑中英文混合）
        chinese_chars = sum(1 for c in display_text if ord(c) > 127)
        english_chars = len(display_text) - chinese_chars
        
        # 中文字符通常比英文字符宽
        estimated_width = (chinese_chars * font_size * 1.0 + english_chars * font_size * 0.6) + self.text_padding * 2
        
        # 计算高度（考虑可能的多行显示）
        lines = display_text.count('\n') + 1
        estimated_height = (lines * font_size * 1.2) + self.text_padding * 2
        
        # 应用最小尺寸限制
        self.width = max(self.min_width, int(estimated_width))
        self.height = max(self.min_height, int(estimated_height))
        
        return self.width, self.height
    
    def get_spouse_count(self):
        """获取配偶数量"""
        return len(self.spouses)
    
    def set_village_color(self, color=None):
        """设置村落颜色"""
        self.village_color = color


@dataclass
class NodeView:
    rect_id: Optional[int] = None
    text_id: Optional[int] = None
    toggle_id: Optional[int] = None
    toggle_text_id: Optional[int] = None


@dataclass
class EdgeView:
    line_id: Optional[int] = None


class FamilyTreeCanvas(tk.Canvas):
    """族谱思维导图画布"""
    
    def __init__(self, parent, db):
        # 获取外观设置（添加错误处理）
        self.config_manager = None
        try:
            self.config_manager = get_config_manager()
            canvas_bg = self.config_manager.config["appearance"]["canvas"]["background"]
            # 从配置中加载节点间距
            node_config = self.config_manager.get_node_config()
            self.node_spacing_x = node_config.get("spacing_x", 200)
            self.node_spacing_y = node_config.get("spacing_y", 60)
        except Exception as e:
            print(f"加载画布配置失败: {e}")
            canvas_bg = "#F8F9FA"  # 使用默认背景色
            self.node_spacing_x = 200  # 默认水平间距
            self.node_spacing_y = 60   # 默认垂直间距
        
        super().__init__(parent, bg=canvas_bg, highlightthickness=0)
        self.db = db
        self.root_node = TreeNode(name="族谱根节点", level=0)
        self.selected_node = self.root_node
        self.nodes = [self.root_node]
        self.scale = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.dragging = False
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.node_views: Dict[TreeNode, NodeView] = {}
        self.edge_views: Dict[Tuple[TreeNode, TreeNode], EdgeView] = {}
        self._visible_nodes: List[TreeNode] = []
        self.relationships_dirty = True
        self._config_cache = self._build_config_cache()
        
        # 信息显示回调函数
        self.info_callback = None
        
        # 数据变化回调函数
        self.data_change_callback = None
        
        # 代数显示相关变量
        self.generation_display_height = 50  # 代数显示区域高度
        self.generation_text_id = None       # 代数文本的canvas ID
        
        # 绑定事件（注意：只使用ButtonPress-1来统一处理点击和拖拽开始）
        self.bind("<ButtonPress-1>", self.on_mouse_press)
        self.bind("<ButtonRelease-1>", self.on_mouse_release)
        self.bind("<Double-Button-1>", self.on_double_click)
        self.bind("<B1-Motion>", self.on_drag_motion)
        self.bind("<Motion>", self.on_mouse_move)
        self.bind("<Button-3>", self.on_right_click)
        
        # 绑定鼠标滚轮事件
        self.bind("<MouseWheel>", self.on_mouse_wheel)
        self.bind("<Button-4>", self.on_mouse_wheel)  # Linux
        self.bind("<Button-5>", self.on_mouse_wheel)  # Linux
        
        # 拖拽状态
        self.drag_data = {"x": 0, "y": 0, "dragging": False}
        
        # 键盘事件需要在顶层窗口绑定
        self.focus_set()
        self.bind("<Key>", self.on_key_press)
        
        # 初始化显示
        self.load_existing_relationships(force=True)
        self.update_layout()
        self.draw_tree()
    
    def load_existing_relationships(self, force=False):
        """加载现有的配偶关系（按需刷新）"""
        if not force and not self.relationships_dirty:
            return
        
        for node in self.nodes:
            if node.person_id:
                # 清空现有配偶信息
                node.spouses = []
                
                # 查找所有配偶关系
                relationships = self.db.get_relationships(node.person_id)
                for rel in relationships:
                    if rel['relationship_type'] == '配偶':
                        # 添加配偶信息到节点
                        node.add_spouse(rel['related_person_id'], rel['related_name'])
        self.relationships_dirty = False

    def _build_config_cache(self):
        """构建一次性配置缓存，减少频繁查询"""
        cache = {
            "font": {"family": "Microsoft YaHei", "size": 12},
            "colors": {
                "text_color": "#2C3E50",
                "selected_color": "#FF8C00",
                "node_colors": ["#FFE6E6", "#E6F3FF", "#E6FFE6", "#FFF0E6", "#F0E6FF"]
            },
            "line": {"length_multiplier": 1.0, "width": 2},
        }
        try:
            manager = self.config_manager or get_config_manager()
            if manager:
                cache["font"] = manager.get_font_config()
                appearance = manager.config.get("appearance", {})
                colors = appearance.get("colors", {})
                cache["colors"].update(colors)
                cache["line"] = manager.get_line_config()
        except Exception as exc:
            print(f"构建配置缓存失败: {exc}")
        return cache

    def refresh_config_cache(self):
        """外部调用时刷新缓存"""
        self._config_cache = self._build_config_cache()

    def reset_render_cache(self):
        """重置渲染相关状态"""
        self.delete("all")
        self.node_views.clear()
        self.edge_views.clear()
        self._visible_nodes = []
        self.generation_text_id = None
        self.relationships_dirty = True
    
    def on_key_press(self, event):
        """处理键盘事件"""
        if event.keysym == "q" and event.state & 0x4:  # Ctrl+Q
            self.add_child_node()
        elif event.keysym == "w" and event.state & 0x4:  # Ctrl+W
            self.add_spouse_for_person()
        elif event.keysym == "Insert":
            self.add_sibling_node()
        elif event.keysym == "Return":
            self.edit_node()
        elif event.keysym == "Up":
            self.move_to_sibling(-1)
        elif event.keysym == "Down":
            self.move_to_sibling(1)
        elif event.keysym == "Left":
            self.move_to_parent()
        elif event.keysym == "Right":
            self.move_to_child()
        elif event.keysym == "Delete":
            self.delete_node()
        elif event.keysym == "f" and event.state & 0x4:  # Ctrl+F
            # 聚焦到搜索框
            if hasattr(self, 'parent') and hasattr(self.parent, 'search_entry'):
                self.parent.search_entry.focus_set()
            else:
                self.show_search_dialog()
        elif event.keysym == "s" and event.state & 0x4:  # Ctrl+S
            self.quick_save()
        elif event.keysym == "z" and event.state & 0x4:  # Ctrl+Z
            self.undo_last_action()
        elif event.keysym == "Home":
            self.go_to_root()
        elif event.keysym == "End":
            self.canvas.expand_all_nodes()
        elif event.keysym == "t" and event.state & 0x4:  # Ctrl+T
            self.use_template()
        elif event.keysym == "b" and event.state & 0x4:  # Ctrl+B
            self.show_batch_operations()
        elif event.keysym in ["Up", "Down", "Left", "Right"] and event.state & 0x4:  # Ctrl+方向键滚动画布
            self.scroll_canvas(event.keysym)
    
    def add_child_node(self):
        """添加子节点"""
        if self.selected_node:
            # 计算同级节点数量，用于编号
            child_count = len(self.selected_node.children) + 1
            level = self.selected_node.level + 1
            
            # 生成默认名称：第X代-Y
            if level == 0:
                default_name = "族谱根节点"
            else:
                generation_names = ["", "第一代", "第二代", "第三代", "第四代", "第五代", "第六代", "第七代", "第八代", "第九代", "第十代"]
                if level < len(generation_names):
                    default_name = f"{generation_names[level]}-{child_count}"
                else:
                    default_name = f"第{level}代-{child_count}"
            
            new_node = TreeNode(name=default_name, level=level)
            
            # 自动继承父节点的村落信息
            inherited_location = None
            
            # 优先从数据库获取父节点的居住地（确保是最新的数据）
            if self.selected_node.person_id:
                try:
                    # 获取父节点的居住地信息
                    parent_person = self.db.get_person(self.selected_node.person_id)
                    if parent_person and parent_person.get('location'):
                        inherited_location = parent_person['location']
                        # 同步更新节点的inherited_location属性，确保下次继承时能直接使用
                        self.selected_node.inherited_location = inherited_location
                        print(f"子节点继承父节点数据库中的村落: {inherited_location}")
                except Exception as e:
                    print(f"继承父节点村落信息失败: {e}")
            
            # 如果数据库中没有，再检查节点属性中的继承信息
            if not inherited_location and hasattr(self.selected_node, 'inherited_location') and self.selected_node.inherited_location:
                inherited_location = self.selected_node.inherited_location
                print(f"子节点继承父节点的村落信息（从属性）: {inherited_location}")
            
            # 设置继承的村落信息
            if inherited_location:
                new_node.inherited_location = inherited_location
            
            insert_index = 0 if self.selected_node.children else None
            self.selected_node.add_child(new_node, index=insert_index)
            self.nodes.append(new_node)
            self.selected_node = new_node
            
            # 立即保存新节点到数据库
            try:
                # 处理继承的村落信息
                location = None
                village_id = None
                if hasattr(new_node, 'inherited_location') and new_node.inherited_location:
                    location = new_node.inherited_location
                    village_id = self.get_or_create_village(location)
                
                # 创建数据库记录
                person_id = self.db.add_person(
                    name=new_node.name,
                    gender=None,  # 未指定性别
                    birth_date=None,
                    death_date=None,
                    location=location,
                    village_id=village_id,
                    biography=None,
                    portrait_url=None,
                    tree_level=new_node.level
                )
                new_node.person_id = person_id
                
                # 建立与父节点的关系
                if self.selected_node.parent and self.selected_node.parent.person_id:
                    self.db.add_relationship(person_id, self.selected_node.parent.person_id, '父亲')
                    self.db.add_relationship(self.selected_node.parent.person_id, person_id, '儿子')
                
                # 数据库操作已自动提交，无需手动commit
                
                print(f"已保存新节点到数据库: {new_node.name} (ID: {person_id})")
                
            except Exception as e:
                print(f"保存新节点到数据库失败: {e}")
                import traceback
                traceback.print_exc()
                # 即使保存失败，也继续显示节点，在自动保存时重试
            
            # 重新计算整个树的布局，确保不会有节点重叠
            self.update_layout()
            self.draw_tree()
            # 通知数据已更改
            self.notify_data_changed()
            # 不自动进入编辑模式，让用户可以继续快速添加节点
    
    def add_sibling_node(self):
        """添加同级节点"""
        if self.selected_node and self.selected_node.parent:
            # 计算同级节点数量，用于编号
            sibling_count = len(self.selected_node.parent.children) + 1
            level = self.selected_node.level
            
            # 生成默认名称：第X代-Y
            if level == 0:
                default_name = "族谱根节点"
            else:
                generation_names = ["", "第一代", "第二代", "第三代", "第四代", "第五代", "第六代", "第七代", "第八代", "第九代", "第十代"]
                if level < len(generation_names):
                    default_name = f"{generation_names[level]}-{sibling_count}"
                else:
                    default_name = f"第{level}代-{sibling_count}"
            
            new_node = TreeNode(name=default_name, level=level)
            
            # 自动继承父节点的村落信息（兄弟节点应该从父节点继承）
            inherited_location = None
            
            # 优先从数据库获取父节点的居住地（确保是最新的数据）
            if self.selected_node.parent and self.selected_node.parent.person_id:
                try:
                    # 获取父节点的居住地信息
                    parent_person = self.db.get_person(self.selected_node.parent.person_id)
                    if parent_person and parent_person.get('location'):
                        inherited_location = parent_person['location']
                        # 同步更新父节点的inherited_location属性，确保下次继承时能直接使用
                        self.selected_node.parent.inherited_location = inherited_location
                        print(f"兄弟节点继承父节点数据库中的村落: {inherited_location}")
                except Exception as e:
                    print(f"继承父节点村落信息失败: {e}")
            
            # 如果父节点数据库中没有，再检查父节点属性中的继承信息
            if not inherited_location and self.selected_node.parent and hasattr(self.selected_node.parent, 'inherited_location') and self.selected_node.parent.inherited_location:
                inherited_location = self.selected_node.parent.inherited_location
                print(f"兄弟节点继承父节点的村落信息（从属性）: {inherited_location}")
            
            # 如果父节点也没有，再尝试从当前节点继承（作为后备方案）
            if not inherited_location:
                if hasattr(self.selected_node, 'inherited_location') and self.selected_node.inherited_location:
                    inherited_location = self.selected_node.inherited_location
                    print(f"兄弟节点继承当前节点的村落信息（后备）: {inherited_location}")
                elif self.selected_node.person_id:
                    try:
                        # 获取当前选中节点的居住地信息
                        current_person = self.db.get_person(self.selected_node.person_id)
                        if current_person and current_person.get('location'):
                            inherited_location = current_person['location']
                            print(f"兄弟节点继承当前节点数据库中的村落（后备）: {inherited_location}")
                    except Exception as e:
                        print(f"继承当前节点村落信息失败: {e}")
            
            # 设置继承的村落信息
            if inherited_location:
                new_node.inherited_location = inherited_location
            
            parent_node = self.selected_node.parent
            insert_index = None
            if parent_node and parent_node.children:
                try:
                    current_index = parent_node.children.index(self.selected_node)
                    insert_index = current_index + 1
                except ValueError:
                    insert_index = None
            parent_node.add_child(new_node, index=insert_index)
            self.nodes.append(new_node)
            self.selected_node = new_node
            
            # 立即保存新节点到数据库
            try:
                # 处理继承的村落信息
                location = None
                village_id = None
                if hasattr(new_node, 'inherited_location') and new_node.inherited_location:
                    location = new_node.inherited_location
                    village_id = self.get_or_create_village(location)
                
                # 创建数据库记录
                person_id = self.db.add_person(
                    name=new_node.name,
                    gender=None,  # 未指定性别
                    birth_date=None,
                    death_date=None,
                    location=location,
                    village_id=village_id,
                    biography=None,
                    portrait_url=None,
                    tree_level=new_node.level
                )
                new_node.person_id = person_id
                
                # 建立与父节点的关系
                if self.selected_node.parent and self.selected_node.parent.person_id:
                    self.db.add_relationship(person_id, self.selected_node.parent.person_id, '父亲')
                    self.db.add_relationship(self.selected_node.parent.person_id, person_id, '儿子')
                
                # 数据库操作已自动提交，无需手动commit
                
                print(f"已保存新同级节点到数据库: {new_node.name} (ID: {person_id})")
                
            except Exception as e:
                print(f"保存新同级节点到数据库失败: {e}")
                import traceback
                traceback.print_exc()
                # 即使保存失败，也继续显示节点，在自动保存时重试
            
            # 重新计算整个树的布局，确保所有同级节点都有正确的间距
            self.update_layout()
            self.draw_tree()
            # 通知数据已更改
            self.notify_data_changed()
            # 不自动进入编辑模式，让用户可以继续快速添加节点
    
    def delete_node(self):
        """删除节点"""
        if self.selected_node == self.root_node:
            messagebox.showwarning("警告", "不能删除根节点")
            return
        
        if messagebox.askyesno("确认", f"确定要删除节点 '{self.selected_node.name}' 及其所有子节点吗？"):
            # 递归删除所有子节点
            self.delete_node_recursive(self.selected_node)
            
            # 从父节点中移除
            if self.selected_node.parent:
                self.selected_node.parent.remove_child(self.selected_node)
            
            # 从节点列表中移除
            if self.selected_node in self.nodes:
                self.nodes.remove(self.selected_node)
            
            # 选择父节点
            self.selected_node = self.selected_node.parent or self.root_node
            
            self.update_layout()
            self.draw_tree()
            # 通知数据已更改
            self.notify_data_changed()
    
    def delete_node_recursive(self, node):
        """递归删除节点及其子节点"""
        for child in node.children[:]:
            self.delete_node_recursive(child)
            if child in self.nodes:
                self.nodes.remove(child)
        
        # 如果节点有数据库记录，删除数据库记录
        if node.person_id:
            self.db.delete_person(node.person_id)
    
    def edit_node(self):
        """编辑节点"""
        if self.selected_node:
            # 如果节点有配偶，显示选择编辑对象对话框
            if self.selected_node.has_spouse():
                while True:  # 循环直到用户选择编辑或取消
                    edit_person_id = self.show_couple_edit_dialog()
                    if edit_person_id is None:  # 用户取消
                        return
                    elif edit_person_id == "refresh_dialog":  # 删除配偶后需要刷新对话框
                        continue  # 重新显示对话框
                    else:
                        break  # 用户选择了编辑对象
            else:
                edit_person_id = self.selected_node.person_id
            
            # 打开编辑表单
            form = PersonForm(self, self.db, edit_person_id, self.selected_node)
            result = form.show()
            if result:
                # 如果编辑的是主人物，更新节点名称和居住地信息
                if edit_person_id == self.selected_node.person_id:
                    self.selected_node.name = result.get('name', self.selected_node.name)
                    # 同步更新节点的inherited_location属性，确保子节点能正确继承
                    # 优先使用result中的location，如果没有则从数据库获取（确保是最新的数据）
                    location = result.get('location')
                    if not location and self.selected_node.person_id:
                        # 如果result中没有location，从数据库重新获取（可能已被更新）
                        try:
                            person_data = self.db.get_person(self.selected_node.person_id)
                            if person_data and person_data.get('location'):
                                location = person_data['location']
                                print(f"从数据库重新获取节点继承的村落信息: {location}")
                        except Exception as e:
                            print(f"重新获取节点村落信息失败: {e}")
                    
                    # 更新节点的inherited_location属性
                    if location:
                        self.selected_node.inherited_location = location
                        print(f"更新节点继承的村落信息: {location}")
                    elif hasattr(self.selected_node, 'inherited_location'):
                        # 如果location为空，清空inherited_location属性
                        self.selected_node.inherited_location = None
                
                # 无论编辑的是主人物还是配偶，都要重新加载所有配偶信息
                if self.selected_node.person_id:
                    self.selected_node.spouses = []  # 清空现有配偶信息
                    relationships = self.db.get_relationships(self.selected_node.person_id)
                    for rel in relationships:
                        if rel['relationship_type'] == '配偶':
                            self.selected_node.add_spouse(rel['related_person_id'], rel['related_name'])
                
                if not self.selected_node.person_id:
                    # 新节点，保存到数据库
                    birth_date = None
                    if result.get('birth_year'):
                        birth_date = (result.get('birth_year'), 
                                    result.get('birth_month'), 
                                    result.get('birth_day'))
                    
                    death_date = None
                    if result.get('death_year'):
                        death_date = (result.get('death_year'), 
                                    result.get('death_month'), 
                                    result.get('death_day'))
                    
                    # 处理村落信息
                    village_id = None
                    location = result.get('location')
                    
                    # 如果没有填写居住地，但有继承的村落信息，使用继承的村落
                    if not location and hasattr(self.selected_node, 'inherited_location') and self.selected_node.inherited_location:
                        location = self.selected_node.inherited_location
                        print(f"使用继承的村落信息: {location}")
                    
                    if location:
                        village_id = self.get_or_create_village(location)
                    
                    person_id = self.db.add_person(
                        name=result['name'],
                        gender=result.get('gender'),
                        birth_date=birth_date,
                        death_date=death_date,
                        location=location,
                        village_id=village_id,
                        biography=result.get('biography'),
                        portrait_url=result.get('portrait_url'),
                        tree_level=self.selected_node.level
                    )
                    self.selected_node.person_id = person_id
                    
                    # 新节点保存后，也要加载配偶信息（如果有的话）
                    relationships = self.db.get_relationships(person_id)
                    for rel in relationships:
                        if rel['relationship_type'] == '配偶':
                            self.selected_node.add_spouse(rel['related_person_id'], rel['related_name'])
                    
                    # 处理家族关系
                    if self.selected_node.parent and self.selected_node.parent.person_id:
                        parent_gender = self.db.get_person(self.selected_node.parent.person_id).get('gender')
                        if parent_gender == '男':
                            self.db.add_relationship(self.selected_node.person_id, 
                                                   self.selected_node.parent.person_id, '父亲')
                            self.db.add_relationship(self.selected_node.parent.person_id, 
                                                   self.selected_node.person_id, 
                                                   '儿子' if result.get('gender') == '男' else '女儿')
                        elif parent_gender == '女':
                            self.db.add_relationship(self.selected_node.person_id, 
                                                   self.selected_node.parent.person_id, '母亲')
                            self.db.add_relationship(self.selected_node.parent.person_id, 
                                                   self.selected_node.person_id, 
                                                   '儿子' if result.get('gender') == '男' else '女儿')
                    
                    # 移除配偶处理逻辑，统一使用编辑后添加配偶的流程
                
                # 重新加载关系信息，确保显示正确
                self.load_existing_relationships(force=True)
                self.update_layout()
                self.draw_tree()
    
    def show_couple_edit_dialog(self):
        """显示多配偶编辑选择对话框"""
        spouses = self.selected_node.spouses
        total_people = 1 + len(spouses)  # 主人物 + 配偶们
        
        # 动态调整对话框大小（最小高度，支持拉伸）
        min_height = 200 + total_people * 50
        dialog = tk.Toplevel(self)
        dialog.title("选择编辑对象")
        dialog.geometry(f"600x{min_height}")
        dialog.resizable(True, True)  # 允许拉伸
        dialog.minsize(500, min_height)  # 设置最小尺寸
        dialog.transient(self)
        
        # 居中显示
        dialog.update_idletasks()
        dialog.grab_set()  # 在update_idletasks之后设置grab
        x = (dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (dialog.winfo_screenheight() // 2) - (min_height // 2)
        dialog.geometry(f"600x{min_height}+{x}+{y}")
        
        result = [None]  # 使用列表来存储结果，避免闭包问题
        
        # 主框架
        main_frame = tk.Frame(dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 说明文本
        spouse_names = ', '.join([s['name'] for s in spouses])
        info_text = f"此节点包含：{self.selected_node.name}"
        if spouses:
            info_text += f" 和配偶 {spouse_names}"
        info_text += "\n请选择要编辑的人物："
        
        info_label = tk.Label(main_frame, text=info_text,
                             font=("Arial", 11), justify=tk.CENTER)
        info_label.pack(pady=(0, 20))
        
        # 创建滚动区域
        canvas = tk.Canvas(main_frame, highlightthickness=0)
        scrollbar = tk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # 按钮框架
        button_frame = tk.Frame(scrollable_frame)
        button_frame.pack(fill=tk.X, padx=10)
        
        # 主人物按钮
        def edit_main_person():
            result[0] = self.selected_node.person_id
            dialog.destroy()
        
        main_person_frame = tk.Frame(button_frame)
        main_person_frame.pack(fill=tk.X, pady=5)
        
        tk.Button(main_person_frame, text=f"编辑 {self.selected_node.name} (主)", 
                 command=edit_main_person, width=25, font=("Arial", 10)).pack(side=tk.LEFT)
        
        # 配偶按钮（带删除功能）
        spouse_frames = []
        for i, spouse in enumerate(spouses):
            spouse_frame = tk.Frame(button_frame)
            spouse_frame.pack(fill=tk.X, pady=2)
            spouse_frames.append(spouse_frame)
            
            def edit_spouse(spouse_id=spouse['id']):
                result[0] = spouse_id
                dialog.destroy()
            
            def delete_spouse(spouse_id=spouse['id'], spouse_name=spouse['name']):
                if messagebox.askyesno("确认删除", f"确定要删除配偶 {spouse_name} 吗？\n\n此操作将：\n1. 从数据库中删除该人员记录\n2. 删除与主人物间的配偶关系\n3. 无法撤销"):
                    try:
                        # 删除数据库中的配偶记录
                        self.db.delete_person(spouse_id)
                        
                        # 从节点中移除配偶信息
                        self.selected_node.spouses = [s for s in self.selected_node.spouses if s['id'] != spouse_id]
                        
                        # 重新加载关系信息
                        self.load_existing_relationships(force=True)
                        self.update_layout()
                        self.draw_tree()
                        
                        # 标记数据已更改
                        self.notify_data_changed()
                        
                        # 关闭当前对话框并重新打开选择编辑对象对话框
                        dialog.destroy()
                        # 重新调用编辑节点方法，会重新显示选择编辑对象对话框
                        result[0] = "refresh_dialog"
                        
                    except Exception as e:
                        messagebox.showerror("错误", f"删除配偶失败：{str(e)}")
            
            # 编辑按钮
            tk.Button(spouse_frame, text=f"编辑 {spouse['name']} (配偶{i+1})", 
                     command=edit_spouse, width=20, font=("Arial", 10)).pack(side=tk.LEFT, padx=(0, 10))
            
            # 删除按钮
            tk.Button(spouse_frame, text="删除", 
                     command=delete_spouse, width=8, font=("Arial", 9),
                     bg="#ff6b6b", fg="white").pack(side=tk.LEFT)
        
        # 取消按钮
        def cancel_edit():
            result[0] = None
            dialog.destroy()
        
        cancel_frame = tk.Frame(button_frame)
        cancel_frame.pack(fill=tk.X, pady=(20, 10))
        
        tk.Button(cancel_frame, text="取消", 
                 command=cancel_edit, width=15, font=("Arial", 10)).pack()
        
        # 布局滚动区域
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 绑定鼠标滚轮事件
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def _bind_to_mousewheel(event):
            canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        def _unbind_from_mousewheel(event):
            canvas.unbind_all("<MouseWheel>")
        
        canvas.bind('<Enter>', _bind_to_mousewheel)
        canvas.bind('<Leave>', _unbind_from_mousewheel)
        
        # 绑定键盘事件
        dialog.bind("<Escape>", lambda e: cancel_edit())
        dialog.bind("<Return>", lambda e: edit_main_person())  # 回车默认编辑主人物
        
        # 焦点设置到第一个按钮
        dialog.focus_set()
        
        # 等待用户选择
        dialog.wait_window()
        
        return result[0]
    
    def add_spouse_for_person(self, person_node=None):
        """为指定人物添加配偶"""
        person_node = person_node or self.selected_node
        if not person_node:
            messagebox.showwarning("提示", "请先选择一个要添加配偶的节点")
            return
        if not person_node.person_id:
            messagebox.showwarning("提示", "请先为该节点保存人物信息，再添加配偶")
            return
        
        person_info = self.db.get_person(person_node.person_id)
        if not person_info:
            messagebox.showerror("错误", "未能获取当前人物信息，无法添加配偶")
            return
        
        # 使用人物表单录入配偶信息
        spouse_form = PersonForm(self, self.db, current_node=person_node)
        spouse_form.dialog.title(f"为 {person_info.get('name', '当前人物')} 添加配偶")
        # 预填默认性别与居住地，减少输入
        spouse_form.gender_entry.delete(0, tk.END)
        spouse_form.gender_entry.insert(0, '女')
        if person_info.get('location'):
            spouse_form.location_entry.delete(0, tk.END)
            spouse_form.location_entry.insert(0, person_info['location'])
        
        spouse_data = spouse_form.show()
        
        if spouse_data:
            spouse_birth_date = None
            if spouse_data.get('birth_year'):
                spouse_birth_date = (
                    spouse_data.get('birth_year'),
                    spouse_data.get('birth_month'),
                    spouse_data.get('birth_day')
                )
            
            spouse_death_date = None
            if spouse_data.get('death_year'):
                spouse_death_date = (
                    spouse_data.get('death_year'),
                    spouse_data.get('death_month'),
                    spouse_data.get('death_day')
                )
            
            spouse_location = spouse_data.get('location')
            spouse_village_id = spouse_data.get('village_id')
            if spouse_location and not spouse_village_id:
                spouse_village_id = self.get_or_create_village(spouse_location)
            
            spouse_id = self.db.add_person(
                name=spouse_data['name'],
                gender=spouse_data.get('gender'),
                birth_date=spouse_birth_date,
                death_date=spouse_death_date,
                location=spouse_location,
                village_id=spouse_village_id,
                biography=spouse_data.get('biography'),
                portrait_url=spouse_data.get('portrait_url'),
                portrait_gallery=spouse_data.get('portrait_gallery'),
                talented=spouse_data.get('talented', 0),
                tree_level=person_node.level  # 配偶同级
            )
            
            # 建立配偶关系
            self.db.add_relationship(person_node.person_id, spouse_id, '配偶')
            self.db.add_relationship(spouse_id, person_node.person_id, '配偶')
            
            # 重新加载关系信息以显示配偶（不创建独立节点）
            self.load_existing_relationships(force=True)
            self.update_layout()
            self.draw_tree()
            self.notify_data_changed()
    
    def show_search_dialog(self):
        """显示搜索对话框"""
        search_text = tk.simpledialog.askstring("搜索节点", "请输入要搜索的姓名或关键词：")
        if search_text:
            self.search_nodes(search_text)
    
    def search_nodes(self, search_text):
        """搜索节点"""
        search_text = search_text.lower()
        found_nodes = []
        
        for node in self.nodes:
            if search_text in node.name.lower():
                found_nodes.append(node)
        
        if found_nodes:
            # 如果找到多个节点，显示选择对话框
            if len(found_nodes) > 1:
                selected_node = self.show_search_results_dialog(found_nodes, search_text)
                if selected_node:
                    self.selected_node = selected_node
                    self.ensure_node_visible(selected_node)
                    self.show_node_info(self.selected_node)
                    self.update_generation_display()
                    # 将搜索结果居中显示
                    self.center_node_on_screen(self.selected_node)
            else:
                # 只有一个结果，直接跳转并居中显示
                self.selected_node = found_nodes[0]
                self.ensure_node_visible(found_nodes[0])
                self.show_node_info(self.selected_node)
                self.update_generation_display()
                # 将搜索结果居中显示
                self.center_node_on_screen(self.selected_node)
        else:
            messagebox.showinfo("搜索结果", "未找到匹配的节点")
    
    def show_search_results_dialog(self, found_nodes, search_text):
        """显示搜索结果选择对话框"""
        dialog = tk.Toplevel(self)
        dialog.title(f"搜索结果 - '{search_text}'")
        dialog.geometry("500x400")
        dialog.resizable(True, True)
        dialog.transient(self)
        dialog.grab_set()
        
        # 居中显示
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (dialog.winfo_screenheight() // 2) - (400 // 2)
        dialog.geometry(f"500x400+{x}+{y}")
        
        result = [None]
        
        # 主框架
        main_frame = tk.Frame(dialog, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_text = f"找到 {len(found_nodes)} 个匹配 '{search_text}' 的节点"
        title_label = tk.Label(main_frame, text=title_text, 
                              font=("Microsoft YaHei", 12, "bold"))
        title_label.pack(pady=(0, 15))
        
        # 说明
        desc_label = tk.Label(main_frame, text="请选择要跳转的节点：", 
                             font=("Microsoft YaHei", 10))
        desc_label.pack(anchor="w", pady=(0, 10))
        
        # 结果列表框架
        list_frame = tk.Frame(main_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
        
        # 创建列表框和滚动条
        listbox = tk.Listbox(list_frame, font=("Microsoft YaHei", 10))
        scrollbar = tk.Scrollbar(list_frame, orient=tk.VERTICAL, command=listbox.yview)
        listbox.configure(yscrollcommand=scrollbar.set)
        
        # 填充搜索结果
        for i, node in enumerate(found_nodes):
            # 构建节点信息
            info = f"{node.name}"
            if node.level > 0:
                generation_name = self.get_generation_name(node.level)
                info += f" ({generation_name})"
            
            # 添加父节点信息
            if node.parent:
                info += f" - 父: {node.parent.name}"
            
            # 添加子节点数量
            if node.children:
                info += f" - 子: {len(node.children)}个"
            
            listbox.insert(tk.END, info)
        
        listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 默认选择第一个
        listbox.selection_set(0)
        
        # 按钮框架
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        def on_select():
            selection = listbox.curselection()
            if selection:
                result[0] = found_nodes[selection[0]]
                dialog.destroy()
        
        def on_cancel():
            result[0] = None
            dialog.destroy()
        
        tk.Button(button_frame, text="跳转到选中节点", command=on_select, 
                 font=("Microsoft YaHei", 11), bg="#4CAF50", fg="white").pack(side=tk.RIGHT, padx=(10, 0))
        tk.Button(button_frame, text="取消", command=on_cancel, 
                 font=("Microsoft YaHei", 11)).pack(side=tk.RIGHT)
        
        # 双击跳转
        listbox.bind("<Double-Button-1>", lambda e: on_select())
        
        # 键盘快捷键
        dialog.bind("<Return>", lambda e: on_select())
        dialog.bind("<Escape>", lambda e: on_cancel())
        
        # 焦点设置到列表框
        listbox.focus_set()
        
        dialog.wait_window()
        return result[0]
    
    def ensure_node_visible(self, node):
        """确保节点可见（展开所有父节点）"""
        current = node.parent
        while current:
            current.expanded = True
            current = current.parent
    
    def ensure_node_in_viewport(self, node):
        """确保节点在画布可视区域内"""
        if not node:
            return
        
        # 获取画布可视区域
        canvas_width = self.winfo_width()
        canvas_height = self.winfo_height()
        
        if canvas_width <= 1 or canvas_height <= 1:
            return  # 画布还未初始化
        
        # 计算节点在画布中的实际位置
        node_x = node.x * self.scale + self.offset_x
        node_y = node.y * self.scale + self.offset_y
        node_width = node.width * self.scale
        node_height = node.height * self.scale
        
        # 计算需要的偏移调整
        offset_adjust_x = 0
        offset_adjust_y = 0
        
        # 检查水平方向
        margin = 50  # 边距
        if node_x < margin:
            # 节点在左边界外
            offset_adjust_x = margin - node_x
        elif node_x + node_width > canvas_width - margin:
            # 节点在右边界外
            offset_adjust_x = canvas_width - margin - (node_x + node_width)
        
        # 检查垂直方向（考虑代数显示区域）
        top_margin = self.generation_display_height + margin
        if node_y < top_margin:
            # 节点在上边界外
            offset_adjust_y = top_margin - node_y
        elif node_y + node_height > canvas_height - margin:
            # 节点在下边界外
            offset_adjust_y = canvas_height - margin - (node_y + node_height)
        
        # 应用偏移调整
        if offset_adjust_x != 0 or offset_adjust_y != 0:
            self.offset_x += offset_adjust_x
            self.offset_y += offset_adjust_y
    
    def toggle_node_with_position_lock(self, node):
        """展开/收起节点，同时保持节点在画布中的位置不变"""
        if not node or not node.children:
            return
        
        # 记录节点展开/收起前的屏幕位置
        old_screen_x = node.x * self.scale + self.offset_x
        old_screen_y = node.y * self.scale + self.offset_y
        
        # 切换展开/收起状态
        node.expanded = not node.expanded
        
        # 重新计算布局
        self.update_layout()
        
        # 计算节点新的逻辑位置
        new_logical_x = node.x * self.scale
        new_logical_y = node.y * self.scale
        
        # 调整偏移，使节点在屏幕上的位置保持不变
        self.offset_x = old_screen_x - new_logical_x
        self.offset_y = old_screen_y - new_logical_y
        
        # 重绘画布
        self.draw_tree()
    
    def quick_save(self):
        """快速保存当前状态"""
        # 这里可以添加保存当前编辑状态的逻辑
        messagebox.showinfo("保存", "当前状态已保存")
    
    def undo_last_action(self):
        """撤销上一个操作"""
        # 这里可以添加撤销逻辑
        messagebox.showinfo("撤销", "撤销功能待实现")
    
    def go_to_root(self):
        """跳转到根节点"""
        self.selected_node = self.root_node
        self.ensure_node_visible(self.root_node)
        self.show_node_info(self.selected_node)
        self.update_generation_display()
        # 确保根节点在可视区域内
        self.ensure_node_in_viewport(self.selected_node)
        self.draw_tree()
    
    def expand_all_nodes(self):
        """展开所有节点"""
        def expand_recursive(node):
            node.expanded = True
            for child in node.children:
                expand_recursive(child)
        
        expand_recursive(self.root_node)
        self.update_layout()
        self.draw_tree()
        messagebox.showinfo("展开", "已展开所有节点")
    
    def collapse_all_nodes(self):
        """收起所有节点"""
        def collapse_recursive(node):
            if node != self.root_node:  # 保持根节点展开
                node.expanded = False
            for child in node.children:
                collapse_recursive(child)
        
        collapse_recursive(self.root_node)
        self.update_layout()
        self.draw_tree()
        messagebox.showinfo("收起", "已收起所有子节点")
    
    def expand_by_generation(self, max_generation):
        """按代数展开节点"""
        def expand_recursive(node):
            if node.level < max_generation:
                node.expanded = True
            else:
                node.expanded = False  # 超过指定代数的节点收起
            
            for child in node.children:
                expand_recursive(child)
        
        expand_recursive(self.root_node)
        self.update_layout()
        self.draw_tree()
        
        generation_name = self.get_generation_name(max_generation)
        messagebox.showinfo("展开", f"已展开到{generation_name}")
    
    def expand_from_current_node(self, max_generation):
        """从当前节点开始展开到指定代数"""
        if not self.selected_node:
            messagebox.showwarning("提示", "请先选择一个节点")
            return
        
        current_generation = self.selected_node.level
        if max_generation <= current_generation:
            messagebox.showwarning("提示", f"展开代数必须大于当前节点的代数（第{current_generation}代）")
            return
        
        def expand_from_node_recursive(node):
            if node.level <= max_generation:
                node.expanded = True
            else:
                node.expanded = False  # 超过指定代数的节点收起
            
            for child in node.children:
                expand_from_node_recursive(child)
        
        # 从根节点开始展开，但保持当前节点作为锚点
        expand_from_node_recursive(self.root_node)
        self.update_layout()
        self.draw_tree()
        
        current_generation_name = self.get_generation_name(current_generation)
        max_generation_name = self.get_generation_name(max_generation)
        messagebox.showinfo("展开", f"从{current_generation_name}展开到{max_generation_name}")
    
    def collapse_by_generation(self, start_generation):
        """从指定代数开始收起节点"""
        def collapse_recursive(node):
            if node.level >= start_generation and node != self.root_node:
                node.expanded = False
            else:
                node.expanded = True  # 保持指定代数之前的节点展开
            
            for child in node.children:
                collapse_recursive(child)
        
        collapse_recursive(self.root_node)
        self.update_layout()
        self.draw_tree()
        
        generation_name = self.get_generation_name(start_generation)
        messagebox.showinfo("收起", f"已从{generation_name}开始收起")
    
    def collapse_current_node_children(self):
        """收起当前选中节点的子节点"""
        if not self.selected_node:
            messagebox.showwarning("提示", "请先选择一个节点")
            return
        
        # 收起当前节点的所有子节点
        def collapse_children_recursive(node):
            node.expanded = False
            for child in node.children:
                collapse_children_recursive(child)
        
        collapse_children_recursive(self.selected_node)
        self.update_layout()
        self.draw_tree()
        
        node_name = self.selected_node.name
        messagebox.showinfo("收起", f"已收起节点「{node_name}」的所有子节点")
    
    def collapse_from_current_node(self, start_generation):
        """从当前节点开始收起到指定代数"""
        if not self.selected_node:
            messagebox.showwarning("提示", "请先选择一个节点")
            return
        
        current_generation = self.selected_node.level
        if start_generation <= current_generation:
            messagebox.showwarning("提示", f"收起代数必须大于当前节点的代数（第{current_generation}代）")
            return
        
        def collapse_from_node_recursive(node):
            if node.level >= start_generation:
                node.expanded = False
            else:
                node.expanded = True  # 保持指定代数之前的节点展开
            
            for child in node.children:
                collapse_from_node_recursive(child)
        
        # 从根节点开始收起，但保持当前节点作为锚点
        collapse_from_node_recursive(self.root_node)
        self.update_layout()
        self.draw_tree()
        
        current_generation_name = self.get_generation_name(current_generation)
        start_generation_name = self.get_generation_name(start_generation)
        messagebox.showinfo("收起", f"从{current_generation_name}收起到{start_generation_name}")
    
    def collapse_siblings_from_current_node(self, target_generation):
        """收起当前节点往左的旁支，只保留直系"""
        if not self.selected_node:
            messagebox.showwarning("警告", "请先选择一个节点")
            return
        
        current_generation = self.selected_node.level
        
        # 验证目标代数必须小于当前代数
        if target_generation >= current_generation:
            messagebox.showwarning("警告", f"目标代数必须小于当前代数{current_generation}")
            return
        
        # 确保所有节点都有collapsed属性
        for node in self.nodes:
            if not hasattr(node, 'collapsed'):
                node.collapsed = False
        
        # 获取当前节点的直系路径
        direct_line = self.get_direct_line_path(self.selected_node)
        # 构建需要保留的节点集合：直系 + 每一代的兄弟节点
        retained_nodes = set()
        for node in direct_line:
            retained_nodes.add(node)
            if node.parent:
                for sibling in node.parent.children:
                    retained_nodes.add(sibling)
        
        # 收起指定代数及之前的所有旁支（保留直系与其同辈）
        collapsed_count = 0
        for node in self.nodes:
            if node.level <= target_generation:
                if node in retained_nodes:
                    # 确保保留节点可见；同辈节点默认不展开子树以保持简洁
                    if getattr(node, "collapsed", False):
                        node.collapsed = False
                    if node in direct_line:
                        node.expanded = True
                    else:
                        node.expanded = False
                else:
                    if not node.collapsed:
                        collapsed_count += 1
                    node.collapsed = True
        
        # 重新计算布局
        self.calculate_positions(self.root_node, 0, 0)
        self.draw_tree()
        
        # 显示结果
        current_generation_name = self.get_generation_name(current_generation)
        target_generation_name = self.get_generation_name(target_generation)
        messagebox.showinfo("收起旁支", f"已收起{target_generation_name}及之前的旁支，共{collapsed_count}个节点\n保留{current_generation_name}的直系路径及兄弟节点")
    
    def expand_siblings_from_current_node(self, target_generation):
        """展开当前节点往左的旁支"""
        if not self.selected_node:
            messagebox.showwarning("警告", "请先选择一个节点")
            return
        
        current_generation = self.selected_node.level
        
        # 验证目标代数必须小于当前代数
        if target_generation >= current_generation:
            messagebox.showwarning("警告", f"目标代数必须小于当前代数{current_generation}")
            return
        
        # 确保所有节点都有collapsed属性
        for node in self.nodes:
            if not hasattr(node, 'collapsed'):
                node.collapsed = False
        
        # 展开指定代数及之前的所有旁支
        expanded_count = 0
        for node in self.nodes:
            if node.level <= target_generation:
                if node.collapsed:
                    node.collapsed = False
                    expanded_count += 1
        
        # 重新计算布局
        self.calculate_positions(self.root_node, 0, 0)
        self.draw_tree()
        
        # 显示结果
        current_generation_name = self.get_generation_name(current_generation)
        target_generation_name = self.get_generation_name(target_generation)
        messagebox.showinfo("展开旁支", f"已展开{target_generation_name}及之前的旁支，共{expanded_count}个节点")
    
    def get_direct_line_path(self, node):
        """获取从根节点到指定节点的直系路径"""
        path = []
        current = node
        
        # 向上追溯到根节点
        while current:
            path.append(current)
            current = current.parent
        
        return path
    
    def get_generation_name(self, level):
        """获取代数名称"""
        generation_names = ["始祖", "第一代", "第二代", "第三代", "第四代", "第五代", 
                           "第六代", "第七代", "第八代", "第九代", "第十代"]
        
        if level < len(generation_names):
            return generation_names[level]
        else:
            return f"第{level}代"
    
    def use_template(self):
        """使用家族模板"""
        if not TEMPLATES_AVAILABLE or FamilyTemplateDialog is None or apply_template_to_canvas is None:
            messagebox.showwarning(
                "模板功能不可用",
                "当前目录缺少 templates.py 模块，暂无法使用家族模板功能。如需启用，请补充该模块后重新运行程序。"
            )
            return
        
        if len(self.nodes) > 1:
            if not messagebox.askyesno("确认", "使用模板将清空当前族谱结构，是否继续？"):
                return
        
        dialog = FamilyTemplateDialog(self.parent)
        template = dialog.show()
        
        if template:
            apply_template_to_canvas(self, template)
    
    def show_batch_operations(self):
        """显示批量操作对话框"""
        dialog = BatchEditDialog(self.parent, self)
        dialog.show()
    
    def move_to_sibling(self, direction):
        """移动到兄弟节点"""
        old_node = self.selected_node
        if direction > 0:
            next_node = self.selected_node.get_next_sibling()
            if next_node:
                self.selected_node = next_node
        else:
            prev_node = self.selected_node.get_prev_sibling()
            if prev_node:
                self.selected_node = prev_node
        
        # 如果节点发生了变化，更新显示
        if self.selected_node != old_node:
            self.show_node_info(self.selected_node)
            self.update_generation_display()
            # 确保新选中的节点在可视区域内
            self.ensure_node_in_viewport(self.selected_node)
        self.draw_tree()
    
    def move_to_parent(self):
        """移动到父节点"""
        if self.selected_node.parent:
            self.selected_node = self.selected_node.parent
            self.show_node_info(self.selected_node)
            self.update_generation_display()
            # 确保新选中的节点在可视区域内
            self.ensure_node_in_viewport(self.selected_node)
            self.draw_tree()
    
    def move_to_child(self):
        """移动到第一个子节点"""
        if self.selected_node.children:
            self.selected_node = self.selected_node.children[0]
            self.show_node_info(self.selected_node)
            self.update_generation_display()
            # 确保新选中的节点在可视区域内
            self.ensure_node_in_viewport(self.selected_node)
            self.draw_tree()
    
    def reload_node_config(self):
        """重新加载节点配置"""
        try:
            manager = self.config_manager or get_config_manager()
            self.config_manager = manager
            node_config = manager.get_node_config()
            
            # 更新间距
            self.node_spacing_x = node_config.get("spacing_x", 200)
            self.node_spacing_y = node_config.get("spacing_y", 60)
            
            # 更新所有现有节点的尺寸
            for node in self.nodes:
                if hasattr(node, 'person_id') and node.person_id:  # 跳过根节点
                    node.width = node_config.get("width", 100)
                    node.height = node_config.get("height", 30)
                    node.min_width = node_config.get("min_width", 80)
                    node.min_height = node_config.get("min_height", 30)
                    node.text_padding = node_config.get("padding", 10)
            
            self.refresh_config_cache()
            # 重新布局和绘制
            self.update_layout()
            self.draw_tree()
            
        except Exception as e:
            print(f"重新加载节点配置失败: {e}")
    
    def update_layout(self):
        """更新布局"""
        # 先计算每个节点需要的总高度（包括所有后代）
        self.calculate_subtree_heights(self.root_node)
        # 然后计算位置，确保父节点居中对齐
        # 根节点从屏幕中心开始，给足够的空间，并考虑代数显示区域的高度
        root_center_y = max(300, self.root_node.subtree_height / 2 + 50 + self.generation_display_height)
        self.calculate_positions(self.root_node, 50, root_center_y)
    
    def calculate_subtree_heights(self, node):
        """计算每个节点的子树总高度"""
        if not node.expanded or not node.children:
            node.subtree_height = self.node_spacing_y
            return node.subtree_height
        
        # 递归计算所有子节点的子树高度
        total_height = 0
        for child in node.children:
            child_height = self.calculate_subtree_heights(child)
            total_height += child_height
        
        # 子树高度是所有子节点高度的总和，但至少是一个节点的高度
        node.subtree_height = max(total_height, self.node_spacing_y)
        return node.subtree_height
    
    def calculate_positions(self, node, x, y):
        """递归计算节点位置，确保父节点在子节点中心"""
        if not node.expanded or not node.children:
            # 叶子节点直接设置位置
            node.x = x
            node.y = y
            return
        
        # 计算所有子节点的位置
        child_x = x + self.node_spacing_x
        
        # 计算起始Y位置：从当前节点的子树范围的顶部开始
        # 确保子节点不会超出父节点分配的空间
        start_y = y - (node.subtree_height / 2) + (self.node_spacing_y / 2)
        current_y = start_y
        
        # 为每个子节点分配空间并计算位置
        for child in node.children:
            # 子节点在其分配空间的中心
            child_center_y = current_y + child.subtree_height / 2 - self.node_spacing_y / 2
            self.calculate_positions(child, child_x, child_center_y)
            current_y += child.subtree_height
        
        # 父节点位置：水平位置固定，垂直位置在所有子节点的中心
        node.x = x
        if node.children:
            # 计算所有子节点的中心位置，确保父节点与子节点中心对齐
            first_child_center = node.children[0].y + node.children[0].height // 2
            last_child_center = node.children[-1].y + node.children[-1].height // 2
            node.y = (first_child_center + last_child_center) / 2 - node.height // 2
        else:
            node.y = y
    
    def set_info_callback(self, callback):
        """设置信息显示回调函数"""
        self.info_callback = callback
    
    def set_data_change_callback(self, callback):
        """设置数据变化回调函数"""
        self.data_change_callback = callback
    
    def notify_data_changed(self):
        """通知数据已更改"""
        self.relationships_dirty = True
        if self.data_change_callback:
            self.data_change_callback()
    
    def draw_generation_display(self):
        """绘制画布顶部的代数显示区域"""
        self.delete("generation_overlay")
        self.generation_text_id = None
        # 获取画布可见区域
        canvas_width = self.winfo_width()
        if canvas_width <= 1:  # 如果画布还没有初始化完成，使用默认宽度
            canvas_width = 800
        
        # 绘制代数显示背景
        bg_x1 = self.canvasx(0)
        bg_y1 = self.canvasy(0) 
        bg_x2 = bg_x1 + canvas_width
        bg_y2 = bg_y1 + self.generation_display_height
        
        # 创建半透明背景
        self.create_rectangle(
            bg_x1, bg_y1, bg_x2, bg_y2,
            fill="#F8F9FA", outline="#DEE2E6", width=1,
            tags="generation_overlay"
        )
        
        # 显示当前选中节点的代数信息
        if self.selected_node:
            generation_text = self.get_generation_text(self.selected_node)
            
            # 创建代数显示文本
            text_x = bg_x1 + canvas_width // 2  # 居中显示
            text_y = bg_y1 + self.generation_display_height // 2
            
            font_config = self._config_cache["font"]
            font_family = self._resolve_font_family(font_config["family"])
            base_font_size = font_config["size"]
            text_color = self._config_cache["colors"].get("text_color", "#2C3E50")
            
            self.generation_text_id = self.create_text(
                text_x, text_y,
                text=generation_text,
                font=(font_family, base_font_size + 4, "bold"),
                fill=text_color,
                anchor="center",
                tags=("generation_overlay", "generation_text")
            )
    
    def get_generation_text(self, node):
        """获取节点的代数显示文本"""
        if not node:
            return "未选择节点"
        
        # 基本代数信息
        generation_names = ["始祖", "第一代", "第二代", "第三代", "第四代", "第五代", 
                           "第六代", "第七代", "第八代", "第九代", "第十代"]
        
        if node.level < len(generation_names):
            generation_name = generation_names[node.level]
        else:
            generation_name = f"第{node.level}代"
        
        # 构建显示文本
        display_text = f"📍 {generation_name}"
        
        # 添加节点名称
        if node.name != "族谱根节点":
            display_text += f" - {node.name}"
        
        # 添加配偶信息
        if node.spouses:
            spouse_names = [spouse['name'] for spouse in node.spouses]
            display_text += f" (配偶: {', '.join(spouse_names)})"
        
        # 添加子女数量信息
        if node.children:
            display_text += f" | 子女: {len(node.children)}人"
        
        return display_text
    
    def update_generation_display(self):
        """更新代数显示（不重绘整个画布）"""
        try:
            # 检查Canvas是否仍然存在且有效
            if (hasattr(self, 'generation_text_id') and 
                self.generation_text_id and 
                hasattr(self, 'selected_node') and 
                self.selected_node and 
                self.winfo_exists()):
                
                # 更新文本内容
                new_text = self.get_generation_text(self.selected_node)
                self.itemconfig(self.generation_text_id, text=new_text)
        except (tk.TclError, AttributeError):
            # 如果Canvas已经被销毁或属性不存在，忽略错误
            pass
    
    def draw_tree(self):
        """绘制树状图（增量重绘）"""
        self.load_existing_relationships()
        visible_nodes, visible_edges = self._collect_visible_elements()
        self._visible_nodes = visible_nodes
        
        # 更新代数显示
        self.draw_generation_display()
        
        # 绘制连接线和节点
        self._render_edges(visible_edges)
        self._render_nodes(visible_nodes)
        self._purge_unused_edge_views(visible_edges)
        self._purge_unused_node_views(visible_nodes)
        
        # 更新滚动区域
        self.update_scroll_region(visible_nodes)
    
    def _collect_visible_elements(self):
        """收集当前应渲染的节点和边"""
        nodes: List[TreeNode] = []
        edges: List[Tuple[TreeNode, TreeNode]] = []
        self._collect_visible_recursive(self.root_node, nodes, edges)
        return nodes, edges
    
    def _collect_visible_recursive(self, node, nodes, edges):
        if node.collapsed:
            return
        nodes.append(node)
        if not node.expanded:
            return
        for child in node.children:
            if child.collapsed:
                continue
            edges.append((node, child))
            self._collect_visible_recursive(child, nodes, edges)
    
    def _render_edges(self, visible_edges):
        """根据可见边进行增量绘制"""
        line_config = self._config_cache.get("line", {})
        line_width = line_config.get("width", 2)
        multiplier = line_config.get("length_multiplier", 1.0)
        
        for parent, child in visible_edges:
            key = (parent, child)
            coords = self._edge_coords(parent, child, multiplier)
            line_color = child.village_color if child.village_color else "#7F8C8D"
            view = self.edge_views.get(key)
            if view and view.line_id:
                self.coords(view.line_id, *coords)
                self.itemconfig(view.line_id, fill=line_color, width=line_width)
            else:
                line_id = self.create_line(
                    *coords,
                    fill=line_color,
                    width=line_width,
                    smooth=False,
                    tags=("edge",)
                )
                self.edge_views[key] = EdgeView(line_id=line_id)
    
    def _render_nodes(self, visible_nodes):
        """根据可见节点进行增量绘制"""
        font_config = self._config_cache["font"]
        font_family = self._resolve_font_family(font_config["family"])
        base_font_size = font_config["size"]
        colors = self._config_cache["colors"]
        text_color = colors.get("text_color", "#2C3E50")
        
        for node in visible_nodes:
            view = self.node_views.get(node)
            if not view:
                view = NodeView()
                self.node_views[node] = view
            
            x, y = self._to_canvas_coords(node.x, node.y)
            width = node.width * self.scale
            height = node.height * self.scale
            
            fill_color, outline_color, outline_width = self._resolve_node_colors(node)
            coords = (x, y, x + width, y + height)
            if view.rect_id:
                self.coords(view.rect_id, *coords)
                self.itemconfig(view.rect_id, fill=fill_color, outline=outline_color, width=outline_width)
            else:
                view.rect_id = self.create_rectangle(
                    *coords,
                    fill=fill_color,
                    outline=outline_color,
                    width=outline_width,
                    tags=("node",)
                )
            node.canvas_id = view.rect_id
            
            display_text = node.get_display_text()
            font_size = int((base_font_size - 1) * self.scale) if node.has_spouse() else int(base_font_size * self.scale)
            font_size = max(8, font_size)
            text_coords = (x + width / 2, y + height / 2)
            
            if view.text_id:
                self.coords(view.text_id, *text_coords)
                self.itemconfig(view.text_id, text=display_text, font=(font_family, font_size), fill=text_color, justify=tk.CENTER)
            else:
                view.text_id = self.create_text(
                    *text_coords,
                    text=display_text,
                    font=(font_family, font_size),
                    fill=text_color,
                    justify=tk.CENTER,
                    tags=("node_text",)
                )
            node.text_id = view.text_id
            
            if node.children:
                btn_x = x + width + 15
                btn_y = y + height / 2
                btn_size = max(10, int(12 * self.scale))
                
                if node.expanded:
                    btn_fill = "#FFE4B5"
                    btn_outline = "#FF8C00"
                    symbol_color = "#FF8C00"
                    symbol = "-"
                else:
                    btn_fill = "#E6F3FF"
                    btn_outline = "#4169E1"
                    symbol_color = "#4169E1"
                    symbol = "+"
                
                if view.toggle_id:
                    self.coords(view.toggle_id, btn_x - btn_size, btn_y - btn_size, btn_x + btn_size, btn_y + btn_size)
                    self.itemconfig(view.toggle_id, fill=btn_fill, outline=btn_outline, width=2)
                else:
                    view.toggle_id = self.create_oval(
                        btn_x - btn_size, btn_y - btn_size,
                        btn_x + btn_size, btn_y + btn_size,
                        fill=btn_fill,
                        outline=btn_outline,
                        width=2,
                        tags=("toggle",)
                    )
                symbol_font = (font_family, max(8, int(font_size * 0.8)), "bold")
                if view.toggle_text_id:
                    self.coords(view.toggle_text_id, btn_x, btn_y)
                    self.itemconfig(view.toggle_text_id, text=symbol, fill=symbol_color, font=symbol_font)
                else:
                    view.toggle_text_id = self.create_text(
                        btn_x,
                        btn_y,
                        text=symbol,
                        fill=symbol_color,
                        font=symbol_font,
                        tags=("toggle",)
                    )
                node.toggle_btn_id = view.toggle_id
            else:
                if view.toggle_id:
                    self.delete(view.toggle_id)
                    view.toggle_id = None
                if view.toggle_text_id:
                    self.delete(view.toggle_text_id)
                    view.toggle_text_id = None
                node.toggle_btn_id = None
    
    def _edge_coords(self, parent, child, multiplier):
        parent_x = (parent.x + parent.width) * self.scale + self.offset_x
        parent_y = (parent.y + parent.height / 2) * self.scale + self.offset_y
        child_x = child.x * self.scale + self.offset_x
        child_y = (child.y + child.height / 2) * self.scale + self.offset_y
        mid_x = parent_x + (child_x - parent_x) * 0.5 * multiplier
        return (parent_x, parent_y, mid_x, parent_y, mid_x, child_y, child_x, child_y)
    
    def _to_canvas_coords(self, x, y):
        return x * self.scale + self.offset_x, y * self.scale + self.offset_y

    def export_pure_postscript(self, file_path: str, margin: int = 20) -> bool:
        """只导出连线与文字的 PostScript，去掉颜色、节点框、展开按钮。"""
        self.update_idletasks()
        visible_nodes, visible_edges = self._collect_visible_elements()
        if not visible_nodes and not visible_edges:
            messagebox.showwarning("警告", "画布为空，无法导出")
            return False

        line_config = self._config_cache.get("line", {})
        multiplier = line_config.get("length_multiplier", 1.0)
        edge_coords = [self._edge_coords(p, c, multiplier) for p, c in visible_edges]

        font_config = self._config_cache["font"]
        font_family = self._resolve_font_family(font_config["family"])
        base_font_size = font_config["size"]
        text_entries = []
        minx = miny = float("inf")
        maxx = maxy = float("-inf")

        # 统计边界
        for coords in edge_coords:
            xs = coords[0::2]
            ys = coords[1::2]
            minx = min(minx, *xs)
            maxx = max(maxx, *xs)
            miny = min(miny, *ys)
            maxy = max(maxy, *ys)

        for node in visible_nodes:
            x, y = self._to_canvas_coords(node.x, node.y)
            width = node.width * self.scale
            height = node.height * self.scale
            minx = min(minx, x, x + width)
            maxx = max(maxx, x, x + width)
            miny = min(miny, y, y + height)
            maxy = max(maxy, y, y + height)

            display_text = node.get_display_text()
            font_size = int((base_font_size - 1) * self.scale) if node.has_spouse() else int(base_font_size * self.scale)
            font_size = max(8, font_size)
            text_x = x + width / 2
            text_y = y + height / 2
            text_entries.append((text_x, text_y, display_text, font_size))
            minx = min(minx, text_x)
            maxx = max(maxx, text_x)
            miny = min(miny, text_y)
            maxy = max(maxy, text_y)

        if minx == float("inf") or miny == float("inf"):
            messagebox.showwarning("警告", "没有可导出的元素")
            return False

        # 将文字转换为笔顺折线，缺字则回退到字体文本
        stroke_polylines: List[List[Tuple[float, float]]] = []
        fallback_text_entries: List[Tuple[float, float, str, int]] = []
        for text_x, text_y, text, font_size in text_entries:
            polys = self._text_to_stroke_polylines(text, font_size, text_x, text_y)
            if polys is None:
                fallback_text_entries.append((text_x, text_y, text, font_size))
                continue
            stroke_polylines.extend(polys)
            for poly in polys:
                xs = [p[0] for p in poly]
                ys = [p[1] for p in poly]
                minx = min(minx, *xs)
                maxx = max(maxx, *xs)
                miny = min(miny, *ys)
                maxy = max(maxy, *ys)

        width_ps = int(maxx - minx + 2 * margin)
        height_ps = int(maxy - miny + 2 * margin)
        offset_x = margin - minx
        offset_y = margin - miny

        line_width = max(1, int(line_config.get("width", 2) * self.scale))

        # 先尝试使用 reportlab，保证中文字符不会在 PostScript 中丢失
        font_path_hint = font_config.get("path")
        if self._export_postscript_with_reportlab(
            file_path,
            width_ps,
            height_ps,
            edge_coords,
            text_entries,
            stroke_polylines,
            fallback_text_entries,
            line_width,
            offset_x,
            offset_y,
            font_family,
            font_path_hint,
        ):
            return True
        else:
            print("未检测到可用的 reportlab/字体文件，回退 Tk PostScript，可能导致中文文字缺失。")

        tmp_canvas = tk.Canvas(self, width=width_ps, height=height_ps, bg="white", highlightthickness=0)

        for coords in edge_coords:
            shifted = []
            for i in range(0, len(coords), 2):
                shifted.append(coords[i] + offset_x)
                shifted.append(coords[i + 1] + offset_y)
            tmp_canvas.create_line(*shifted, fill="black", width=line_width, smooth=False)

        stroke_width = max(1, int(max(1, line_width) * 0.8))
        for poly in stroke_polylines:
            if len(poly) < 2:
                continue
            shifted = []
            for x, y in poly:
                shifted.extend([x + offset_x, y + offset_y])
            tmp_canvas.create_line(*shifted, fill="black", width=stroke_width, smooth=False)

        for text_x, text_y, text, font_size in fallback_text_entries:
            tmp_canvas.create_text(
                text_x + offset_x,
                text_y + offset_y,
                text=text,
                font=(font_family, font_size),
                fill="black",
                justify=tk.CENTER,
            )

        tmp_canvas.postscript(
            file=file_path,
            colormode="mono",
            x=0,
            y=0,
            width=width_ps,
            height=height_ps,
        )
        tmp_canvas.destroy()
        return True
    
    def _resolve_node_colors(self, node):
        colors = self._config_cache["colors"]
        selected_color = colors.get("selected_color", "#FF8C00")
        text_color = colors.get("text_color", "#2C3E50")
        if node == self.selected_node:
            fill_color = self.create_highlight_color(node.color, selected_color)
            outline_color = selected_color
            outline_width = 3
        else:
            fill_color = node.color
            outline_color = text_color
            outline_width = 1
        return fill_color, outline_color, outline_width

    def _resolve_font_family(self, preferred: str) -> str:
        """导出前保证字体在当前系统可用，避免 PostScript 转换时缺字。"""
        available = set(tkfont.families())
        if preferred in available:
            return preferred
        fallback_order = [
            "Noto Sans CJK SC",
            "Noto Sans CJK TC",
            "Noto Sans CJK JP",
            "Noto Sans CJK KR",
            "WenQuanYi Micro Hei",
            "SimHei",
            "SimSun",
            "Arial Unicode MS",
        ]
        for name in fallback_order:
            if name in available:
                return name
        try:
            return tkfont.nametofont("TkDefaultFont").actual("family")
        except Exception:
            return preferred
    
    # ------------- 笔顺/字体查找 -------------
    def _load_graphics_db(self, path: Path) -> Dict[str, dict]:
        cached = _MAH_DB_CACHE.get(path)
        if cached is not None:
            return cached
        try:
            data: Dict[str, dict] = {}
            with path.open(encoding="utf-8") as f:
                import json

                for line in f:
                    row = json.loads(line)
                    ch = row.get("character")
                    if ch:
                        data[ch] = row
            _MAH_DB_CACHE[path] = data
            return data
        except Exception as exc:
            print(f"加载笔顺数据失败: {exc}")
            return {}

    def _load_kvg_index(self, root: Path) -> Dict[str, List[str]]:
        cached = _KVG_INDEX_CACHE.get(root)
        if cached is not None:
            return cached
        idx_path = root / "kvg-index.json"
        if not idx_path.exists():
            return {}
        try:
            import json

            idx_raw = json.loads(idx_path.read_text(encoding="utf-8"))
            idx = {k: v for k, v in idx_raw.items() if v}
            _KVG_INDEX_CACHE[root] = idx
            return idx
        except Exception as exc:
            print(f"加载 KanjiVG 索引失败: {exc}")
            return {}

    def _kvg_medians(self, ch: str, root: Path) -> Optional[List[List[Tuple[float, float]]]]:
        key = (root, ch)
        if key in _KVG_MEDIANS_CACHE:
            return _KVG_MEDIANS_CACHE[key]
        idx = self._load_kvg_index(root)
        lookup = ch
        if lookup not in idx and ch in {"，", "？", "！", "。", "、"}:
            fallback_map = {"，": ",", "？": "?", "！": "!", "。": ".", "、": "、"}
            lookup = fallback_map.get(ch, ch)
        files = idx.get(lookup)
        if not files:
            return None
        svg_path = root / "kanji" / files[0]
        if not svg_path.exists():
            return None
        try:
            import xml.etree.ElementTree as ET

            root_node = ET.parse(svg_path).getroot()
            view_box = root_node.attrib.get("viewBox", "0 0 109 109").split()
            vb_w = vb_h = 109.0
            if len(view_box) == 4:
                try:
                    _, _, vb_w, vb_h = map(float, view_box)
                except Exception:
                    pass
            scale = GRID_HEIGHT / vb_h if vb_h else 1.0
            strokes: List[List[Tuple[float, float]]] = []
            ns = {"svg": "http://www.w3.org/2000/svg"}
            for path_node in root_node.findall(".//svg:path", ns):
                d = path_node.attrib.get("d")
                if not d:
                    continue
                for seg in self._path_to_points(d):
                    norm_seg: List[Tuple[float, float]] = []
                    for x, y in seg:
                        x_scaled = x * scale
                        y_inv = -y
                        y_scaled = (y_inv + vb_h) * scale + GRID_MIN_Y
                        norm_seg.append((x_scaled, y_scaled))
                    if norm_seg:
                        strokes.append(norm_seg)
            _KVG_MEDIANS_CACHE[key] = strokes
            return strokes
        except Exception:
            return None

    def _path_to_points(self, d: str) -> List[List[Tuple[float, float]]]:
        """简易 SVG path 采样为折线，覆盖常见指令。"""
        import re

        tokens = re.findall(r"[A-Za-z]|-?\d*\.?\d+(?:[eE][+-]?\d+)?", d)
        i = 0
        cmd = None
        cur = (0.0, 0.0)
        start = (0.0, 0.0)
        strokes: List[List[Tuple[float, float]]] = []
        stroke: List[Tuple[float, float]] = []

        def push():
            nonlocal stroke
            if stroke:
                strokes.append(stroke)
                stroke = []

        while i < len(tokens):
            token = tokens[i]
            if token.isalpha():
                cmd = token
                i += 1
            if cmd is None:
                break
            if cmd in ("M", "m"):
                push()
                if i + 1 >= len(tokens):
                    break
                x = float(tokens[i])
                y = float(tokens[i + 1])
                i += 2
                if cmd == "m":
                    x += cur[0]
                    y += cur[1]
                cur = (x, y)
                start = cur
                stroke.append(cur)
                cmd = "L" if cmd == "M" else "l"
            elif cmd in ("L", "l"):
                while i + 1 < len(tokens) and not tokens[i].isalpha():
                    x = float(tokens[i])
                    y = float(tokens[i + 1])
                    i += 2
                    if cmd == "l":
                        x += cur[0]
                        y += cur[1]
                    cur = (x, y)
                    stroke.append(cur)
            elif cmd in ("H", "h"):
                while i < len(tokens) and not tokens[i].isalpha():
                    x = float(tokens[i])
                    i += 1
                    if cmd == "h":
                        x += cur[0]
                    cur = (x, cur[1])
                    stroke.append(cur)
            elif cmd in ("V", "v"):
                while i < len(tokens) and not tokens[i].isalpha():
                    y = float(tokens[i])
                    i += 1
                    if cmd == "v":
                        y += cur[1]
                    cur = (cur[0], y)
                    stroke.append(cur)
            elif cmd in ("C", "c"):
                while i + 5 < len(tokens) and not tokens[i].isalpha():
                    p1 = (float(tokens[i]), float(tokens[i + 1]))
                    p2 = (float(tokens[i + 2]), float(tokens[i + 3]))
                    p3 = (float(tokens[i + 4]), float(tokens[i + 5]))
                    i += 6
                    if cmd == "c":
                        p1 = (p1[0] + cur[0], p1[1] + cur[1])
                        p2 = (p2[0] + cur[0], p2[1] + cur[1])
                        p3 = (p3[0] + cur[0], p3[1] + cur[1])
                    pts = self._sample_cubic(cur, p1, p2, p3)
                    stroke.extend(pts[1:])
                    cur = p3
            elif cmd in ("Q", "q"):
                while i + 3 < len(tokens) and not tokens[i].isalpha():
                    p1 = (float(tokens[i]), float(tokens[i + 1]))
                    p2 = (float(tokens[i + 2]), float(tokens[i + 3]))
                    i += 4
                    if cmd == "q":
                        p1 = (p1[0] + cur[0], p1[1] + cur[1])
                        p2 = (p2[0] + cur[0], p2[1] + cur[1])
                    pts = self._sample_quadratic(cur, p1, p2)
                    stroke.extend(pts[1:])
                    cur = p2
            elif cmd in ("Z", "z"):
                stroke.append(start)
                push()
                cur = start
            else:
                # 未支持的命令直接跳出
                break
        push()
        return strokes

    def _sample_cubic(self, p0, p1, p2, p3, steps: int = 20) -> List[Tuple[float, float]]:
        pts = []
        for i in range(steps + 1):
            t = i / steps
            xa = p0[0] + (p1[0] - p0[0]) * t
            ya = p0[1] + (p1[1] - p0[1]) * t
            xb = p1[0] + (p2[0] - p1[0]) * t
            yb = p1[1] + (p2[1] - p1[1]) * t
            xc = p2[0] + (p3[0] - p2[0]) * t
            yc = p2[1] + (p3[1] - p2[1]) * t
            xm = xa + (xb - xa) * t
            ym = ya + (yb - ya) * t
            xn = xb + (xc - xb) * t
            yn = yb + (yc - yb) * t
            x = xm + (xn - xm) * t
            y = ym + (yn - ym) * t
            pts.append((x, y))
        return pts

    def _sample_quadratic(self, p0, p1, p2, steps: int = 16) -> List[Tuple[float, float]]:
        pts = []
        for i in range(steps + 1):
            t = i / steps
            xa = p0[0] + (p1[0] - p0[0]) * t
            ya = p0[1] + (p1[1] - p0[1]) * t
            xb = p1[0] + (p2[0] - p1[0]) * t
            yb = p1[1] + (p2[1] - p1[1]) * t
            x = xa + (xb - xa) * t
            y = ya + (yb - ya) * t
            pts.append((x, y))
        return pts

    def _get_char_strokes(self, ch: str) -> Optional[List[List[Tuple[float, float]]]]:
        """获取单个字符的笔顺折线集合，失败返回 None。"""
        # Makemeahanzi 主数据
        db = self._load_graphics_db(DEFAULT_GRAPHICS_TXT)
        medians = None
        row = db.get(ch)
        if row:
            medians = row.get("medians")
        if medians is None:
            medians = self._kvg_medians(ch, DEFAULT_KVG_ROOT)
        if medians is None:
            return None
        strokes: List[List[Tuple[float, float]]] = []
        try:
            for seg in medians:
                stroke = []
                for x, y in seg:
                    stroke.append((float(x), float(y)))
                if stroke:
                    strokes.append(stroke)
            return strokes
        except Exception:
            return None

    def _text_to_stroke_polylines(
        self, text: str, font_size: int, center_x: float, center_y: float
    ) -> Optional[List[List[Tuple[float, float]]]]:
        """将文字转换为以 center_x/center_y 为中心的笔顺折线集合。任何字符缺失则返回 None。"""
        lines = text.split("\n")
        line_height = font_size * (1.0 + LINE_SPACING_RATIO)
        total_height = line_height * len(lines)
        start_y = center_y - (total_height - line_height) / 2
        scale = font_size / GRID_HEIGHT
        all_polylines: List[List[Tuple[float, float]]] = []

        for line_idx, line in enumerate(lines):
            char_infos: List[Tuple[List[List[Tuple[float, float]]], float, float]] = []
            line_has_missing = False
            # 预处理每个字符
            for ch in line:
                strokes = self._get_char_strokes(ch)
                if not strokes:
                    line_has_missing = True
                    break
                minx = min(pt[0] for seg in strokes for pt in seg)
                maxx = max(pt[0] for seg in strokes for pt in seg)
                miny = min(pt[1] for seg in strokes for pt in seg)
                maxy = max(pt[1] for seg in strokes for pt in seg)
                width_raw = maxx - minx
                height_raw = maxy - miny if maxy > miny else font_size
                scaled = []
                for seg in strokes:
                    scaled.append([((x - minx) * scale, (y - miny) * scale) for x, y in seg])
                char_infos.append((scaled, width_raw * scale, height_raw * scale))
            if line_has_missing:
                return None

            # 计算行宽并布局
            line_width = 0.0
            for idx, (_, w, _) in enumerate(char_infos):
                ratio = ASCII_SPACING_RATIO if (idx < len(line) and line[idx].isascii()) else LETTER_SPACING_RATIO
                step = w * (1.0 + ratio)
                line_width += step
            line_width = line_width if char_infos else 0.0
            cursor_x = center_x - line_width / 2
            line_center_y = start_y + line_idx * line_height

            for idx, (seg_list, w, h) in enumerate(char_infos):
                ratio = ASCII_SPACING_RATIO if (idx < len(line) and line[idx].isascii()) else LETTER_SPACING_RATIO
                target_cx = cursor_x + w / 2
                target_cy = line_center_y
                orig_cx = w / 2
                orig_cy = h / 2
                for seg in seg_list:
                    poly = []
                    for x, y in seg:
                        # 翻转 Y 轴以匹配 Tk 坐标
                        px = target_cx + (x - orig_cx)
                        py = target_cy - (y - orig_cy)
                        poly.append((px, py))
                    if len(poly) >= 2:
                        all_polylines.append(poly)
                cursor_x += w * (1.0 + ratio)

        return all_polylines

    def _find_font_file_for_export(self, font_family: str, font_path_hint: Optional[str] = None) -> Optional[str]:
        """为 PostScript 导出寻找可用的字体文件路径。"""
        from pathlib import Path

        # 显式路径优先
        for path_str in (font_path_hint, os.environ.get("FAMILY_TREE_FONT_FILE")):
            if not path_str:
                continue
            p = Path(path_str).expanduser()
            if p.exists():
                return str(p)

        # 常见字体文件名映射
        name_map = {
            "microsoft yahei": ["msyh.ttc", "msyh.ttf", "msyhbd.ttc"],
            "微软雅黑": ["msyh.ttc", "msyh.ttf", "msyhbd.ttc"],
            "simsun": ["simsun.ttc", "simsun.ttf"],
            "宋体": ["simsun.ttc", "simsun.ttf"],
            "simhei": ["simhei.ttf", "simhei.ttc"],
            "黑体": ["simhei.ttf", "simhei.ttc"],
            "ar pl ukai": ["ukai.ttc", "ukai.ttf"],
            "ar pl uming": ["uming.ttc", "uming.ttf"],
            "noto sans cjk": [
                "NotoSansCJK-Regular.ttc",
                "NotoSansCJKsc-Regular.otf",
                "NotoSansSC-Regular.otf",
            ],
            "noto serif cjk": [
                "NotoSerifCJK-Regular.ttc",
                "NotoSerifSC-Regular.otf",
            ],
            "arial unicode ms": ["ARIALUNI.TTF", "arialuni.ttf"],
        }
        normalized = font_family.lower()
        candidate_files: List[str] = []
        for key, files in name_map.items():
            if key in normalized:
                candidate_files.extend(files)
        if not candidate_files:
            safe = "".join(ch for ch in font_family if ch.isalnum())
            if safe:
                base = safe.lower()
                candidate_files.extend([base + ext for ext in (".ttc", ".ttf", ".otf")])
        candidate_lower = {f.lower() for f in candidate_files}

        search_dirs: List[Path] = []
        if os.name == "nt":
            windir = os.environ.get("WINDIR", r"C:\Windows")
            search_dirs.append(Path(windir) / "Fonts")
        search_dirs.extend(
            [
                Path("/usr/share/fonts"),
                Path("/usr/local/share/fonts"),
                Path.home() / ".fonts",
                Path.home() / ".local" / "share" / "fonts",
            ]
        )

        tokens = [normalized.replace(" ", ""), normalized]
        for directory in search_dirs:
            if not directory.exists():
                continue
            for fname in candidate_files:
                candidate = directory / fname
                if candidate.exists():
                    return str(candidate)
            try:
                for font_file in directory.rglob("*.*"):
                    if not font_file.is_file():
                        continue
                    lower_name = font_file.name.lower()
                    if lower_name in candidate_lower or any(tok and tok in lower_name for tok in tokens):
                        return str(font_file)
            except Exception:
                continue

        # 最后使用 fontconfig 尝试一次
        if shutil.which("fc-match"):
            try:
                res = subprocess.run(
                    ["fc-match", "-f", "%{file}\\n", font_family],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                candidate = res.stdout.strip().splitlines()[0] if res.stdout else ""
                if candidate and Path(candidate).exists():
                    return candidate
            except Exception:
                pass
        return None

    def _export_postscript_with_reportlab(
        self,
        file_path: str,
        width_ps: int,
        height_ps: int,
        edge_coords: List[Tuple[float, ...]],
        text_entries: List[Tuple[float, float, str, int]],
        stroke_polylines: List[List[Tuple[float, float]]],
        fallback_text_entries: List[Tuple[float, float, str, int]],
        line_width: int,
        offset_x: float,
        offset_y: float,
        font_family: str,
        font_path_hint: Optional[str],
    ) -> bool:
        """使用 reportlab 生成包含中文文字的 PostScript。"""
        try:
            from pathlib import Path
            from reportlab.pdfgen import canvas as rl_canvas
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
        except ImportError:
            return False

        font_candidates = [
            font_family,
            "Microsoft YaHei",
            "SimSun",
            "SimHei",
            "Noto Sans CJK SC",
            "Noto Serif CJK SC",
            "AR PL UMing",
            "AR PL UKai",
            "Arial Unicode MS",
        ]
        seen = set()
        tried_paths = set()
        font_name = None
        for idx, fam in enumerate(font_candidates):
            if fam in seen:
                continue
            seen.add(fam)
            path = self._find_font_file_for_export(fam, font_path_hint if fam == font_family else None)
            if not path or path in tried_paths:
                continue
            tried_paths.add(path)
            candidate_name = f"FamilyTreeExportFont_{Path(path).stem}"
            try:
                if candidate_name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(candidate_name, path))
                font_name = candidate_name
                break
            except Exception as exc:
                print(f"注册导出字体失败({path}): {exc}")
                continue

        if not font_name:
            return False

        tmp_pdf = Path(file_path).with_suffix(".tmp.pdf")
        try:
            c = rl_canvas.Canvas(str(tmp_pdf), pagesize=(width_ps, height_ps))
            c.setStrokeColorRGB(0, 0, 0)
            c.setFillColorRGB(0, 0, 0)
            c.setLineWidth(line_width)

            for coords in edge_coords:
                shifted: List[float] = []
                for i in range(0, len(coords), 2):
                    shifted.append(coords[i] + offset_x)
                    shifted.append(coords[i + 1] + offset_y)
                if len(shifted) < 4:
                    continue
                path = c.beginPath()
                path.moveTo(shifted[0], height_ps - shifted[1])
                for i in range(2, len(shifted), 2):
                    path.lineTo(shifted[i], height_ps - shifted[i + 1])
                c.drawPath(path, stroke=1, fill=0)

            for poly in stroke_polylines:
                if len(poly) < 2:
                    continue
                path = c.beginPath()
                x0 = poly[0][0] + offset_x
                y0 = height_ps - (poly[0][1] + offset_y)
                path.moveTo(x0, y0)
                for px, py in poly[1:]:
                    path.lineTo(px + offset_x, height_ps - (py + offset_y))
                c.drawPath(path, stroke=1, fill=0)

            for text_x, text_y, text, font_size in fallback_text_entries:
                if not text:
                    continue
                tx = text_x + offset_x
                ty = text_y + offset_y
                lines = text.split("\n")
                line_height = font_size * 1.2
                total_height = line_height * len(lines)
                start_y = ty - (total_height - line_height) / 2
                c.setFont(font_name, font_size)
                for idx, line in enumerate(lines):
                    y_tk = start_y + idx * line_height
                    y_pdf = height_ps - y_tk
                    c.drawCentredString(tx, y_pdf, line)

            c.showPage()
            c.save()
        except Exception as exc:
            print(f"生成 PDF 失败: {exc}")
            return False

        converted = False
        gs_exec = _find_ghostscript_exec()
        if gs_exec:
            cmd = [
                gs_exec,
                "-dBATCH",
                "-dNOPAUSE",
                "-dSAFER",
                "-sDEVICE=ps2write",
                f"-sOutputFile={file_path}",
                str(tmp_pdf),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            converted = proc.returncode == 0
            if proc.returncode != 0:
                print(f"ghostscript 转换失败: {proc.stderr or proc.stdout}")
        if not converted:
            pdftops = shutil.which("pdftops")
            if pdftops:
                cmd = [pdftops, str(tmp_pdf), file_path]
                proc = subprocess.run(cmd, capture_output=True, text=True)
                converted = proc.returncode == 0
                if proc.returncode != 0:
                    print(f"pdftops 转换失败: {proc.stderr or proc.stdout}")

        try:
            tmp_pdf.unlink(missing_ok=True)
        except Exception:
            pass
        return converted
    
    def _purge_unused_node_views(self, visible_nodes):
        visible_set = set(visible_nodes)
        for node, view in list(self.node_views.items()):
            if node not in visible_set:
                for item_id in (view.rect_id, view.text_id, view.toggle_id, view.toggle_text_id):
                    if item_id:
                        self.delete(item_id)
                self.node_views.pop(node, None)
                node.canvas_id = None
                node.text_id = None
                node.toggle_btn_id = None
    
    def _purge_unused_edge_views(self, visible_edges):
        visible_set = set(visible_edges)
        for key, view in list(self.edge_views.items()):
            if key not in visible_set:
                if view.line_id:
                    self.delete(view.line_id)
                self.edge_views.pop(key, None)
    
    
    def on_mouse_press(self, event):
        """处理鼠标按下事件（统一处理点击和拖拽开始）"""
        # 记录按下位置和时间
        self.drag_data["x"] = event.x
        self.drag_data["y"] = event.y
        self.drag_data["start_time"] = self.tk.call('clock', 'milliseconds')
        
        # 检查点击的元素（转换为画布坐标）
        canvas_x = self.canvasx(event.x)
        canvas_y = self.canvasy(event.y)
        clicked_item = self.find_closest(canvas_x, canvas_y)[0]
        
        # 首先检查是否点击了展开/收起按钮
        for node in self.nodes:
            if node.toggle_btn_id and node.children:
                # 计算按钮区域
                node_x = node.x * self.scale + self.offset_x
                node_y = node.y * self.scale + self.offset_y
                node_width = node.width * self.scale
                node_height = node.height * self.scale
                btn_x = node_x + node_width + 15
                btn_y = node_y + node_height // 2
                btn_size = max(10, int(12 * self.scale))
                
                # 检查点击位置是否在按钮区域内
                if (btn_x - btn_size <= canvas_x <= btn_x + btn_size and 
                    btn_y - btn_size <= canvas_y <= btn_y + btn_size):
                    # 点击了展开/收起按钮，保持节点位置不变
                    self.toggle_node_with_position_lock(node)
                    return
        
        # 检查是否点击了节点
        clicked_node = self.find_node_at(canvas_x, canvas_y)
        if clicked_node:
            # 选中节点
            self.selected_node = clicked_node
            self.show_node_info(clicked_node)
            # 更新代数显示
            self.update_generation_display()
            self.draw_tree()  # 重绘以显示选中状态
            return
        
        # 如果点击了空白区域，不清除选中状态，保持当前选中节点
        # 这样用户仍然可以使用键盘快捷键添加子节点
    
    def on_double_click(self, event):
        """处理双击"""
        canvas_x = self.canvasx(event.x)
        canvas_y = self.canvasy(event.y)
        clicked_node = self.find_node_at(canvas_x, canvas_y)
        if clicked_node:
            self.selected_node = clicked_node
            self.edit_node()
    
    def on_mouse_release(self, event):
        """处理鼠标释放事件"""
        # 计算按下到释放的时间和距离
        if hasattr(self, 'drag_data') and "start_time" in self.drag_data:
            current_time = self.tk.call('clock', 'milliseconds')
            time_diff = current_time - self.drag_data.get("start_time", current_time)
            
            dx = abs(event.x - self.drag_data.get("x", event.x))
            dy = abs(event.y - self.drag_data.get("y", event.y))
            distance = (dx * dx + dy * dy) ** 0.5
            
            # 如果时间短且移动距离小，认为是点击而不是拖拽
            if time_diff < 200 and distance < 5:
                # 这是一个点击事件，已在on_mouse_press中处理
                pass
        
        # 结束拖拽状态
        if self.drag_data["dragging"]:
            self.drag_data["dragging"] = False
            self.config(cursor="")  # 恢复鼠标指针
    
    def on_mouse_move(self, event):
        """处理鼠标移动（悬停效果）"""
        if self.drag_data["dragging"]:
            return  # 如果正在拖拽，不处理悬停
        
        # 检查悬停的元素（转换为画布坐标）
        canvas_x = self.canvasx(event.x)
        canvas_y = self.canvasy(event.y)
        hovered_item = self.find_closest(canvas_x, canvas_y)[0]
        cursor_set = False
        
        # 检查是否悬停在toggle按钮上
        for node in self.nodes:
            if node.toggle_btn_id and node.children:
                # 计算按钮区域
                node_x = node.x * self.scale + self.offset_x
                node_y = node.y * self.scale + self.offset_y
                node_width = node.width * self.scale
                node_height = node.height * self.scale
                btn_x = node_x + node_width + 15
                btn_y = node_y + node_height // 2
                btn_size = max(10, int(12 * self.scale))
                
                # 检查悬停位置是否在按钮区域内
                if (btn_x - btn_size <= canvas_x <= btn_x + btn_size and 
                    btn_y - btn_size <= canvas_y <= btn_y + btn_size):
                    # 鼠标悬停在按钮上，改变样式
                    self.itemconfig(node.toggle_btn_id, width=3, outline="#FF0000")
                    self.config(cursor="hand2")
                    cursor_set = True
                else:
                    # 恢复默认样式
                    outline_color = "#FF8C00" if node.expanded else "#4169E1"
                    self.itemconfig(node.toggle_btn_id, width=2, outline=outline_color)
        
        # 如果没有悬停在按钮上，检查是否悬停在节点上
        if not cursor_set:
            hovered_node = self.find_node_at(canvas_x, canvas_y)
            if hovered_node:
                self.config(cursor="hand2")
                cursor_set = True
        
        # 如果没有悬停在任何交互元素上，恢复默认指针
        if not cursor_set:
            self.config(cursor="")
    
    def on_right_click(self, event):
        """处理右键点击"""
        # 可以添加右键菜单
        pass
    
    
    def find_node_at(self, canvas_x, canvas_y):
        """查找指定画布坐标的节点"""
        node_source = self._visible_nodes or self.nodes
        for node in node_source:
            # 计算节点在画布中的实际位置（包括缩放和偏移）
            node_x = node.x * self.scale + self.offset_x
            node_y = node.y * self.scale + self.offset_y
            node_width = node.width * self.scale
            node_height = node.height * self.scale
            
            # 检查画布坐标是否在节点范围内
            if (node_x <= canvas_x <= node_x + node_width and 
                node_y <= canvas_y <= node_y + node_height):
                return node
        return None
    
    def update_scroll_region(self, nodes=None):
        """更新滚动区域"""
        nodes = nodes or self.nodes
        if not nodes:
            return
        
        # 计算所有节点的边界
        min_x = min_y = float('inf')
        max_x = max_y = float('-inf')
        
        for node in nodes:
            # 考虑缩放和偏移
            node_x = node.x * self.scale + self.offset_x
            node_y = node.y * self.scale + self.offset_y
            node_width = node.width * self.scale
            node_height = node.height * self.scale
            
            min_x = min(min_x, node_x)
            min_y = min(min_y, node_y)
            max_x = max(max_x, node_x + node_width)
            max_y = max(max_y, node_y + node_height)
        
        # 添加边距
        margin = 100
        scroll_region = (
            min_x - margin,
            min_y - margin,
            max_x + margin,
            max_y + margin
        )
        
        # 设置滚动区域
        self.configure(scrollregion=scroll_region)
    
    def scroll_canvas(self, direction):
        """滚动画布"""
        scroll_amount = 50
        
        if direction == "Up":
            self.offset_y += scroll_amount
        elif direction == "Down":
            self.offset_y -= scroll_amount
        elif direction == "Left":
            self.offset_x += scroll_amount
        elif direction == "Right":
            self.offset_x -= scroll_amount
        
        self.draw_tree()
    
    def on_mouse_wheel(self, event):
        """处理鼠标滚轮事件 - 改为缩放功能"""
        # 检查是否按住Shift键进行滚动
        if event.state & 0x1:  # Shift键按下，进行滚动
            if event.delta > 0 or event.num == 4:  # 向上滚动
                self.yview_scroll(-1, "units")
            else:  # 向下滚动
                self.yview_scroll(1, "units")
        else:
            # 默认进行缩放
            mouse_x = self.canvasx(event.x)
            mouse_y = self.canvasy(event.y)
            
            # 计算缩放因子
            if event.delta > 0 or event.num == 4:  # 向上滚动，放大
                scale_factor = 1.1
            else:  # 向下滚动，缩小
                scale_factor = 0.9
            
            # 限制缩放范围
            new_scale = self.scale * scale_factor
            if 0.1 <= new_scale <= 3.0:
                # 以鼠标位置为中心缩放
                self.scale = new_scale
                
                # 调整偏移以保持鼠标位置不变
                self.offset_x = mouse_x - (mouse_x - self.offset_x) * scale_factor
                self.offset_y = mouse_y - (mouse_y - self.offset_y) * scale_factor
                
                self.draw_tree()
    
    def clear_search_highlight(self):
        """清除搜索高亮"""
        # 如果有搜索高亮的节点，恢复正常显示
        self.draw_tree()
    
    def center_node_on_screen(self, node):
        """将节点定位到屏幕中心"""
        if not node:
            return
            
        # 获取画布尺寸
        canvas_width = self.winfo_width()
        canvas_height = self.winfo_height()
        
        # 考虑代数显示区域的高度
        available_height = canvas_height - self.generation_display_height
        
        # 计算节点在画布上的实际位置
        node_screen_x = node.x * self.scale + self.offset_x
        node_screen_y = node.y * self.scale + self.offset_y
        
        # 计算需要的偏移量，使节点居中
        target_x = canvas_width / 2
        target_y = self.generation_display_height + available_height / 2
        
        # 调整偏移量
        self.offset_x = target_x - (node.x * self.scale)
        self.offset_y = target_y - (node.y * self.scale)
        
        # 重新绘制
        self.draw_tree()
    
    def create_highlight_color(self, base_color, highlight_color):
        """创建高亮版本的颜色"""
        try:
            # 将颜色转换为RGB
            def hex_to_rgb(hex_color):
                hex_color = hex_color.lstrip('#')
                return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
            
            def rgb_to_hex(rgb):
                return '#%02x%02x%02x' % rgb
            
            # 获取基础颜色和高亮颜色的RGB值
            base_rgb = hex_to_rgb(base_color)
            highlight_rgb = hex_to_rgb(highlight_color)
            
            # 创建混合颜色（70%基础色 + 30%高亮色）
            mixed_rgb = tuple(
                int(base_rgb[i] * 0.7 + highlight_rgb[i] * 0.3)
                for i in range(3)
            )
            
            return rgb_to_hex(mixed_rgb)
            
        except:
            # 如果颜色处理失败，返回稍微变亮的基础色
            return base_color
    
    
    def on_drag_motion(self, event):
        """拖拽过程中"""
        # 检查是否应该开始拖拽（移动距离超过阈值）
        if not self.drag_data["dragging"] and "start_time" in self.drag_data:
            dx = abs(event.x - self.drag_data["x"])
            dy = abs(event.y - self.drag_data["y"])
            distance = (dx * dx + dy * dy) ** 0.5
            
            # 如果移动距离超过5像素，开始拖拽
            if distance > 5:
                # 检查是否可以拖拽（没有点击节点或按钮）
                canvas_x = self.canvasx(self.drag_data["x"])
                canvas_y = self.canvasy(self.drag_data["y"])
                clicked_item = self.find_closest(canvas_x, canvas_y)[0]
                
                # 检查是否点击了toggle按钮
                for node in self.nodes:
                    if node.toggle_btn_id and node.children:
                        # 计算按钮区域
                        node_x = node.x * self.scale + self.offset_x
                        node_y = node.y * self.scale + self.offset_y
                        node_width = node.width * self.scale
                        node_height = node.height * self.scale
                        btn_x = node_x + node_width + 15
                        btn_y = node_y + node_height // 2
                        btn_size = max(10, int(12 * self.scale))
                        
                        # 检查点击位置是否在按钮区域内
                        if (btn_x - btn_size <= canvas_x <= btn_x + btn_size and 
                            btn_y - btn_size <= canvas_y <= btn_y + btn_size):
                            return  # 点击了按钮，不启动拖拽
                
                # 检查是否点击了节点（没按Ctrl的情况下）
                clicked_node = self.find_node_at(canvas_x, canvas_y)
                if clicked_node:
                    return  # 点击了节点，不启动拖拽
                
                # 启动画布拖拽
                self.drag_data["dragging"] = True
                self.config(cursor="fleur")
        
        # 如果正在拖拽，更新位置
        if self.drag_data["dragging"]:
            # 计算移动距离
            dx = event.x - self.drag_data["x"]
            dy = event.y - self.drag_data["y"]
            
            # 更新偏移
            self.offset_x += dx
            self.offset_y += dy
            
            # 更新拖拽起始点
            self.drag_data["x"] = event.x
            self.drag_data["y"] = event.y
            
            # 重绘画布
            self.draw_tree()
    
    def on_drag_end(self, event):
        """结束拖拽"""
        if self.drag_data["dragging"]:
            self.drag_data["dragging"] = False
            self.config(cursor="")  # 恢复鼠标指针
    
    def show_node_info(self, node):
        """显示节点信息"""
        # 调用信息显示回调函数（如果设置了的话）
        if self.info_callback:
            self.info_callback(node)
        
        # 保留原有的状态栏显示逻辑（如果有的话）
        app = self.master
        while hasattr(app, 'master') and app.master:
            app = app.master
        
        if hasattr(app, 'status_bar'):
            info = f"选中: {node.name}"
            if node.children:
                info += f" | 子节点: {len(node.children)}个"
            if node.spouses:
                info += f" | 配偶: {len(node.spouses)}个"
            info += f" | 第{node.level}代"
            app.status_bar.config(text=info)

    def get_or_create_village(self, location):
        """获取或创建村落记录"""
        try:
            # 首先尝试查找现有村落
            village = self.db.get_village_by_name(location)
            if village:
                return village['id']
            
            # 如果不存在，创建新的村落记录
            village_id = self.db.add_village(name=location)
            print(f"已创建新村落: {location} (ID: {village_id})")
            return village_id
            
        except Exception as e:
            print(f"处理村落信息失败: {e}")
            return None


class FamilyTreeApp:
    """主应用程序"""
    
    def __init__(self):
        # 初始化配置管理器
        self.config_manager = get_config_manager()
        self.config_launcher = get_config_launcher()
        
        self.root = tk.Tk()
        self.root.title("🌳 族谱思维导图录入系统")
        
        # 设置窗口图标和样式
        try:
            # 设置现代化的窗口样式
            self.root.configure(bg="#F5F5F5")
        except:
            pass
        
        # 从配置中恢复窗口大小
        display_config = self.config_manager.get_display_config()
        window_size = display_config.get("window_size", "1200x800")
        window_position = display_config.get("window_position", "center")
        
        if window_position == "center":
            # 居中显示
            self.root.update_idletasks()
            width, height = map(int, window_size.split('x'))
            x = (self.root.winfo_screenwidth() // 2) - (width // 2)
            y = (self.root.winfo_screenheight() // 2) - (height // 2)
            self.root.geometry(f"{window_size}+{x}+{y}")
        else:
            self.root.geometry(window_size)
        
        # 设置最小窗口大小
        self.root.minsize(1000, 700)
        
        # 初始化数据库
        self.db = FamilyTreeDB()
        self.current_file = "family_tree.db"  # 默认文件名
        
        # 自动保存相关
        self.auto_save_timer = None
        self.data_changed = False
        
        # 先创建主界面（包括canvas）
        self.create_widgets()
        
        # 暂时跳过启动配置，避免启动错误
        # self.root.after(100, self.apply_startup_config_delayed)
        
        # 然后创建菜单（需要引用canvas）
        self.create_menu()
        
        # 绑定键盘事件到主窗口
        self.root.bind("<Key>", self.on_key_press)
        self.root.focus_set()
        
        # 绑定窗口关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # 自动打开上次编辑的族谱
        self.auto_open_last_file()
        
        # 启动自动保存
        self.start_auto_save()
    
    def apply_startup_config_delayed(self):
        """延迟应用启动配置"""
        try:
            self.config_launcher.set_parent_and_canvas(self.root, self.canvas)
            success = self.config_launcher.apply_startup_config(self.root, self.canvas)
            if not success:
                print("应用配置时出错: 部分配置可能未正确应用")
        except Exception as e:
            print(f"应用配置时出错: {e}")
            # 继续运行，使用默认配置
    
    def create_menu(self):
        """创建菜单栏"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="新建族谱 (Ctrl+N)", command=self.new_tree)
        file_menu.add_command(label="使用模板 (Ctrl+T)", command=self.canvas.use_template)
        file_menu.add_separator()
        file_menu.add_command(label="打开族谱 (Ctrl+O)", command=self.open_tree)
        file_menu.add_command(label="保存族谱 (Ctrl+S)", command=self.save_tree)
        file_menu.add_command(label="另存为...", command=self.save_tree_as)
        file_menu.add_separator()
        file_menu.add_command(label="关闭族谱", command=self.close_tree)
        file_menu.add_separator()
        file_menu.add_command(label="导入数据", command=self.import_data)
        file_menu.add_command(label="导出数据", command=self.export_data)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        
        # 编辑菜单
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="编辑", menu=edit_menu)
        edit_menu.add_command(label="添加子节点 (Ctrl+Q)", command=self.canvas.add_child_node)
        edit_menu.add_command(label="添加同级节点 (Insert)", command=self.canvas.add_sibling_node)
        edit_menu.add_command(label="添加配偶 (Ctrl+W)", command=self.canvas.add_spouse_for_person)
        edit_menu.add_command(label="编辑节点 (Enter)", command=self.canvas.edit_node)
        edit_menu.add_command(label="删除节点 (Delete)", command=self.canvas.delete_node)
        edit_menu.add_separator()
        edit_menu.add_command(label="搜索节点 (Ctrl+F)", command=self.focus_search_entry)
        edit_menu.add_command(label="批量操作 (Ctrl+B)", command=self.canvas.show_batch_operations)
        edit_menu.add_separator()
        edit_menu.add_command(label="村落编辑", command=self.open_village_edit_dialog)
        edit_menu.add_separator()
        edit_menu.add_command(label="快速保存 (Ctrl+S)", command=self.canvas.quick_save)
        edit_menu.add_command(label="撤销操作 (Ctrl+Z)", command=self.canvas.undo_last_action)
        
        # 视图菜单
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="视图", menu=view_menu)
        view_menu.add_command(label="放大", command=self.zoom_in)
        view_menu.add_command(label="缩小", command=self.zoom_out)
        view_menu.add_command(label="重置视图", command=self.reset_view)
        view_menu.add_separator()
        view_menu.add_command(label="跳转到根节点 (Home)", command=self.canvas.go_to_root)
        view_menu.add_command(label="按代数展开...", command=self.show_expand_by_generation_dialog)
        view_menu.add_command(label="按代数收起...", command=self.show_collapse_by_generation_dialog)
        view_menu.add_command(label="收起旁支...", command=self.collapse_siblings_from_current_node)
        view_menu.add_command(label="展开旁支...", command=self.expand_siblings_from_current_node)
        view_menu.add_command(label="展开所有", command=self.canvas.expand_all_nodes)
        view_menu.add_separator()
        view_menu.add_command(label="部署配置...", command=self.show_deployment_config)

        # 高级操作菜单
        advanced_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="高级操作", menu=advanced_menu)
        advanced_menu.add_command(label="拆分", command=self.split_branch)
        advanced_menu.add_command(label="拆分旁支", command=self.split_branch_with_lineage)
        advanced_menu.add_command(label="村落拆分", command=self.split_branch_by_village)
        
        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="快捷键说明", command=self.show_help)
        help_menu.add_command(label="关于", command=self.show_about)
    
    def create_widgets(self):
        """创建主界面组件"""
        # 创建画布框架
        canvas_frame = ttk.Frame(self.root)
        canvas_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建画布和滚动条
        self.canvas = FamilyTreeCanvas(canvas_frame, self.db)
        
        # 添加滚动条
        h_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        v_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        
        self.canvas.configure(xscrollcommand=h_scrollbar.set, yscrollcommand=v_scrollbar.set)
        
        # 布局
        self.canvas.grid(row=0, column=0, sticky="nsew")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        
        canvas_frame.grid_rowconfigure(0, weight=1)
        canvas_frame.grid_columnconfigure(0, weight=1)
        
        # 创建工具栏（在canvas创建之后）
        toolbar = ttk.Frame(self.root, style="Toolbar.TFrame")
        toolbar.pack(side=tk.TOP, fill=tk.X, padx=8, pady=8, before=canvas_frame)
        
        # 创建工具栏样式
        style = ttk.Style()
        style.configure("Toolbar.TFrame", background="#F8F9FA")
        style.configure("ToolButton.TButton", padding=(8, 4))
        
        
        
        # 创建信息面板（在工具栏和画布之间）
        self.info_frame = ttk.LabelFrame(self.root, text="👤 人物信息", padding=8)
        self.info_frame.pack(side=tk.TOP, fill=tk.X, padx=8, pady=(0, 8), before=canvas_frame)
        
        # 创建基本信息行（姓名、性别、生卒、生活地、配偶、子女）
        self.basic_info_frame = ttk.Frame(self.info_frame)
        self.basic_info_frame.pack(fill=tk.X, pady=(0, 8))
        
        # 创建肖像和生平区域
        self.detail_frame = ttk.Frame(self.info_frame)
        self.detail_frame.pack(fill=tk.BOTH, expand=True)
        
        # 肖像图片区域（左侧固定）
        self.portrait_frame = ttk.LabelFrame(self.detail_frame, text="肖像", padding=5)
        self.portrait_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        
        self.portrait_label = tk.Label(self.portrait_frame, text="暂无图片", 
                                      bg="#F0F0F0", relief=tk.SUNKEN, bd=1)
        self.portrait_label.pack(expand=True, fill=tk.BOTH)
        
        # 生平介绍区域（环绕肖像，横向撑满剩余空间）
        self.biography_frame = ttk.LabelFrame(self.detail_frame, text="生平介绍", padding=5)
        self.biography_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 创建生平介绍文本框（与肖像同高）
        font_config = self.config_manager.get_font_config()
        font_family, font_size = font_config["family"], font_config["size"]
        self.biography_text = tk.Text(self.biography_frame, wrap=tk.WORD, 
                                     font=(font_family, font_size), state=tk.DISABLED,
                                     bg="#FAFAFA", relief=tk.FLAT, bd=1, height=8)
        biography_scrollbar = ttk.Scrollbar(self.biography_frame, orient=tk.VERTICAL, command=self.biography_text.yview)
        self.biography_text.configure(yscrollcommand=biography_scrollbar.set)
        
        # 布局生平介绍区域
        self.biography_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        biography_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 初始显示提示信息
        self.update_info_display("点击节点查看详细信息")
        
        # 设置canvas的回调函数来更新信息显示
        self.canvas.set_info_callback(self.show_node_info)
        
        # 设置数据变化回调函数
        self.canvas.set_data_change_callback(self.mark_data_changed)
        
        # 设置Canvas对主应用的引用，用于快捷键处理
        self.canvas.parent = self
        
        # 搜索操作组
        search_group = ttk.LabelFrame(toolbar, text="🔍 快速搜索", padding=5)
        search_group.pack(side=tk.LEFT, padx=(0, 10), pady=2)
        
        # 搜索输入框
        ttk.Label(search_group, text="搜索:").pack(side=tk.LEFT, padx=(0, 5))
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_group, textvariable=self.search_var, width=15)
        self.search_entry.pack(side=tk.LEFT, padx=2)
        
        # 搜索按钮
        ttk.Button(search_group, text="🔍", command=self.perform_inline_search, 
                  style="ToolButton.TButton", width=3).pack(side=tk.LEFT, padx=2)
        
        # 清空按钮
        ttk.Button(search_group, text="✖", command=self.clear_search, 
                  style="ToolButton.TButton", width=3).pack(side=tk.LEFT, padx=2)
        
        # 绑定回车键搜索
        self.search_entry.bind("<Return>", lambda e: self.perform_inline_search())
        self.search_entry.bind("<Escape>", lambda e: self.clear_search())
        
        # 视图操作组
        view_group = ttk.LabelFrame(toolbar, text="🔍 视图操作", padding=5)
        view_group.pack(side=tk.LEFT, padx=(0, 10), pady=2)
        
        ttk.Button(view_group, text="🏠 根节点", command=self.canvas.go_to_root, 
                  style="ToolButton.TButton").pack(side=tk.LEFT, padx=2)
        ttk.Button(view_group, text="📂 展开", command=self.show_expand_by_generation_dialog, 
                  style="ToolButton.TButton").pack(side=tk.LEFT, padx=2)
        ttk.Button(view_group, text="📁 收起", command=self.show_collapse_by_generation_dialog, 
                  style="ToolButton.TButton").pack(side=tk.LEFT, padx=2)
        ttk.Button(view_group, text="🔽 收起旁支", command=self.collapse_siblings_from_current_node, 
                  style="ToolButton.TButton").pack(side=tk.LEFT, padx=2)
        ttk.Button(view_group, text="🔼 展开旁支", command=self.expand_siblings_from_current_node, 
                  style="ToolButton.TButton").pack(side=tk.LEFT, padx=2)
        ttk.Button(view_group, text="📋 展开所有", command=self.canvas.expand_all_nodes, 
                  style="ToolButton.TButton").pack(side=tk.LEFT, padx=2)
        
        # 缩放操作组
        zoom_group = ttk.LabelFrame(toolbar, text="🔎 缩放操作", padding=5)
        zoom_group.pack(side=tk.LEFT, padx=(0, 10), pady=2)
        
        ttk.Button(zoom_group, text="🔍+ 放大", command=self.zoom_in, 
                  style="ToolButton.TButton").pack(side=tk.LEFT, padx=2)
        ttk.Button(zoom_group, text="🔍- 缩小", command=self.zoom_out, 
                  style="ToolButton.TButton").pack(side=tk.LEFT, padx=2)
        ttk.Button(zoom_group, text="🎯 重置", command=self.reset_view, 
                  style="ToolButton.TButton").pack(side=tk.LEFT, padx=2)
        
        
        # 高级操作组
        advanced_group = ttk.LabelFrame(toolbar, text="🔧 高级操作", padding=5)
        advanced_group.pack(side=tk.LEFT, padx=(0, 10), pady=2)
        
        split_btn = ttk.Button(advanced_group, text="✂️ 拆分", command=self.split_branch, 
                  style="ToolButton.TButton")
        split_btn.pack(side=tk.LEFT, padx=2)
        # 添加提示信息
        self.create_tooltip(split_btn, "拆分分支：将选中节点及其子孙保存为独立文件\n支持保存为数据库(.db)或JSON(.json)格式")
        split_with_ancestor_btn = ttk.Button(
            advanced_group, text="✂️ 拆分旁支", command=self.split_branch_with_lineage,
            style="ToolButton.TButton"
        )
        split_with_ancestor_btn.pack(side=tk.LEFT, padx=2)
        self.create_tooltip(
            split_with_ancestor_btn,
            "拆分带父辈旁支：按“收起旁支”视图导出，保留直系与每代兄弟节点，便于单独保存渊源及后代"
        )
        split_by_village_btn = ttk.Button(
            advanced_group, text="🏡 村落拆分", command=self.split_branch_by_village,
            style="ToolButton.TButton"
        )
        split_by_village_btn.pack(side=tk.LEFT, padx=2)
        self.create_tooltip(
            split_by_village_btn,
            "村落拆分：将指定村落的人物从大族谱中挑出，导出为独立文件便于校对"
        )
        ttk.Button(advanced_group, text="🔗 连接", command=self.connect_branch, 
                  style="ToolButton.TButton").pack(side=tk.LEFT, padx=2)
        ttk.Button(advanced_group, text="🏡 村落信息", command=self.open_village_edit_dialog, 
                  style="ToolButton.TButton").pack(side=tk.LEFT, padx=2)
        
        # 状态栏
        status_frame = ttk.Frame(self.root)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.status_bar = ttk.Label(
            status_frame, 
            text="🌟 就绪 | 💡 提示: 滚轮=缩放, Shift+滚轮=滚动, Ctrl+Q=添加子代, Ctrl+W=添加配偶, Enter=编辑, Ctrl+F=搜索",
            style="Status.TLabel"
        )
        self.status_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, pady=3)
        
        # 状态栏样式
        style.configure("Status.TLabel", background="#E8F4FD", foreground="#2C3E50", 
                       font=(font_family, font_size-1))
    
    def on_key_press(self, event):
        """处理键盘事件"""
        # 文件操作快捷键
        if event.keysym == "n" and event.state & 0x4:  # Ctrl+N
            self.new_tree()
        elif event.keysym == "o" and event.state & 0x4:  # Ctrl+O
            self.open_tree()
        elif event.keysym == "s" and event.state & 0x4:  # Ctrl+S
            self.save_tree()
        elif event.keysym == "f" and event.state & 0x4:  # Ctrl+F
            # 聚焦到搜索框
            self.search_entry.focus_set()
            self.search_entry.select_range(0, tk.END)  # 选中所有文本
        else:
            # 其他键盘事件转发给画布
            self.canvas.on_key_press(event)
    
    def new_tree(self):
        """新建族谱"""
        if messagebox.askyesno("确认", "创建新族谱将清空当前数据，是否继续？"):
            # 使用文件对话框选择新数据库文件位置
            file_path = filedialog.asksaveasfilename(
                title="新建族谱 - 选择保存位置",
                defaultextension=".db",
                filetypes=[("数据库文件", "*.db"), ("所有文件", "*.*")]
            )
            
            if file_path:
                try:
                    # 如果文件已存在，删除它
                    if os.path.exists(file_path):
                        os.remove(file_path)
                    
                    # 创建新数据库
                    self.db = FamilyTreeDB(file_path)
                    self.current_file = file_path
                    
                    # 更新现有画布的数据库连接，避免重新创建
                    self.canvas.db = self.db
                    self.canvas.root_node = TreeNode(name="族谱根节点", level=0)
                    self.canvas.selected_node = self.canvas.root_node
                    self.canvas.nodes = [self.canvas.root_node]
                    
                    # 更新窗口标题
                    self.root.title(f"族谱思维导图录入系统 - {os.path.basename(file_path)}")
                    
                    # 更新配置管理器
                    self.config_manager.set_last_opened_file(file_path)
                    
                    messagebox.showinfo("成功", f"新族谱已创建：{file_path}")
                    
                except Exception as e:
                    messagebox.showerror("错误", f"创建新族谱失败：{str(e)}")
    
    def open_tree(self):
        """打开族谱"""
        file_path = filedialog.askopenfilename(
            title="打开族谱文件",
            filetypes=[("数据库文件", "*.db"), ("所有文件", "*.*")]
        )
        
        if file_path and os.path.exists(file_path):
            try:
                # 创建新数据库连接
                new_db = FamilyTreeDB(file_path)
                
                # 检查数据库是否有效（尝试读取一些数据）
                try:
                    test_persons = new_db.get_all_persons()
                except:
                    if not messagebox.askyesno("警告", "选择的文件可能不是有效的族谱数据库文件，是否继续？"):
                        return
                
                # 替换当前数据库
                self.db = new_db
                self.current_file = file_path
                
                # 更新现有画布的数据库连接，避免重新创建
                self.canvas.db = self.db
                self.canvas.root_node = TreeNode(name="族谱根节点", level=0)
                self.canvas.selected_node = self.canvas.root_node
                self.canvas.nodes = [self.canvas.root_node]
                
                # 加载族谱数据到画布
                self.load_tree_data()
                
                # 更新窗口标题
                self.root.title(f"族谱思维导图录入系统 - {os.path.basename(file_path)}")
                
                # 更新配置管理器
                self.config_manager.set_last_opened_file(file_path)
                
                messagebox.showinfo("成功", f"族谱已打开：{file_path}")
                
            except Exception as e:
                messagebox.showerror("错误", f"打开族谱失败：{str(e)}")
    
    def save_tree(self):
        """保存族谱"""
        if hasattr(self, 'current_file') and self.current_file:
            try:
                # 执行手动保存操作
                self.perform_auto_save()
                
                # 标记数据为已保存
                self.mark_data_saved()
                
                # 显示保存成功消息
                filename = os.path.basename(self.current_file)
                messagebox.showinfo("保存成功", f"族谱已保存到：{filename}\n路径：{self.current_file}")
                
                # 更新状态栏
                self.status_bar.config(text=f"🌟 已保存 | 文件: {filename}")
                
            except Exception as e:
                messagebox.showerror("错误", f"保存失败：{str(e)}")
        else:
            # 如果没有当前文件，执行另存为
            self.save_tree_as()
    
    def save_tree_as(self):
        """另存为族谱"""
        file_path = filedialog.asksaveasfilename(
            title="另存为族谱",
            defaultextension=".db",
            filetypes=[("数据库文件", "*.db"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                # 复制当前数据库到新文件
                shutil.copy2(self.db.db_path, file_path)
                
                # 更新当前文件路径和数据库连接
                self.db = FamilyTreeDB(file_path)
                self.current_file = file_path
                
                # 重新创建画布连接
                self.canvas.db = self.db
                
                # 更新窗口标题
                self.root.title(f"族谱思维导图录入系统 - {os.path.basename(file_path)}")
                messagebox.showinfo("成功", f"族谱已另存为：{file_path}")
                
            except Exception as e:
                messagebox.showerror("错误", f"另存为失败：{str(e)}")
    
    def close_tree(self):
        """关闭当前族谱"""
        # 检查是否有未保存的更改
        if hasattr(self, 'data_changed') and self.data_changed:
            result = messagebox.askyesnocancel(
                "保存更改", 
                "当前族谱有未保存的更改，是否要保存？\n\n"
                "是(Y) - 保存并关闭\n"
                "否(N) - 不保存直接关闭\n"
                "取消 - 继续编辑"
            )
            
            if result is None:  # 用户点击取消
                return
            elif result:  # 用户选择保存
                self.save_tree()
        
        # 确认关闭
        if messagebox.askyesno("关闭族谱", "确定要关闭当前族谱吗？"):
            try:
                # 清空画布
                self.canvas.reset_render_cache()
                
                # 重置为空的族谱状态
                self.db = FamilyTreeDB()  # 创建新的空数据库
                self.current_file = None
                
                # 重置画布状态
                self.canvas.db = self.db
                self.canvas.root_node = TreeNode(name="族谱根节点", level=0)
                self.canvas.selected_node = self.canvas.root_node
                self.canvas.nodes = [self.canvas.root_node]
                self.canvas.scale = 1.0
                self.canvas.offset_x = 0
                self.canvas.offset_y = 0
                
                # 计算根节点尺寸
                font_config = self.config_manager.get_font_config()
                font_family, font_size = font_config["family"], font_config["size"]
                self.canvas.root_node.calculate_optimal_size(font_family, font_size)
                
                # 重新绘制空画布
                self.canvas.update_layout()
                self.canvas.draw_tree()
                
                # 更新窗口标题
                self.root.title("🌳 族谱思维导图录入系统")
                
                # 清空信息面板
                self.biography_text.config(state=tk.NORMAL)
                self.biography_text.delete(1.0, tk.END)
                self.biography_text.insert(1.0, "请创建新族谱或打开已有族谱开始编辑")
                self.biography_text.config(state=tk.DISABLED)
                
                # 更新状态栏
                self.status_bar.config(text="🌟 就绪 | 💡 提示: 请使用文件菜单创建新族谱或打开已有族谱")
                
                # 标记数据为已保存状态
                self.mark_data_saved()
                
                # 清空配置中的最后打开文件
                self.config_manager.set_last_opened_file("")
                
                messagebox.showinfo("成功", "族谱已关闭")
                
            except Exception as e:
                messagebox.showerror("错误", f"关闭族谱失败：{str(e)}")
    
    def load_tree_data(self):
        """从数据库加载族谱数据到画布"""
        try:
            # 获取所有人员数据
            persons = self.db.get_all_persons()
            if not persons:
                return
            
            # 清空现有节点列表，避免重复加载
            self.canvas.reset_render_cache()
            self.canvas.root_node.children.clear()
            self.canvas.nodes = [self.canvas.root_node]
            
            # 找到根节点（level=0的人员）
            root_persons = [p for p in persons if p.get('tree_level', 0) == 0]
            if not root_persons:
                # 如果没有level=0的，使用第一个人作为根节点
                root_person = persons[0]
            else:
                root_person = root_persons[0]
            
            # 设置根节点
            self.canvas.root_node.name = root_person['name']
            self.canvas.root_node.person_id = root_person['id']
            self.canvas.root_node.level = root_person.get('tree_level', 0)
            
            # 加载根节点的村落信息（如果有居住地）
            if root_person.get('location'):
                village = self.db.get_village_by_name(root_person['location'])
                if village and village.get('color'):
                    self.canvas.root_node.set_village_color(village['color'])
                # 设置继承的村落信息
                self.canvas.root_node.inherited_location = root_person['location']
            
            # 计算根节点尺寸
            font_config = self.config_manager.get_font_config()
            font_family, font_size = font_config["family"], font_config["size"]
            self.canvas.root_node.calculate_optimal_size(font_family, font_size)
            
            # 使用完整的树构建方法，确保不遗漏任何节点
            self.build_complete_tree(persons)
            
            # 加载所有关系
            self.canvas.load_existing_relationships(force=True)
            
            # 更新布局和绘制
            self.canvas.update_layout()
            self.canvas.draw_tree()
            
            print(f"成功加载族谱数据，共 {len(self.canvas.nodes)} 个节点")
            
        except Exception as e:
            print(f"加载族谱数据失败: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("错误", f"加载族谱数据失败：{str(e)}")
    
    def build_tree_recursive(self, parent_node, all_persons):
        """递归构建树结构"""
        # 查找父节点的所有子节点
        children = []
        if parent_node.person_id:
            relationships = self.db.get_relationships(parent_node.person_id)
            for rel in relationships:
                if is_child_relationship(rel['relationship_type']):
                    # 找到子节点的详细信息
                    child_person = next((p for p in all_persons if p['id'] == rel['related_person_id']), None)
                    if child_person and child_person not in children:
                        children.append(child_person)
        
        # 为每个子节点创建TreeNode
        for child_person in children:
            child_node = TreeNode(
                person_id=child_person['id'],
                name=child_person['name'],
                level=parent_node.level + 1,
                parent=parent_node
            )
            
            # 加载村落信息（如果有居住地）
            if child_person.get('location'):
                village = self.db.get_village_by_name(child_person['location'])
                if village and village.get('color'):
                    child_node.set_village_color(village['color'])
                # 设置继承的村落信息，用于后续子节点继承
                child_node.inherited_location = child_person['location']
                print(f"加载节点村落信息: {child_person['name']} -> {child_person['location']}")
            
            # 根据当前外观设置计算节点尺寸
            font_config = self.config_manager.get_font_config()
            font_family, font_size = font_config["family"], font_config["size"]
            child_node.calculate_optimal_size(font_family, font_size)
            
            parent_node.add_child(child_node)
            self.canvas.nodes.append(child_node)
            
            # 递归构建子树
            self.build_tree_recursive(child_node, all_persons)
    
    def build_tree_recursive_improved(self, parent_node, all_persons):
        """改进的递归树构建方法，确保不丢失节点"""
        try:
            # 查找父节点的所有子节点
            children = []
            if parent_node.person_id:
                relationships = self.db.get_relationships(parent_node.person_id)
                for rel in relationships:
                    if is_child_relationship(rel['relationship_type']):
                        # 找到子节点的详细信息
                        child_person = next((p for p in all_persons if p['id'] == rel['related_person_id']), None)
                        if child_person and child_person not in children:
                            children.append(child_person)
            
            # 为每个子节点创建TreeNode
            for child_person in children:
                child_node = TreeNode(
                    person_id=child_person['id'],
                    name=child_person['name'],
                    level=parent_node.level + 1,
                    parent=parent_node
                )
                
                # 加载村落信息（如果有居住地）
                if child_person.get('location'):
                    village = self.db.get_village_by_name(child_person['location'])
                    if village and village.get('color'):
                        child_node.set_village_color(village['color'])
                    # 设置继承的村落信息，用于后续子节点继承
                    child_node.inherited_location = child_person['location']
                    print(f"加载节点村落信息: {child_person['name']} -> {child_person['location']}")
                
                # 根据当前外观设置计算节点尺寸
                font_config = self.config_manager.get_font_config()
                font_family, font_size = font_config["family"], font_config["size"]
                child_node.calculate_optimal_size(font_family, font_size)
                
                parent_node.add_child(child_node)
                self.canvas.nodes.append(child_node)
                
                # 递归构建子树
                self.build_tree_recursive_improved(child_node, all_persons)
            
            print(f"递归树构建完成，当前节点数: {len(self.canvas.nodes)}")
            
        except Exception as e:
            print(f"递归树构建失败: {e}")
            import traceback
            traceback.print_exc()
    
    def build_complete_tree(self, all_persons):
        """构建完整的树结构，确保不遗漏任何节点"""
        try:
            print(f"开始构建完整树结构，总人数: {len(all_persons)}")
            
            # 清空现有节点
            self.canvas.root_node.children.clear()
            self.canvas.nodes = [self.canvas.root_node]
            
            # 创建所有人员的节点映射
            person_nodes = {}
            
            # 首先创建所有节点
            for person in all_persons:
                if person['id'] == self.canvas.root_node.person_id:
                    # 跳过根节点，已经存在
                    person_nodes[person['id']] = self.canvas.root_node
                    continue
                
                node = TreeNode(
                    person_id=person['id'],
                    name=person['name'],
                    level=person.get('tree_level', 0),
                    parent=None
                )
                
                # 加载村落信息
                if person.get('location'):
                    village = self.db.get_village_by_name(person['location'])
                    if village and village.get('color'):
                        node.set_village_color(village['color'])
                    node.inherited_location = person['location']
                
                # 计算节点尺寸
                font_config = self.config_manager.get_font_config()
                font_family, font_size = font_config["family"], font_config["size"]
                node.calculate_optimal_size(font_family, font_size)
                
                person_nodes[person['id']] = node
                self.canvas.nodes.append(node)
            
            # 然后建立父子关系（仅建立真正的父子关系，配偶关系通过load_existing_relationships加载）
            for person in all_persons:
                if person['id'] == self.canvas.root_node.person_id:
                    continue
                
                node = person_nodes[person['id']]
                
                # 查找父节点
                parent_id = self.find_parent_id(person['id'])
                if parent_id and parent_id in person_nodes:
                    parent_node = person_nodes[parent_id]
                    parent_node.add_child(node)
                    node.parent = parent_node
                    node.level = parent_node.level + 1
                # 注：没有父节点的配偶不应该连接到任何节点，它们会通过load_existing_relationships加载
            
            print(f"完整树构建完成，总节点数: {len(self.canvas.nodes)}")
            
            # 验证数据一致性
            if len(self.canvas.nodes) != len(all_persons):
                print(f"⚠️  数据不一致警告: Canvas节点数({len(self.canvas.nodes)}) != 数据库人数({len(all_persons)})")
                
                # 找出缺失的节点
                canvas_person_ids = {node.person_id for node in self.canvas.nodes if node.person_id}
                db_person_ids = {person['id'] for person in all_persons}
                missing_ids = db_person_ids - canvas_person_ids
                
                if missing_ids:
                    print(f"缺失的节点ID: {list(missing_ids)[:10]}...")  # 只显示前10个
                    
                    # 尝试添加缺失的节点
                    for person_id in missing_ids:
                        person = next((p for p in all_persons if p['id'] == person_id), None)
                        if person:
                            node = TreeNode(
                                person_id=person['id'],
                                name=person['name'],
                                level=person.get('tree_level', 0),
                                parent=self.canvas.root_node
                            )
                            self.canvas.root_node.add_child(node)
                            self.canvas.nodes.append(node)
                            print(f"已添加缺失节点: {person['name']}")
            
        except Exception as e:
            print(f"完整树构建失败: {e}")
            import traceback
            traceback.print_exc()
    
    def find_parent_id(self, person_id):
        """查找指定人员的父节点ID"""
        try:
            relationships = self.db.get_relationships(person_id)
            for rel in relationships:
                if rel['relationship_type'] in ['父亲', '母亲']:
                    return rel['related_person_id']
            return None
        except:
            return None
    
    def find_spouse_id(self, person_id):
        """查找指定人员的配偶ID"""
        try:
            relationships = self.db.get_relationships(person_id)
            for rel in relationships:
                if rel['relationship_type'] == '配偶':
                    return rel['related_person_id']
            return None
        except:
            return None
    
    def import_data(self):
        """导入数据"""
        file_path = filedialog.askopenfilename(
            title="导入族谱数据",
            filetypes=[
                ("所有支持文件", "*.json;*.csv;*.db"),
                ("JSON文件", "*.json"),
                ("CSV文件", "*.csv"),
                ("数据库文件", "*.db"),
                ("文本文件", "*.txt"),
                ("所有文件", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            file_ext = os.path.splitext(file_path)[1].lower()
            
            if file_ext == '.json':
                self.import_json_data(file_path)
            elif file_ext == '.csv':
                self.import_csv_data(file_path)
            elif file_ext == '.db':
                self.import_database_data(file_path)
            else:
                messagebox.showwarning("警告", "不支持的文件格式")
                
        except Exception as e:
            messagebox.showerror("错误", f"导入数据失败：{str(e)}")
    
    def export_data(self):
        """导出数据"""
        file_path = filedialog.asksaveasfilename(
            title="导出族谱数据",
            defaultextension=".json",
            filetypes=[
                ("JSON文件", "*.json"),
                ("CSV文件", "*.csv"),
                ("文本文件", "*.txt"),
                ("PNG图片", "*.png"),
                ("JPEG图片", "*.jpg"),
                ("PostScript", "*.ps"),
                ("PDF文件", "*.pdf"),
                ("所有文件", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            file_ext = os.path.splitext(file_path)[1].lower()
            
            if file_ext == '.json':
                self.export_json_data(file_path)
            elif file_ext == '.csv':
                self.export_csv_data(file_path)
            elif file_ext == '.txt':
                self.export_text_data(file_path)
            elif file_ext in ['.png', '.jpg', '.jpeg']:
                self.export_image_data(file_path)
            elif file_ext == '.ps':
                self.export_postscript_data(file_path)
            elif file_ext == '.pdf':
                self.export_pdf_data(file_path)
            else:
                messagebox.showwarning("警告", "不支持的文件格式")
                
        except Exception as e:
            messagebox.showerror("错误", f"导出数据失败：{str(e)}")
    
    def import_json_data(self, file_path):
        """导入JSON格式数据"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 验证数据格式
        if not isinstance(data, dict) or 'persons' not in data:
            messagebox.showerror("错误", "JSON文件格式不正确，需要包含'persons'字段")
            return
        
        # 导入人员数据
        imported_count = 0
        for person_data in data['persons']:
            try:
                person_id = self.db.add_person(**person_data)
                imported_count += 1
            except Exception as e:
                print(f"导入人员失败: {person_data.get('name', 'Unknown')}, 错误: {e}")
        
        # 导入关系数据
        if 'relationships' in data:
            for rel_data in data['relationships']:
                try:
                    self.db.add_relationship(
                        rel_data['person_id'],
                        rel_data['related_person_id'],
                        rel_data['relationship_type']
                    )
                except Exception as e:
                    print(f"导入关系失败: {rel_data}, 错误: {e}")
        
        # 重新加载数据
        self.load_tree_data()
        messagebox.showinfo("成功", f"已导入 {imported_count} 个人员记录")
    
    def export_json_data(self, file_path):
        """导出JSON格式数据"""
        # 获取所有数据
        persons = self.db.get_all_persons()
        relationships = self.db.get_all_relationships()
        
        data = {
            'persons': persons,
            'relationships': relationships,
            'export_time': datetime.now().isoformat(),
            'version': '1.0'
        }
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        messagebox.showinfo("成功", f"已导出 {len(persons)} 个人员记录到：{file_path}")
    
    def import_csv_data(self, file_path):
        """导入CSV格式数据"""
        import csv
        
        imported_count = 0
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    # 处理日期字段
                    birth_date = None
                    if row.get('birth_year'):
                        birth_date = (
                            int(row.get('birth_year', 0)) or None,
                            int(row.get('birth_month', 0)) or None,
                            int(row.get('birth_day', 0)) or None
                        )
                    
                    death_date = None
                    if row.get('death_year'):
                        death_date = (
                            int(row.get('death_year', 0)) or None,
                            int(row.get('death_month', 0)) or None,
                            int(row.get('death_day', 0)) or None
                        )
                    
                    # 处理村落信息
                    village_id = None
                    if row.get('location'):
                        village_id = self.get_or_create_village(row['location'])
                    
                    person_id = self.db.add_person(
                        name=row['name'],
                        gender=row.get('gender'),
                        birth_date=birth_date,
                        death_date=death_date,
                        location=row.get('location'),
                        village_id=village_id,
                        biography=row.get('biography'),
                        portrait_url=row.get('portrait_url'),
                        tree_level=int(row.get('tree_level', 0))
                    )
                    imported_count += 1
                except Exception as e:
                    print(f"导入CSV行失败: {row.get('name', 'Unknown')}, 错误: {e}")
        
        self.load_tree_data()
        messagebox.showinfo("成功", f"已从CSV导入 {imported_count} 个人员记录")
    
    def import_database_data(self, file_path):
        """导入数据库格式数据"""
        import sqlite3
        
        try:
            # 连接到源数据库
            source_conn = sqlite3.connect(file_path)
            source_conn.row_factory = sqlite3.Row
            source_cursor = source_conn.cursor()
            
            # 获取所有人物数据
            source_cursor.execute("""
                SELECT name, gender, talented,
                       birth_year, birth_month, birth_day,
                       death_year, death_month, death_day,
                       location, biography, portrait_url, tree_level, tree_order
                FROM persons
                ORDER BY id
            """)
            persons_rows = source_cursor.fetchall()
            
            # 获取所有关系数据（保存原始ID）
            source_cursor.execute("""
                SELECT person_id, related_person_id, relationship_type
                FROM relationships
            """)
            relationships_rows = source_cursor.fetchall()
            
            # 同时获取原始ID用于映射
            source_cursor.execute("SELECT id FROM persons ORDER BY id")
            original_ids = [row[0] for row in source_cursor.fetchall()]
            
            source_conn.close()
            
            if not persons_rows:
                messagebox.showwarning("警告", "数据库文件中没有人物数据")
                return
            
            # 导入人物数据并建立ID映射
            imported_count = 0
            id_mapping = {}  # 原始ID -> 新ID
            
            for i, row in enumerate(persons_rows):
                try:
                    # 处理日期
                    birth_date = None
                    if row['birth_year']:
                        birth_date = (
                            row['birth_year'],
                            row['birth_month'],
                            row['birth_day']
                        )
                    
                    death_date = None
                    if row['death_year']:
                        death_date = (
                            row['death_year'],
                            row['death_month'],
                            row['death_day']
                        )
                    
                    # 添加人物到当前数据库
                    new_person_id = self.db.add_person(
                        name=row['name'],
                        gender=row['gender'],
                        talented=row['talented'] if row['talented'] else 0,
                        birth_date=birth_date,
                        death_date=death_date,
                        location=row['location'],
                        biography=row['biography'],
                        portrait_url=row['portrait_url'],
                        tree_level=row['tree_level'] if row['tree_level'] else 0
                    )
                    
                    # 建立ID映射
                    if i < len(original_ids):
                        id_mapping[original_ids[i]] = new_person_id
                    
                    imported_count += 1
                    
                except Exception as e:
                    print(f"导入人物失败: {row['name']}, 错误: {e}")
            
            # 导入关系数据（使用新ID）
            relationship_count = 0
            for row in relationships_rows:
                try:
                    old_person_id = row['person_id']
                    old_related_id = row['related_person_id']
                    
                    # 查找对应的新ID
                    if old_person_id in id_mapping and old_related_id in id_mapping:
                        new_person_id = id_mapping[old_person_id]
                        new_related_id = id_mapping[old_related_id]
                        
                        self.db.add_relationship(
                            new_person_id,
                            new_related_id,
                            row['relationship_type']
                        )
                        relationship_count += 1
                        
                except Exception as e:
                    print(f"导入关系失败: {row}, 错误: {e}")
            
            # 重新加载数据
            self.load_tree_data()
            messagebox.showinfo(
                "成功", 
                f"已从数据库导入：\n"
                f"- {imported_count} 个人员记录\n"
                f"- {relationship_count} 条关系记录"
            )
            
        except sqlite3.Error as e:
            messagebox.showerror("错误", f"读取数据库文件失败：{str(e)}")
        except Exception as e:
            messagebox.showerror("错误", f"导入数据库数据失败：{str(e)}")
    
    def export_csv_data(self, file_path):
        """导出CSV格式数据"""
        import csv
        
        persons = self.db.get_all_persons()
        
        fieldnames = [
            'id', 'name', 'gender', 'birth_year', 'birth_month', 'birth_day',
            'death_year', 'death_month', 'death_day', 'location', 'biography',
            'portrait_url', 'tree_level', 'created_at', 'updated_at'
        ]
        
        with open(file_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(persons)
        
        messagebox.showinfo("成功", f"已导出 {len(persons)} 个人员记录到：{file_path}")
    
    def export_text_data(self, file_path):
        """导出文本格式数据"""
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write("族谱数据导出\n")
            f.write("=" * 50 + "\n\n")
            
            # 导出树形结构
            self.export_node_text(self.canvas.root_node, f, 0)
        
        messagebox.showinfo("成功", f"已导出族谱结构到：{file_path}")
    
    def export_node_text(self, node, file_obj, level):
        """递归导出节点文本"""
        indent = "  " * level
        file_obj.write(f"{indent}{node.name}")
        
        # 添加配偶信息
        if node.spouses:
            spouse_names = [spouse['name'] for spouse in node.spouses]
            file_obj.write(f" (配偶: {', '.join(spouse_names)})")
        
        file_obj.write("\n")
        
        # 递归导出子节点
        for child in node.children:
            self.export_node_text(child, file_obj, level + 1)
    
    def export_image_data(self, file_path):
        """导出族谱为图片"""
        try:
            # 获取画布
            canvas = self.canvas
            canvas.update_idletasks()
            
            # 获取画布的边界框
            bbox = canvas.bbox("all")
            if not bbox:
                messagebox.showwarning("警告", "画布为空，无法导出")
                return
            
            # 添加一些边距
            margin = 20
            x1, y1, x2, y2 = bbox
            width = x2 - x1 + 2 * margin
            height = y2 - y1 + 2 * margin
            
            try:
                from PIL import Image, ImageDraw, ImageFont
                import subprocess
                
                # 创建PostScript文件
                ps_file = file_path.replace(os.path.splitext(file_path)[1], '.ps')
                canvas.postscript(
                    file=ps_file,
                    x=x1-margin, y=y1-margin,
                    width=width, height=height
                )
                
                # 使用ghostscript将PostScript转换为图片
                gs_exec = _find_ghostscript_exec()
                if gs_exec:
                    cmd = [
                        gs_exec, '-dNOPAUSE', '-dBATCH', '-sDEVICE=png16m',
                        f'-sOutputFile={file_path}', '-r300', ps_file
                    ]
                    result = subprocess.run(cmd, capture_output=True, text=True)
                    
                    if result.returncode == 0:
                        # 删除临时PostScript文件
                        os.remove(ps_file)
                        messagebox.showinfo("成功", f"族谱已导出为图片：{file_path}")
                        return
                    else:
                        print(f"Ghostscript转换失败: {result.stderr}")
                else:
                    print("未找到ghostscript，尝试使用PIL直接处理")
                
                # 如果ghostscript不可用，尝试使用PIL
                try:
                    # 读取PostScript并转换为图片
                    img = Image.open(ps_file)
                    
                    # 转换为RGB模式（支持JPEG）
                    if img.mode != 'RGB':
                        img = img.convert('RGB')
                    
                    # 保存为指定格式
                    img.save(file_path, quality=95, optimize=True)
                    
                    # 删除临时PostScript文件
                    os.remove(ps_file)
                    
                    messagebox.showinfo("成功", f"族谱已导出为图片：{file_path}")
                    
                except Exception as pil_error:
                    print(f"PIL处理失败: {pil_error}")
                    # 如果PIL也无法处理，保留PostScript文件
                    messagebox.showinfo("提示", f"已生成PostScript文件：{ps_file}\n可使用其他工具转换为图片")
                
            except ImportError:
                # 如果没有PIL，提示用户安装
                messagebox.showerror("错误", "导出图片需要安装Pillow库\n请运行：pip install Pillow")
                # 删除临时PostScript文件
                if os.path.exists(ps_file):
                    os.remove(ps_file)
                    
        except Exception as e:
            messagebox.showerror("错误", f"导出图片失败：{str(e)}")
    
    def export_postscript_data(self, file_path):
        """仅导出连线和文字的PostScript（去掉颜色/节点框/展开按钮）。"""
        try:
            ok = self.canvas.export_pure_postscript(file_path)
            if ok:
                messagebox.showinfo("成功", f"已导出PostScript文件：{file_path}")
        except Exception as e:
            messagebox.showerror("错误", f"导出PostScript失败：{str(e)}")
    
    def export_pdf_data(self, file_path):
        """导出族谱为PDF"""
        try:
            # 获取画布
            canvas = self.canvas
            canvas.update_idletasks()
            
            # 获取画布的边界框
            bbox = canvas.bbox("all")
            if not bbox:
                messagebox.showwarning("警告", "画布为空，无法导出")
                return
            
            # 添加一些边距
            margin = 20
            x1, y1, x2, y2 = bbox
            width = x2 - x1 + 2 * margin
            height = y2 - y1 + 2 * margin
            
            # 创建PostScript文件
            ps_file = file_path.replace('.pdf', '.ps')
            canvas.postscript(
                file=ps_file,
                x=x1-margin, y=y1-margin,
                width=width, height=height
            )
            
            try:
                from PIL import Image
                from reportlab.pdfgen import canvas as rl_canvas
                from reportlab.lib.pagesizes import A4
                import subprocess
                
                # 首先尝试使用ghostscript直接转换为PDF
                gs_exec = _find_ghostscript_exec()
                if gs_exec:
                    cmd = [
                        gs_exec, '-dNOPAUSE', '-dBATCH', '-sDEVICE=pdfwrite',
                        f'-sOutputFile={file_path}', '-dAutoRotatePages=/None', ps_file
                    ]
                    result = subprocess.run(cmd, capture_output=True, text=True)
                    
                    if result.returncode == 0:
                        # 删除临时PostScript文件
                        os.remove(ps_file)
                        messagebox.showinfo("成功", f"族谱已导出为PDF：{file_path}")
                        return
                    else:
                        print(f"Ghostscript PDF转换失败: {result.stderr}")
                else:
                    print("未找到ghostscript，尝试使用reportlab")
                
                # 如果ghostscript不可用，使用reportlab
                try:
                    # 读取PostScript并转换为图片
                    img = Image.open(ps_file)
                    
                    # 转换为RGB模式
                    if img.mode != 'RGB':
                        img = img.convert('RGB')
                    
                    # 计算PDF页面尺寸
                    img_width, img_height = img.size
                    page_width, page_height = A4
                    
                    # 调整图片尺寸以适应页面
                    scale = min(page_width / img_width, page_height / img_height)
                    if scale < 1:
                        new_width = int(img_width * scale)
                        new_height = int(img_height * scale)
                        img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                    
                    # 创建PDF
                    pdf_canvas = rl_canvas.Canvas(file_path, pagesize=A4)
                    
                    # 居中放置图片
                    x_offset = (page_width - img.width) / 2
                    y_offset = (page_height - img.height) / 2
                    
                    # 保存图片为临时文件
                    temp_img = file_path.replace('.pdf', '_temp.png')
                    img.save(temp_img)
                    
                    # 在PDF中添加图片
                    pdf_canvas.drawImage(temp_img, x_offset, y_offset, 
                                       width=img.width, height=img.height)
                    
                    # 添加标题
                    pdf_canvas.setFont("Helvetica-Bold", 16)
                    pdf_canvas.drawString(50, page_height - 30, "族谱图")
                    
                    # 添加导出时间
                    pdf_canvas.setFont("Helvetica", 10)
                    export_time = datetime.now().strftime("%Y年%m月%d日 %H:%M")
                    pdf_canvas.drawString(50, page_height - 50, f"导出时间：{export_time}")
                    
                    # 保存PDF
                    pdf_canvas.save()
                    
                    # 清理临时文件
                    os.remove(ps_file)
                    os.remove(temp_img)
                    
                    messagebox.showinfo("成功", f"族谱已导出为PDF：{file_path}")
                    
                except Exception as reportlab_error:
                    print(f"Reportlab处理失败: {reportlab_error}")
                    # 如果reportlab也无法处理，保留PostScript文件
                    messagebox.showinfo("提示", f"已生成PostScript文件：{ps_file}\n可使用其他工具转换为PDF")
                
            except ImportError as e:
                missing_module = str(e).split("'")[1] if "'" in str(e) else "未知模块"
                messagebox.showerror("错误", f"导出PDF需要安装额外库\n缺少：{missing_module}\n请运行：pip install Pillow reportlab")
                # 删除临时PostScript文件
                if os.path.exists(ps_file):
                    os.remove(ps_file)
                    
        except Exception as e:
            messagebox.showerror("错误", f"导出PDF失败：{str(e)}")
    
    def zoom_in(self):
        """放大"""
        self.canvas.scale *= 1.2
        self.canvas.scale = min(3.0, self.canvas.scale)
        self.canvas.draw_tree()
    
    def zoom_out(self):
        """缩小"""
        self.canvas.scale *= 0.8
        self.canvas.scale = max(0.1, self.canvas.scale)
        self.canvas.draw_tree()
    
    def reset_view(self):
        """重置视图"""
        self.canvas.scale = 1.0
        self.canvas.offset_x = 0
        self.canvas.offset_y = 0
        self.canvas.update_layout()
        self.canvas.draw_tree()
    
    def show_help(self):
        """显示帮助"""
        help_text = """
高效录入流程：

第一阶段 - 快速建立族谱结构：
Ctrl+Q - 添加子代（自动命名为"第X代-Y"）
Insert - 添加同辈（自动命名为"第X代-Y"）
方向键 - 快速导航选择节点
Delete - 删除不需要的节点

第二阶段 - 完善详细资料：
Enter - 编辑选中节点的详细信息
Ctrl+W - 为选中人物添加配偶
双击 - 也可以编辑节点信息

方向键导航：
↑↓ - 在同级节点间移动
←→ - 在不同级节点间移动

鼠标操作：
单击 - 选择节点
双击 - 编辑节点详细信息
Ctrl+拖拽 - 移动整个画布
Ctrl+滚轮 - 缩放画布

节点管理：
圆圈按钮 - 展开/收起子节点树
        """
        messagebox.showinfo("高效录入指南", help_text)
    
    def show_about(self):
        """显示关于"""
        messagebox.showinfo("关于", "族谱思维导图录入系统 v1.0\n\n基于Python和tkinter开发\n支持类似Freeplane的操作方式")
    
    def show_expand_by_generation_dialog(self):
        """显示按代数展开对话框"""
        if not self.canvas.selected_node:
            messagebox.showwarning("提示", "请先选择一个节点")
            return
        
        current_generation = self.canvas.selected_node.level
        result = self.show_generation_dialog_from_current("展开到第几代？", "expand", current_generation)
        if result is not None:
            self.canvas.expand_from_current_node(result)
    
    def show_collapse_by_generation_dialog(self):
        """显示按代数收起对话框"""
        if not self.canvas.selected_node:
            messagebox.showwarning("提示", "请先选择一个节点")
            return
        
        current_generation = self.canvas.selected_node.level
        result = self.show_generation_dialog_from_current("从第几代开始收起？", "collapse", current_generation)
        if result is not None:
            self.canvas.collapse_from_current_node(result)
    
    def collapse_current_node_children(self):
        """收起当前选中节点的子节点"""
        self.canvas.collapse_current_node_children()
    
    def show_simple_generation_dialog(self, title, operation_type):
        """显示简化的代数选择对话框"""
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("550x350")
        dialog.resizable(True, True)  # 允许调整大小
        dialog.minsize(450, 300)      # 设置最小尺寸
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 居中显示
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (550 // 2)
        y = (dialog.winfo_screenheight() // 2) - (350 // 2)
        dialog.geometry(f"550x350+{x}+{y}")
        
        result = [None]  # 使用列表存储结果
        
        # 主框架
        main_frame = tk.Frame(dialog, padx=25, pady=25)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题（去除重复文字）
        if operation_type == "expand":
            clean_title = "展开到指定代数"
        else:
            clean_title = "收起指定代数"
        
        title_label = tk.Label(main_frame, text=clean_title, 
                              font=("Microsoft YaHei", 14, "bold"))
        title_label.pack(pady=(0, 20))
        
        # 选择框架
        select_frame = tk.LabelFrame(main_frame, text="代数选择", 
                                    font=("Microsoft YaHei", 12), padx=20, pady=15)
        select_frame.pack(fill=tk.X, pady=(0, 20))
        
        # 选择行
        choice_frame = tk.Frame(select_frame)
        choice_frame.pack(fill=tk.X, pady=(0, 15))
        
        tk.Label(choice_frame, text="输入代数：", 
                font=("Microsoft YaHei", 12)).pack(side=tk.LEFT, padx=(0, 15))
        
        generation_var = tk.StringVar(value="3")
        generation_entry = ttk.Entry(choice_frame, textvariable=generation_var, 
                                   font=("Microsoft YaHei", 12), width=10)
        generation_entry.pack(side=tk.LEFT)
        
        # 说明文字
        if operation_type == "expand":
            desc_text = "💡 展开到选择的代数，之后的代数收起\n🌳 操作影响整个族谱的所有分支"
        else:
            desc_text = "💡 从选择的代数开始收起，之前的保持展开\n🌳 操作影响整个族谱的所有分支"
        
        desc_label = tk.Label(select_frame, text=desc_text, 
                             font=("Microsoft YaHei", 11), fg="blue", justify=tk.LEFT)
        desc_label.pack(pady=(0, 10))
        
        # 按钮框架
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(15, 0))
        
        def confirm_selection():
            value = generation_var.get().strip()
            try:
                generation = int(value)
                if generation < 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("错误", "请输入合法的代数字（>=0）")
                return
            result[0] = generation
            dialog.destroy()
        
        def cancel_selection():
            result[0] = None
            dialog.destroy()
        
        # 按钮居右布局
        btn_container = tk.Frame(button_frame)
        btn_container.pack(side=tk.RIGHT)
        
        tk.Button(btn_container, text="确定", command=confirm_selection, 
                 font=("Microsoft YaHei", 12), width=10, bg="#4CAF50", fg="white",
                 relief=tk.RAISED, bd=2).pack(side=tk.LEFT, padx=(0, 15))
        tk.Button(btn_container, text="取消", command=cancel_selection, 
                 font=("Microsoft YaHei", 12), width=10, bg="#f44336", fg="white",
                 relief=tk.RAISED, bd=2).pack(side=tk.LEFT)
        
        # 绑定快捷键
        dialog.bind("<Return>", lambda e: confirm_selection())
        dialog.bind("<Escape>", lambda e: cancel_selection())
        
        # 焦点设置到输入框
        generation_entry.focus_set()
        
        generation_entry.focus_set()
        dialog.bind("<Return>", lambda e: on_confirm())
        dialog.bind("<Escape>", lambda e: on_cancel())
        
        # 等待用户选择
        dialog.wait_window()
        return result[0]
    
    def show_generation_dialog_from_current(self, title, operation_type, current_generation):
        """显示基于当前节点代数的代数选择对话框"""
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("600x500")
        dialog.resizable(True, True)  # 允许拉伸
        dialog.minsize(500, 400)     # 设置最小尺寸
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 居中显示
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (dialog.winfo_screenheight() // 2) - (500 // 2)
        dialog.geometry(f"600x500+{x}+{y}")
        
        result = [None]
        
        # 主框架
        main_frame = tk.Frame(dialog, padx=25, pady=25)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = tk.Label(main_frame, text=title, 
                              font=("Microsoft YaHei", 16, "bold"), fg="blue")
        title_label.pack(pady=(0, 15))
        
        # 当前节点信息
        current_generation_name = self.canvas.get_generation_name(current_generation)
        current_info = tk.Label(main_frame, text=f"当前节点：{current_generation_name}", 
                               font=("Microsoft YaHei", 12, "bold"), fg="green")
        current_info.pack(pady=(0, 15))
        
        # 选择框架
        select_frame = tk.LabelFrame(main_frame, text="代数选择", 
                                    font=("Microsoft YaHei", 12), padx=20, pady=15)
        select_frame.pack(fill=tk.X, pady=(0, 15))
        
        # 选择标签和下拉框
        choice_frame = tk.Frame(select_frame)
        choice_frame.pack(fill=tk.X, pady=(0, 15))
        
        tk.Label(choice_frame, text="输入代数：", 
                font=("Microsoft YaHei", 12)).pack(side=tk.LEFT, padx=(0, 15))
        
        generation_var = tk.StringVar(value=str(current_generation + 1))
        generation_entry = ttk.Entry(choice_frame, textvariable=generation_var, 
                                   font=("Microsoft YaHei", 12), width=10)
        generation_entry.pack(side=tk.LEFT)
        
        # 说明文字
        if operation_type == "expand":
            desc_text = f"💡 从{current_generation_name}展开到选择的代数\n🌳 当前节点作为锚点，不会漂移\n📌 只能选择{current_generation_name}之后的代数"
        else:
            desc_text = f"💡 从{current_generation_name}收起到选择的代数\n🌳 当前节点作为锚点，不会漂移\n📌 只能选择{current_generation_name}之后的代数"
        
        desc_label = tk.Label(select_frame, text=desc_text, 
                             font=("Microsoft YaHei", 11), fg="blue", justify=tk.LEFT)
        desc_label.pack(pady=(0, 10))
        
        # 按钮框架
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(15, 0))
        
        def confirm_selection():
            value = generation_var.get().strip()
            try:
                generation = int(value)
            except ValueError:
                messagebox.showerror("错误", "请输入合法数字")
                return
            if generation <= current_generation:
                messagebox.showwarning("警告", f"请输入大于当前代数（{current_generation}）的数字")
                return
            result[0] = generation
            dialog.destroy()
        
        def cancel_selection():
            result[0] = None
            dialog.destroy()
        
        # 按钮居右布局
        btn_container = tk.Frame(button_frame)
        btn_container.pack(side=tk.RIGHT)
        
        tk.Button(btn_container, text="确定", command=confirm_selection, 
                 font=("Microsoft YaHei", 12), width=10, bg="#4CAF50", fg="white",
                 relief=tk.RAISED, bd=2).pack(side=tk.LEFT, padx=(0, 15))
        tk.Button(btn_container, text="取消", command=cancel_selection, 
                 font=("Microsoft YaHei", 12), width=10, bg="#f44336", fg="white",
                 relief=tk.RAISED, bd=2).pack(side=tk.LEFT)
        
        # 绑定快捷键
        dialog.bind("<Return>", lambda e: confirm_selection())
        dialog.bind("<Escape>", lambda e: cancel_selection())
        
        # 焦点设置到输入框
        generation_entry.focus_set()
        
        # 等待用户选择
        dialog.wait_window()
        return result[0]
    
    def show_deployment_config(self):
        """显示部署配置对话框"""
        dialog = DeploymentConfigDialog(self.root, self.config_manager)
        result = dialog.show()
        if result:
            # 应用配置设置
            self.apply_deployment_config()
    
    def apply_deployment_config(self):
        """应用部署配置"""
        try:
            # 重新应用启动配置
            self.config_launcher.apply_startup_config(self.root, self.canvas)
            
            # 重新加载画布的节点配置
            if hasattr(self, 'canvas') and self.canvas:
                self.canvas.reload_node_config()
            
            # 安全地显示消息框
            if self.root.winfo_exists():
                messagebox.showinfo("配置应用", "部署配置已应用，节点尺寸和间距设置已更新")
        except Exception as e:
            print(f"应用配置时出错: {e}")
            # 如果主窗口已销毁，只打印消息
            print("部署配置已应用，节点尺寸和间距设置已更新")
    
    def perform_inline_search(self):
        """执行内联搜索"""
        search_text = self.search_var.get().strip()
        if search_text:
            # 调用Canvas的搜索功能
            self.canvas.search_nodes(search_text)
        else:
            # 如果搜索框为空，清除高亮
            self.clear_search()
    
    def clear_search(self):
        """清空搜索"""
        self.search_var.set("")
        # 清除搜索高亮（如果有的话）
        self.canvas.clear_search_highlight()
        # 焦点回到搜索框
        self.search_entry.focus_set()
    
    def focus_search_entry(self):
        """聚焦到搜索框"""
        self.search_entry.focus_set()
        self.search_entry.select_range(0, tk.END)  # 选中所有文本
    
    def auto_open_last_file(self):
        """自动打开上次编辑的族谱文件"""
        last_file = self.config_manager.get_last_opened_file()
        
        if last_file and os.path.exists(last_file):
            try:
                # 静默打开文件，不显示提示
                from database import FamilyTreeDB
                new_db = FamilyTreeDB(last_file)
                
                # 替换当前数据库
                self.db = new_db
                self.current_file = last_file
                
                # 更新现有画布的数据库连接，避免重新创建
                self.canvas.db = self.db
                self.canvas.root_node = TreeNode(name="族谱根节点", level=0)
                self.canvas.selected_node = self.canvas.root_node
                self.canvas.nodes = [self.canvas.root_node]
                
                # 加载族谱数据到画布
                self.load_tree_data()
                
                # 更新窗口标题
                self.root.title(f"族谱思维导图录入系统 - {os.path.basename(last_file)}")
                
                # 更新状态栏（不显示提示消息）
                self.status_bar.config(text=f"已打开: {os.path.basename(last_file)}")
                
            except Exception as e:
                print(f"自动打开文件失败: {e}")
                # 如果自动打开失败，使用默认数据库
                self.status_bar.config(text="就绪 - 使用默认数据库")
        else:
            self.status_bar.config(text="就绪 - 新建族谱")
    
    def start_auto_save(self):
        """启动自动保存"""
        if self.config_manager.is_auto_save_enabled():
            interval = self.config_manager.get_auto_save_interval()
            self.schedule_auto_save(interval * 1000)  # 转换为毫秒
    
    def schedule_auto_save(self, delay_ms):
        """安排下次自动保存"""
        if self.auto_save_timer:
            self.root.after_cancel(self.auto_save_timer)
        
        self.auto_save_timer = self.root.after(delay_ms, self.perform_auto_save)
    
    def perform_auto_save(self):
        """执行自动保存"""
        if self.data_changed and self.current_file:
            try:
                # 保存所有节点到数据库（包括未编辑的节点）
                self.save_all_nodes_to_database()
                
                timestamp = datetime.now().strftime("%H:%M:%S")
                self.status_bar.config(text=f"自动保存 - {timestamp}")
                self.data_changed = False
                
                # 更新配置中的最后文件
                self.config_manager.set_last_opened_file(self.current_file)
                
                # 移除窗口标题中的未保存标记
                self.mark_data_saved()
                
            except Exception as e:
                print(f"自动保存失败: {e}")
        
        # 安排下次自动保存
        if self.config_manager.is_auto_save_enabled():
            interval = self.config_manager.get_auto_save_interval()
            self.schedule_auto_save(interval * 1000)
    
    def save_all_nodes_to_database(self):
        """保存所有节点到数据库（包括未编辑的节点）"""
        try:
            saved_count = 0
            skipped_count = 0
            
            # 遍历所有节点
            for node in self.canvas.nodes:
                if not node.person_id and node.name:
                    # 检查是否已存在相同名称的记录
                    existing_person = self.db.get_person_by_name(node.name)
                    if existing_person:
                        # 如果已存在，直接使用现有记录
                        node.person_id = existing_person['id']
                        print(f"使用现有记录: {node.name} (ID: {existing_person['id']})")
                        skipped_count += 1
                        continue
                    
                    # 节点没有person_id且数据库中没有重复记录，创建新记录
                    # 处理继承的村落信息
                    location = None
                    village_id = None
                    
                    # 检查是否有继承的村落信息
                    if hasattr(node, 'inherited_location') and node.inherited_location:
                        location = node.inherited_location
                        # 获取或创建村落记录
                        village_id = self.canvas.get_or_create_village(location)
                        print(f"保存继承的村落信息: {location}")
                    
                    # 使用默认值创建person记录
                    person_id = self.db.add_person(
                        name=node.name,
                        gender=None,  # 未指定性别
                        birth_date=None,
                        death_date=None,
                        location=location,
                        village_id=village_id,
                        biography=None,
                        portrait_url=None,
                        tree_level=node.level
                    )
                    node.person_id = person_id
                    saved_count += 1
                    
                    # 建立与父节点的关系
                    if node.parent and node.parent.person_id:
                        # 添加父子关系（由于性别未知，暂时使用"儿子"）
                        self.db.add_relationship(node.person_id, node.parent.person_id, '父亲')
                        self.db.add_relationship(node.parent.person_id, node.person_id, '儿子')
                
                # 确保配偶关系已保存
                if node.person_id and node.spouses:
                    for spouse in node.spouses:
                        if spouse.get('id'):
                            # 确保配偶关系存在
                            try:
                                self.db.add_relationship(node.person_id, spouse['id'], "配偶")
                                self.db.add_relationship(spouse['id'], node.person_id, "配偶")
                            except:
                                # 关系可能已存在，忽略错误
                                pass
                                
            print(f"已保存所有节点到数据库，共 {len(self.canvas.nodes)} 个节点")
            print(f"  新增记录: {saved_count} 个")
            print(f"  使用现有记录: {skipped_count} 个")

            # 按站位更新子女长幼关系
            self.update_child_relationship_orders()
            
            # 验证数据一致性
            self.verify_data_consistency()
            
        except Exception as e:
            print(f"保存节点到数据库时出错: {e}")
            raise

    def update_child_relationship_orders(self):
        """按站位从上到下更新子女关系的长幼顺序"""
        if not self._supports_child_order_labels():
            if not self._ensure_relationship_allows_ordered_children():
                print("当前数据库关系类型受限，跳过长幼排序更新")
                return 0

        import sqlite3

        conn = None
        try:
            self.canvas.update_layout()
            persons = self.db.get_all_persons()
            gender_map = {p["id"]: p.get("gender") for p in persons}
            second_prefix = self._detect_second_prefix()
            updated_count = 0

            conn = sqlite3.connect(self.db.db_path)
            cursor = conn.cursor()

            for parent in self.canvas.nodes:
                if not parent.person_id or not parent.children:
                    continue
                children = [child for child in parent.children if child.person_id]
                if not children:
                    continue
                children.sort(key=lambda n: (n.y if n.y is not None else 0,
                                             n.x if n.x is not None else 0))

                male_children = []
                female_children = []
                for child in children:
                    gender = gender_map.get(child.person_id)
                    if gender == "女":
                        female_children.append(child)
                    else:
                        male_children.append(child)

                if male_children:
                    total = len(male_children)
                    for index, child in enumerate(male_children, start=1):
                        gender = gender_map.get(child.person_id)
                        rel_type = self._build_child_relation_label(index, total, gender, second_prefix)
                        self._replace_child_relation(cursor, parent.person_id, child.person_id, rel_type)
                        updated_count += 1

                if female_children:
                    total = len(female_children)
                    for index, child in enumerate(female_children, start=1):
                        rel_type = self._build_child_relation_label(index, total, "女", second_prefix)
                        self._replace_child_relation(cursor, parent.person_id, child.person_id, rel_type)
                        updated_count += 1

            conn.commit()
            if updated_count:
                print(f"已根据站位更新子女关系标注: {updated_count} 条")
            return updated_count
        except sqlite3.IntegrityError:
            if conn:
                conn.rollback()
            print("更新子女关系排序失败：数据库关系类型限制")
            return 0
        except Exception as e:
            if conn:
                conn.rollback()
            print(f"更新子女关系排序失败: {e}")
            return 0
        finally:
            if conn:
                conn.close()

    def _build_child_relation_label(self, index, total, gender, second_prefix):
        """生成子女关系标签"""
        if index < 1:
            index = 1
        if total < index:
            total = index

        if total >= 5 and index == total:
            prefix = "幼"
        elif index == 1:
            prefix = "长"
        elif index == 2:
            prefix = second_prefix
        else:
            ordinal_map = {
                3: "三",
                4: "四",
                5: "五",
                6: "六",
                7: "七",
                8: "八",
                9: "九",
                10: "十",
            }
            prefix = ordinal_map.get(index, f"第{index}")

        suffix = "女" if gender == "女" else "子"
        return f"{prefix}{suffix}"

    def _detect_second_prefix(self):
        """检测“二/次”风格"""
        try:
            rels = self.db.get_all_relationships()
        except Exception:
            return "二"

        count_er = 0
        count_ci = 0
        for rel in rels:
            rel_type = rel.get("relationship_type") or ""
            if rel_type.startswith("二") and rel_type.endswith(("子", "女")):
                count_er += 1
            elif rel_type.startswith("次") and rel_type.endswith(("子", "女")):
                count_ci += 1

        if count_er or count_ci:
            return "二" if count_er >= count_ci else "次"
        return "二"

    def _supports_child_order_labels(self):
        """检查数据库是否允许保存长幼关系"""
        import sqlite3

        conn = None
        try:
            conn = sqlite3.connect(self.db.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='relationships'")
            row = cursor.fetchone()
            if not row or not row[0]:
                return True
            ddl = row[0]
            if "CHECK" not in ddl:
                return True
            ordered_tokens = ("长子", "次子", "二子", "三子", "四子", "五子", "幼子",
                              "长女", "次女", "二女", "三女", "四女", "五女", "幼女")
            return any(token in ddl for token in ordered_tokens)
        except Exception:
            return True
        finally:
            if conn:
                conn.close()

    def _ensure_relationship_allows_ordered_children(self):
        """必要时放宽关系类型约束以支持长幼标签"""
        import sqlite3

        conn = None
        try:
            conn = sqlite3.connect(self.db.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='relationships'")
            row = cursor.fetchone()
            if not row or not row[0]:
                return True
            ddl = row[0]
            if "CHECK" not in ddl:
                return True

            ordered_tokens = ("长子", "次子", "二子", "三子", "四子", "五子", "幼子",
                              "长女", "次女", "二女", "三女", "四女", "五女", "幼女")
            if any(token in ddl for token in ordered_tokens):
                return True

            cursor.execute("ALTER TABLE relationships RENAME TO relationships_old")
            cursor.execute(
                """
                CREATE TABLE relationships (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    person_id INTEGER NOT NULL,
                    related_person_id INTEGER NOT NULL,
                    relationship_type TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (person_id) REFERENCES persons (id),
                    FOREIGN KEY (related_person_id) REFERENCES persons (id),
                    UNIQUE(person_id, related_person_id, relationship_type)
                )
                """
            )

            cursor.execute("PRAGMA table_info(relationships_old)")
            old_columns = [row[1] for row in cursor.fetchall()]
            new_columns = ["id", "person_id", "related_person_id", "relationship_type", "created_at"]
            common_columns = [col for col in new_columns if col in old_columns]
            if common_columns:
                cols = ", ".join(common_columns)
                cursor.execute(
                    f"INSERT INTO relationships ({cols}) SELECT {cols} FROM relationships_old"
                )
            cursor.execute("DROP TABLE relationships_old")
            conn.commit()
            print("已放宽关系类型约束，支持长幼排序标注")
            return True
        except Exception as e:
            if conn:
                conn.rollback()
            print(f"放宽关系类型约束失败: {e}")
            return False
        finally:
            if conn:
                conn.close()

    def _replace_child_relation(self, cursor, parent_id, child_id, new_rel_type):
        cursor.execute(
            """
            DELETE FROM relationships
            WHERE person_id = ? AND related_person_id = ?
              AND relationship_type NOT IN ('配偶', '父亲', '母亲')
            """,
            (parent_id, child_id),
        )
        cursor.execute(
            """
            INSERT INTO relationships (person_id, related_person_id, relationship_type)
            VALUES (?, ?, ?)
            """,
            (parent_id, child_id, new_rel_type),
        )
    
    def verify_data_consistency(self):
        """验证数据一致性"""
        try:
            # 获取数据库中的总人数
            db_persons = self.db.get_all_persons()
            db_count = len(db_persons)
            canvas_count = len(self.canvas.nodes)
            
            print(f"数据一致性检查:")
            print(f"  数据库人数: {db_count}")
            print(f"  Canvas节点数: {canvas_count}")
            
            if db_count != canvas_count:
                print(f"  ⚠️  数据不一致！数据库有 {db_count} 人，Canvas有 {canvas_count} 个节点")
                
                # 检查哪些节点没有对应的数据库记录
                missing_in_db = []
                for node in self.canvas.nodes:
                    if not node.person_id:
                        missing_in_db.append(node.name)
                
                if missing_in_db:
                    print(f"  缺失数据库记录的节点: {missing_in_db}")
            else:
                print(f"  ✅ 数据一致")
                
        except Exception as e:
            print(f"数据一致性检查失败: {e}")
    
    def mark_data_changed(self):
        """标记数据已更改"""
        self.data_changed = True
        
        # 更新窗口标题显示未保存状态
        current_title = self.root.title()
        if not current_title.endswith("*"):
            self.root.title(current_title + "*")
    
    def mark_data_saved(self):
        """标记数据已保存"""
        self.data_changed = False
        
        # 更新窗口标题移除未保存标记
        current_title = self.root.title()
        if current_title.endswith("*"):
            self.root.title(current_title[:-1])
    
    def on_closing(self):
        """窗口关闭时的处理"""
        try:
            # 保存窗口几何信息
            geometry = self.root.geometry()
            self.config_manager.set_window_geometry(geometry)
            
            # 保存当前文件路径
            if self.current_file:
                self.config_manager.set_last_opened_file(self.current_file)
            
            # 如果有未保存的更改，执行最后一次保存
            if self.data_changed:
                self.perform_auto_save()
            
        except Exception as e:
            print(f"保存配置失败: {e}")
        
        # 关闭程序
        self.root.destroy()
    
    def update_info_display(self, text):
        """更新信息显示区域（兼容旧版本）"""
        # 清空基本信息行
        for widget in self.basic_info_frame.winfo_children():
            widget.destroy()
        
        # 隐藏详细信息区域
        self._hide_detail_areas()
        
        # 清空生平介绍
        self.biography_text.config(state=tk.NORMAL)
        self.biography_text.delete(1.0, tk.END)
        self.biography_text.insert(1.0, text)
        self.biography_text.config(state=tk.DISABLED)
        
        # 重置肖像
        self.portrait_label.config(text="暂无图片", image="")
        self.portrait_label.image = None
    
    def show_collapse_siblings_dialog(self):
        """显示收起旁支对话框"""
        if not self.canvas.selected_node:
            messagebox.showwarning("警告", "请先选择一个节点")
            return
        
        current_generation = self.canvas.selected_node.level
        current_generation_name = self.canvas.get_generation_name(current_generation)
        
        dialog = tk.Toplevel(self.root)
        dialog.title("收起旁支")
        dialog.geometry("600x400")
        dialog.resizable(True, True)
        dialog.minsize(500, 350)
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 居中显示
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (dialog.winfo_screenheight() // 2) - (400 // 2)
        dialog.geometry(f"600x400+{x}+{y}")
        
        result = [None]
        
        # 主框架
        main_frame = tk.Frame(dialog, padx=25, pady=25)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = tk.Label(main_frame, text="收起旁支", 
                              font=("Microsoft YaHei", 16, "bold"), fg="blue")
        title_label.pack(pady=(0, 15))
        
        # 当前节点信息
        current_info = tk.Label(main_frame, text=f"当前节点：{current_generation_name}", 
                               font=("Microsoft YaHei", 12, "bold"), fg="green")
        current_info.pack(pady=(0, 20))
        
        # 说明文字
        explanation = tk.Label(
            main_frame, 
            text="选择要收起到的代数，将收起该代数及之前的旁支，保留直系路径以及每一代的兄弟节点，便于查看分支结构。",
            font=("Microsoft YaHei", 11), fg="gray", wraplength=500, justify="left"
        )
        explanation.pack(pady=(0, 20))
        
        # 代数选择框架
        choice_frame = tk.Frame(main_frame)
        choice_frame.pack(pady=10)
        
        tk.Label(choice_frame, text="输入代数：", font=("Microsoft YaHei", 12)).pack(side=tk.LEFT, padx=(0, 10))
        
        generation_var = tk.StringVar(value=str(max(0, current_generation - 1)))
        generation_entry = ttk.Entry(choice_frame, textvariable=generation_var, 
                                   font=("Microsoft YaHei", 12), width=10)
        generation_entry.pack(side=tk.LEFT)
        
        # 按钮框架
        button_frame = tk.Frame(main_frame)
        button_frame.pack(pady=30)
        
        def on_confirm():
            value = generation_var.get().strip()
            try:
                target_generation = int(value)
            except ValueError:
                messagebox.showerror("错误", "请输入合法数字")
                return
            if target_generation < 0 or target_generation >= current_generation:
                messagebox.showwarning("警告", f"请输入 0 到 {current_generation - 1} 之间的数字")
                return
            result[0] = target_generation
            dialog.destroy()
        
        def on_cancel():
            result[0] = None
            dialog.destroy()
        
        # 按钮
        ttk.Button(button_frame, text="确定", command=on_confirm, 
                  style="Accent.TButton").pack(side=tk.LEFT, padx=10)
        ttk.Button(button_frame, text="取消", command=on_cancel).pack(side=tk.LEFT, padx=10)
        
        # 等待用户选择
        dialog.wait_window()
        return result[0]
    
    def show_expand_siblings_dialog(self):
        """显示展开旁支对话框"""
        if not self.canvas.selected_node:
            messagebox.showwarning("警告", "请先选择一个节点")
            return
        
        current_generation = self.canvas.selected_node.level
        current_generation_name = self.canvas.get_generation_name(current_generation)
        
        dialog = tk.Toplevel(self.root)
        dialog.title("展开旁支")
        dialog.geometry("600x400")
        dialog.resizable(True, True)
        dialog.minsize(500, 350)
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 居中显示
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (dialog.winfo_screenheight() // 2) - (400 // 2)
        dialog.geometry(f"600x400+{x}+{y}")
        
        result = [None]
        
        # 主框架
        main_frame = tk.Frame(dialog, padx=25, pady=25)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = tk.Label(main_frame, text="展开旁支", 
                              font=("Microsoft YaHei", 16, "bold"), fg="blue")
        title_label.pack(pady=(0, 15))
        
        # 当前节点信息
        current_info = tk.Label(main_frame, text=f"当前节点：{current_generation_name}", 
                               font=("Microsoft YaHei", 12, "bold"), fg="green")
        current_info.pack(pady=(0, 20))
        
        # 说明文字
        explanation = tk.Label(main_frame, 
                              text="选择要展开到的代数，将展开该代数及之前的所有旁支。",
                              font=("Microsoft YaHei", 11), fg="gray", wraplength=500, justify="left")
        explanation.pack(pady=(0, 20))
        
        # 代数选择框架
        choice_frame = tk.Frame(main_frame)
        choice_frame.pack(pady=10)
        
        tk.Label(choice_frame, text="输入代数：", font=("Microsoft YaHei", 12)).pack(side=tk.LEFT, padx=(0, 10))
        
        generation_var = tk.StringVar(value=str(max(0, current_generation - 1)))
        generation_entry = ttk.Entry(choice_frame, textvariable=generation_var, 
                                   font=("Microsoft YaHei", 12), width=10)
        generation_entry.pack(side=tk.LEFT)
        
        # 按钮框架
        button_frame = tk.Frame(main_frame)
        button_frame.pack(pady=30)
        
        def on_confirm():
            value = generation_var.get().strip()
            try:
                target_generation = int(value)
            except ValueError:
                messagebox.showerror("错误", "请输入合法数字")
                return
            if target_generation < 0 or target_generation >= current_generation:
                messagebox.showwarning("警告", f"请输入 0 到 {current_generation - 1} 之间的数字")
                return
            result[0] = target_generation
            dialog.destroy()
        
        def on_cancel():
            result[0] = None
            dialog.destroy()
        
        # 按钮
        ttk.Button(button_frame, text="确定", command=on_confirm, 
                  style="Accent.TButton").pack(side=tk.LEFT, padx=10)
        ttk.Button(button_frame, text="取消", command=on_cancel).pack(side=tk.LEFT, padx=10)
        
        generation_entry.focus_set()
        dialog.bind("<Return>", lambda e: on_confirm())
        dialog.bind("<Escape>", lambda e: on_cancel())
        
        # 等待用户选择
        dialog.wait_window()
        return result[0]
    
    def collapse_siblings_from_current_node(self):
        """收起当前节点的旁支"""
        target_generation = self.show_collapse_siblings_dialog()
        if target_generation is not None:
            self.canvas.collapse_siblings_from_current_node(target_generation)
    
    def expand_siblings_from_current_node(self):
        """展开当前节点的旁支"""
        target_generation = self.show_expand_siblings_dialog()
        if target_generation is not None:
            self.canvas.expand_siblings_from_current_node(target_generation)
    
    def show_node_info(self, node):
        """显示节点的详细信息"""
        if not node:
            self.update_info_display("点击节点查看详细信息")
            return
        
        # 清空基本信息行
        for widget in self.basic_info_frame.winfo_children():
            widget.destroy()
        
        # 从数据库获取人物详细信息
        person_data = self.db.get_person(node.person_id) if node.person_id else None
        
        if not person_data:
            # 如果没有详细信息，显示基本信息
            self._create_basic_info_row(node.name, "未知", "", "", "", "")
            biography_text = f"层级：第{node.level}代\n子节点数：{len(node.children)}\n\n点击 [编辑] 按钮或按 Enter 键添加详细信息"
            # 隐藏肖像和生平介绍区域
            self._hide_detail_areas()
        else:
            # 构建基本信息
            name = person_data.get('name', '未填写')
            gender = person_data.get('gender', '未填写')
            
            # 生卒日期
            birth_year = person_data.get('birth_year')
            birth_month = person_data.get('birth_month')
            birth_day = person_data.get('birth_day')
            death_year = person_data.get('death_year')
            death_month = person_data.get('death_month')
            death_day = person_data.get('death_day')
            
            birth_date = ""
            if birth_year:
                birth_date = f"{birth_year}年"
                if birth_month:
                    birth_date += f"{birth_month}月"
                    if birth_day:
                        birth_date += f"{birth_day}日"
            
            death_date = ""
            if death_year:
                death_date = f"{death_year}年"
                if death_month:
                    death_date += f"{death_month}月"
                    if death_day:
                        death_date += f"{death_day}日"
            
            birth_death = f"{birth_date} - {death_date}" if birth_date or death_date else "未填写"
            
            # 生活地点
            location = person_data.get('location', '未填写')
            
            # 配偶信息
            spouse_info = ""
            if node.spouses:
                spouse_names = [spouse['name'] for spouse in node.spouses]
                spouse_info = ', '.join(spouse_names)
            else:
                spouse_info = "无"
            
            # 子女信息
            children_info = ""
            if node.children:
                children_names = [child.name for child in node.children]
                children_info = ', '.join(children_names)
            else:
                children_info = "无"
            
            # 创建基本信息行
            self._create_basic_info_row(name, gender, birth_death, location, spouse_info, children_info)
            
            # 检查是否有肖像和生平介绍
            portrait_url = person_data.get('portrait_url', '') or ''
            biography = person_data.get('biography', '') or ''
            has_portrait = bool(portrait_url.strip())
            has_biography = bool(biography.strip()) or person_data.get('talented', False)
            
            if has_portrait or has_biography:
                # 显示详细信息区域
                self._show_detail_areas()
                
                # 构建生平介绍
                biography_text = ""
                if person_data.get('talented'):
                    biography_text += "荣誉：本村才俊\n\n"
                
                if biography:
                    biography_text += f"生平简介：\n{biography}\n"
                else:
                    biography_text += "暂无生平介绍"
                
                # 处理肖像图片
                self._load_portrait(portrait_url)
                
                # 更新生平介绍
                self.biography_text.config(state=tk.NORMAL)
                self.biography_text.delete(1.0, tk.END)
                self.biography_text.insert(1.0, biography_text)
                self.biography_text.config(state=tk.DISABLED)
            else:
                # 隐藏详细信息区域
                self._hide_detail_areas()
    
    def _create_basic_info_row(self, name, gender, birth_death, location, spouse, children):
        """创建基本信息行"""
        # 姓名
        name_label = ttk.Label(self.basic_info_frame, text=f"姓名：{name}", font=("Microsoft YaHei", 10, "bold"))
        name_label.pack(side=tk.LEFT, padx=(0, 20))
        
        # 性别
        gender_label = ttk.Label(self.basic_info_frame, text=f"性别：{gender}")
        gender_label.pack(side=tk.LEFT, padx=(0, 20))
        
        # 生卒
        birth_label = ttk.Label(self.basic_info_frame, text=f"生卒：{birth_death}")
        birth_label.pack(side=tk.LEFT, padx=(0, 20))
        
        # 生活地
        location_label = ttk.Label(self.basic_info_frame, text=f"生活地：{location}")
        location_label.pack(side=tk.LEFT, padx=(0, 20))
        
        # 配偶
        spouse_label = ttk.Label(self.basic_info_frame, text=f"配偶：{spouse}")
        spouse_label.pack(side=tk.LEFT, padx=(0, 20))
        
        # 子女
        children_label = ttk.Label(self.basic_info_frame, text=f"子女：{children}")
        children_label.pack(side=tk.LEFT)
    
    def _load_portrait(self, portrait_url):
        """加载肖像图片"""
        print(f"尝试加载肖像图片: {portrait_url}")  # 调试信息
        
        if not portrait_url:
            self.portrait_label.config(text="暂无图片", image="")
            self.portrait_label.image = None
            return
        
        try:
            # 尝试加载图片
            from PIL import Image, ImageTk
            from portrait_utils import get_portrait_absolute_path
            
            # 将相对路径转换为绝对路径
            absolute_path = get_portrait_absolute_path(portrait_url)
            
            print(f"检查文件路径: {portrait_url}")  # 调试信息
            print(f"绝对路径: {absolute_path}")  # 调试信息
            
            if absolute_path and os.path.exists(absolute_path):
                # 本地文件
                print("开始加载图片...")  # 调试信息
                image = Image.open(absolute_path)
                print(f"原始图片尺寸: {image.size}")  # 调试信息
            else:
                # 文件不存在，显示路径
                self.portrait_label.config(text=f"图片路径：\n{portrait_url}\n(文件不存在)", image="")
                self.portrait_label.image = None
                return
            
            # 调整图片大小以适应显示区域
            # 按宽度填满肖像框
            max_width = 300  # 肖像框宽度
            max_height = 200  # 肖像框高度
            
            # 按宽度填满，计算缩放比例
            scale_ratio = max_width / image.width
            
            new_width = int(image.width * scale_ratio)
            new_height = int(image.height * scale_ratio)
            
            print(f"缩放比例: {scale_ratio}, 新尺寸: {new_width}x{new_height}")  # 调试信息
            
            # 调整图片大小
            image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # 转换为Tkinter可用的格式
            photo = ImageTk.PhotoImage(image)
            print("图片转换成功")  # 调试信息
            
            # 显示图片
            self.portrait_label.config(image=photo, text="")
            self.portrait_label.image = photo  # 保持引用防止被垃圾回收
            print("图片显示成功")  # 调试信息
            
        except ImportError as e:
            # PIL未安装，显示提示信息
            print(f"PIL导入错误: {e}")  # 调试信息
            self.portrait_label.config(text="需要安装PIL库\n来显示图片", image="")
            self.portrait_label.image = None
        except Exception as e:
            # 其他错误，显示错误信息
            print(f"图片加载错误: {e}")  # 调试信息
            self.portrait_label.config(text=f"图片加载失败：\n{str(e)}", image="")
            self.portrait_label.image = None
    
    def _show_detail_areas(self):
        """显示详细信息区域（肖像和生平介绍）"""
        self.detail_frame.pack(fill=tk.BOTH, expand=True)
        self.portrait_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        self.biography_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    
    def _hide_detail_areas(self):
        """隐藏详细信息区域（肖像和生平介绍）"""
        self.detail_frame.pack_forget()
        self.portrait_frame.pack_forget()
        self.biography_frame.pack_forget()
    
    
    def open_village_form(self):
        try:
            from village_form import VillageForm
        except Exception:
            # 相对导入兜底
            from .village_form import VillageForm  # type: ignore
        form = VillageForm(self.root, self.db)
        result = form.show()
        if result:
            self.status_bar.config(text=f"✅ 已保存村落信息：{result.get('name')}")
    
    def get_or_create_village(self, location):
        """获取或创建村落记录"""
        try:
            # 首先尝试查找现有村落
            village = self.db.get_village_by_name(location)
            if village:
                return village['id']
            
            # 如果不存在，创建新的村落记录
            village_id = self.db.add_village(name=location)
            print(f"已创建新村落: {location} (ID: {village_id})")
            return village_id
            
        except Exception as e:
            print(f"处理村落信息失败: {e}")
            return None

    def create_tooltip(self, widget, text):
        """创建工具提示"""
        def on_enter(event):
            tooltip = tk.Toplevel()
            tooltip.wm_overrideredirect(True)
            tooltip.wm_geometry(f"+{event.x_root+10}+{event.y_root+10}")
            
            label = tk.Label(tooltip, text=text, justify=tk.LEFT,
                           background="#ffffe0", relief=tk.SOLID, borderwidth=1,
                           font=("Arial", 9))
            label.pack(ipadx=1)
            
            widget.tooltip = tooltip
            
        def on_leave(event):
            if hasattr(widget, 'tooltip'):
                widget.tooltip.destroy()
                del widget.tooltip
                
        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    def open_village_edit_dialog(self):
        """打开村落编辑对话框"""
        try:
            from village_form import VillageEditDialog
            dialog = VillageEditDialog(self.root, self.db)
            dialog.show()
        except Exception as e:
            messagebox.showerror("错误", f"打开村落编辑对话框失败：{str(e)}")
    

    def split_branch_with_lineage(self):
        """拆分当前节点，携带父辈旁支（遵循“收起旁支”视图）"""
        if not self.canvas.selected_node:
            messagebox.showwarning("提示", "请先选择要拆分的节点")
            return
        
        # 选择保留的父辈代数（沿用收起旁支的交互）
        target_generation = self.show_collapse_siblings_dialog()
        if target_generation is None:
            return
        
        file_path = filedialog.asksaveasfilename(
            title="保存拆分（含父辈旁支）",
            defaultextension=".db",
            filetypes=[
                ("数据库文件", "*.db"),
                ("JSON文件", "*.json"),
                ("所有文件", "*.*")
            ]
        )
        if not file_path:
            return
        
        try:
            if file_path.lower().endswith('.db'):
                node_count = self.save_lineage_view_to_database(target_generation, file_path)
                messagebox.showinfo("成功", f"视图已保存为数据库文件：\n{file_path}\n\n包含 {node_count} 个节点")
            else:
                lineage_data = self.export_lineage_view_data(target_generation)
                if not lineage_data:
                    messagebox.showwarning("提示", "没有可导出的节点")
                    return
                visible_nodes = self.collect_lineage_view_nodes(target_generation)
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(lineage_data, f, ensure_ascii=False, indent=2)
                messagebox.showinfo("成功", f"视图已保存为JSON文件：\n{file_path}\n\n包含 {len(visible_nodes)} 个节点")
        except Exception as e:
            messagebox.showerror("错误", f"保存拆分文件失败：{str(e)}")

    def split_branch_by_village(self):
        """按村落拆分族谱"""
        villages = self.db.list_villages()
        if not villages:
            messagebox.showwarning("提示", "当前数据库没有村落信息")
            return

        selected_village = self.show_village_split_dialog(villages)
        if not selected_village:
            return

        village_name = selected_village.get("name")
        if not village_name:
            messagebox.showwarning("提示", "选中的村落名称为空")
            return

        file_path = filedialog.asksaveasfilename(
            title="保存村落拆分文件",
            defaultextension=".db",
            initialfile=f"{village_name}",
            filetypes=[
                ("数据库文件", "*.db"),
                ("JSON文件", "*.json"),
                ("所有文件", "*.*")
            ]
        )
        if not file_path:
            return

        try:
            if file_path.lower().endswith(".db"):
                node_count = self.save_village_split_to_database(village_name, file_path)
                messagebox.showinfo(
                    "成功",
                    f"村落拆分已保存为数据库文件：\n{file_path}\n\n包含 {node_count} 个节点"
                )
            else:
                village_data = self.export_village_split_data(village_name)
                if not village_data:
                    messagebox.showwarning("提示", "没有可导出的节点")
                    return
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(village_data, f, ensure_ascii=False, indent=2)
                node_count = self.count_nodes_in_data(village_data)
                messagebox.showinfo(
                    "成功",
                    f"村落拆分已保存为JSON文件：\n{file_path}\n\n包含 {node_count} 个节点"
                )
        except Exception as e:
            messagebox.showerror("错误", f"保存村落拆分文件失败：{str(e)}")

    def _get_person_location(self, person_id):
        """获取人物村落名称"""
        if not person_id:
            return None
        person_data = self.db.get_person(person_id)
        if not person_data:
            return None
        return person_data.get("location")

    def collect_village_branch_nodes(self, node, village_name):
        """收集属于指定村落的节点（含匹配节点的后代）"""
        nodes = []
        node_location = self._get_person_location(node.person_id)
        matched = node_location == village_name

        if matched:
            nodes.append(node)
            for child in node.children:
                nodes.extend(self.collect_branch_nodes(child))
            return nodes

        for child in node.children:
            nodes.extend(self.collect_village_branch_nodes(child, village_name))
        return nodes

    def export_village_split_data(self, village_name):
        """导出村落拆分数据（用于JSON）"""
        selected_nodes = self.collect_village_branch_nodes(self.canvas.root_node, village_name)
        if not selected_nodes:
            return None

        selected_set = set(selected_nodes)

        def export_node(node):
            data = {
                "name": node.name,
                "person_id": node.person_id,
                "level": node.level,
                "spouses": node.spouses.copy(),
                "children": []
            }

            if node.person_id:
                person_data = self.canvas.db.get_person(node.person_id)
                if person_data:
                    data["person_data"] = person_data

            for child in node.children:
                if child in selected_set:
                    child_data = export_node(child)
                    data["children"].append(child_data)

            return data

        selected_roots = [n for n in selected_nodes if n.parent not in selected_set]
        if len(selected_roots) == 1:
            return export_node(selected_roots[0])

        pseudo_root = {
            "name": f"{village_name}（村落拆分）",
            "person_id": None,
            "level": 0,
            "spouses": [],
            "children": []
        }
        for root in selected_roots:
            pseudo_root["children"].append(export_node(root))

        return pseudo_root

    def save_village_split_to_database(self, village_name, file_path):
        """将村落拆分保存为数据库文件"""
        import sqlite3
        import os

        selected_nodes = self.collect_village_branch_nodes(self.canvas.root_node, village_name)
        if not selected_nodes:
            return 0

        selected_set = set(selected_nodes)
        selected_roots = [n for n in selected_nodes if n.parent not in selected_set]
        use_pseudo_root = len(selected_roots) > 1

        # 如果文件已存在，先删除
        if os.path.exists(file_path):
            os.remove(file_path)

        conn = sqlite3.connect(file_path)
        cursor = conn.cursor()

        # 创建表结构（保持与拆分分支一致）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS persons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                gender TEXT,
                talented INTEGER DEFAULT 0,
                birth_year INTEGER,
                birth_month INTEGER,
                birth_day INTEGER,
                death_year INTEGER,
                death_month INTEGER,
                death_day INTEGER,
                location TEXT,
                biography TEXT,
                portrait_url TEXT,
                tree_level INTEGER DEFAULT 0,
                tree_order INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS relationships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id INTEGER NOT NULL,
                related_person_id INTEGER NOT NULL,
                relationship_type TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (person_id) REFERENCES persons (id),
                FOREIGN KEY (related_person_id) REFERENCES persons (id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS villages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                latitude REAL,
                longitude REAL,
                population INTEGER,
                origin TEXT,
                introduction TEXT,
                image_url TEXT,
                color TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        selected_person_ids = [node.person_id for node in selected_nodes if node.person_id]
        spouse_ids = set()
        for pid in selected_person_ids:
            for rel in self.db.get_relationships(pid):
                if rel["relationship_type"] == "配偶":
                    spouse_ids.add(rel["related_person_id"])

        all_person_ids = []
        seen = set()
        for pid in selected_person_ids + list(spouse_ids):
            if pid and pid not in seen:
                seen.add(pid)
                all_person_ids.append(pid)

        # 创建ID映射（原ID -> 新ID）
        id_mapping: Dict[int, int] = {}
        new_id = 1
        pseudo_root_id = None
        if use_pseudo_root:
            pseudo_root_id = new_id
            cursor.execute("""
                INSERT INTO persons (id, name, gender, talented, birth_year, birth_month, birth_day,
                                   death_year, death_month, death_day, location, biography,
                                   portrait_url, tree_level, tree_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                pseudo_root_id,
                f"{village_name}（村落拆分）",
                None,
                0,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                None,
                0,
                -1
            ))
            new_id += 1

        for pid in all_person_ids:
            person_data = self.db.get_person(pid)
            if not person_data:
                continue
            cursor.execute("""
                INSERT INTO persons (id, name, gender, talented, birth_year, birth_month, birth_day,
                                   death_year, death_month, death_day, location, biography,
                                   portrait_url, tree_level, tree_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                new_id,
                person_data["name"],
                person_data["gender"],
                person_data.get("talented", 0),
                person_data["birth_year"],
                person_data["birth_month"],
                person_data["birth_day"],
                person_data["death_year"],
                person_data["death_month"],
                person_data["death_day"],
                person_data["location"],
                person_data["biography"],
                person_data["portrait_url"],
                person_data.get("tree_level", 0),
                person_data.get("tree_order", 0)
                ))
            id_mapping[pid] = new_id
            new_id += 1

        # 插入关系（仅保留映射内的关系，包含配偶）
        for pid in all_person_ids:
            if pid not in id_mapping:
                continue
            new_person_id = id_mapping[pid]
            relationships = self.db.get_relationships(pid)
            for rel in relationships:
                related_id = rel["related_person_id"]
                if related_id in id_mapping:
                    cursor.execute("""
                        INSERT INTO relationships (person_id, related_person_id, relationship_type)
                        VALUES (?, ?, ?)
                    """, (new_person_id, id_mapping[related_id], rel["relationship_type"]))

        if use_pseudo_root and pseudo_root_id:
            for root_node in selected_roots:
                root_pid = root_node.person_id
                if not root_pid or root_pid not in id_mapping:
                    continue
                child_id = id_mapping[root_pid]
                cursor.execute("""
                    INSERT INTO relationships (person_id, related_person_id, relationship_type)
                    VALUES (?, ?, ?)
                """, (child_id, pseudo_root_id, "父亲"))
                root_person = self.db.get_person(root_pid) or {}
                child_rel = "女儿" if root_person.get("gender") == "女" else "儿子"
                cursor.execute("""
                    INSERT INTO relationships (person_id, related_person_id, relationship_type)
                    VALUES (?, ?, ?)
                """, (pseudo_root_id, child_id, child_rel))

        # 插入村落数据（只保存分支中使用的村落）
        used_villages = set()
        for node in selected_nodes:
            if node.person_id:
                person_data = self.db.get_person(node.person_id)
                if person_data and person_data.get("location"):
                    used_villages.add(person_data["location"])

        for village_name in used_villages:
            village_data = self.db.get_village_by_name(village_name)
            if village_data:
                cursor.execute("""
                    INSERT INTO villages (name, latitude, longitude, population, origin,
                                       introduction, image_url, color)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    village_data["name"],
                    village_data.get("latitude"),
                    village_data.get("longitude"),
                    village_data.get("population"),
                    village_data.get("origin"),
                    village_data.get("introduction"),
                    village_data.get("image_url"),
                    village_data.get("color")
                ))

        conn.commit()
        conn.close()
        return len(selected_nodes)

    def show_village_split_dialog(self, villages):
        """显示村落拆分选择对话框"""
        dialog = tk.Toplevel(self.root)
        dialog.title("村落拆分")
        dialog.geometry("650x500")
        dialog.resizable(True, True)
        dialog.minsize(550, 400)
        dialog.transient(self.root)
        dialog.grab_set()

        # 居中显示
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (650 // 2)
        y = (dialog.winfo_screenheight() // 2) - (500 // 2)
        dialog.geometry(f"650x500+{x}+{y}")

        result = {"village": None}

        main_frame = tk.Frame(dialog, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        title_label = tk.Label(main_frame, text="选择要拆分的村落",
                               font=("Microsoft YaHei", 14, "bold"))
        title_label.pack(pady=(0, 15))

        search_frame = tk.Frame(main_frame)
        search_frame.pack(fill=tk.X, pady=(0, 10))
        tk.Label(search_frame, text="搜索:", font=("Microsoft YaHei", 11)).pack(side=tk.LEFT)
        search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=search_var, width=25)
        search_entry.pack(side=tk.LEFT, padx=(8, 0))

        list_frame = tk.Frame(main_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 10))
        listbox = tk.Listbox(list_frame, font=("Microsoft YaHei", 10))
        scrollbar = tk.Scrollbar(list_frame, orient=tk.VERTICAL, command=listbox.yview)
        listbox.configure(yscrollcommand=scrollbar.set)
        listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        villages_sorted = sorted(villages, key=lambda v: v.get("name", ""))

        def refresh_listbox(filter_text=""):
            listbox.delete(0, tk.END)
            for village in villages_sorted:
                name = village.get("name") or ""
                if filter_text and filter_text not in name:
                    continue
                display = name
                listbox.insert(tk.END, display)

        def on_search(*_):
            refresh_listbox(search_var.get().strip())

        def on_confirm():
            selection = listbox.curselection()
            if not selection:
                messagebox.showwarning("提示", "请先选择一个村落")
                return
            selected_name = listbox.get(selection[0])
            for village in villages_sorted:
                if village.get("name") == selected_name:
                    result["village"] = village
                    break
            dialog.destroy()

        def on_cancel():
            dialog.destroy()

        refresh_listbox()
        search_var.trace_add("write", on_search)

        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        btn_container = tk.Frame(button_frame)
        btn_container.pack(side=tk.RIGHT)
        tk.Button(btn_container, text="确定", command=on_confirm,
                 font=("Microsoft YaHei", 11), width=10,
                 bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=(0, 10))
        tk.Button(btn_container, text="取消", command=on_cancel,
                 font=("Microsoft YaHei", 11), width=10,
                 bg="#f44336", fg="white").pack(side=tk.LEFT)

        search_entry.focus_set()
        dialog.bind("<Return>", lambda e: on_confirm())
        dialog.bind("<Escape>", lambda e: on_cancel())

        dialog.wait_window()
        return result["village"]

    def _build_lineage_retained_sets(self, target_generation):
        """构建拆分视图的直系与保留节点集合"""
        direct_line = self.canvas.get_direct_line_path(self.canvas.selected_node)
        direct_line_set = set(direct_line)
        retained_nodes = set()
        for ancestor in direct_line:
            retained_nodes.add(ancestor)
            if ancestor.parent:
                for sibling in ancestor.parent.children:
                    retained_nodes.add(sibling)
        return direct_line_set, retained_nodes

    def collect_lineage_view_nodes(self, target_generation):
        """按“收起旁支”规则收集可见节点"""
        if not self.canvas.selected_node:
            return []
        
        direct_line_set, retained_nodes = self._build_lineage_retained_sets(target_generation)
        visible_nodes = []
        
        def traverse(node):
            # 跳过被收起的旁支
            if node.level <= target_generation and node not in retained_nodes:
                return
            
            visible_nodes.append(node)
            
            # 非直系兄弟节点只保留自己，不展开子树
            if node.level <= target_generation and node in retained_nodes and node not in direct_line_set:
                return
            
            # 直系保持展开，其余节点遵循自身的expanded状态
            expand_children = True if node in direct_line_set else node.expanded
            if expand_children:
                for child in node.children:
                    traverse(child)
        
        traverse(self.canvas.root_node)
        return visible_nodes

    def export_lineage_view_data(self, target_generation):
        """导出“收起旁支”后的视图数据（用于JSON）"""
        if not self.canvas.selected_node:
            return None
        
        direct_line_set, retained_nodes = self._build_lineage_retained_sets(target_generation)
        
        def export_node(node):
            if node.level <= target_generation and node not in retained_nodes:
                return None
            
            data = {
                'name': node.name,
                'person_id': node.person_id,
                'level': node.level,
                'spouses': node.spouses.copy(),
                'children': []
            }
            
            if node.person_id:
                person_data = self.canvas.db.get_person(node.person_id)
                if person_data:
                    data['person_data'] = person_data
            
            # 非直系兄弟节点只保留自己
            if node.level <= target_generation and node in retained_nodes and node not in direct_line_set:
                return data
            
            # 直系保持展开，其余节点遵循自身expanded状态
            expand_children = True if node in direct_line_set else node.expanded
            if expand_children:
                for child in node.children:
                    child_data = export_node(child)
                    if child_data:
                        data['children'].append(child_data)
            
            return data
        
        return export_node(self.canvas.root_node)

    def save_lineage_view_to_database(self, target_generation, file_path):
        """将“收起旁支”视图保存为数据库文件"""
        import sqlite3
        import os
        
        visible_nodes = self.collect_lineage_view_nodes(target_generation)
        if not visible_nodes:
            return 0
        
        # 如果文件已存在，先删除
        if os.path.exists(file_path):
            os.remove(file_path)
        
        conn = sqlite3.connect(file_path)
        cursor = conn.cursor()
        
        # 创建表结构（保持与拆分分支一致）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS persons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                gender TEXT,
                talented INTEGER DEFAULT 0,
                birth_year INTEGER,
                birth_month INTEGER,
                birth_day INTEGER,
                death_year INTEGER,
                death_month INTEGER,
                death_day INTEGER,
                location TEXT,
                biography TEXT,
                portrait_url TEXT,
                tree_level INTEGER DEFAULT 0,
                tree_order INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS relationships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id INTEGER NOT NULL,
                related_person_id INTEGER NOT NULL,
                relationship_type TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (person_id) REFERENCES persons (id),
                FOREIGN KEY (related_person_id) REFERENCES persons (id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS villages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                latitude REAL,
                longitude REAL,
                population INTEGER,
                origin TEXT,
                introduction TEXT,
                image_url TEXT,
                color TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        visible_person_ids = [node.person_id for node in visible_nodes if node.person_id]
        spouse_ids = set()
        for pid in visible_person_ids:
            for rel in self.db.get_relationships(pid):
                if rel["relationship_type"] == "配偶":
                    spouse_ids.add(rel["related_person_id"])

        all_person_ids = []
        seen = set()
        for pid in visible_person_ids + list(spouse_ids):
            if pid and pid not in seen:
                seen.add(pid)
                all_person_ids.append(pid)

        # 创建ID映射（原ID -> 新ID）
        id_mapping = {}
        new_id = 1
        
        for pid in all_person_ids:
            person_data = self.db.get_person(pid)
            if person_data:
                cursor.execute("""
                    INSERT INTO persons (id, name, gender, talented, birth_year, birth_month, birth_day,
                                       death_year, death_month, death_day, location, biography, 
                                       portrait_url, tree_level, tree_order)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    new_id,
                    person_data['name'],
                    person_data['gender'],
                    person_data.get('talented', 0),
                    person_data['birth_year'],
                    person_data['birth_month'],
                    person_data['birth_day'],
                    person_data['death_year'],
                    person_data['death_month'],
                    person_data['death_day'],
                    person_data['location'],
                    person_data['biography'],
                    person_data['portrait_url'],
                    person_data.get('tree_level', 0),
                    person_data.get('tree_order', 0)
                ))
                id_mapping[pid] = new_id
                new_id += 1
        
        # 插入关系（仅保留映射内的关系，包含配偶）
        for pid in all_person_ids:
            if pid not in id_mapping:
                continue
            new_person_id = id_mapping[pid]
            relationships = self.db.get_relationships(pid)
            for rel in relationships:
                related_id = rel['related_person_id']
                if related_id in id_mapping:
                    cursor.execute("""
                        INSERT INTO relationships (person_id, related_person_id, relationship_type)
                        VALUES (?, ?, ?)
                    """, (new_person_id, id_mapping[related_id], rel['relationship_type']))
        
        # 插入村落数据（只保存视图中使用的村落）
        used_villages = set()
        for node in visible_nodes:
            if node.person_id:
                person_data = self.db.get_person(node.person_id)
                if person_data and person_data.get('location'):
                    used_villages.add(person_data['location'])
        
        for village_name in used_villages:
            village_data = self.db.get_village_by_name(village_name)
            if village_data:
                cursor.execute("""
                    INSERT INTO villages (name, latitude, longitude, population, origin, 
                                       introduction, image_url, color)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    village_data['name'],
                    village_data.get('latitude'),
                    village_data.get('longitude'),
                    village_data.get('population'),
                    village_data.get('origin'),
                    village_data.get('introduction'),
                    village_data.get('image_url'),
                    village_data.get('color')
                ))
        
        conn.commit()
        conn.close()
        return len(visible_nodes)

    def split_branch(self):
        """拆分分支功能"""
        if not self.canvas.selected_node:
            messagebox.showwarning("提示", "请先选择要拆分的节点")
            return
        
        node = self.canvas.selected_node
        if not node.children:
            messagebox.showwarning("提示", "所选节点没有子节点，无法拆分")
            return
        
        # 询问保存文件类型和路径
        file_path = filedialog.asksaveasfilename(
            title="保存分支文件",
            defaultextension=".db",
            filetypes=[
                ("数据库文件", "*.db"),
                ("JSON文件", "*.json"), 
                ("所有文件", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            # 根据文件扩展名选择保存方式
            if file_path.lower().endswith('.db'):
                # 保存为数据库文件
                self.save_branch_to_database(node, file_path)
            else:
                # 保存为JSON文件
                branch_data = self.export_branch_data(node)
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(branch_data, f, ensure_ascii=False, indent=2)
                messagebox.showinfo("成功", f"分支已保存到：{file_path}\n\n包含 {self.count_nodes_in_branch(node)} 个节点")
            
        except Exception as e:
            messagebox.showerror("错误", f"保存分支文件失败：{str(e)}")
    
    def save_branch_to_database(self, node, file_path):
        """将分支保存为数据库文件"""
        import sqlite3
        import os
        
        try:
            # 如果文件已存在，先删除
            if os.path.exists(file_path):
                os.remove(file_path)
            
            # 创建新的数据库文件
            conn = sqlite3.connect(file_path)
            cursor = conn.cursor()
            
            # 创建表结构（复制当前数据库的表结构）
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS persons (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    gender TEXT,
                    talented INTEGER DEFAULT 0,
                    birth_year INTEGER,
                    birth_month INTEGER,
                    birth_day INTEGER,
                    death_year INTEGER,
                    death_month INTEGER,
                    death_day INTEGER,
                    location TEXT,
                    biography TEXT,
                    portrait_url TEXT,
                    tree_level INTEGER DEFAULT 0,
                    tree_order INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS relationships (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    person_id INTEGER NOT NULL,
                    related_person_id INTEGER NOT NULL,
                    relationship_type TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (person_id) REFERENCES persons (id),
                    FOREIGN KEY (related_person_id) REFERENCES persons (id)
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS villages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    latitude REAL,
                    longitude REAL,
                    population INTEGER,
                    origin TEXT,
                    introduction TEXT,
                    image_url TEXT,
                    color TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 收集分支中的所有节点
            branch_nodes = self.collect_branch_nodes(node)
            
            # 先收集分支人物及其配偶
            branch_person_ids = [n.person_id for n in branch_nodes if n.person_id]
            spouse_ids = set()
            for pid in branch_person_ids:
                for rel in self.db.get_relationships(pid):
                    if rel["relationship_type"] == "配偶":
                        spouse_ids.add(rel["related_person_id"])
            all_person_ids = []
            seen = set()
            for pid in branch_person_ids + list(spouse_ids):
                if pid and pid not in seen:
                    seen.add(pid)
                    all_person_ids.append(pid)

            # 创建ID映射（原ID -> 新ID），先插入人物
            id_mapping: Dict[int, int] = {}
            new_id = 1
            for pid in all_person_ids:
                person_data = self.db.get_person(pid)
                if not person_data:
                    continue
                cursor.execute("""
                    INSERT INTO persons (id, name, gender, talented, birth_year, birth_month, birth_day,
                                       death_year, death_month, death_day, location, biography, 
                                       portrait_url, tree_level, tree_order)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    new_id,
                    person_data['name'],
                    person_data['gender'],
                    person_data.get('talented', 0),
                    person_data['birth_year'],
                    person_data['birth_month'],
                    person_data['birth_day'],
                    person_data['death_year'],
                    person_data['death_month'],
                    person_data['death_day'],
                    person_data['location'],
                    person_data['biography'],
                    person_data['portrait_url'],
                    person_data.get('tree_level', 0),
                    person_data.get('tree_order', 0)
                ))
                id_mapping[pid] = new_id
                new_id += 1
            
            # 插入关系数据（只要两端在映射中，包含配偶关系）
            for pid in all_person_ids:
                if pid not in id_mapping:
                    continue
                new_person_id = id_mapping[pid]
                relationships = self.db.get_relationships(pid)
                for rel in relationships:
                    related_id = rel['related_person_id']
                    if related_id in id_mapping:
                        cursor.execute("""
                            INSERT INTO relationships (person_id, related_person_id, relationship_type)
                            VALUES (?, ?, ?)
                        """, (new_person_id, id_mapping[related_id], rel['relationship_type']))
            
            # 插入村落数据（只保存分支中使用的村落）
            used_villages = set()
            for branch_node in branch_nodes:
                if branch_node.person_id:
                    person_data = self.db.get_person(branch_node.person_id)
                    if person_data and person_data.get('location'):
                        used_villages.add(person_data['location'])
            
            for village_name in used_villages:
                village_data = self.db.get_village_by_name(village_name)
                if village_data:
                    cursor.execute("""
                        INSERT INTO villages (name, latitude, longitude, population, origin, 
                                           introduction, image_url, color)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        village_data['name'],
                        village_data.get('latitude'),
                        village_data.get('longitude'),
                        village_data.get('population'),
                        village_data.get('origin'),
                        village_data.get('introduction'),
                        village_data.get('image_url'),
                        village_data.get('color')
                    ))
            
            conn.commit()
            conn.close()
            
            messagebox.showinfo("成功", f"分支已保存为数据库文件：{file_path}\n\n包含 {len(branch_nodes)} 个节点")
            
        except Exception as e:
            if 'conn' in locals():
                conn.close()
            raise e
    
    def collect_branch_nodes(self, root_node):
        """收集分支中的所有节点（递归）"""
        nodes = [root_node]
        for child in root_node.children:
            nodes.extend(self.collect_branch_nodes(child))
        return nodes
    
    def load_branch_from_database(self, db_path):
        """从数据库文件读取分支数据并转换为JSON格式"""
        import sqlite3
        
        try:
            # 连接到数据库文件
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row  # 允许通过列名访问
            cursor = conn.cursor()
            
            # 获取所有人物数据
            cursor.execute("""
                SELECT id, name, gender, talented, 
                       birth_year, birth_month, birth_day,
                       death_year, death_month, death_day,
                       location, biography, portrait_url, tree_level, tree_order
                FROM persons
                ORDER BY tree_level, tree_order
            """)
            persons_rows = cursor.fetchall()
            
            # 获取所有关系数据
            cursor.execute("""
                SELECT person_id, related_person_id, relationship_type
                FROM relationships
            """)
            relationships_rows = cursor.fetchall()
            
            conn.close()
            
            if not persons_rows:
                messagebox.showerror("错误", "数据库文件中没有人物数据")
                return None
            
            # 构建人物ID映射（数据库ID -> 新ID）
            person_dict = {}
            id_mapping = {}
            
            for row in persons_rows:
                old_id = row['id']
                person_data = {
                    'id': old_id,
                    'name': row['name'],
                    'gender': row['gender'],
                    'talented': row['talented'] if row['talented'] else 0,
                    'birth_year': row['birth_year'],
                    'birth_month': row['birth_month'],
                    'birth_day': row['birth_day'],
                    'death_year': row['death_year'],
                    'death_month': row['death_month'],
                    'death_day': row['death_day'],
                    'location': row['location'],
                    'biography': row['biography'],
                    'portrait_url': row['portrait_url'],
                    'tree_level': row['tree_level'],
                    'tree_order': row['tree_order']
                }
                person_dict[old_id] = person_data
                id_mapping[old_id] = old_id
            
            # 构建关系映射
            relationships_map = {}
            spouse_map = {}
            parent_map = {}
            
            for row in relationships_rows:
                person_id = row['person_id']
                related_id = row['related_person_id']
                rel_type = row['relationship_type']
                
                if person_id not in relationships_map:
                    relationships_map[person_id] = []
                relationships_map[person_id].append({
                    'related_person_id': related_id,
                    'relationship_type': rel_type
                })
                
                # 建立配偶关系映射
                if rel_type == '配偶':
                    if person_id not in spouse_map:
                        spouse_map[person_id] = []
                    spouse_map[person_id].append(related_id)
                
                # 建立父子关系映射
                if is_child_relationship(rel_type):
                    if person_id not in parent_map:
                        parent_map[person_id] = []
                    parent_map[person_id].append(related_id)
            
            # 查找根节点（tree_level最小且没有父节点的）
            root_candidates = []
            for person_id, person_data in person_dict.items():
                # 检查是否有人指向此人为儿子/女儿
                has_parent = False
                for pid, rels in relationships_map.items():
                    for rel in rels:
                        if rel['related_person_id'] == person_id and is_child_relationship(rel['relationship_type']):
                            has_parent = True
                            break
                    if has_parent:
                        break
                
                if not has_parent:
                    root_candidates.append((person_data['tree_level'], person_id, person_data))
            
            if not root_candidates:
                messagebox.showerror("错误", "无法找到根节点（没有父节点的人物）")
                return None
            
            # 选择tree_level最小的作为根节点
            root_candidates.sort(key=lambda x: x[0])
            root_id = root_candidates[0][1]
            root_person = root_candidates[0][2]
            
            # 递归构建树形结构
            def build_tree_node(person_id):
                person = person_dict.get(person_id)
                if not person:
                    return None
                
                node = {
                    'id': person['id'],
                    'name': person['name'],
                    'gender': person['gender'],
                    'talented': person['talented'],
                    'birth_year': person['birth_year'],
                    'birth_month': person['birth_month'],
                    'birth_day': person['birth_day'],
                    'death_year': person['death_year'],
                    'death_month': person['death_month'],
                    'death_day': person['death_day'],
                    'location': person['location'],
                    'biography': person['biography'],
                    'portrait_url': person['portrait_url'],
                    'tree_level': person['tree_level'],
                    'tree_order': person['tree_order'],
                    'children': [],
                    'spouses': []
                }
                
                # 添加配偶信息
                if person_id in spouse_map:
                    for spouse_id in spouse_map[person_id]:
                        spouse = person_dict.get(spouse_id)
                        if spouse:
                            spouse_node = {
                                'id': spouse['id'],
                                'name': spouse['name'],
                                'gender': spouse['gender'],
                                'talented': spouse['talented'],
                                'birth_year': spouse['birth_year'],
                                'birth_month': spouse['birth_month'],
                                'birth_day': spouse['birth_day'],
                                'death_year': spouse['death_year'],
                                'death_month': spouse['death_month'],
                                'death_day': spouse['death_day'],
                                'location': spouse['location'],
                                'biography': spouse['biography'],
                                'portrait_url': spouse['portrait_url']
                            }
                            node['spouses'].append(spouse_node)
                
                # 添加子节点
                if person_id in parent_map:
                    for child_id in parent_map[person_id]:
                        child_node = build_tree_node(child_id)
                        if child_node:
                            node['children'].append(child_node)
                
                return node
            
            # 从根节点开始构建树
            branch_data = build_tree_node(root_id)
            
            if not branch_data:
                messagebox.showerror("错误", "构建分支树结构失败")
                return None
            
            return branch_data
            
        except sqlite3.Error as e:
            messagebox.showerror("错误", f"读取数据库文件失败：{str(e)}")
            return None
        except Exception as e:
            messagebox.showerror("错误", f"加载分支数据失败：{str(e)}")
            return None
    
    def connect_branch(self):
        """连接分支功能"""
        if not self.canvas.selected_node:
            messagebox.showwarning("提示", "请先选择要连接分支的节点")
            return
        
        # 选择要导入的分支文件
        file_path = filedialog.askopenfilename(
            title="选择分支文件",
            filetypes=[
                ("所有支持文件", "*.json;*.db"),
                ("JSON文件", "*.json"),
                ("数据库文件", "*.db"),
                ("所有文件", "*.*")
            ]
        )
        
        if not file_path:
            return
        
        try:
            # 根据文件类型读取分支数据
            file_ext = os.path.splitext(file_path)[1].lower()
            
            if file_ext == '.db':
                # 从数据库文件读取数据
                branch_data = self.load_branch_from_database(file_path)
            elif file_ext == '.json':
                # 读取JSON文件
                with open(file_path, 'r', encoding='utf-8') as f:
                    branch_data = json.load(f)
            else:
                messagebox.showerror("错误", "不支持的文件格式，仅支持JSON和数据库(.db)文件")
                return
            
            # 验证文件格式
            if not self.validate_branch_file(branch_data):
                messagebox.showerror("错误", "分支文件格式不正确")
                return
            
            # 检查根节点名称是否匹配
            selected_node = self.canvas.selected_node
            branch_root_name = branch_data.get('name', '')
            
            if selected_node.name != branch_root_name:
                # 询问处理方式
                choice = self.handle_name_mismatch(selected_node.name, branch_root_name)
                if choice == "cancel":
                    return
                elif choice == "new_branch":
                    # 处理新分支情况
                    self.handle_new_branch_connection(branch_data)
                    return
                # choice == "continue" 时继续原有逻辑
            
            # 确认导入
            node_count = self.count_nodes_in_data(branch_data)
            result = messagebox.askyesno(
                "确认连接",
                f"即将导入 {node_count} 个节点到当前位置\n\n"
                f"此操作将会：\n"
                f"1. 更新当前节点的信息\n"
                f"2. 添加所有子节点和关系\n"
                f"3. 更新数据库\n\n"
                f"确认执行吗？"
            )
            
            if result:
                # 执行导入
                self.import_branch_data(selected_node, branch_data)
                messagebox.showinfo("成功", f"分支连接成功！\n已导入 {node_count} 个节点")
                
        except json.JSONDecodeError:
            messagebox.showerror("错误", "分支文件格式错误，无法解析JSON")
        except Exception as e:
            messagebox.showerror("错误", f"连接分支失败：{str(e)}")
    
    def handle_name_mismatch(self, current_name, branch_name):
        """处理名称不匹配的情况"""
        # 创建自定义对话框
        dialog = tk.Toplevel(self)
        dialog.title("名称不匹配处理")
        dialog.geometry("500x400")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()
        
        # 居中显示
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (dialog.winfo_screenheight() // 2) - (400 // 2)
        dialog.geometry(f"500x400+{x}+{y}")
        
        result = {"choice": "cancel"}
        choice_var = tk.StringVar(value="continue")
        
        # 主框架
        main_frame = ttk.Frame(dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="名称不匹配处理", font=("Microsoft YaHei", 14, "bold"))
        title_label.pack(pady=(0, 20))
        
        # 信息显示
        info_frame = ttk.LabelFrame(main_frame, text="当前情况", padding="15")
        info_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(info_frame, text=f"当前选中节点：{current_name}", font=("Microsoft YaHei", 10)).pack(anchor=tk.W)
        ttk.Label(info_frame, text=f"分支根节点：{branch_name}", font=("Microsoft YaHei", 10)).pack(anchor=tk.W)
        
        # 说明文本
        explanation_frame = ttk.LabelFrame(main_frame, text="处理方式说明", padding="15")
        explanation_frame.pack(fill=tk.X, pady=(0, 20))
        
        explanation_text = """由于年代久远，资料丢失，某些族群（分支）已经不知道具体从哪个节点分枝而来。

请选择处理方式："""
        
        ttk.Label(explanation_frame, text=explanation_text, font=("Microsoft YaHei", 9), 
                 foreground="gray").pack(anchor=tk.W)
        
        # 选项框架
        options_frame = ttk.LabelFrame(main_frame, text="选择处理方式", padding="15")
        options_frame.pack(fill=tk.X, pady=(0, 20))
        
        # 选项1：继续连接（更新当前节点）
        option1_frame = ttk.Frame(options_frame)
        option1_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Radiobutton(option1_frame, text="继续连接", value="continue", 
                       variable=choice_var).pack(side=tk.LEFT)
        ttk.Label(option1_frame, text="（使用分支数据更新当前节点）", 
                 font=("Microsoft YaHei", 8), foreground="gray").pack(side=tk.LEFT, padx=(10, 0))
        
        # 选项2：作为新分支
        option2_frame = ttk.Frame(options_frame)
        option2_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Radiobutton(option2_frame, text="作为新分支", value="new_branch", 
                       variable=choice_var).pack(side=tk.LEFT)
        ttk.Label(option2_frame, text="（在族谱下方陈列此族群）", 
                 font=("Microsoft YaHei", 8), foreground="gray").pack(side=tk.LEFT, padx=(10, 0))
        
        # 选项3：取消
        option3_frame = ttk.Frame(options_frame)
        option3_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Radiobutton(option3_frame, text="取消连接", value="cancel", 
                       variable=choice_var).pack(side=tk.LEFT)
        ttk.Label(option3_frame, text="（不进行任何操作）", 
                 font=("Microsoft YaHei", 8), foreground="gray").pack(side=tk.LEFT, padx=(10, 0))
        
        # 按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(20, 0))
        
        def on_ok():
            result["choice"] = choice_var.get()
            dialog.destroy()
        
        def on_cancel():
            result["choice"] = "cancel"
            dialog.destroy()
        
        ttk.Button(button_frame, text="确定", command=on_ok).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="取消", command=on_cancel).pack(side=tk.RIGHT)
        
        # 等待对话框关闭
        dialog.wait_window()
        return result["choice"]
    
    def handle_new_branch_connection(self, branch_data):
        """处理新分支连接"""
        # 询问分支根节点是第几代
        generation = self.ask_branch_generation()
        if generation is None:
            return
        
        # 确认导入新分支
        node_count = self.count_nodes_in_data(branch_data)
        result = messagebox.askyesno(
            "确认导入新分支",
            f"即将导入 {node_count} 个节点作为新分支\n\n"
            f"分支根节点：{branch_data.get('name', '')}\n"
            f"分支代数：第 {generation} 代\n\n"
            f"此操作将会：\n"
            f"1. 在族谱下方陈列此族群\n"
            f"2. 设置分支根节点为第 {generation} 代\n"
            f"3. 添加所有子节点和关系\n"
            f"4. 更新数据库\n\n"
            f"确认执行吗？"
        )
        
        if result:
            try:
                # 执行新分支导入
                self.import_new_branch(branch_data, generation)
                messagebox.showinfo("成功", f"新分支导入成功！\n已导入 {node_count} 个节点")
            except Exception as e:
                messagebox.showerror("错误", f"导入新分支失败：{str(e)}")
    
    def ask_branch_generation(self):
        """询问分支根节点是第几代"""
        while True:
            try:
                generation = simpledialog.askinteger(
                    "分支代数",
                    "请输入分支根节点是第几代：\n\n"
                    "（例如：第2代、第3代等）",
                    minvalue=1,
                    maxvalue=20,
                    initialvalue=2
                )
                if generation is None:
                    return None
                return generation
            except ValueError:
                messagebox.showerror("错误", "请输入有效的数字（1-20）")
    
    def import_new_branch(self, branch_data, generation):
        """导入新分支到族谱下方"""
        # 创建新分支根节点
        branch_root = TreeNode(
            name=branch_data.get('name', ''),
            level=generation - 1,  # 转换为0基索引
            parent=None
        )
        
        # 如果有人物数据，创建数据库记录
        if 'person_data' in branch_data:
            person_data = branch_data['person_data']
            person_id = self.canvas.db.add_person(**person_data)
            branch_root.person_id = person_id
        else:
            # 即使没有person_data，也要确保节点有person_id
            person_id = self.canvas.db.add_person(
                name=branch_root.name,
                gender=None,
                birth_date=None,
                death_date=None,
                location=None,
                biography=None,
                portrait_url=None,
                tree_level=branch_root.level
            )
            branch_root.person_id = person_id
        
        # 递归导入子节点
        self.import_branch_children(branch_root, branch_data.get('children', []), generation)
        
        # 将新分支添加到画布
        self.canvas.nodes.append(branch_root)
        
        # 重新计算布局
        self.canvas.calculate_layout()
        self.canvas.draw_tree()
        
        # 标记数据已更改
        self.mark_data_changed()
    
    def import_branch_children(self, parent_node, children_data, base_generation):
        """递归导入分支子节点"""
        for child_data in children_data:
            child_node = TreeNode(
                name=child_data.get('name', ''),
                level=parent_node.level + 1,
                parent=parent_node
            )
            
            # 如果有人物数据，创建数据库记录
            if 'person_data' in child_data:
                person_data = child_data['person_data']
                person_id = self.canvas.db.add_person(**person_data)
                child_node.person_id = person_id
            else:
                # 即使没有person_data，也要确保节点有person_id
                person_id = self.canvas.db.add_person(
                    name=child_node.name,
                    gender=None,
                    birth_date=None,
                    death_date=None,
                    location=None,
                    biography=None,
                    portrait_url=None,
                    tree_level=child_node.level
                )
                child_node.person_id = person_id
            
            # 添加配偶信息
            if 'spouses' in child_data:
                child_node.spouses = child_data['spouses'].copy()
            
            # 添加到父节点
            parent_node.children.append(child_node)
            self.canvas.nodes.append(child_node)
            
            # 建立父子关系
            if parent_node.person_id and child_node.person_id:
                try:
                    child_gender = child_data.get('person_data', {}).get('gender')
                    parent_rel = '父亲'
                    child_rel = '儿子' if child_gender == '男' else ('女儿' if child_gender == '女' else '儿子')
                    
                    self.canvas.db.add_relationship(child_node.person_id, parent_node.person_id, parent_rel)
                    self.canvas.db.add_relationship(parent_node.person_id, child_node.person_id, child_rel)
                except:
                    # 关系可能已存在，忽略错误
                    pass
            
            # 递归处理子节点
            self.import_branch_children(child_node, child_data.get('children', []), base_generation)
    
    def export_branch_data(self, node):
        """导出分支数据"""
        data = {
            'name': node.name,
            'person_id': node.person_id,
            'level': node.level,
            'spouses': node.spouses.copy(),
            'children': []
        }
        
        # 如果节点有person_id，获取详细信息
        if node.person_id:
            person_data = self.canvas.db.get_person(node.person_id)
            if person_data:
                data['person_data'] = person_data
        
        # 递归导出子节点
        for child in node.children:
            child_data = self.export_branch_data(child)
            data['children'].append(child_data)
        
        return data
    
    def import_branch_data(self, target_node, branch_data):
        """导入分支数据"""
        # 更新目标节点信息
        target_node.name = branch_data.get('name', target_node.name)
        
        # 如果有人物数据，导入到数据库
        if 'person_data' in branch_data:
            person_data = branch_data['person_data']
            if target_node.person_id:
                # 更新现有记录
                self.canvas.db.update_person(target_node.person_id, **person_data)
            else:
                # 创建新记录
                person_id = self.canvas.db.add_person(**person_data)
                target_node.person_id = person_id
        else:
            # 即使没有person_data，也要确保节点有person_id
            if not target_node.person_id:
                person_id = self.canvas.db.add_person(
                    name=target_node.name,
                    gender=None,
                    birth_date=None,
                    death_date=None,
                    location=None,
                    biography=None,
                    portrait_url=None,
                    tree_level=target_node.level
                )
                target_node.person_id = person_id
        
        # 导入配偶信息
        if 'spouses' in branch_data:
            target_node.spouses = branch_data['spouses'].copy()
            # 重新建立配偶关系
            if target_node.person_id:
                for spouse in target_node.spouses:
                    if spouse.get('id'):
                        try:
                            self.canvas.db.add_relationship(target_node.person_id, spouse['id'], "配偶")
                            self.canvas.db.add_relationship(spouse['id'], target_node.person_id, "配偶")
                        except:
                            # 关系可能已存在，忽略错误
                            pass
        
        # 递归导入子节点
        for child_data in branch_data.get('children', []):
            # 创建子节点
            child_node = TreeNode(
                name=child_data.get('name', '新节点'),
                level=target_node.level + 1,
                parent=target_node
            )
            
            # 添加到父节点
            target_node.add_child(child_node)
            self.canvas.nodes.append(child_node)
            
            # 递归导入子节点数据
            self.import_branch_data(child_node, child_data)
            
            # 建立父子关系
            if target_node.person_id and child_node.person_id:
                try:
                    # 获取子节点性别来确定关系类型
                    child_gender = child_data.get('person_data', {}).get('gender')
                    parent_rel = '父亲'  # 默认父亲关系
                    child_rel = '儿子' if child_gender == '男' else ('女儿' if child_gender == '女' else '儿子')
                    
                    self.canvas.db.add_relationship(child_node.person_id, target_node.person_id, parent_rel)
                    self.canvas.db.add_relationship(target_node.person_id, child_node.person_id, child_rel)
                except:
                    # 关系可能已存在，忽略错误
                    pass
        
        # 重新计算布局和绘制
        self.canvas.update_layout()
        self.canvas.draw_tree()
        
        # 标记数据已更改
        self.mark_data_changed()
    
    def validate_branch_file(self, data):
        """验证分支文件格式"""
        if not isinstance(data, dict):
            return False
        
        required_fields = ['name']
        for field in required_fields:
            if field not in data:
                return False
        
        # 验证children字段（如果存在）
        if 'children' in data:
            if not isinstance(data['children'], list):
                return False
            for child in data['children']:
                if not self.validate_branch_file(child):
                    return False
        
        return True
    
    def count_nodes_in_branch(self, node):
        """计算分支中的节点数量"""
        count = 1  # 当前节点
        for child in node.children:
            count += self.count_nodes_in_branch(child)
        return count
    
    def count_nodes_in_data(self, data):
        """计算数据中的节点数量"""
        count = 1  # 当前节点
        for child_data in data.get('children', []):
            count += self.count_nodes_in_data(child_data)
        return count
    
    def run(self):
        """运行应用程序"""
        self.root.mainloop()


if __name__ == "__main__":
    app = FamilyTreeApp()
    app.run()
