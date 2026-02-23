#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
外观设置模块
管理字体、颜色、主题等外观设置
"""

import tkinter as tk
from tkinter import ttk, colorchooser, messagebox
import json
import os
import tkinter.font as tkfont


class AppearanceManager:
    """外观管理器"""
    
    def __init__(self, config_file="appearance_config.json"):
        self.config_file = config_file
        self.settings = self.load_settings()
        
        # 预定义的主题
        self.themes = {
            "默认": {
                "canvas_bg": "#FFFFFF",
                "node_colors": ["#FFE6E6", "#E6F3FF", "#E6FFE6", "#FFF0E6", "#F0E6FF"],
                "text_color": "#000000",
                "line_color": "#808080",
                "selected_color": "#FF0000"
            },
            "护眼绿": {
                "canvas_bg": "#F0F8F0",
                "node_colors": ["#E8F5E8", "#E0F0E0", "#D8F0D8", "#D0F0D0", "#C8F0C8"],
                "text_color": "#2F4F2F",
                "line_color": "#708070",
                "selected_color": "#FF6B6B"
            },
            "深色": {
                "canvas_bg": "#2F3349",
                "node_colors": ["#4A4E69", "#5A5E79", "#6A6E89", "#7A7E99", "#8A8EA9"],
                "text_color": "#E8E8E8",
                "line_color": "#9B9B9B",
                "selected_color": "#FFD93D"
            },
            "温暖": {
                "canvas_bg": "#FFF8F0",
                "node_colors": ["#FFE4B5", "#FFDAB9", "#FFE4E1", "#F0E68C", "#DDA0DD"],
                "text_color": "#8B4513",
                "line_color": "#CD853F",
                "selected_color": "#FF4500"
            }
        }
    
    def load_settings(self):
        """加载设置"""
        default_settings = {
            "font_family": "Microsoft YaHei",
            "font_size": 10,
            "canvas_bg": "#FFFFFF",
            "node_colors": ["#FFE6E6", "#E6F3FF", "#E6FFE6", "#FFF0E6", "#F0E6FF"],
            "text_color": "#000000",
            "line_color": "#808080",
            "selected_color": "#FF0000",
            "theme": "默认"
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded_settings = json.load(f)
                    default_settings.update(loaded_settings)
            except Exception as e:
                print(f"加载外观设置失败: {e}")
        
        return default_settings
    
    def save_settings(self):
        """保存设置"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存外观设置失败: {e}")
    
    def get_font(self):
        """获取字体设置"""
        return (self.settings["font_family"], self.settings["font_size"])
    
    def set_font(self, family, size):
        """设置字体"""
        self.settings["font_family"] = family
        self.settings["font_size"] = size
        self.save_settings()
    
    def get_canvas_bg(self):
        """获取画布背景色"""
        return self.settings["canvas_bg"]
    
    def set_canvas_bg(self, color):
        """设置画布背景色"""
        self.settings["canvas_bg"] = color
        self.save_settings()
    
    def get_node_colors(self):
        """获取节点颜色"""
        return self.settings["node_colors"]
    
    def get_text_color(self):
        """获取文字颜色"""
        return self.settings["text_color"]
    
    def get_line_color(self):
        """获取连线颜色"""
        return self.settings["line_color"]
    
    def get_selected_color(self):
        """获取选中颜色"""
        return self.settings["selected_color"]
    
    def apply_theme(self, theme_name):
        """应用主题"""
        if theme_name in self.themes:
            theme = self.themes[theme_name]
            self.settings.update(theme)
            self.settings["theme"] = theme_name
            self.save_settings()
            return True
        return False
    
    def get_current_theme(self):
        """获取当前主题"""
        return self.settings.get("theme", "默认")


