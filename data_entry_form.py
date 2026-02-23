#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
人物资料录入表单
提供详细的人物信息编辑界面
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from pathlib import Path
import json
import re
import shutil
import uuid


class PersonForm:
    """人物信息录入表单"""
    
    def __init__(self, parent, db, person_id=None, current_node=None):
        self.parent = parent
        self.db = db
        self.person_id = person_id
        self.current_node = current_node  # 当前节点，用于获取父级和层级信息
        self.result = None
        self.portrait_paths = []
        
        # 创建模态对话框
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("人物资料录入" if not person_id else "编辑人物资料")
        self.dialog.geometry("900x2000")  # 确保有足够空间显示所有内容
        self.dialog.resizable(True, True)  # 允许调整大小
        self.dialog.transient(parent)
        
        # 居中显示
        self.center_window()
        
        # 确保窗口可见后再设置模态
        self.dialog.update_idletasks()
        self.dialog.grab_set()
        
        # 创建界面
        self.create_widgets()
        
        # 如果是编辑模式，加载现有数据
        if person_id:
            self.load_person_data()
        
        # 设置智能输入
        self.setup_smart_date_input()
        
        # 焦点设置到姓名输入框并全选文本
        self.name_entry.focus_set()
        # 全选姓名文本，方便用户直接编辑
        self.name_entry.select_range(0, tk.END)
    
    def center_window(self):
        """窗口居中"""
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (900 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (1000 // 2)
        self.dialog.geometry(f"900x1000+{x}+{y}")
    
    def create_widgets(self):
        """创建表单组件"""
        # 主框架
        main_frame = ttk.Frame(self.dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 移除重复的标题（窗口标题栏已有）
        
        # 创建滚动框架 - 为按钮预留空间
        scroll_container = ttk.Frame(main_frame)
        scroll_container.pack(fill=tk.BOTH, expand=True)
        
        canvas = tk.Canvas(scroll_container)
        scrollbar = ttk.Scrollbar(scroll_container, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # 姓名（必填）
        name_frame = ttk.LabelFrame(scrollable_frame, text="基本信息", padding=10)
        name_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(name_frame, text="姓名 *", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky=tk.W, pady=5)
        self.name_entry = ttk.Entry(name_frame, width=30, font=("Arial", 10))
        self.name_entry.grid(row=0, column=1, sticky=tk.W, padx=(10, 0), pady=5)
        
        # 性别 - 改为文字输入框，支持上下键选择
        ttk.Label(name_frame, text="性别").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.gender_entry = ttk.Entry(name_frame, width=10, font=("Arial", 10))
        self.gender_entry.grid(row=1, column=1, sticky=tk.W, padx=(10, 0), pady=5)
        self.gender_entry.insert(0, "男")  # 默认填入"男"
        
        # 绑定上下键选择性别
        def on_gender_key(event):
            if event.keysym == "Up":
                self.gender_entry.delete(0, tk.END)
                self.gender_entry.insert(0, "男")
                return "break"
            elif event.keysym == "Down":
                self.gender_entry.delete(0, tk.END)
                self.gender_entry.insert(0, "女")
                return "break"
        
        self.gender_entry.bind("<KeyPress>", on_gender_key)
        
        # 出生日期
        birth_frame = ttk.LabelFrame(scrollable_frame, text="出生日期", padding=10)
        birth_frame.pack(fill=tk.X, pady=(0, 10))
        
        birth_date_frame = ttk.Frame(birth_frame)
        birth_date_frame.pack(fill=tk.X)
        
        ttk.Label(birth_date_frame, text="年").grid(row=0, column=0, sticky=tk.W)
        self.birth_year_var = tk.StringVar()
        birth_year_spinbox = ttk.Spinbox(birth_date_frame, from_=1800, to=datetime.now().year, 
                                       width=8, textvariable=self.birth_year_var)
        birth_year_spinbox.grid(row=0, column=1, padx=(5, 10))
        
        ttk.Label(birth_date_frame, text="月").grid(row=0, column=2, sticky=tk.W)
        self.birth_month_var = tk.StringVar()
        birth_month_spinbox = ttk.Spinbox(birth_date_frame, from_=1, to=12, width=5, 
                                        textvariable=self.birth_month_var)
        birth_month_spinbox.grid(row=0, column=3, padx=(5, 10))
        
        ttk.Label(birth_date_frame, text="日").grid(row=0, column=4, sticky=tk.W)
        self.birth_day_var = tk.StringVar()
        birth_day_spinbox = ttk.Spinbox(birth_date_frame, from_=1, to=31, width=5, 
                                      textvariable=self.birth_day_var)
        birth_day_spinbox.grid(row=0, column=5, padx=(5, 0))
        
        # 逝世日期
        death_frame = ttk.LabelFrame(scrollable_frame, text="逝世日期", padding=10)
        death_frame.pack(fill=tk.X, pady=(0, 10))
        
        death_date_frame = ttk.Frame(death_frame)
        death_date_frame.pack(fill=tk.X)
        
        ttk.Label(death_date_frame, text="年").grid(row=0, column=0, sticky=tk.W)
        self.death_year_var = tk.StringVar()
        death_year_spinbox = ttk.Spinbox(death_date_frame, from_=1800, to=datetime.now().year, 
                                       width=8, textvariable=self.death_year_var)
        death_year_spinbox.grid(row=0, column=1, padx=(5, 10))
        
        ttk.Label(death_date_frame, text="月").grid(row=0, column=2, sticky=tk.W)
        self.death_month_var = tk.StringVar()
        death_month_spinbox = ttk.Spinbox(death_date_frame, from_=1, to=12, width=5, 
                                        textvariable=self.death_month_var)
        death_month_spinbox.grid(row=0, column=3, padx=(5, 10))
        
        ttk.Label(death_date_frame, text="日").grid(row=0, column=4, sticky=tk.W)
        self.death_day_var = tk.StringVar()
        death_day_spinbox = ttk.Spinbox(death_date_frame, from_=1, to=31, width=5, 
                                      textvariable=self.death_day_var)
        death_day_spinbox.grid(row=0, column=5, padx=(5, 0))
        
        # 生活地
        location_frame = ttk.LabelFrame(scrollable_frame, text="生活地", padding=10)
        location_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(location_frame, text="村落或街道").pack(anchor=tk.W)
        self.location_entry = ttk.Entry(location_frame, width=50)
        self.location_entry.pack(fill=tk.X, pady=(5, 0))
        
        # 居住地继承选项
        self.inherit_location_var = tk.BooleanVar(value=False)
        inherit_frame = ttk.Frame(location_frame)
        inherit_frame.pack(fill=tk.X, pady=(8, 0))
        
        self.inherit_checkbox = ttk.Checkbutton(
            inherit_frame, 
            text="🏠 同时更新所有子孙的居住地（适用于家族统一迁移）",
            variable=self.inherit_location_var,
            style="Accent.TCheckbutton"
        )
        self.inherit_checkbox.pack(anchor=tk.W)
        
        # 本村才俊
        self.talented_var = tk.BooleanVar(value=False)
        talented_frame = ttk.Frame(location_frame)
        talented_frame.pack(fill=tk.X, pady=(8, 0))
        self.talented_checkbox = ttk.Checkbutton(
            talented_frame,
            text="加入本村才俊",
            variable=self.talented_var,
            style="Accent.TCheckbutton"
        )
        self.talented_checkbox.pack(anchor=tk.W)
        
        # 设置默认生活地（继承上一级）
        self.set_default_location()
        
        # 生平事迹
        biography_frame = ttk.LabelFrame(scrollable_frame, text="生平事迹", padding=10)
        biography_frame.pack(fill=tk.X, pady=(0, 10))
        
        biography_text_frame = ttk.Frame(biography_frame)
        biography_text_frame.pack(fill=tk.BOTH, expand=True)
        
        self.biography_text = tk.Text(biography_text_frame, height=10, wrap=tk.WORD, font=("Arial", 10))
        biography_scrollbar = ttk.Scrollbar(biography_text_frame, orient="vertical", 
                                          command=self.biography_text.yview)
        self.biography_text.configure(yscrollcommand=biography_scrollbar.set)
        
        # 绑定TAB键跳转到下一个输入框
        def on_biography_tab(event):
            self.portrait_listbox.focus_set()
            return "break"
        
        self.biography_text.bind("<Tab>", on_biography_tab)
        
        self.biography_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        biography_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        biography_toolbar = ttk.Frame(biography_frame)
        biography_toolbar.pack(fill=tk.X, pady=(8, 0))
        ttk.Button(biography_toolbar, text="插入图片", command=self.insert_biography_image).pack(side=tk.LEFT)
        ttk.Label(
            biography_toolbar,
            text="提示：选中的图片会复制到 images 目录，并以Markdown格式插入",
            font=("Arial", 9),
            foreground="gray"
        ).pack(side=tk.LEFT, padx=(10, 0))
        
        # 肖像
        portrait_frame = ttk.LabelFrame(scrollable_frame, text="肖像", padding=10)
        portrait_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(portrait_frame, text="已选图片（双击或点击按钮设置主图）").pack(anchor=tk.W)
        self.portrait_listbox = tk.Listbox(portrait_frame, height=5, exportselection=False)
        self.portrait_listbox.pack(fill=tk.BOTH, expand=True, pady=(5, 5))
        self.portrait_listbox.bind("<Double-Button-1>", self.set_primary_portrait)
        
        portrait_button_frame = ttk.Frame(portrait_frame)
        portrait_button_frame.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Button(portrait_button_frame, text="添加图片", 
                  command=self.add_portrait_images).pack(side=tk.LEFT)
        ttk.Button(portrait_button_frame, text="删除选中", 
                  command=self.remove_selected_portrait).pack(side=tk.LEFT, padx=(5, 0))
        ttk.Button(portrait_button_frame, text="设为主图", 
                  command=self.set_primary_portrait).pack(side=tk.LEFT, padx=(5, 0))
        
        self.primary_portrait_label = ttk.Label(portrait_frame, text="当前主图：暂无", foreground="gray")
        self.primary_portrait_label.pack(anchor=tk.W)
        
        # 将按钮框架移到最底部，方便TAB跳转
        # （先配置滚动，再添加按钮）
        
        # 配置滚动 - 在scroll_container中
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 底部按钮框架 - 在滚动区域外，独立布局
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(20, 0))
        
        # 按钮布局：左对齐排列，方便TAB跳转
        # 调整顺序：保存在最前面，避免误操作
        ttk.Button(button_frame, text="保存", command=self.save_data).pack(side=tk.LEFT, padx=(0, 10))
        
        # 统一流程：所有人物都只显示"添加配偶"按钮（如果是现有人物）
        if self.person_id:
            # 只有编辑现有人物时才显示"添加配偶"
            ttk.Button(button_frame, text="添加配偶", 
                      command=self.add_spouse_for_existing).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="取消", command=self.cancel).pack(side=tk.LEFT)
        
        # 绑定鼠标滚轮事件
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        canvas.bind("<MouseWheel>", _on_mousewheel)
        
        # 绑定键盘快捷键
        self.dialog.bind("<Return>", lambda e: self.save_data())
        self.dialog.bind("<Escape>", lambda e: self.cancel())
        self.dialog.bind("<Control-s>", lambda e: self.save_data())  # Ctrl+S 保存
        # 仅编辑模式下提供 Ctrl+W 添加配偶
        self.dialog.bind("<Control-w>", lambda e: self.add_spouse_for_existing() if self.person_id else None)
    
    def normalize_location_name(self, name):
        """剔除省/市等行政后缀，便于模糊比较"""
        if not name:
            return ""
        cleaned = re.sub(r'[省区县市镇乡村屯\s·.,，、\-、]', '', name)
        return cleaned.strip()
    
    def find_similar_villages(self, location):
        """查找与当前输入相似的村落"""
        normalized_input = self.normalize_location_name(location)
        if not normalized_input:
            return []
        
        similar = []
        try:
            villages = self.db.list_villages()
        except Exception:
            return []
        
        for village in villages:
            name = (village.get('name') or '').strip()
            if not name or name == location:
                continue
            normalized_existing = self.normalize_location_name(name)
            if not normalized_existing:
                continue
            if (normalized_existing == normalized_input or
                normalized_input in normalized_existing or
                normalized_existing in normalized_input):
                similar.append({'id': village['id'], 'name': name})
        return similar
    
    def prompt_village_detail_entry(self, location):
        """提示用户录入新的村落详情"""
        result = messagebox.askyesno(
            "新地名检测",
            f"检测到新地名：{location}\n\n是否立即录入该村落的详细信息？",
            icon='question'
        )
        if result:
            self.open_village_form(location)
    
    def parse_portrait_gallery_value(self, raw_value):
        """解析数据库中的肖像列表"""
        if not raw_value:
            return []
        if isinstance(raw_value, list):
            return [item.strip() for item in raw_value if isinstance(item, str) and item.strip()]
        if isinstance(raw_value, str):
            raw_value = raw_value.strip()
            if not raw_value:
                return []
            try:
                parsed = json.loads(raw_value)
                if isinstance(parsed, list):
                    return [item.strip() for item in parsed if isinstance(item, str) and item.strip()]
            except json.JSONDecodeError:
                return [raw_value]
        return []
    
    def add_portrait_images(self):
        """添加肖像图片"""
        file_paths = filedialog.askopenfilenames(
            title="选择肖像图片",
            filetypes=[
                ("图片文件", "*.jpg *.jpeg *.png *.gif *.bmp"),
                ("所有文件", "*.*")
            ]
        )
        if not file_paths:
            return
        
        added = False
        for path in file_paths:
            stored_path = self.ensure_image_in_library(path, purpose="portrait")
            if stored_path and stored_path not in self.portrait_paths:
                self.portrait_paths.append(stored_path)
                added = True
        
        if added:
            self.update_portrait_display()
    
    def remove_selected_portrait(self):
        """删除选中的肖像"""
        selection = self.portrait_listbox.curselection()
        if not selection:
            return
        index = selection[0]
        if 0 <= index < len(self.portrait_paths):
            self.portrait_paths.pop(index)
            self.update_portrait_display()
    
    def set_primary_portrait(self, event=None):
        """设置主肖像"""
        selection = self.portrait_listbox.curselection()
        if not selection:
            return
        index = selection[0]
        if index == 0 or index >= len(self.portrait_paths):
            return
        path = self.portrait_paths.pop(index)
        self.portrait_paths.insert(0, path)
        self.update_portrait_display()
    
    def update_portrait_display(self):
        """更新肖像列表显示"""
        if not hasattr(self, 'portrait_listbox'):
            return
        self.portrait_listbox.delete(0, tk.END)
        for path in self.portrait_paths:
            self.portrait_listbox.insert(tk.END, path)
        if self.portrait_paths:
            self.portrait_listbox.selection_clear(0, tk.END)
            self.portrait_listbox.selection_set(0)
            self.portrait_listbox.activate(0)
            self.primary_portrait_label.config(text=f"当前主图：{self.portrait_paths[0]}")
        else:
            self.primary_portrait_label.config(text="当前主图：暂无")
    
    def get_primary_portrait(self):
        """获取主肖像路径"""
        return self.portrait_paths[0] if self.portrait_paths else None
    
    def ensure_image_in_library(self, source_path, purpose="image"):
        """确保图片复制到images目录"""
        if not source_path:
            return None
        try:
            source = Path(source_path).expanduser().resolve()
        except Exception as exc:
            messagebox.showerror("错误", f"无法读取图片：{source_path}\n{exc}")
            return None
        
        if not source.exists():
            messagebox.showerror("错误", f"图片不存在：{source_path}")
            return None
        
        images_dir = Path("images")
        images_dir.mkdir(exist_ok=True)
        images_dir_resolved = images_dir.resolve()
        
        try:
            relative = source.relative_to(images_dir_resolved)
            return str(Path("images") / relative)
        except ValueError:
            suffix = source.suffix.lower()
            new_filename = f"{purpose}_{uuid.uuid4().hex}{suffix}"
            target = images_dir / new_filename
            try:
                shutil.copy2(source, target)
                return str(target)
            except Exception as exc:
                messagebox.showerror("错误", f"复制图片失败：{exc}")
                return None
    
    def insert_biography_image(self):
        """在生平事迹中插入图片引用"""
        file_paths = filedialog.askopenfilenames(
            title="选择图片",
            filetypes=[
                ("图片文件", "*.jpg *.jpeg *.png *.gif *.bmp"),
                ("所有文件", "*.*")
            ]
        )
        if not file_paths:
            return
        
        inserted = False
        for path in file_paths:
            stored_path = self.ensure_image_in_library(path, purpose="biography")
            if stored_path:
                markup = f"\n![生平图片]({stored_path})\n"
                self.biography_text.insert(tk.INSERT, markup)
                inserted = True
        
        if inserted:
            self.biography_text.focus_set()
    
    def set_default_location(self):
        """设置默认生活地（继承上一级）"""
        # 如果是编辑现有人物，不设置默认值
        if self.person_id:
            return
            
        # 从当前节点获取父级信息
        if self.current_node and self.current_node.parent and self.current_node.parent.person_id:
            # 获取父级人物信息
            parent_person = self.db.get_person(self.current_node.parent.person_id)
            if parent_person and parent_person.get('location'):
                # 继承父级的生活地
                self.location_entry.insert(0, parent_person['location'])
                return
        
        # 如果没有父级信息，尝试获取同级的生活地
        if self.current_node and self.current_node.parent:
            for sibling in self.current_node.parent.children:
                if sibling != self.current_node and sibling.person_id:
                    sibling_person = self.db.get_person(sibling.person_id)
                    if sibling_person and sibling_person.get('location'):
                        self.location_entry.insert(0, sibling_person['location'])
                        return
    
    def setup_smart_date_input(self):
        """设置智能日期输入"""
        # 为年份输入框添加智能提示
        def validate_year(value):
            if not value:
                return True
            try:
                year = int(value)
                return 1800 <= year <= datetime.now().year + 10
            except ValueError:
                return False
        
        year_validator = (self.dialog.register(validate_year), '%P')
        
        # 应用验证器（需要重新获取spinbox引用）
        # 这里我们通过事件绑定来实现智能提示
        def smart_date_complete(event, date_type):
            widget = event.widget
            current_value = widget.get()
            
            if date_type == 'year' and len(current_value) == 2:
                # 自动补全年份：输入两位数字自动补全为19xx或20xx
                try:
                    year_suffix = int(current_value)
                    if year_suffix <= 30:  # 00-30 -> 20xx
                        full_year = 2000 + year_suffix
                    else:  # 31-99 -> 19xx
                        full_year = 1900 + year_suffix
                    
                    widget.delete(0, tk.END)
                    widget.insert(0, str(full_year))
                except ValueError:
                    pass
        
        # 绑定智能输入事件
        self.birth_year_var.trace('w', lambda *args: self.validate_date_input())
        self.death_year_var.trace('w', lambda *args: self.validate_date_input())
    
    def validate_date_input(self):
        """验证日期输入的合理性"""
        try:
            birth_year = self.birth_year_var.get()
            death_year = self.death_year_var.get()
            
            if birth_year and death_year:
                birth_y = int(birth_year) if birth_year else 0
                death_y = int(death_year) if death_year else 0
                
                if birth_y > 0 and death_y > 0 and death_y <= birth_y:
                    # 逝世年份不能早于或等于出生年份
                    self.show_date_warning("逝世年份应晚于出生年份")
                elif birth_y > 0 and (datetime.now().year - birth_y) > 150:
                    # 年龄超过150岁的提醒
                    self.show_date_warning("年龄超过150岁，请检查日期")
        except ValueError:
            pass
    
    def show_date_warning(self, message):
        """显示日期警告（非阻塞）"""
        # 可以在这里添加状态栏提示或者工具提示
        pass
    
    def load_person_data(self):
        """加载现有人物数据"""
        person = self.db.get_person(self.person_id)
        if person:
            # 清空姓名输入框并插入数据，然后全选以便用户直接编辑
            self.name_entry.delete(0, tk.END)
            self.name_entry.insert(0, person.get('name', ''))
            # 全选姓名文本，方便用户直接编辑
            self.name_entry.select_range(0, tk.END)
            if person.get('gender'):
                self.gender_entry.delete(0, tk.END)
                self.gender_entry.insert(0, person['gender'])
            
            # 才俊
            if person.get('talented') is not None:
                try:
                    self.talented_var.set(bool(person.get('talented')))
                except Exception:
                    self.talented_var.set(False)
            
            if person.get('birth_year'):
                self.birth_year_var.set(str(person['birth_year']))
            if person.get('birth_month'):
                self.birth_month_var.set(str(person['birth_month']))
            if person.get('birth_day'):
                self.birth_day_var.set(str(person['birth_day']))
            
            if person.get('death_year'):
                self.death_year_var.set(str(person['death_year']))
            if person.get('death_month'):
                self.death_month_var.set(str(person['death_month']))
            if person.get('death_day'):
                self.death_day_var.set(str(person['death_day']))
            
            if person.get('location'):
                self.location_entry.insert(0, person['location'])
            
            if person.get('biography'):
                self.biography_text.insert('1.0', person['biography'])
            
            gallery = self.parse_portrait_gallery_value(person.get('portrait_gallery'))
            self.portrait_paths = gallery
            portrait_url = person.get('portrait_url')
            if portrait_url:
                if portrait_url not in self.portrait_paths:
                    self.portrait_paths.insert(0, portrait_url)
            self.update_portrait_display()
    
    def validate_data(self):
        """验证数据"""
        # 姓名是必填的
        if not self.name_entry.get().strip():
            messagebox.showerror("错误", "姓名是必填项，请输入姓名。")
            self.name_entry.focus_set()
            return False
        
        # 验证日期的有效性
        try:
            birth_year = self.birth_year_var.get()
            birth_month = self.birth_month_var.get()
            birth_day = self.birth_day_var.get()
            
            if birth_year and birth_month and birth_day:
                datetime(int(birth_year), int(birth_month), int(birth_day))
        except ValueError:
            messagebox.showerror("错误", "出生日期无效，请检查输入。")
            return False
        
        try:
            death_year = self.death_year_var.get()
            death_month = self.death_month_var.get()
            death_day = self.death_day_var.get()
            
            if death_year and death_month and death_day:
                datetime(int(death_year), int(death_month), int(death_day))
        except ValueError:
            messagebox.showerror("错误", "逝世日期无效，请检查输入。")
            return False
        
        return True
    
    def collect_data(self):
        """收集表单数据"""
        biography_value = self.biography_text.get('1.0', tk.END).strip()
        location_value = self.location_entry.get().strip()
        data = {
            'name': self.name_entry.get().strip(),
            'gender': self.gender_entry.get().strip() if self.gender_entry.get().strip() else None,
            'location': location_value if location_value else None,
            'biography': biography_value if biography_value else None,
            'portrait_url': self.get_primary_portrait(),
            'portrait_gallery': list(self.portrait_paths) if self.portrait_paths else None,
            'talented': 1 if self.talented_var.get() else 0
        }
        
        # 处理出生日期
        if self.birth_year_var.get():
            data['birth_year'] = int(self.birth_year_var.get())
        if self.birth_month_var.get():
            data['birth_month'] = int(self.birth_month_var.get())
        if self.birth_day_var.get():
            data['birth_day'] = int(self.birth_day_var.get())
        
        # 处理逝世日期
        if self.death_year_var.get():
            data['death_year'] = int(self.death_year_var.get())
        if self.death_month_var.get():
            data['death_month'] = int(self.death_month_var.get())
        if self.death_day_var.get():
            data['death_day'] = int(self.death_day_var.get())
        
        return data
    
    def save_data(self):
        """保存数据"""
        if not self.validate_data():
            return
        
        self.result = self.collect_data()
        
        # 处理村落信息
        location = self.result.get('location')
        village_id = None
        
        # 如果没有填写居住地，但有继承的村落信息，使用继承的村落
        if not location and hasattr(self.current_node, 'inherited_location') and self.current_node.inherited_location:
            location = self.current_node.inherited_location
            self.result['location'] = location
            print(f"使用继承的村落信息: {location}")
        
        if location:
            # 查找或创建村落记录
            village_id, resolved_location = self.get_or_create_village(location)
            # 更新结果中的village_id
            self.result['village_id'] = village_id
            if resolved_location and resolved_location != location:
                self.result['location'] = resolved_location
                self.location_entry.delete(0, tk.END)
                self.location_entry.insert(0, resolved_location)
        
        # 如果是编辑模式，更新数据库
        if self.person_id:
            self.db.update_person(self.person_id, **self.result)
            
            # 检查是否需要继承居住地到子孙
            if (self.inherit_location_var.get() and 
                self.result.get('location') and 
                self.current_node):
                # 先不关闭对话框，让继承功能完成后再关闭
                self.inherit_location_to_descendants()
                return  # 不立即关闭对话框，让继承功能处理
            else:
                self.dialog.destroy()
        else:
            self.dialog.destroy()
    
    def get_or_create_village(self, location):
        """获取或创建村落记录，并结合模糊对比"""
        if not location:
            return None, None
        
        location = location.strip()
        try:
            # 首先尝试查找现有村落
            village = self.db.get_village_by_name(location)
            if village:
                return village['id'], village['name']
            
            # 如果不存在，先检查模糊匹配
            similar_villages = self.find_similar_villages(location)
            if similar_villages:
                similar_names = "\n".join(f"- {item['name']}" for item in similar_villages[:5])
                message = (
                    f"检测到可能重复的村落：\n{similar_names}\n\n"
                    "是否直接沿用现有村落信息？"
                )
                if messagebox.askyesno("相似地名提示", message):
                    chosen = similar_villages[0]
                    return chosen['id'], chosen['name']
            
            # 如果不存在，创建新的村落记录
            village_id = self.db.add_village(name=location)
            print(f"已创建新村落: {location} (ID: {village_id})")
            self.prompt_village_detail_entry(location)
            return village_id, location
            
        except Exception as e:
            print(f"处理村落信息失败: {e}")
            return None, location
    
    def inherit_location_to_descendants(self):
        """将居住地继承给子孙（选择代数方式）"""
        if not self.current_node or not self.result.get('location'):
            return
        
        new_location = self.result['location']
        
        # 打开更新代数的选择对话框
        self.show_generation_selection_dialog(new_location)
    
    def show_generation_selection_dialog(self, new_location):
        """显示更新代数选择对话框"""
        dialog = tk.Toplevel(self.dialog)
        dialog.title("选择更新代数")
        dialog.geometry("400x300")
        dialog.transient(self.dialog)
        dialog.grab_set()
        
        # 居中显示
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
        y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")
        
        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="同时更新所有子孙居住地", 
                               font=("Arial", 12, "bold"))
        title_label.pack(pady=(0, 20))
        
        # 当前节点信息
        current_node = self.current_node
        current_person = self.db.get_person(current_node.person_id) if current_node.person_id else None
        current_location = current_person.get('location', '无') if current_person else '无'
        
        info_frame = ttk.LabelFrame(main_frame, text="当前节点信息", padding=10)
        info_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(info_frame, text=f"节点名称: {current_node.name}").pack(anchor=tk.W)
        ttk.Label(info_frame, text=f"当前生活地: {current_location}").pack(anchor=tk.W)
        ttk.Label(info_frame, text=f"新生活地: {new_location}").pack(anchor=tk.W)
        
        # 代数选择
        generation_frame = ttk.LabelFrame(main_frame, text="选择更新到第几代", padding=10)
        generation_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(generation_frame, text="更新代数:").pack(anchor=tk.W)
        
        generation_var = tk.StringVar(value="5")  # 默认5代
        generation_spinbox = ttk.Spinbox(generation_frame, from_=1, to=20, 
                                       textvariable=generation_var, width=10)
        generation_spinbox.pack(anchor=tk.W, pady=(5, 0))
        
        ttk.Label(generation_frame, text="说明: 选择要更新到第几代子孙", 
                 font=("Arial", 9), foreground="gray").pack(anchor=tk.W, pady=(5, 0))
        
        # 预览信息
        preview_frame = ttk.LabelFrame(main_frame, text="更新预览", padding=10)
        preview_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        preview_text = tk.Text(preview_frame, height=6, wrap=tk.WORD)
        preview_scrollbar = ttk.Scrollbar(preview_frame, orient=tk.VERTICAL, command=preview_text.yview)
        preview_text.configure(yscrollcommand=preview_scrollbar.set)
        
        preview_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        preview_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        def update_preview():
            """更新预览信息"""
            try:
                max_generation = int(generation_var.get())
                nodes_to_update = self.get_nodes_to_update(current_node, max_generation)
                
                preview_text.delete(1.0, tk.END)
                preview_text.insert(tk.END, f"将更新以下 {len(nodes_to_update)} 个节点:\n\n")
                
                for i, node in enumerate(nodes_to_update[:20]):  # 只显示前20个
                    preview_text.insert(tk.END, f"{i+1}. {node.name} (第{node.level}代)\n")
                
                if len(nodes_to_update) > 20:
                    preview_text.insert(tk.END, f"... 还有 {len(nodes_to_update) - 20} 个节点")
                    
            except ValueError:
                preview_text.delete(1.0, tk.END)
                preview_text.insert(tk.END, "请输入有效的代数")
        
        # 绑定代数变化事件
        generation_var.trace('w', lambda *args: update_preview())
        update_preview()  # 初始预览
        
        # 按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        def on_confirm():
            """确认更新"""
            try:
                max_generation = int(generation_var.get())
                nodes_to_update = self.get_nodes_to_update(current_node, max_generation)
                
                if not nodes_to_update:
                    messagebox.showwarning("警告", "没有找到要更新的节点")
                    return
                
                # 最终确认
                result = messagebox.askyesno("最终确认", 
                    f"确定要更新 {len(nodes_to_update)} 个节点到第 {max_generation} 代吗？\n\n"
                    f"此操作无法撤销！")
                
                if result:
                    # 执行更新
                    count = 0
                    target_location = new_location
                    for node in nodes_to_update:
                        if node.person_id:
                            # 获取或创建村落记录
                            village_id, resolved_location = self.get_or_create_village(target_location)
                            if resolved_location:
                                target_location = resolved_location
                            
                            # 更新子节点的居住地和村落关联
                            update_data = {'location': target_location}
                            if village_id:
                                update_data['village_id'] = village_id
                            
                            self.db.update_person(node.person_id, **update_data)
                            count += 1
                    
                    messagebox.showinfo("完成", f"已为 {count} 个节点更新生活地为: {target_location}")
                    dialog.destroy()
                    # 关闭主对话框
                    self.dialog.destroy()
                    
            except ValueError:
                messagebox.showerror("错误", "请输入有效的代数")
        
        def on_cancel():
            dialog.destroy()
            self.dialog.destroy()
        
        ttk.Button(button_frame, text="确认更新", command=on_confirm).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="取消", command=on_cancel).pack(side=tk.RIGHT)
    
    def get_nodes_to_update(self, root_node, max_generation):
        """获取要更新的节点列表（递归到指定代数）"""
        nodes = []
        
        def collect_nodes(node, current_generation):
            if current_generation > max_generation:
                return
            
            if node.person_id:
                nodes.append(node)
            
            for child in node.children:
                collect_nodes(child, current_generation + 1)
        
        collect_nodes(root_node, root_node.level)
        return nodes
    
    # 删除save_and_add_spouse方法，统一使用编辑后添加配偶的流程
    
    def add_spouse_for_existing(self):
        """为现有人物添加配偶"""
        # 先保存当前编辑的信息
        if not self.validate_data():
            return
        
        person_data = self.collect_data()
        
        # 更新现有人物信息
        self.db.update_person(self.person_id, **person_data)
        
        # 获取当前人物信息
        current_person = self.db.get_person(self.person_id)
        
        # 打开配偶录入界面（使用完整的PersonForm）
        spouse_form = PersonForm(self.parent, self.db, current_node=self.current_node)
        spouse_form.dialog.title(f"为 {current_person['name']} 添加配偶")
        
        # 设置配偶的默认信息 - 所有配偶默认为女性
        spouse_form.gender_entry.delete(0, tk.END)
        spouse_form.gender_entry.insert(0, '女')
        
        # 继承相同的生活地
        if current_person.get('location'):
            spouse_form.location_entry.delete(0, tk.END)
            spouse_form.location_entry.insert(0, current_person['location'])
        
        spouse_result = spouse_form.show()
        
        if spouse_result:
            # 保存配偶信息
            spouse_birth_date = None
            if spouse_result.get('birth_year'):
                spouse_birth_date = (spouse_result.get('birth_year'), 
                                   spouse_result.get('birth_month'), 
                                   spouse_result.get('birth_day'))
            
            spouse_death_date = None
            if spouse_result.get('death_year'):
                spouse_death_date = (spouse_result.get('death_year'), 
                                   spouse_result.get('death_month'), 
                                   spouse_result.get('death_day'))
            
            spouse_id = self.db.add_person(
                name=spouse_result['name'],
                gender=spouse_result.get('gender'),
                birth_date=spouse_birth_date,
                death_date=spouse_death_date,
                location=spouse_result.get('location'),
                biography=spouse_result.get('biography'),
                portrait_url=spouse_result.get('portrait_url'),
                portrait_gallery=spouse_result.get('portrait_gallery'),
                tree_level=self.current_node.level if self.current_node else 0
            )
            
            # 在关系表中标记夫妻关系
            self.db.add_relationship(self.person_id, spouse_id, '配偶')
            self.db.add_relationship(spouse_id, self.person_id, '配偶')
            
            # 返回当前人物的信息，主程序会通过load_existing_relationships()加载配偶信息
            self.result = self.collect_data()  # 获取当前表单的数据
            
            # 关闭对话框，返回到主程序
            self.dialog.destroy()
    
    def cancel(self):
        """取消"""
        self.result = None
        self.dialog.destroy()
    
    def open_village_form(self, suggested_name=None):
        """打开村落信息录入表单"""
        try:
            from village_form import VillageForm
        except ImportError:
            messagebox.showerror("错误", "无法导入村落表单模块")
            return
        
        # 创建村落表单
        village_form = VillageForm(self.parent, self.db)
        
        # 如果提供了建议名称，预填入
        if suggested_name:
            village_form.name_entry.delete(0, tk.END)
            village_form.name_entry.insert(0, suggested_name)
        
        result = village_form.show()
        
        if result:
            messagebox.showinfo("成功", f"已保存村落信息：{result.get('name', '未知')}")
    
    def show(self):
        """显示对话框并返回结果"""
        self.dialog.wait_window()
        return self.result


# SpouseForm类已删除，现在配偶也使用完整的PersonForm
