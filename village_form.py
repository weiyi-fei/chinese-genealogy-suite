#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
村落信息录入/编辑表单
包含：名称、经纬度、人口、来源地、文字介绍、图片
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import shutil
from pathlib import Path
import threading
from update_village_origin_location import update_village_origin_location


class VillageForm:
    def __init__(self, parent, db, village_id=None):
        self.parent = parent
        self.db = db
        self.village_id = village_id
        self.result = None
        self.image_gallery = []

        self.dialog = tk.Toplevel(parent)
        self.dialog.title("村落信息录入" if not village_id else "编辑村落信息")
        self.dialog.geometry("800x700")
        self.dialog.resizable(True, True)
        self.dialog.transient(parent)
        # 使用grab_set确保对话框保持焦点
        self.dialog.grab_set()

        self.create_widgets()
        if village_id:
            self.load_data()

        self.name_entry.focus_set()

    def create_widgets(self):
        main = ttk.Frame(self.dialog)
        main.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)

        # 可滚动区域
        container = ttk.Frame(main)
        container.pack(fill=tk.BOTH, expand=True)
        canvas = tk.Canvas(container, highlightthickness=0)
        vbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        body = ttk.Frame(canvas)
        body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=body, anchor="nw")
        canvas.configure(yscrollcommand=vbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 基本信息
        base = ttk.LabelFrame(body, text="基本信息", padding=10)
        base.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(base, text="名称 *", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky=tk.W, pady=5)
        self.name_entry = ttk.Entry(base, width=32)
        self.name_entry.grid(row=0, column=1, sticky=tk.W, padx=(8, 0), pady=5)

        ttk.Label(base, text="来源地").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.origin_entry = ttk.Entry(base, width=32)
        self.origin_entry.grid(row=1, column=1, sticky=tk.W, padx=(8, 0), pady=5)

        # 村落颜色设置
        color_frame = ttk.LabelFrame(body, text="村落颜色设置", padding=10)
        color_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(color_frame, text="连线颜色", font=("Arial", 10, "bold")).grid(row=0, column=0, sticky=tk.W, pady=5)
        color_input_frame = ttk.Frame(color_frame)
        color_input_frame.grid(row=0, column=1, sticky=tk.W, padx=(8, 0), pady=5)
        
        self.color_entry = ttk.Entry(color_input_frame, width=12)
        self.color_entry.pack(side=tk.LEFT)
        
        # 颜色选择按钮
        ttk.Button(color_input_frame, text="选择颜色", command=self.pick_color).pack(side=tk.LEFT, padx=(8, 0))
        
        # 常用颜色按钮
        common_colors = [
            ("红色", "#FF0000"), ("绿色", "#00FF00"), ("蓝色", "#0000FF"),
            ("橙色", "#FFA500"), ("紫色", "#800080"), ("青色", "#00FFFF"),
            ("黄色", "#FFFF00"), ("粉色", "#FFC0CB"), ("棕色", "#A52A2A")
        ]
        
        color_buttons_frame = ttk.Frame(color_frame)
        color_buttons_frame.grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(5, 0))
        
        for i, (color_name, color_code) in enumerate(common_colors):
            btn = ttk.Button(color_buttons_frame, text=color_name, width=8,
                           command=lambda c=color_code: self.set_color(c))
            btn.grid(row=i//3, column=i%3, padx=2, pady=2)

        # 地理信息
        geo = ttk.LabelFrame(body, text="地理信息", padding=10)
        geo.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(geo, text="纬度(latitude)").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.lat_entry = ttk.Entry(geo, width=16)
        self.lat_entry.grid(row=0, column=1, sticky=tk.W, padx=(8, 16), pady=5)

        ttk.Label(geo, text="经度(longitude)").grid(row=0, column=2, sticky=tk.W, pady=5)
        self.lon_entry = ttk.Entry(geo, width=16)
        self.lon_entry.grid(row=0, column=3, sticky=tk.W, padx=(8, 0), pady=5)

        ttk.Label(geo, text="人口").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.population_entry = ttk.Entry(geo, width=16)
        self.population_entry.grid(row=1, column=1, sticky=tk.W, padx=(8, 16), pady=5)

        # 图片
        pic = ttk.LabelFrame(body, text="图片", padding=10)
        pic.pack(fill=tk.X, pady=(0, 10))

        cover_frame = ttk.Frame(pic)
        cover_frame.pack(fill=tk.X, pady=(0, 6))

        ttk.Label(cover_frame, text="封面图片").pack(side=tk.LEFT, padx=(0, 8))
        self.image_entry = ttk.Entry(cover_frame)
        self.image_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(cover_frame, text="浏览...", command=self.pick_image).pack(side=tk.RIGHT, padx=(8, 0))

        gallery_frame = ttk.Frame(pic)
        gallery_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(gallery_frame, text="图片库（可多选，封面默认使用第一张）").pack(anchor=tk.W, pady=(4, 4))
        listbox_frame = ttk.Frame(gallery_frame)
        listbox_frame.pack(fill=tk.BOTH, expand=True)

        self.gallery_listbox = tk.Listbox(listbox_frame, height=5, selectmode=tk.EXTENDED)
        self.gallery_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        list_scroll = ttk.Scrollbar(listbox_frame, orient="vertical", command=self.gallery_listbox.yview)
        list_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.gallery_listbox.configure(yscrollcommand=list_scroll.set)

        gallery_btns = ttk.Frame(gallery_frame)
        gallery_btns.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(gallery_btns, text="添加图片...", command=self.pick_gallery_images).pack(side=tk.LEFT)
        ttk.Button(gallery_btns, text="移除选中", command=self.remove_selected_gallery).pack(side=tk.LEFT, padx=(8, 0))

        # 文字介绍
        intro = ttk.LabelFrame(body, text="文字介绍", padding=10)
        intro.pack(fill=tk.BOTH, expand=True)

        self.intro_text = tk.Text(intro, height=12, wrap=tk.WORD)
        s = ttk.Scrollbar(intro, orient="vertical", command=self.intro_text.yview)
        self.intro_text.configure(yscrollcommand=s.set)
        self.intro_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        s.pack(side=tk.RIGHT, fill=tk.Y)

        # 底部按钮
        buttons = ttk.Frame(main)
        buttons.pack(fill=tk.X, pady=(12, 0))
        ttk.Button(buttons, text="保存", command=self.save).pack(side=tk.LEFT)
        ttk.Button(buttons, text="取消", command=self.cancel).pack(side=tk.LEFT, padx=(8, 0))

        # 快捷键
        self.dialog.bind("<Return>", lambda e: self.save())
        self.dialog.bind("<Escape>", lambda e: self.cancel())

    def pick_image(self):
        filename = filedialog.askopenfilename(
            title="选择村落图片",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.gif *.bmp"), ("所有文件", "*.*")]
        )
        if filename:
            self.image_entry.delete(0, tk.END)
            self.image_entry.insert(0, filename)
            self.add_gallery_paths([filename])

    def pick_gallery_images(self):
        filenames = filedialog.askopenfilenames(
            title="选择村落图片（可多选）",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.gif *.bmp"), ("所有文件", "*.*")]
        )
        if filenames:
            self.add_gallery_paths(filenames)

    def add_gallery_paths(self, paths):
        """添加图片到列表，避免重复"""
        updated = False
        for path in paths:
            if path and path not in self.image_gallery:
                self.image_gallery.append(path)
                updated = True
        if updated:
            self.refresh_gallery_listbox()

    def remove_selected_gallery(self):
        """移除选中的图库项"""
        selected_indices = list(self.gallery_listbox.curselection())
        if not selected_indices:
            return
        for idx in sorted(selected_indices, reverse=True):
            if 0 <= idx < len(self.image_gallery):
                self.image_gallery.pop(idx)
        self.refresh_gallery_listbox()

    def refresh_gallery_listbox(self):
        """刷新图库展示"""
        self.gallery_listbox.delete(0, tk.END)
        for i, path in enumerate(self.image_gallery, start=1):
            display_name = os.path.basename(path) if os.path.basename(path) else path
            self.gallery_listbox.insert(tk.END, f"{i}. {display_name}")
    
    def set_color(self, color):
        """设置颜色"""
        self.color_entry.delete(0, tk.END)
        self.color_entry.insert(0, color)
    
    def pick_color(self):
        """选择颜色"""
        from tkinter import colorchooser
        color = colorchooser.askcolor(title="选择村落连线颜色")
        if color[1]:  # 如果用户选择了颜色
            self.color_entry.delete(0, tk.END)
            self.color_entry.insert(0, color[1])

    def load_data(self):
        village = self.db.get_village(self.village_id)
        if not village:
            return
        self.name_entry.insert(0, village.get('name') or '')
        if village.get('origin_location'):
            self.origin_entry.insert(0, village['origin_location'])
        if village.get('latitude') is not None:
            self.lat_entry.insert(0, str(village['latitude']))
        if village.get('longitude') is not None:
            self.lon_entry.insert(0, str(village['longitude']))
        if village.get('population') is not None:
            self.population_entry.insert(0, str(village['population']))
        
        gallery = village.get('image_gallery') or []
        cover_image = village.get('image_url')
        if cover_image and cover_image not in gallery:
            gallery = [cover_image] + gallery
        self.image_gallery = gallery
        self.refresh_gallery_listbox()
        if cover_image:
            self.image_entry.insert(0, cover_image)
        if village.get('introduction'):
            self.intro_text.insert('1.0', village['introduction'])
        if village.get('color'):
            self.color_entry.insert(0, village['color'])
        

    def validate(self):
        if not self.name_entry.get().strip():
            messagebox.showerror("错误", "名称为必填项")
            self.name_entry.focus_set()
            return False
        # 经纬度与人口校验可选
        for entry, typ, name in [
            (self.lat_entry, float, '纬度'),
            (self.lon_entry, float, '经度'),
            (self.population_entry, int, '人口'),
        ]:
            val = entry.get().strip()
            if val:
                try:
                    typ(val)
                except Exception:
                    messagebox.showerror("错误", f"{name}格式不正确")
                    entry.focus_set()
                    return False
        
        # 验证颜色格式
        color_val = self.color_entry.get().strip()
        if color_val:
            if not color_val.startswith('#') or len(color_val) != 7:
                messagebox.showerror("错误", "颜色格式不正确，应为#RRGGBB格式")
                self.color_entry.focus_set()
                return False
            try:
                int(color_val[1:], 16)  # 验证是否为有效的十六进制颜色
            except ValueError:
                messagebox.showerror("错误", "颜色格式不正确，应为#RRGGBB格式")
                self.color_entry.focus_set()
                return False
        
        return True

    def save(self):
        if not self.validate():
            return
        name = self.name_entry.get().strip()
        origin = self.origin_entry.get().strip() or None
        lat = self.lat_entry.get().strip()
        lon = self.lon_entry.get().strip()
        pop = self.population_entry.get().strip()
        image = self.image_entry.get().strip() or None
        gallery_paths = list(self.image_gallery)
        intro = self.intro_text.get('1.0', tk.END).strip() or None
        color = self.color_entry.get().strip() or None
        lat_val = float(lat) if lat else None
        lon_val = float(lon) if lon else None
        pop_val = int(pop) if pop else 0
        # 将封面优先加入图库并去重
        if image:
            gallery_paths = [image] + [p for p in gallery_paths if p != image]
        else:
            gallery_paths = list(dict.fromkeys(gallery_paths))
        
        # 处理图片路径：如果是绝对路径，复制到images目录并改名为村落名称
        processed_gallery = self.process_gallery_paths(gallery_paths, name) if gallery_paths else []
        if processed_gallery:
            image = processed_gallery[0]
        
        if self.village_id:
            # 获取旧名称用于比较
            old_village = self.db.get_village(self.village_id)
            old_name = old_village.get('name') if old_village else None
            
            # 更新村落信息
            self.db.update_village(self.village_id,
                                   name=name,
                                   origin_location=origin,
                                   latitude=lat_val,
                                   longitude=lon_val,
                                   population=pop_val,
                                   image_url=image,
                                   image_gallery=processed_gallery,
                                   introduction=intro,
                                   color=color)
            
            # 如果村落名称发生变化，更新所有相关人物的location字段
            if old_name and old_name != name:
                self.db.update_village_name(self.village_id, name)
            
            self.result = {'id': self.village_id, 'name': name}
        else:
            vid = self.db.add_village(name=name,
                                      origin_location=origin,
                                      latitude=lat_val,
                                      longitude=lon_val,
                                      population=pop_val,
                                      image_url=image,
                                      image_gallery=processed_gallery,
                                      introduction=intro,
                                      color=color)
            self.result = {'id': vid, 'name': name}
        
        # 关闭当前对话框，返回到村落信息管理
        self.dialog.destroy()
    
    def process_image_path(self, image_path, village_name):
        """
        处理村落图片路径：
        1. 如果是绝对路径或其他位置，复制到images目录
        2. 改名为村落名称
        3. 返回相对路径
        """
        if not image_path or not village_name:
            return image_path
        
        # 确保 images 目录存在
        images_dir = Path("images")
        images_dir.mkdir(exist_ok=True)
        
        original_path = Path(image_path)
        
        # 如果文件不存在，返回原路径（可能是已有相对路径）
        if not original_path.exists():
            return image_path
        
        # 获取文件扩展名
        suffix = original_path.suffix
        
        # 使用村落名称作为文件名，清理特殊字符
        safe_name = "".join(c for c in village_name if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_name = safe_name.replace(' ', '_')
        new_filename = f"{safe_name}{suffix}"
        
        # 目标路径
        target_path = images_dir / new_filename
        
        # 如果目标文件已存在且不是同一个文件，生成唯一名称
        if target_path.exists() and target_path.resolve() != original_path.resolve():
            counter = 1
            while target_path.exists():
                new_filename = f"{safe_name}_{counter}{suffix}"
                target_path = images_dir / new_filename
                counter += 1
        
        try:
            # 复制文件（如果源文件和目标文件不同）
            if original_path.resolve() != target_path.resolve():
                shutil.copy2(original_path, target_path)
                print(f"村落图片已复制到: {target_path}")
            
            # 返回相对路径
            relative_path = f"images/{target_path.name}"
            return relative_path
            
        except Exception as e:
            print(f"处理村落图片失败: {e}")
            return image_path
    
    def process_gallery_paths(self, gallery_paths, village_name):
        """批量处理图库路径"""
        processed = []
        for path in gallery_paths:
            processed_path = self.process_image_path(path, village_name)
            if processed_path and processed_path not in processed:
                processed.append(processed_path)
        return processed

    def cancel(self):
        self.result = None
        self.dialog.destroy()

    def show(self):
        self.dialog.wait_window()
        return self.result


class VillageEditDialog:
    """村落编辑对话框"""
    def __init__(self, parent, db):
        self.parent = parent
        self.db = db
        self.result = None
        self.selected_villages = []  # 选中的村落列表

        self.dialog = tk.Toplevel(parent)
        self.dialog.title("村落信息管理")
        self.dialog.geometry("1000x700")
        self.dialog.resizable(True, True)
        self.dialog.transient(parent)
        # 使用grab_set确保对话框保持焦点
        self.dialog.grab_set()
        
        # 居中显示
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (1000 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (700 // 2)
        self.dialog.geometry(f"1000x700+{x}+{y}")
        
        self.create_widgets()
        
        # 绑定键盘事件
        self.dialog.bind("<Escape>", lambda e: self.cancel_dialog())
        
        # 焦点设置
        self.dialog.focus_set()
    
    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = tk.Frame(self.dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 顶部功能按钮
        self.create_top_buttons(main_frame)
        
        # 三列布局框架
        content_frame = tk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # 左侧：选择项（包含村落名称）
        self.create_selection_column(content_frame)
        
        # 右侧：信息
        self.create_info_column(content_frame)
        
        # 底部按钮
        self.create_bottom_buttons(main_frame)
    
    def create_top_buttons(self, parent):
        """创建顶部功能按钮"""
        top_frame = tk.Frame(parent)
        top_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 标题
        title_label = tk.Label(top_frame, text="村落信息管理", 
                             font=("Microsoft YaHei", 16, "bold"))
        title_label.pack(side=tk.LEFT)
        
        # 功能按钮
        button_frame = tk.Frame(top_frame)
        button_frame.pack(side=tk.RIGHT)
        
        # 新增按钮
        add_btn = tk.Button(button_frame, text="新增", command=self.add_village,
                           width=8, height=2, font=("Microsoft YaHei", 10),
                           bg="#4CAF50", fg="white")
        add_btn.pack(side=tk.LEFT, padx=2)
        
        # 修改按钮
        edit_btn = tk.Button(button_frame, text="修改", command=self.edit_village,
                           width=8, height=2, font=("Microsoft YaHei", 10),
                           bg="#2196F3", fg="white")
        edit_btn.pack(side=tk.LEFT, padx=2)
        
        # 合并按钮
        merge_btn = tk.Button(button_frame, text="合并", command=self.merge_villages,
                             width=8, height=2, font=("Microsoft YaHei", 10),
                             bg="#FF9800", fg="white")
        merge_btn.pack(side=tk.LEFT, padx=2)
        
        # 删除按钮
        delete_btn = tk.Button(button_frame, text="删除", command=self.delete_village,
                              width=8, height=2, font=("Microsoft YaHei", 10),
                              bg="#F44336", fg="white")
        delete_btn.pack(side=tk.LEFT, padx=2)
        
        # 更新来源地按钮
        update_btn = tk.Button(button_frame, text="更新来源地", command=self.update_village_origin,
                              width=10, height=2, font=("Microsoft YaHei", 10),
                              bg="#9C27B0", fg="white")
        update_btn.pack(side=tk.LEFT, padx=2)
        
        # 返回按钮
        return_btn = tk.Button(button_frame, text="返回", command=self.return_to_main,
                              width=8, height=2, font=("Microsoft YaHei", 10),
                              bg="#9E9E9E", fg="white")
        return_btn.pack(side=tk.LEFT, padx=2)
    
    def create_selection_column(self, parent):
        """创建左侧选择列"""
        # 选择列框架（包含村落名称）
        self.selection_frame = tk.LabelFrame(parent, text="村落列表", font=("Microsoft YaHei", 12, "bold"))
        self.selection_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # 排序按钮框架
        sort_frame = tk.Frame(self.selection_frame)
        sort_frame.pack(fill=tk.X, padx=5, pady=5)
        
        tk.Label(sort_frame, text="排序:", font=("Microsoft YaHei", 9)).pack(side=tk.LEFT)
        
        # 升序按钮
        self.sort_asc_btn = tk.Button(sort_frame, text="↑ 升序", command=self.sort_ascending,
                                     width=8, height=1, font=("Microsoft YaHei", 8),
                                     bg="#4CAF50", fg="white")
        self.sort_asc_btn.pack(side=tk.LEFT, padx=2)
        
        # 降序按钮
        self.sort_desc_btn = tk.Button(sort_frame, text="↓ 降序", command=self.sort_descending,
                                      width=8, height=1, font=("Microsoft YaHei", 8),
                                      bg="#2196F3", fg="white")
        self.sort_desc_btn.pack(side=tk.LEFT, padx=2)
        
        # 存储排序状态
        self.sort_order = "asc"  # asc 或 desc
        
        # 创建滚动区域
        canvas = tk.Canvas(self.selection_frame, highlightthickness=0)
        scrollbar = tk.Scrollbar(self.selection_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # 获取村落数据
        self.villages = self.get_all_locations()
        self.village_vars = {}  # 存储每个村落的选中状态
        
        # 创建村落选择项
        for i, village in enumerate(self.villages):
            var = tk.BooleanVar()
            self.village_vars[village['id']] = var
            
            # 创建选择框和标签
            item_frame = tk.Frame(scrollable_frame)
            item_frame.pack(fill=tk.X, pady=2)
            
            # 复选框
            checkbox = tk.Checkbutton(item_frame, variable=var, 
                                    command=lambda v=village: self.on_village_select(v))
            checkbox.pack(side=tk.LEFT, padx=5)
            
            # 村落名称
            name_label = tk.Label(item_frame, text=village['name'], 
                                font=("Microsoft YaHei", 10), anchor="w")
            name_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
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
    
    def sort_ascending(self):
        """按名称升序排序"""
        self.sort_order = "asc"
        self.refresh_village_list()
    
    def sort_descending(self):
        """按名称降序排序"""
        self.sort_order = "desc"
        self.refresh_village_list()
    
    def refresh_village_list(self):
        """刷新村落列表"""
        # 获取当前选中的村落
        selected_ids = []
        for village in self.villages:
            if self.village_vars.get(village['id']) and self.village_vars[village['id']].get():
                selected_ids.append(village['id'])
        
        # 重新获取村落数据并排序
        self.villages = self.get_all_locations()
        
        # 按名称排序
        if self.sort_order == "asc":
            self.villages.sort(key=lambda x: x['name'])
        else:
            self.villages.sort(key=lambda x: x['name'], reverse=True)
        
        # 重新创建选择列
        self.recreate_selection_column()
        
        # 恢复选中状态
        for village in self.villages:
            if village['id'] in selected_ids:
                self.village_vars[village['id']].set(True)
                if village not in self.selected_villages:
                    self.selected_villages.append(village)
    
    def recreate_selection_column(self):
        """重新创建选择列"""
        # 清除现有的选择列
        for widget in self.dialog.winfo_children():
            if isinstance(widget, tk.Frame):
                for child in widget.winfo_children():
                    if isinstance(child, tk.LabelFrame) and child.cget("text") == "村落列表":
                        child.destroy()
                        break
        
        # 重新创建选择列
        content_frame = None
        for widget in self.dialog.winfo_children():
            if isinstance(widget, tk.Frame):
                for child in widget.winfo_children():
                    if isinstance(child, tk.Frame):
                        content_frame = child
                        break
                if content_frame:
                    break
        
        if content_frame:
            self.create_selection_column(content_frame)
    
    def return_to_main(self):
        """返回主程序"""
        self.dialog.destroy()
    
    def create_name_column(self, parent):
        """创建中间名称列"""
        # 名称列框架
        name_frame = tk.LabelFrame(parent, text="名称", font=("Microsoft YaHei", 12, "bold"))
        name_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        # 创建滚动区域
        canvas = tk.Canvas(name_frame, highlightthickness=0)
        scrollbar = tk.Scrollbar(name_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # 创建村落名称列表（只显示名称，不重复显示）
        for village in self.villages:
            name_frame_item = tk.Frame(scrollable_frame)
            name_frame_item.pack(fill=tk.X, pady=2)
            
            # 村落名称
            name_label = tk.Label(name_frame_item, text=village['name'], 
                                font=("Microsoft YaHei", 10), anchor="w")
            name_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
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
    
    def create_info_column(self, parent):
        """创建右侧信息列"""
        # 信息列框架
        info_frame = tk.LabelFrame(parent, text="信息", font=("Microsoft YaHei", 12, "bold"))
        info_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        # 创建信息显示区域
        self.info_display_frame = tk.Frame(info_frame)
        self.info_display_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 初始显示提示信息
        self.info_label = tk.Label(self.info_display_frame, 
                                 text="请选择村落查看详细信息", 
                                 font=("Microsoft YaHei", 12), 
                                 fg="gray")
        self.info_label.pack(expand=True)
        
        # 存储当前选中的村落信息
        self.current_selected_village = None
    
    def create_bottom_buttons(self, parent):
        """创建底部按钮"""
        # 底部按钮已移到顶部，这里保留空方法以保持接口一致
        pass
    
    def get_all_locations(self):
        """获取所有村落信息（只从villages表获取）"""
        villages = self.db.list_villages()
        villages.sort(key=lambda x: x.get('name', ''))
        return villages
    
    def on_village_select(self, village):
        """村落选择事件处理"""
        if self.village_vars[village['id']].get():
            if village not in self.selected_villages:
                self.selected_villages.append(village)
            # 更新信息显示
            self.update_info_display(village)
        else:
            if village in self.selected_villages:
                self.selected_villages.remove(village)
            # 如果取消选择，清空信息显示
            if not self.selected_villages:
                self.update_info_display(None)
    
    def update_info_display(self, village):
        """更新信息显示"""
        # 清除当前显示
        for widget in self.info_display_frame.winfo_children():
            widget.destroy()
        
        if village is None:
            # 显示提示信息
            self.info_label = tk.Label(self.info_display_frame, 
                                     text="请选择村落查看详细信息", 
                                     font=("Microsoft YaHei", 12), 
                                     fg="gray")
            self.info_label.pack(expand=True)
            return
        
        # 显示选中村落的详细信息
        self.current_selected_village = village
        
        # 创建滚动区域
        canvas = tk.Canvas(self.info_display_frame, highlightthickness=0)
        scrollbar = tk.Scrollbar(self.info_display_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # 村落名称
        name_frame = tk.Frame(scrollable_frame)
        name_frame.pack(fill=tk.X, pady=(0, 10))
        
        name_label = tk.Label(name_frame, text=village['name'], 
                             font=("Microsoft YaHei", 16, "bold"), 
                             fg="#2E7D32")
        name_label.pack(anchor="w")
        
        # 详细信息
        details_frame = tk.Frame(scrollable_frame)
        details_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 连线颜色信息
        if village.get('color'):
            color_frame = tk.Frame(details_frame)
            color_frame.pack(fill=tk.X, pady=(0, 5))
            
            # 颜色显示
            color_display_frame = tk.Frame(color_frame)
            color_display_frame.pack(anchor="w")
            
            # 颜色方块
            color_square = tk.Canvas(color_display_frame, width=20, height=20, highlightthickness=0)
            color_square.pack(side=tk.LEFT)
            color_square.create_rectangle(0, 0, 20, 20, fill=village['color'], outline="black", width=1)
            
            # 颜色文字
            color_label = tk.Label(color_display_frame, 
                                 text=f"连线颜色: {village['color']}", 
                                 font=("Microsoft YaHei", 10), fg="gray")
            color_label.pack(side=tk.LEFT, padx=(8, 0))
        
        # 经纬度信息
        if village.get('latitude') and village.get('longitude'):
            coord_frame = tk.Frame(details_frame)
            coord_frame.pack(fill=tk.X, pady=(0, 5))
            
            coord_label = tk.Label(coord_frame, 
                                 text=f"坐标: {village['latitude']:.4f}, {village['longitude']:.4f}", 
                                 font=("Microsoft YaHei", 10), fg="gray")
            coord_label.pack(anchor="w")
        
        # 人口信息
        if village.get('population'):
            pop_frame = tk.Frame(details_frame)
            pop_frame.pack(fill=tk.X, pady=(0, 5))
            
            pop_label = tk.Label(pop_frame, 
                               text=f"人口: {village['population']}", 
                               font=("Microsoft YaHei", 10), fg="gray")
            pop_label.pack(anchor="w")
        
        # 来源地信息
        if village.get('origin_location'):
            origin_frame = tk.Frame(details_frame)
            origin_frame.pack(fill=tk.X, pady=(0, 5))
            
            origin_label = tk.Label(origin_frame, 
                                  text=f"来源地: {village['origin_location']}", 
                                  font=("Microsoft YaHei", 10), fg="gray")
            origin_label.pack(anchor="w")
        
        # 第一个迁入者信息
        if village.get('first_migrant_name'):
            migrant_frame = tk.Frame(details_frame)
            migrant_frame.pack(fill=tk.X, pady=(0, 5))
            
            migrant_info = f"第一个迁入者: {village['first_migrant_name']}"
            if village.get('first_migrant_generation') is not None:
                migrant_info += f" (第{village['first_migrant_generation']}代)"
            
            migrant_label = tk.Label(migrant_frame, 
                                   text=migrant_info, 
                                   font=("Microsoft YaHei", 10), fg="#1976D2")
            migrant_label.pack(anchor="w")
        
        # 繁衍代数信息
        if village.get('generations_in_village') is not None:
            gen_frame = tk.Frame(details_frame)
            gen_frame.pack(fill=tk.X, pady=(0, 5))
            
            gen_label = tk.Label(gen_frame, 
                               text=f"繁衍代数: {village['generations_in_village']} 代", 
                               font=("Microsoft YaHei", 10), fg="#388E3C")
            gen_label.pack(anchor="w")
        
        # 图片信息
        if village.get('image_gallery'):
            gallery_frame = tk.Frame(details_frame)
            gallery_frame.pack(fill=tk.X, pady=(0, 5))
            tk.Label(gallery_frame, text="图片：", font=("Microsoft YaHei", 10, "bold"), fg="gray").pack(anchor="w")
            for img_path in village['image_gallery']:
                display_name = os.path.basename(img_path) if os.path.basename(img_path) else img_path
                tk.Label(gallery_frame, text=f"- {display_name}", font=("Microsoft YaHei", 9), fg="#555555").pack(anchor="w")
        
        # 介绍信息
        if village.get('introduction'):
            intro_frame = tk.Frame(details_frame)
            intro_frame.pack(fill=tk.X, pady=(0, 5))
            
            intro_label = tk.Label(intro_frame, 
                                 text="介绍:", 
                                 font=("Microsoft YaHei", 10, "bold"), 
                                 fg="gray")
            intro_label.pack(anchor="w")
            
            intro_text = tk.Text(intro_frame, height=4, width=40, 
                               font=("Microsoft YaHei", 9), 
                               wrap=tk.WORD, state=tk.DISABLED)
            intro_text.pack(fill=tk.X, pady=(2, 0))
            
            # 设置介绍文本
            intro_text.config(state=tk.NORMAL)
            intro_text.insert(tk.END, village['introduction'])
            intro_text.config(state=tk.DISABLED)
        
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
    
    def add_village(self):
        """新增村落"""
        # 关键修复：不关闭当前对话框，使用self.dialog作为父窗口
        village_form = VillageForm(self.dialog, self.db)
        result = village_form.show()
        if result:
            # 新增完成后刷新当前对话框
            self.refresh_village_list()
        # 确保当前对话框仍然可见
        try:
            if hasattr(self, 'dialog') and self.dialog.winfo_exists():
                self.dialog.lift()
                self.dialog.focus_set()
        except:
            pass
    
    def edit_village(self):
        """修改村落"""
        if not self.selected_villages:
            try:
                messagebox.showwarning("提示", "请先选择一个村落")
            except:
                # 如果messagebox失败，使用print输出
                print("提示：请先选择一个村落")
            return
        
        if len(self.selected_villages) > 1:
            try:
                messagebox.showwarning("提示", "请只选择一个村落进行修改")
            except:
                # 如果messagebox失败，使用print输出
                print("提示：请只选择一个村落进行修改")
            return
        
        village = self.selected_villages[0]
        # 关键修复：不关闭当前对话框，直接调用edit_village_info
        self.edit_village_info(village['id'])
    
    def merge_villages(self):
        """合并村落"""
        if len(self.selected_villages) < 2:
            try:
                messagebox.showwarning("提示", "请选择至少两个村落进行合并")
            except:
                print("提示：请选择至少两个村落进行合并")
            return
        
        # 检查是否包含来自人物居住地的村落
        for village in self.selected_villages:
            if village.get('is_from_persons'):
                try:
                    messagebox.showwarning("提示", "不能合并来自人物居住地的村落")
                except:
                    print("提示：不能合并来自人物居住地的村落")
                return
        
        # 打开合并对话框
        self.dialog.destroy()
        self.merge_villages_dialog(self.selected_villages)
    
    def delete_village(self):
        """删除村落"""
        if not self.selected_villages:
            try:
                messagebox.showwarning("提示", "请先选择要删除的村落")
            except:
                print("提示：请先选择要删除的村落")
            return
        
        
        # 二次确认
        village_names = [v['name'] for v in self.selected_villages]
        if messagebox.askyesno("确认删除", 
            f"确定要删除以下村落吗？\n\n{', '.join(village_names)}\n\n"
            f"删除后：\n"
            f"1. 村落记录将被删除\n"
            f"2. 相关人物的居住地将变空白\n"
            f"3. 无法撤销\n\n"
            f"请谨慎操作！"):
            
            # 再次确认
            if messagebox.askyesno("二次确认", 
                f"删除生活地名称，人物中的生活地将变空白，请谨慎！\n\n"
                f"确定要删除以下村落吗？\n{', '.join(village_names)}"):
                
                try:
                    # 删除选中的村落
                    for village in self.selected_villages:
                        # 获取相关人物
                        related_persons = self.db.get_persons_by_village(village['id'])
                        
                        # 清空相关人物的village_id和location
                        for person in related_persons:
                            self.db.update_person_village(person['id'], None)
                        
                        # 删除村落记录
                        import sqlite3
                        conn = sqlite3.connect(self.db.db_path)
                        cursor = conn.cursor()
                        cursor.execute('DELETE FROM villages WHERE id = ?', (village['id'],))
                        conn.commit()
                        conn.close()
                    
                    messagebox.showinfo("成功", f"已删除 {len(self.selected_villages)} 个村落\n相关人物的居住地已清空")
                    # 刷新村落列表
                    self.refresh_village_list()
                    
                except Exception as e:
                    messagebox.showerror("错误", f"删除村落失败：{str(e)}")
    
    def update_village_origin(self):
        """更新村落来源地和迁入者信息"""
        # 确认对话框
        if not messagebox.askyesno("确认更新", 
            "确定要更新村落来源地和迁入者信息吗？\n\n"
            "此操作将：\n"
            "1. 对比父子节点的生活地，更新村落的来源地\n"
            "2. 计算每个村落的第一个迁入者信息\n"
            "3. 计算每个村落的繁衍代数\n\n"
            "此操作可能需要一些时间，请耐心等待..."):
            return
        
        # 创建进度对话框
        progress_dialog = tk.Toplevel(self.dialog)
        progress_dialog.title("更新中...")
        progress_dialog.geometry("500x200")
        progress_dialog.transient(self.dialog)
        progress_dialog.grab_set()
        
        # 居中显示
        progress_dialog.update_idletasks()
        x = (progress_dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (progress_dialog.winfo_screenheight() // 2) - (200 // 2)
        progress_dialog.geometry(f"500x200+{x}+{y}")
        
        # 进度信息
        info_label = tk.Label(progress_dialog, 
                             text="正在更新村落来源地和迁入者信息...\n\n请稍候...",
                             font=("Microsoft YaHei", 12),
                             justify=tk.LEFT)
        info_label.pack(pady=30)
        
        # 进度条
        progress_bar = ttk.Progressbar(progress_dialog, mode='indeterminate', length=400)
        progress_bar.pack(pady=20)
        progress_bar.start(10)
        
        # 结果标签
        result_label = tk.Label(progress_dialog, 
                               text="",
                               font=("Microsoft YaHei", 10),
                               fg="green")
        result_label.pack(pady=10)
        
        # 关闭按钮（初始状态为禁用）
        close_btn = tk.Button(progress_dialog, text="关闭", 
                             command=progress_dialog.destroy,
                             state=tk.DISABLED)
        close_btn.pack(pady=10)
        
        # 保存标准输出以便捕获更新过程的输出
        import sys
        from io import StringIO
        
        def run_update():
            """在后台线程中运行更新"""
            old_stdout = sys.stdout
            try:
                # 重定向标准输出以捕获更新信息
                sys.stdout = StringIO()
                
                # 执行更新
                update_village_origin_location(self.db.db_path)
                
                # 获取输出
                output = sys.stdout.getvalue()
                sys.stdout = old_stdout
                
                # 在主线程中更新UI
                self.dialog.after(0, lambda: self.update_complete(progress_dialog, 
                                                                   progress_bar, 
                                                                   result_label, 
                                                                   close_btn, 
                                                                   output, 
                                                                   True))
            except Exception as e:
                # 恢复标准输出
                if sys.stdout != old_stdout:
                    sys.stdout = old_stdout
                error_msg = f"更新失败：{str(e)}"
                import traceback
                error_msg += f"\n\n详细信息：\n{traceback.format_exc()}"
                # 在主线程中更新UI
                self.dialog.after(0, lambda: self.update_complete(progress_dialog, 
                                                                   progress_bar, 
                                                                   result_label, 
                                                                   close_btn, 
                                                                   error_msg, 
                                                                   False))
        
        # 在后台线程中执行更新
        thread = threading.Thread(target=run_update, daemon=True)
        thread.start()
    
    def update_complete(self, dialog, progress_bar, result_label, close_btn, message, success):
        """更新完成后的UI更新"""
        progress_bar.stop()
        
        if success:
            result_label.config(text="更新完成！", fg="green")
            # 刷新村落列表以显示更新后的信息
            self.refresh_village_list()
            # 显示成功消息
            try:
                messagebox.showinfo("更新完成", 
                    "村落来源地和迁入者信息更新完成！\n\n"
                    "已更新以下信息：\n"
                    "1. 村落的来源地（根据父子节点生活地对比）\n"
                    "2. 每个村落的第一个迁入者姓名\n"
                    "3. 第一个迁入者的代数\n"
                    "4. 每个村落的繁衍代数\n\n"
                    "请在村落列表中查看更新后的信息。")
            except:
                pass
        else:
            result_label.config(text="更新失败，请查看错误信息", fg="red")
            # 显示错误消息
            try:
                # 截取错误信息的前500个字符，避免对话框过大
                error_preview = message[:500] + ("..." if len(message) > 500 else "")
                messagebox.showerror("更新失败", 
                    f"更新过程中发生错误：\n\n{error_preview}\n\n"
                    f"请检查数据库和人物数据是否正确。")
            except:
                pass
        
        close_btn.config(state=tk.NORMAL)
    
    def merge_villages_dialog(self, villages):
        """合并村落对话框"""
        merge_dialog = tk.Toplevel(self.parent)
        merge_dialog.title("合并村落")
        merge_dialog.geometry("720x700")
        merge_dialog.resizable(True, True)
        merge_dialog.transient(self.parent)
        merge_dialog.grab_set()
        
        # 居中显示
        merge_dialog.update_idletasks()
        x = (merge_dialog.winfo_screenwidth() // 2) - (720 // 2)
        y = (merge_dialog.winfo_screenheight() // 2) - (700 // 2)
        merge_dialog.geometry(f"720x700+{x}+{y}")
        
        # 主框架
        main_frame = tk.Frame(merge_dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 标题
        title_label = tk.Label(main_frame, text="合并村落", 
                              font=("Microsoft YaHei", 14, "bold"))
        title_label.pack(pady=(0, 20))
        
        # 说明
        info_label = tk.Label(main_frame, 
                            text="选择要合并的村落，并输入合并后的村落名称：",
                            font=("Microsoft YaHei", 10))
        info_label.pack(pady=(0, 20))
        
        # 村落列表
        list_frame = tk.Frame(main_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        # 创建滚动区域
        canvas = tk.Canvas(list_frame, highlightthickness=0)
        scrollbar = tk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # 显示要合并的村落
        for village in villages:
            village_frame = tk.Frame(scrollable_frame)
            village_frame.pack(fill=tk.X, pady=2)
            
            name_label = tk.Label(village_frame, text=village['name'], 
                                 font=("Microsoft YaHei", 10), anchor="w")
            name_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            
            details = []
            if village.get('population') is not None:
                details.append(f"人口: {village['population']}")
            if village.get('color'):
                details.append(f"颜色: {village['color']}")
            if village.get('latitude') is not None and village.get('longitude') is not None:
                details.append(f"坐标: {village['latitude']:.4f},{village['longitude']:.4f}")
            if details:
                tk.Label(village_frame, text=" | ".join(details), 
                         font=("Microsoft YaHei", 8), fg="gray").pack(side=tk.RIGHT, padx=5)
        
        # 布局滚动区域
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 合并后名称选择
        name_frame = tk.Frame(main_frame)
        name_frame.pack(fill=tk.X, pady=(0, 20))
        
        tk.Label(name_frame, text="合并后名称：", 
                font=("Microsoft YaHei", 10)).pack(side=tk.LEFT)
        
        # 创建名称选择框架
        name_selection_frame = tk.Frame(name_frame)
        name_selection_frame.pack(side=tk.LEFT, padx=(10, 0), fill=tk.X, expand=True)
        
        # 单选按钮选择村落名称
        selected_name = tk.StringVar()
        selected_name.set(villages[0]['name'])  # 默认选择第一个村落名称
        
        for village in villages:
            radio_frame = tk.Frame(name_selection_frame)
            radio_frame.pack(fill=tk.X, pady=2)
            
            radio_btn = tk.Radiobutton(radio_frame, 
                                     text=village['name'], 
                                     variable=selected_name, 
                                     value=village['name'],
                                     font=("Microsoft YaHei", 10))
            radio_btn.pack(side=tk.LEFT)
            
            # 显示村落详细信息
            if village.get('population'):
                detail_label = tk.Label(radio_frame, 
                                       text=f"(人口: {village['population']})", 
                                       font=("Microsoft YaHei", 8), fg="gray")
                detail_label.pack(side=tk.LEFT, padx=(10, 0))
        
        # 自定义名称输入
        custom_frame = tk.Frame(name_selection_frame)
        custom_frame.pack(fill=tk.X, pady=(10, 0))
        
        custom_radio = tk.Radiobutton(custom_frame, 
                                    text="自定义名称：", 
                                    variable=selected_name, 
                                    value="custom",
                                    font=("Microsoft YaHei", 10))
        custom_radio.pack(side=tk.LEFT)
        
        name_entry = tk.Entry(custom_frame, font=("Microsoft YaHei", 10), width=20)
        name_entry.pack(side=tk.LEFT, padx=(10, 0))
        
        # 绑定自定义名称输入事件
        def on_custom_select():
            if selected_name.get() == "custom":
                name_entry.focus()
            else:
                name_entry.delete(0, tk.END)
        
        custom_radio.config(command=on_custom_select)

        # 属性选择区域
        compare_frame = tk.LabelFrame(main_frame, text="合并信息选择", font=("Microsoft YaHei", 11, "bold"), padx=10, pady=10)
        compare_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))

        color_var = tk.StringVar(value="")
        geo_var = tk.StringVar(value="")
        pop_var = tk.StringVar(value="")

        # 去重后的可选值及来源
        color_sources = {}
        geo_sources = {}
        geo_values = {}
        pop_sources = {}
        for v in villages:
            if v.get('color'):
                color_sources.setdefault(v['color'], []).append(v['name'])
            lat, lon = v.get('latitude'), v.get('longitude')
            if lat is not None and lon is not None:
                key = f"{lat},{lon}"
                geo_sources.setdefault(key, []).append(v['name'])
                geo_values[key] = (lat, lon)
            if v.get('population') is not None:
                pop_sources.setdefault(str(v['population']), []).append(v['name'])

        color_options = list(color_sources.keys())
        geo_options = list(geo_sources.keys())
        pop_options = list(pop_sources.keys())

        if color_options:
            color_var.set(color_options[0])
        if geo_options:
            geo_var.set(geo_options[0])
        if pop_options:
            pop_var.set(pop_options[0])

        def build_option_section(title, options, variable, formatter, empty_tip):
            section = tk.LabelFrame(compare_frame, text=title, font=("Microsoft YaHei", 10, "bold"), padx=8, pady=6)
            section.pack(fill=tk.X, pady=(0, 10))
            if not options:
                tk.Label(section, text="无可选值，将保持为空。", font=("Microsoft YaHei", 9), fg="gray").pack(anchor="w")
                return
            for opt in options:
                tk.Radiobutton(section, 
                               text=formatter(opt), 
                               variable=variable, 
                               value=opt,
                               font=("Microsoft YaHei", 9),
                               anchor="w",
                               justify=tk.LEFT).pack(anchor="w", pady=1)
            tk.Radiobutton(section, 
                           text=empty_tip, 
                           variable=variable, 
                           value="",
                           font=("Microsoft YaHei", 9),
                           anchor="w",
                           justify=tk.LEFT).pack(anchor="w", pady=(4, 0))

        build_option_section(
            "连线颜色", 
            color_options, 
            color_var, 
            lambda opt: f"{opt}（来源：{', '.join(color_sources[opt])}）", 
            "不设置颜色"
        )

        build_option_section(
            "地理位置（纬度,经度）",
            geo_options,
            geo_var,
            lambda opt: f"{geo_values[opt][0]:.6f}, {geo_values[opt][1]:.6f}（来源：{', '.join(geo_sources[opt])}）",
            "不设置坐标"
        )

        build_option_section(
            "人口",
            pop_options,
            pop_var,
            lambda opt: f"{opt}（来源：{', '.join(pop_sources[opt])}）",
            "人口留空/0"
        )

        # 合并说明
        tk.Label(compare_frame, 
                 text="提示：图片和文字介绍将自动合并，无需选择。",
                 font=("Microsoft YaHei", 9),
                 fg="#555555").pack(anchor="w", pady=(6, 0))
        
        # 按钮框架
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        def confirm_merge():
            # 获取选择的名称
            selected_name_value = selected_name.get()
            if selected_name_value == "custom":
                new_name = name_entry.get().strip()
                if not new_name:
                    try:
                        messagebox.showwarning("提示", "请输入自定义村落名称")
                    except:
                        print("提示：请输入自定义村落名称")
                    return
            else:
                new_name = selected_name_value
            
            if messagebox.askyesno("确认合并", 
                f"确定要将以下村落合并为 '{new_name}' 吗？\n\n"
                f"{', '.join([v['name'] for v in villages])}\n\n"
                f"合并后：\n"
                f"1. 选中的村落将被删除\n"
                f"2. 相关人物的居住地将更新为 '{new_name}'\n"
                f"3. 无法撤销"):
                
                try:
                    selected_color = color_var.get().strip() or None
                    selected_geo = geo_var.get().strip()
                    lat_val = lon_val = None
                    if selected_geo:
                        try:
                            lat_val_str, lon_val_str = selected_geo.split(",", 1)
                            lat_val = float(lat_val_str)
                            lon_val = float(lon_val_str)
                        except Exception:
                            messagebox.showerror("错误", "地理位置格式有误，请重新选择。")
                            return
                    selected_pop = pop_var.get().strip()
                    pop_val = 0
                    if selected_pop:
                        try:
                            pop_val = int(float(selected_pop))
                        except Exception:
                            messagebox.showerror("错误", "人口格式有误，请重新选择。")
                            return

                    merged_gallery = []
                    for v in villages:
                        for img in [v.get('image_url')] + (v.get('image_gallery') or []):
                            if img and img not in merged_gallery:
                                merged_gallery.append(img)

                    intro_parts = [f"{v['name']}：{v['introduction']}" for v in villages if v.get('introduction')]
                    merged_intro = f"由 {', '.join([v['name'] for v in villages])} 合并而成"
                    if intro_parts:
                        merged_intro += "\n\n" + "\n\n".join(intro_parts)
                    
                    # 创建新的合并村落
                    new_village_id = self.db.add_village(
                        name=new_name,
                        latitude=lat_val,
                        longitude=lon_val,
                        population=pop_val,
                        image_gallery=merged_gallery,
                        introduction=merged_intro,
                        color=selected_color
                    )
                    
                    # 更新相关人物的居住地
                    for village in villages:
                        related_persons = self.db.get_persons_by_village(village['id'])
                        for person in related_persons:
                            self.db.update_person_village(person['id'], new_village_id)
                        
                        # 删除原村落
                        import sqlite3
                        conn = sqlite3.connect(self.db.db_path)
                        cursor = conn.cursor()
                        cursor.execute('DELETE FROM villages WHERE id = ?', (village['id'],))
                        conn.commit()
                        conn.close()
                    
                    messagebox.showinfo("成功", f"村落合并完成！\n合并为: {new_name}")
                    merge_dialog.destroy()
                    # 刷新村落列表
                    self.refresh_village_list()
                    
                except Exception as e:
                    messagebox.showerror("错误", f"合并村落失败：{str(e)}")
        
        def cancel_merge():
            merge_dialog.destroy()
        
        tk.Button(button_frame, text="确认合并", command=confirm_merge, 
                 width=12, font=("Microsoft YaHei", 10)).pack(side=tk.LEFT)
        tk.Button(button_frame, text="取消", command=cancel_merge, 
                 width=10, font=("Microsoft YaHei", 10)).pack(side=tk.RIGHT)
        
        # 焦点设置
        name_entry.focus_set()
    
    def edit_village_info(self, village_id):
        """编辑指定村落的信息"""
        # 所有村落都是真实的数据库记录，直接编辑
        # 关键修复：使用self.dialog作为父窗口，而不是self.parent
        village_form = VillageForm(self.dialog, self.db, village_id)
        result = village_form.show()
        if result:
            # 编辑完成后刷新当前对话框
            self.refresh_village_list()
        # 无论是否保存，都保持在村落信息管理界面
        # 确保当前对话框仍然可见
        try:
            if hasattr(self, 'dialog') and self.dialog.winfo_exists():
                self.dialog.lift()
                self.dialog.focus_set()
        except:
            pass
    
    def refresh_village_list(self):
        """刷新村落列表"""
        # 检查对话框是否仍然存在
        try:
            if not hasattr(self, 'selection_frame') or not self.selection_frame.winfo_exists():
                return
        except:
            return
        
        # 重新获取村落数据
        self.villages = self.get_all_locations()
        
        # 清空现有的选择项（只清除滚动区域内的Frame，保留滚动条和排序按钮）
        try:
            # 找到滚动区域内的Frame并清除
            for widget in self.selection_frame.winfo_children():
                if isinstance(widget, tk.Canvas):
                    # 找到Canvas内的scrollable_frame
                    for child in widget.winfo_children():
                        if isinstance(child, tk.Frame):
                            # 清除scrollable_frame内的所有Frame
                            for item in child.winfo_children():
                                if isinstance(item, tk.Frame):
                                    item.destroy()
                    break
        except:
            return
        
        # 重新创建村落选择项
        try:
            # 找到scrollable_frame
            scrollable_frame = None
            for widget in self.selection_frame.winfo_children():
                if isinstance(widget, tk.Canvas):
                    for child in widget.winfo_children():
                        if isinstance(child, tk.Frame):
                            scrollable_frame = child
                            break
                    break
            
            if scrollable_frame:
                # 清空选择状态
                self.village_vars = {}
                self.selected_villages = []  # 关键修复：清空选中的村落列表
                for i, village in enumerate(self.villages):
                    var = tk.BooleanVar()
                    self.village_vars[village['id']] = var
                    
                    # 创建选择框和标签
                    item_frame = tk.Frame(scrollable_frame)
                    item_frame.pack(fill=tk.X, pady=2)
                    
                    # 复选框
                    checkbox = tk.Checkbutton(item_frame, variable=var, 
                                              command=lambda v=village: self.on_village_select(v))
                    checkbox.pack(side=tk.LEFT, padx=5)
                    
                    # 村落名称
                    name_label = tk.Label(item_frame, text=village['name'], 
                                        font=("Microsoft YaHei", 10), anchor="w")
                    name_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        except:
            return
    
    def cancel_dialog(self):
        """取消对话框"""
        self.dialog.destroy()
    
    def show(self):
        """显示对话框"""
        self.dialog.wait_window()
        return self.result