class AppearanceDialog:
    """外观设置对话框"""
    
    def __init__(self, parent, appearance_manager, canvas):
        self.parent = parent
        self.appearance_manager = appearance_manager
        self.canvas = canvas
        self.result = None
    
    def show(self):
        """显示对话框"""
        dialog = tk.Toplevel(self.parent)
        dialog.title("外观设置")
        dialog.geometry("600x500")
        dialog.resizable(True, True)
        dialog.minsize(550, 450)
        dialog.transient(self.parent)
        dialog.grab_set()
        
        # 居中显示
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (600 // 2)
        y = (dialog.winfo_screenheight() // 2) - (500 // 2)
        dialog.geometry(f"600x500+{x}+{y}")
        
        # 创建笔记本控件
        notebook = ttk.Notebook(dialog)
        notebook.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # 字体设置页面
        font_frame = ttk.Frame(notebook)
        notebook.add(font_frame, text="🔤 字体设置")
        self.create_font_settings(font_frame)
        
        # 颜色主题页面
        color_frame = ttk.Frame(notebook)
        notebook.add(color_frame, text="🎨 颜色主题")
        self.create_color_settings(color_frame)
        
        # 高级设置页面
        advanced_frame = ttk.Frame(notebook)
        notebook.add(advanced_frame, text="⚙️ 高级设置")
        self.create_advanced_settings(advanced_frame)
        
        # 底部按钮
        button_frame = ttk.Frame(dialog)
        button_frame.pack(fill=tk.X, padx=15, pady=(0, 15))
        
        ttk.Button(button_frame, text="应用", 
                  command=self.apply_settings).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="确定", 
                  command=self.save_and_close).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="取消", 
                  command=dialog.destroy).pack(side=tk.RIGHT)
        
        # 预览按钮
        ttk.Button(button_frame, text="预览效果", 
                  command=self.preview_settings).pack(side=tk.LEFT)
        
        dialog.wait_window()
        return self.result
    
    def create_font_settings(self, parent):
        """创建字体设置"""
        # 字体选择
        font_frame = ttk.LabelFrame(parent, text="字体设置", padding=15)
        font_frame.pack(fill=tk.X, pady=(0, 15))
        
        # 字体族
        ttk.Label(font_frame, text="字体族:").grid(row=0, column=0, sticky="w", pady=5)
        
        self.font_family_var = tk.StringVar(value=self.appearance_manager.settings["font_family"])
        # 获取系统字体，失败则使用回退列表
        try:
            system_fonts = sorted(set(tkfont.families()))
        except Exception:
            system_fonts = []
        fallback_fonts = [
            "Microsoft YaHei", "SimSun", "SimHei", "KaiTi", "FangSong",
            "Arial", "Times New Roman", "Courier New"
        ]
        font_families = system_fonts if system_fonts else fallback_fonts
        
        font_combo = ttk.Combobox(
            font_frame,
            textvariable=self.font_family_var,
            values=font_families,
            width=20,
            state="readonly"
        )
        font_combo.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=5)
        
        # 字体大小
        ttk.Label(font_frame, text="字体大小:").grid(row=1, column=0, sticky="w", pady=5)
        
        self.font_size_var = tk.IntVar(value=self.appearance_manager.settings["font_size"])
        size_spinbox = ttk.Spinbox(font_frame, from_=8, to=20, width=10, 
                                  textvariable=self.font_size_var)
        size_spinbox.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=5)
        
        # 字体预览
        ttk.Label(font_frame, text="预览:").grid(row=2, column=0, sticky="w", pady=5)
        
        self.font_preview = tk.Label(font_frame, text="族谱思维导图 Family Tree", 
                                    bg="white", relief=tk.SUNKEN, width=30, height=2)
        self.font_preview.grid(row=2, column=1, sticky="w", padx=(10, 0), pady=5)
        
        # 绑定字体变化事件
        font_combo.bind("<<ComboboxSelected>>", self.update_font_preview)
        size_spinbox.bind("<KeyRelease>", self.update_font_preview)
        
        self.update_font_preview()
    
    def create_color_settings(self, parent):
        """创建颜色设置"""
        # 主题选择
        theme_frame = ttk.LabelFrame(parent, text="预设主题", padding=15)
        theme_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.theme_var = tk.StringVar(value=self.appearance_manager.get_current_theme())
        
        themes = list(self.appearance_manager.themes.keys())
        for i, theme in enumerate(themes):
            ttk.Radiobutton(theme_frame, text=theme, variable=self.theme_var, 
                           value=theme, command=self.apply_theme_preview).grid(
                           row=i//2, column=i%2, sticky="w", padx=10, pady=5)
        
        # 自定义颜色
        custom_frame = ttk.LabelFrame(parent, text="自定义颜色", padding=15)
        custom_frame.pack(fill=tk.X, pady=(0, 15))
        
        # 画布背景色
        ttk.Label(custom_frame, text="画布背景:").grid(row=0, column=0, sticky="w", pady=5)
        
        self.canvas_bg_var = tk.StringVar(value=self.appearance_manager.get_canvas_bg())
        self.canvas_bg_button = tk.Button(custom_frame, text="选择颜色", 
                                         command=self.choose_canvas_bg, width=15)
        self.canvas_bg_button.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=5)
        
        # 文字颜色
        ttk.Label(custom_frame, text="文字颜色:").grid(row=1, column=0, sticky="w", pady=5)
        
        self.text_color_var = tk.StringVar(value=self.appearance_manager.get_text_color())
        self.text_color_button = tk.Button(custom_frame, text="选择颜色", 
                                          command=self.choose_text_color, width=15)
        self.text_color_button.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=5)
        
        self.update_color_buttons()
    
    def create_advanced_settings(self, parent):
        """创建高级设置"""
        # 显示设置
        display_frame = ttk.LabelFrame(parent, text="显示设置", padding=15)
        display_frame.pack(fill=tk.X, pady=(0, 15))
        
        # 节点间距
        ttk.Label(display_frame, text="节点间距:").grid(row=0, column=0, sticky="w", pady=5)
        
        self.node_spacing_var = tk.IntVar(value=60)
        spacing_spinbox = ttk.Spinbox(display_frame, from_=40, to=100, width=10, 
                                     textvariable=self.node_spacing_var)
        spacing_spinbox.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=5)
        
        # 节点大小
        ttk.Label(display_frame, text="节点基础宽度:").grid(row=1, column=0, sticky="w", pady=5)
        
        self.node_width_var = tk.IntVar(value=100)
        width_spinbox = ttk.Spinbox(display_frame, from_=80, to=200, width=10, 
                                   textvariable=self.node_width_var)
        width_spinbox.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=5)
        
        # 操作提示
        tips_frame = ttk.LabelFrame(parent, text="操作提示", padding=15)
        tips_frame.pack(fill=tk.X)
        
        tips_text = """
💡 使用提示：
• 鼠标滚轮：放大/缩小画布
• Shift+滚轮：上下滚动画布
• 右侧/底部滚动条：精确滚动定位
• 字体大小会自动调整节点尺寸
• 主题切换会立即预览效果
        """
        
        ttk.Label(tips_frame, text=tips_text.strip(), justify=tk.LEFT, 
                 font=("Microsoft YaHei", 9)).pack(anchor="w")
    
    def update_font_preview(self, event=None):
        """更新字体预览"""
        try:
            family = self.font_family_var.get()
            size = self.font_size_var.get()
            self.font_preview.config(font=(family, size))
        except:
            pass
    
    def apply_theme_preview(self):
        """应用主题预览"""
        theme_name = self.theme_var.get()
        if theme_name in self.appearance_manager.themes:
            theme = self.appearance_manager.themes[theme_name]
            
            # 更新颜色变量
            self.canvas_bg_var.set(theme["canvas_bg"])
            self.text_color_var.set(theme["text_color"])
            
            # 更新颜色按钮
            self.update_color_buttons()
    
    def choose_canvas_bg(self):
        """选择画布背景色"""
        color = colorchooser.askcolor(color=self.canvas_bg_var.get())[1]
        if color:
            self.canvas_bg_var.set(color)
            self.update_color_buttons()
    
    def choose_text_color(self):
        """选择文字颜色"""
        color = colorchooser.askcolor(color=self.text_color_var.get())[1]
        if color:
            self.text_color_var.set(color)
            self.update_color_buttons()
    
    def update_color_buttons(self):
        """更新颜色按钮显示"""
        try:
            self.canvas_bg_button.config(bg=self.canvas_bg_var.get())
            self.text_color_button.config(bg=self.text_color_var.get())
        except:
            pass
    
    def preview_settings(self):
        """预览设置"""
        # 临时应用设置到画布
        self.apply_to_canvas(preview=True)
        messagebox.showinfo("预览", "设置已临时应用到画布，可以查看效果")
    
    def apply_settings(self):
        """应用设置"""
        self.apply_to_canvas(preview=False)
        messagebox.showinfo("应用", "设置已应用")
    
    def save_and_close(self):
        """保存并关闭"""
        self.apply_to_canvas(preview=False)
        self.result = True
        messagebox.showinfo("保存", "外观设置已保存")
        # 不关闭对话框，让用户手动关闭
    
    def apply_to_canvas(self, preview=False):
        """应用设置到画布"""
        try:
            # 应用主题
            theme_name = self.theme_var.get()
            if not preview:
                self.appearance_manager.apply_theme(theme_name)
            
            # 应用字体
            family = self.font_family_var.get()
            size = self.font_size_var.get()
            if not preview:
                self.appearance_manager.set_font(family, size)
            
            # 应用颜色
            canvas_bg = self.canvas_bg_var.get()
            if not preview:
                self.appearance_manager.set_canvas_bg(canvas_bg)
            
            # 更新画布外观
            self.update_canvas_appearance(family, size, canvas_bg, theme_name)
            
        except Exception as e:
            messagebox.showerror("错误", f"应用设置失败: {str(e)}")
    
    def update_canvas_appearance(self, font_family, font_size, canvas_bg, theme_name):
        """更新画布外观"""
        # 更新画布背景
        self.canvas.config(bg=canvas_bg)
        
        # 更新节点颜色
        if theme_name in self.appearance_manager.themes:
            theme = self.appearance_manager.themes[theme_name]
            
            # 更新所有节点的颜色
            for node in self.canvas.nodes:
                node.colors = theme["node_colors"]
                node.color = node.colors[node.level % len(node.colors)]
        
        # 更新字体大小并调整节点尺寸
        for node in self.canvas.nodes:
            # 根据字体大小调整节点尺寸
            text_width = len(node.get_display_text()) * (font_size * 0.8)
            node.width = max(80, int(text_width))
            node.height = max(30, font_size + 20)
        
        # 重新绘制画布
        self.canvas.update_layout()
        self.canvas.draw_tree()


# 全局外观管理器
appearance_manager = AppearanceManager()


def get_appearance_manager():
    """获取外观管理器实例"""
    return appearance_manager
