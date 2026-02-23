#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
部署配置管理器
管理系统的外观设置、系统参数、主题配置等
"""

import json
import os
import platform
import tkinter as tk
from tkinter import ttk, messagebox, colorchooser
import tkinter.font as tkfont
import subprocess
import sys


class DeploymentConfigManager:
    """部署配置管理器"""
    
    def __init__(self, config_file="deployment_config.json"):
        self.config_file = config_file
        self.config = self.load_config()
        self.detect_system_info()
    
    def load_config(self):
        """加载配置文件"""
        default_config = {
            "version": "1.0.0",
            "appearance": {
                "font": {"family": "Microsoft YaHei", "size": 12, "weight": "normal", "style": "normal"},
                "text": {"color": "#2C3E50", "size": 12, "line_height": 1.2},
                "node": {"width": 100, "height": 30, "min_width": 80, "min_height": 30, "padding": 10, 
                        "border_width": 1, "border_radius": 5, "spacing_x": 200, "spacing_y": 60,
                        "spouse_extra_height": 20, "badge_font_size": 10},
                "colors": {
                    "level_colors": ["#FFE6E6", "#E6F3FF", "#E6FFE6", "#FFF0E6", "#F0E6FF"],
                    "text_color": "#2C3E50", "line_color": "#7F8C8D", "selected_color": "#E74C3C",
                    "hover_color": "#3498DB", "background": "#FFFFFF"
                },
                "lines": {"width": 2, "color": "#7F8C8D", "style": "solid", "arrow_size": 8, "connection_style": "curved", "length_multiplier": 1.0},
                "canvas": {"background": "#F8F9FA", "grid": {"enabled": False, "color": "#E9ECEF", "size": 20}}
            },
            "system": {
                "display": {"screen_width": 1920, "screen_height": 1080, "dpi": 96, "scale_factor": 1.0,
                           "fullscreen": False, "window_size": "1200x800", "window_position": "center"},
                "performance": {"max_nodes": 1000, "render_quality": "high", "animation_enabled": True,
                              "auto_save": True, "auto_save_interval": 300},
                "layout": {"auto_layout": True, "layout_algorithm": "hierarchical", "spacing_multiplier": 1.0, "compact_mode": False}
            },
            "ui": {
                "toolbar": {"enabled": True, "position": "top", "style": "modern", "buttons": []},
                "statusbar": {"enabled": True, "position": "bottom", "show_node_count": True, "show_zoom_level": True, "show_cursor_position": True},
                "info_panel": {"enabled": True, "position": "right", "width": 300, "collapsible": True,
                              "show_person_details": True, "show_relationships": True, "show_statistics": True},
                "menu": {"style": "modern", "show_shortcuts": True, "grouped": True}
            },
            "themes": {},
            "desktop_environments": {},
            "accessibility": {"high_contrast": False, "large_fonts": False, "keyboard_navigation": True,
                            "screen_reader_support": True, "color_blind_friendly": False, "focus_indicators": True},
            "advanced": {"debug_mode": False, "logging_level": "info", "performance_monitoring": False,
                        "experimental_features": False, "custom_styles": False, "plugin_support": False}
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                    # 深度合并配置
                    self.merge_config(default_config, loaded_config)
            except Exception as e:
                print(f"加载配置文件失败: {e}")
                return default_config
        
        return default_config
    
    def merge_config(self, default, loaded):
        """深度合并配置"""
        for key, value in loaded.items():
            if key in default and isinstance(default[key], dict) and isinstance(value, dict):
                self.merge_config(default[key], value)
            else:
                default[key] = value
    
    def save_config(self):
        """保存配置"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存配置文件失败: {e}")
            return False
    
    def detect_system_info(self):
        """检测系统信息"""
        # 确保桌面环境键存在
        self.config.setdefault("desktop_environments", {})
        self.config["desktop_environments"].setdefault("linux", {})
        self.config["desktop_environments"].setdefault("windows", {})
        self.config["desktop_environments"].setdefault("macos", {})

        system = platform.system().lower()
        
        # 检测屏幕分辨率
        try:
            if system == "windows":
                import tkinter as tk
                root = tk.Tk()
                screen_width = root.winfo_screenwidth()
                screen_height = root.winfo_screenheight()
                root.destroy()
            else:
                # Linux/Mac 使用 xrandr 或其他方法
                screen_width = 1920
                screen_height = 1080
        except:
            screen_width = 1920
            screen_height = 1080
        
        # 更新系统配置
        self.config["system"]["display"]["screen_width"] = screen_width
        self.config["system"]["display"]["screen_height"] = screen_height
        
        # 检测桌面环境
        if system == "linux":
            desktop_env = self.detect_linux_desktop()
            self.config["desktop_environments"]["linux"]["desktop_environment"] = desktop_env
        elif system == "windows":
            self.config["desktop_environments"]["windows"]["version"] = platform.version()
        elif system == "darwin":
            self.config["desktop_environments"]["macos"]["version"] = platform.mac_ver()[0]
    
    def detect_linux_desktop(self):
        """检测Linux桌面环境"""
        desktop_env = os.environ.get('XDG_CURRENT_DESKTOP', '').lower()
        if not desktop_env:
            desktop_env = os.environ.get('DESKTOP_SESSION', '').lower()
        
        if 'gnome' in desktop_env:
            return 'gnome'
        elif 'kde' in desktop_env:
            return 'kde'
        elif 'xfce' in desktop_env:
            return 'xfce'
        elif 'lxde' in desktop_env:
            return 'lxde'
        elif 'mate' in desktop_env:
            return 'mate'
        else:
            return 'unknown'
    
    # 外观配置方法
    def get_font_config(self):
        """获取字体配置"""
        return self.config["appearance"]["font"]
    
    def set_font_config(self, family, size, weight="normal", style="normal"):
        """设置字体配置"""
        self.config["appearance"]["font"] = {
            "family": family,
            "size": size,
            "weight": weight,
            "style": style
        }
    
    def get_node_config(self):
        """获取节点配置"""
        return self.config["appearance"]["node"]
    
    def set_node_config(self, width=None, height=None, padding=None, spacing_x=None, spacing_y=None, margin_inner=None, margin_outer=None, spouse_extra_height=None, badge_font_size=None):
        """设置节点配置"""
        node_config = self.config["appearance"]["node"]
        if width is not None:
            node_config["width"] = width
        if height is not None:
            node_config["height"] = height
        if padding is not None:
            node_config["padding"] = padding
        if spacing_x is not None:
            node_config["spacing_x"] = spacing_x
        if spacing_y is not None:
            node_config["spacing_y"] = spacing_y
        if margin_inner is not None:
            node_config["margin_inner"] = margin_inner
        if margin_outer is not None:
            node_config["margin_outer"] = margin_outer
        if spouse_extra_height is not None:
            node_config["spouse_extra_height"] = spouse_extra_height
        if badge_font_size is not None:
            node_config["badge_font_size"] = badge_font_size
    
    def get_color_config(self):
        """获取颜色配置"""
        return self.config["appearance"]["colors"]
    
    def set_color_config(self, **colors):
        """设置颜色配置"""
        color_config = self.config["appearance"]["colors"]
        for key, value in colors.items():
            if key in color_config:
                color_config[key] = value
    
    def get_line_config(self):
        """获取连线配置"""
        return self.config["appearance"]["lines"]
    
    def set_line_config(self, width=None, color=None, style=None, arrow_size=None, length_multiplier=None, line_width=None):
        """设置连线配置"""
        line_config = self.config["appearance"]["lines"]
        if width is not None:
            line_config["width"] = width
        if color is not None:
            line_config["color"] = color
        if style is not None:
            line_config["style"] = style
        if arrow_size is not None:
            line_config["arrow_size"] = arrow_size
        if length_multiplier is not None:
            line_config["length_multiplier"] = length_multiplier
        if line_width is not None:
            line_config["width"] = line_width  # line_width和width是同一个参数
    
    # 系统配置方法
    def get_display_config(self):
        """获取显示配置"""
        return self.config["system"]["display"]
    
    def set_display_config(self, **display_settings):
        """设置显示配置"""
        display_config = self.config["system"]["display"]
        for key, value in display_settings.items():
            if key in display_config:
                display_config[key] = value
    
    def get_performance_config(self):
        """获取性能配置"""
        return self.config["system"]["performance"]
    
    def set_performance_config(self, **performance_settings):
        """设置性能配置"""
        perf_config = self.config["system"]["performance"]
        for key, value in performance_settings.items():
            if key in perf_config:
                perf_config[key] = value
    
    # UI配置方法
    def get_ui_config(self):
        """获取UI配置"""
        return self.config["ui"]
    
    def set_ui_config(self, component, **settings):
        """设置UI配置"""
        if component in self.config["ui"]:
            for key, value in settings.items():
                self.config["ui"][component][key] = value
    
    # 主题配置方法
    def get_available_themes(self):
        """获取可用主题列表"""
        return list(self.config["themes"].keys())
    
    def get_theme_config(self, theme_name):
        """获取主题配置"""
        return self.config["themes"].get(theme_name, {})
    
    def apply_theme(self, theme_name):
        """应用主题"""
        if theme_name in self.config["themes"]:
            theme = self.config["themes"][theme_name]
            # 更新外观配置
            if "colors" in theme:
                self.config["appearance"]["colors"].update(theme["colors"])
            return True
        return False
    
    # 无障碍配置方法
    def get_accessibility_config(self):
        """获取无障碍配置"""
        return self.config["accessibility"]
    
    def set_accessibility_config(self, **accessibility_settings):
        """设置无障碍配置"""
        acc_config = self.config["accessibility"]
        for key, value in accessibility_settings.items():
            if key in acc_config:
                acc_config[key] = value
    
    # 高级配置方法
    def get_advanced_config(self):
        """获取高级配置"""
        return self.config["advanced"]
    
    def set_advanced_config(self, **advanced_settings):
        """设置高级配置"""
        adv_config = self.config["advanced"]
        for key, value in advanced_settings.items():
            if key in adv_config:
                adv_config[key] = value
    
    # 文件管理配置方法
    def get_last_opened_file(self):
        """获取最后打开的文件"""
        return self.config.get("last_opened_file", "")
    
    def set_last_opened_file(self, file_path):
        """设置最后打开的文件"""
        self.config["last_opened_file"] = file_path
        self.save_config()
    
    def get_window_geometry(self):
        """获取窗口几何信息"""
        return self.config.get("window_geometry", "1200x800+100+100")
    
    def set_window_geometry(self, geometry):
        """设置窗口几何信息"""
        self.config["window_geometry"] = geometry
        self.save_config()
    
    def is_auto_save_enabled(self):
        """检查自动保存是否启用"""
        return self.config.get("auto_save_enabled", True)
    
    def set_auto_save_enabled(self, enabled):
        """设置自动保存开关"""
        self.config["auto_save_enabled"] = enabled
        self.save_config()
    
    def get_auto_save_interval(self):
        """获取自动保存间隔（秒）"""
        return self.config.get("auto_save_interval", 300)
    
    def set_auto_save_interval(self, interval):
        """设置自动保存间隔（秒）"""
        self.config["auto_save_interval"] = interval
        self.save_config()
    
    def export_config(self, export_file):
        """导出配置"""
        try:
            with open(export_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"导出配置失败: {e}")
            return False
    
    def import_config(self, import_file):
        """导入配置"""
        try:
            with open(import_file, 'r', encoding='utf-8') as f:
                imported_config = json.load(f)
            self.merge_config(self.config, imported_config)
            return True
        except Exception as e:
            print(f"导入配置失败: {e}")
            return False
    
    def reset_to_default(self):
        """重置为默认配置"""
        self.config = self.load_config()
        return self.save_config()


class DeploymentConfigDialog:
    """部署配置对话框"""
    
    def __init__(self, parent, config_manager):
        self.parent = parent
        self.config_manager = config_manager
        self.result = None
    
    def show(self):
        """显示配置对话框"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("部署配置管理")
        self.dialog.geometry("900x700")
        self.dialog.resizable(True, True)
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # 居中显示
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (900 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (700 // 2)
        self.dialog.geometry(f"900x700+{x}+{y}")
        
        # 创建笔记本控件
        notebook = ttk.Notebook(self.dialog)
        notebook.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # 外观配置页面
        appearance_frame = ttk.Frame(notebook)
        notebook.add(appearance_frame, text="🎨 外观配置")
        self.create_appearance_settings(appearance_frame)
        
        # 系统配置页面
        system_frame = ttk.Frame(notebook)
        notebook.add(system_frame, text="⚙️ 系统配置")
        self.create_system_settings(system_frame)
        
        # UI配置页面
        ui_frame = ttk.Frame(notebook)
        notebook.add(ui_frame, text="🖥️ 界面配置")
        self.create_ui_settings(ui_frame)
        
        # 主题配置页面
        theme_frame = ttk.Frame(notebook)
        notebook.add(theme_frame, text="🎭 主题配置")
        self.create_theme_settings(theme_frame)
        
        # 无障碍配置页面
        accessibility_frame = ttk.Frame(notebook)
        notebook.add(accessibility_frame, text="♿ 无障碍配置")
        self.create_accessibility_settings(accessibility_frame)
        
        # 高级配置页面
        advanced_frame = ttk.Frame(notebook)
        notebook.add(advanced_frame, text="🔧 高级配置")
        self.create_advanced_settings(advanced_frame)
        
        # 底部按钮
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(fill=tk.X, padx=15, pady=(0, 15))
        
        ttk.Button(button_frame, text="导入配置", 
                  command=self.import_config).pack(side=tk.LEFT)
        ttk.Button(button_frame, text="导出配置", 
                  command=self.export_config).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Button(button_frame, text="重置默认", 
                  command=self.reset_config).pack(side=tk.LEFT, padx=(10, 0))
        
        ttk.Button(button_frame, text="应用", 
                  command=self.apply_config).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="确定", 
                  command=self.save_and_close).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="取消", 
                  command=self.dialog.destroy).pack(side=tk.RIGHT)
        
        self.dialog.wait_window()
        return self.result
    
    def create_appearance_settings(self, parent):
        """创建外观设置"""
        # 字体设置
        font_frame = ttk.LabelFrame(parent, text="字体设置", padding=15)
        font_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(font_frame, text="字体族:").grid(row=0, column=0, sticky="w", pady=5)
        self.font_family_var = tk.StringVar(value=self.config_manager.get_font_config()["family"])
        # 尝试获取系统字体列表，若失败则回退到预置列表
        try:
            system_fonts = sorted(set(tkfont.families()))
        except Exception:
            system_fonts = []
        fallback_fonts = [
            "Microsoft YaHei", "SimSun", "SimHei", "KaiTi", "FangSong",
            "Arial", "Times New Roman", "Courier New"
        ]
        font_list = system_fonts if system_fonts else fallback_fonts
        font_combo = ttk.Combobox(
            font_frame,
            textvariable=self.font_family_var,
            values=font_list,
            width=20,
            state="readonly"
        )
        font_combo.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=5)
        
        ttk.Label(font_frame, text="字体大小:").grid(row=1, column=0, sticky="w", pady=5)
        self.font_size_var = tk.IntVar(value=self.config_manager.get_font_config()["size"])
        ttk.Spinbox(font_frame, from_=8, to=24, width=10, textvariable=self.font_size_var).grid(
            row=1, column=1, sticky="w", padx=(10, 0), pady=5)
        
        # 节点设置
        node_frame = ttk.LabelFrame(parent, text="节点设置", padding=15)
        node_frame.pack(fill=tk.X, pady=(0, 15))
        
        node_config = self.config_manager.get_node_config()
        
        ttk.Label(node_frame, text="节点宽度:").grid(row=0, column=0, sticky="w", pady=5)
        self.node_width_var = tk.IntVar(value=node_config["width"])
        ttk.Spinbox(node_frame, from_=60, to=200, width=10, textvariable=self.node_width_var).grid(
            row=0, column=1, sticky="w", padx=(10, 0), pady=5)
        
        ttk.Label(node_frame, text="节点高度:").grid(row=1, column=0, sticky="w", pady=5)
        self.node_height_var = tk.IntVar(value=node_config["height"])
        ttk.Spinbox(node_frame, from_=20, to=100, width=10, textvariable=self.node_height_var).grid(
            row=1, column=1, sticky="w", padx=(10, 0), pady=5)
        
        ttk.Label(node_frame, text="水平间距:").grid(row=2, column=0, sticky="w", pady=5)
        self.spacing_x_var = tk.IntVar(value=node_config["spacing_x"])
        ttk.Spinbox(node_frame, from_=100, to=400, width=10, textvariable=self.spacing_x_var).grid(
            row=2, column=1, sticky="w", padx=(10, 0), pady=5)
        
        ttk.Label(node_frame, text="垂直间距:").grid(row=3, column=0, sticky="w", pady=5)
        self.spacing_y_var = tk.IntVar(value=node_config["spacing_y"])
        ttk.Spinbox(node_frame, from_=30, to=150, width=10, textvariable=self.spacing_y_var).grid(
            row=3, column=1, sticky="w", padx=(10, 0), pady=5)
        
        ttk.Label(node_frame, text="内边距:").grid(row=4, column=0, sticky="w", pady=5)
        self.margin_inner_var = tk.IntVar(value=node_config.get("margin_inner", 5))
        ttk.Spinbox(node_frame, from_=0, to=20, width=10, textvariable=self.margin_inner_var).grid(
            row=4, column=1, sticky="w", padx=(10, 0), pady=5)
        
        ttk.Label(node_frame, text="外边距:").grid(row=5, column=0, sticky="w", pady=5)
        self.margin_outer_var = tk.IntVar(value=node_config.get("margin_outer", 10))
        ttk.Spinbox(node_frame, from_=0, to=30, width=10, textvariable=self.margin_outer_var).grid(
            row=5, column=1, sticky="w", padx=(10, 0), pady=5)

        # 每个配偶增加的高度
        ttk.Label(node_frame, text="每个配偶增加高度(px):").grid(row=6, column=0, sticky="w", pady=5)
        self.spouse_extra_height_var = tk.IntVar(value=node_config.get("spouse_extra_height", 20))
        ttk.Spinbox(node_frame, from_=10, to=100, width=10, textvariable=self.spouse_extra_height_var).grid(
            row=6, column=1, sticky="w", padx=(10, 0), pady=5)
        
        # 角标文字大小
        ttk.Label(node_frame, text="角标文字大小(px):").grid(row=7, column=0, sticky="w", pady=5)
        self.badge_font_size_var = tk.IntVar(value=node_config.get("badge_font_size", 10))
        ttk.Spinbox(node_frame, from_=6, to=20, width=10, textvariable=self.badge_font_size_var).grid(
            row=7, column=1, sticky="w", padx=(10, 0), pady=5)
        
        # 连线设置
        line_frame = ttk.LabelFrame(parent, text="连线设置", padding=15)
        line_frame.pack(fill=tk.X, pady=(0, 15))
        
        line_config = self.config_manager.get_line_config()
        
        ttk.Label(line_frame, text="连线长度倍数:").grid(row=0, column=0, sticky="w", pady=5)
        self.line_length_var = tk.DoubleVar(value=line_config.get("length_multiplier", 1.0))
        ttk.Spinbox(line_frame, from_=0.5, to=2.0, increment=0.1, width=10, textvariable=self.line_length_var).grid(
            row=0, column=1, sticky="w", padx=(10, 0), pady=5)
        
        ttk.Label(line_frame, text="连线粗细:").grid(row=1, column=0, sticky="w", pady=5)
        self.line_width_var = tk.IntVar(value=line_config.get("width", 2))
        ttk.Spinbox(line_frame, from_=1, to=8, width=10, textvariable=self.line_width_var).grid(
            row=1, column=1, sticky="w", padx=(10, 0), pady=5)
        
        # 颜色设置
        color_frame = ttk.LabelFrame(parent, text="颜色设置", padding=15)
        color_frame.pack(fill=tk.X)
        
        color_config = self.config_manager.get_color_config()
        
        ttk.Label(color_frame, text="文字颜色:").grid(row=0, column=0, sticky="w", pady=5)
        self.text_color_var = tk.StringVar(value=color_config["text_color"])
        ttk.Button(color_frame, text="选择颜色", command=self.choose_text_color).grid(
            row=0, column=1, sticky="w", padx=(10, 0), pady=5)
        
        
        # 节点颜色设置
        ttk.Label(color_frame, text="节点颜色配置:").grid(row=2, column=0, sticky="w", pady=5)
        ttk.Button(color_frame, text="配置节点颜色", command=self.configure_node_colors).grid(
            row=2, column=1, sticky="w", padx=(10, 0), pady=5)
    
    def create_system_settings(self, parent):
        """创建系统设置"""
        # 显示设置
        display_frame = ttk.LabelFrame(parent, text="显示设置", padding=15)
        display_frame.pack(fill=tk.X, pady=(0, 15))
        
        display_config = self.config_manager.get_display_config()
        
        ttk.Label(display_frame, text="窗口大小:").grid(row=0, column=0, sticky="w", pady=5)
        self.window_size_var = tk.StringVar(value=display_config["window_size"])
        ttk.Entry(display_frame, textvariable=self.window_size_var, width=15).grid(
            row=0, column=1, sticky="w", padx=(10, 0), pady=5)
        
        ttk.Label(display_frame, text="DPI缩放:").grid(row=1, column=0, sticky="w", pady=5)
        self.scale_factor_var = tk.DoubleVar(value=display_config["scale_factor"])
        ttk.Spinbox(display_frame, from_=0.5, to=3.0, increment=0.1, width=10, 
                   textvariable=self.scale_factor_var).grid(row=1, column=1, sticky="w", padx=(10, 0), pady=5)
        
        # 性能设置
        performance_frame = ttk.LabelFrame(parent, text="性能设置", padding=15)
        performance_frame.pack(fill=tk.X, pady=(0, 15))
        
        perf_config = self.config_manager.get_performance_config()
        
        self.auto_save_var = tk.BooleanVar(value=perf_config["auto_save"])
        ttk.Checkbutton(performance_frame, text="启用自动保存", variable=self.auto_save_var).grid(
            row=0, column=0, sticky="w", pady=5)
        
        ttk.Label(performance_frame, text="自动保存间隔(秒):").grid(row=1, column=0, sticky="w", pady=5)
        self.auto_save_interval_var = tk.IntVar(value=perf_config["auto_save_interval"])
        ttk.Spinbox(performance_frame, from_=60, to=3600, width=10, 
                   textvariable=self.auto_save_interval_var).grid(row=1, column=1, sticky="w", padx=(10, 0), pady=5)
        
        # 布局设置
        layout_frame = ttk.LabelFrame(parent, text="布局设置", padding=15)
        layout_frame.pack(fill=tk.X)
        
        layout_config = self.config_manager.config["system"]["layout"]
        
        self.auto_layout_var = tk.BooleanVar(value=layout_config["auto_layout"])
        ttk.Checkbutton(layout_frame, text="自动布局", variable=self.auto_layout_var).grid(
            row=0, column=0, sticky="w", pady=5)
        
        self.compact_mode_var = tk.BooleanVar(value=layout_config["compact_mode"])
        ttk.Checkbutton(layout_frame, text="紧凑模式", variable=self.compact_mode_var).grid(
            row=1, column=0, sticky="w", pady=5)
    
    def create_ui_settings(self, parent):
        """创建UI设置"""
        # 工具栏设置
        toolbar_frame = ttk.LabelFrame(parent, text="工具栏设置", padding=15)
        toolbar_frame.pack(fill=tk.X, pady=(0, 15))
        
        toolbar_config = self.config_manager.config["ui"]["toolbar"]
        
        self.toolbar_enabled_var = tk.BooleanVar(value=toolbar_config["enabled"])
        ttk.Checkbutton(toolbar_frame, text="启用工具栏", variable=self.toolbar_enabled_var).grid(
            row=0, column=0, sticky="w", pady=5)
        
        ttk.Label(toolbar_frame, text="工具栏位置:").grid(row=1, column=0, sticky="w", pady=5)
        self.toolbar_position_var = tk.StringVar(value=toolbar_config["position"])
        ttk.Combobox(toolbar_frame, textvariable=self.toolbar_position_var, 
                    values=["top", "bottom", "left", "right"], width=15).grid(
            row=1, column=1, sticky="w", padx=(10, 0), pady=5)
        
        # 状态栏设置
        statusbar_frame = ttk.LabelFrame(parent, text="状态栏设置", padding=15)
        statusbar_frame.pack(fill=tk.X, pady=(0, 15))
        
        statusbar_config = self.config_manager.config["ui"]["statusbar"]
        
        self.statusbar_enabled_var = tk.BooleanVar(value=statusbar_config["enabled"])
        ttk.Checkbutton(statusbar_frame, text="启用状态栏", variable=self.statusbar_enabled_var).grid(
            row=0, column=0, sticky="w", pady=5)
        
        self.show_node_count_var = tk.BooleanVar(value=statusbar_config["show_node_count"])
        ttk.Checkbutton(statusbar_frame, text="显示节点数量", variable=self.show_node_count_var).grid(
            row=1, column=0, sticky="w", pady=5)
        
        self.show_zoom_level_var = tk.BooleanVar(value=statusbar_config["show_zoom_level"])
        ttk.Checkbutton(statusbar_frame, text="显示缩放级别", variable=self.show_zoom_level_var).grid(
            row=2, column=0, sticky="w", pady=5)
        
        # 信息面板设置
        info_panel_frame = ttk.LabelFrame(parent, text="信息面板设置", padding=15)
        info_panel_frame.pack(fill=tk.X)
        
        info_panel_config = self.config_manager.config["ui"]["info_panel"]
        
        self.info_panel_enabled_var = tk.BooleanVar(value=info_panel_config["enabled"])
        ttk.Checkbutton(info_panel_frame, text="启用信息面板", variable=self.info_panel_enabled_var).grid(
            row=0, column=0, sticky="w", pady=5)
        
        ttk.Label(info_panel_frame, text="面板宽度:").grid(row=1, column=0, sticky="w", pady=5)
        self.info_panel_width_var = tk.IntVar(value=info_panel_config["width"])
        ttk.Spinbox(info_panel_frame, from_=200, to=500, width=10, 
                   textvariable=self.info_panel_width_var).grid(row=1, column=1, sticky="w", padx=(10, 0), pady=5)
    
    def create_theme_settings(self, parent):
        """创建主题设置"""
        # 主题选择
        theme_frame = ttk.LabelFrame(parent, text="主题选择", padding=15)
        theme_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.theme_var = tk.StringVar()
        themes = self.config_manager.get_available_themes()
        
        for i, theme in enumerate(themes):
            ttk.Radiobutton(theme_frame, text=theme, variable=self.theme_var, value=theme).grid(
                row=i//2, column=i%2, sticky="w", padx=10, pady=5)
        
        # 自定义主题
        custom_frame = ttk.LabelFrame(parent, text="自定义主题", padding=15)
        custom_frame.pack(fill=tk.X)
        
        ttk.Label(custom_frame, text="主题名称:").grid(row=0, column=0, sticky="w", pady=5)
        self.custom_theme_name_var = tk.StringVar()
        ttk.Entry(custom_frame, textvariable=self.custom_theme_name_var, width=20).grid(
            row=0, column=1, sticky="w", padx=(10, 0), pady=5)
        
        ttk.Button(custom_frame, text="创建主题", command=self.create_custom_theme).grid(
            row=0, column=2, sticky="w", padx=(10, 0), pady=5)
    
    def create_accessibility_settings(self, parent):
        """创建无障碍设置"""
        acc_frame = ttk.LabelFrame(parent, text="无障碍设置", padding=15)
        acc_frame.pack(fill=tk.X, pady=(0, 15))
        
        acc_config = self.config_manager.get_accessibility_config()
        
        self.high_contrast_var = tk.BooleanVar(value=acc_config["high_contrast"])
        ttk.Checkbutton(acc_frame, text="高对比度模式", variable=self.high_contrast_var).grid(
            row=0, column=0, sticky="w", pady=5)
        
        self.large_fonts_var = tk.BooleanVar(value=acc_config["large_fonts"])
        ttk.Checkbutton(acc_frame, text="大字体模式", variable=self.large_fonts_var).grid(
            row=1, column=0, sticky="w", pady=5)
        
        self.keyboard_navigation_var = tk.BooleanVar(value=acc_config["keyboard_navigation"])
        ttk.Checkbutton(acc_frame, text="键盘导航", variable=self.keyboard_navigation_var).grid(
            row=2, column=0, sticky="w", pady=5)
        
        self.color_blind_friendly_var = tk.BooleanVar(value=acc_config["color_blind_friendly"])
        ttk.Checkbutton(acc_frame, text="色盲友好模式", variable=self.color_blind_friendly_var).grid(
            row=3, column=0, sticky="w", pady=5)
    
    def create_advanced_settings(self, parent):
        """创建高级设置"""
        adv_frame = ttk.LabelFrame(parent, text="高级设置", padding=15)
        adv_frame.pack(fill=tk.X, pady=(0, 15))
        
        adv_config = self.config_manager.get_advanced_config()
        
        self.debug_mode_var = tk.BooleanVar(value=adv_config["debug_mode"])
        ttk.Checkbutton(adv_frame, text="调试模式", variable=self.debug_mode_var).grid(
            row=0, column=0, sticky="w", pady=5)
        
        self.performance_monitoring_var = tk.BooleanVar(value=adv_config["performance_monitoring"])
        ttk.Checkbutton(adv_frame, text="性能监控", variable=self.performance_monitoring_var).grid(
            row=1, column=0, sticky="w", pady=5)
        
        self.experimental_features_var = tk.BooleanVar(value=adv_config["experimental_features"])
        ttk.Checkbutton(adv_frame, text="实验性功能", variable=self.experimental_features_var).grid(
            row=2, column=0, sticky="w", pady=5)
        
        # 日志级别
        ttk.Label(adv_frame, text="日志级别:").grid(row=3, column=0, sticky="w", pady=5)
        self.logging_level_var = tk.StringVar(value=adv_config["logging_level"])
        ttk.Combobox(adv_frame, textvariable=self.logging_level_var, 
                    values=["debug", "info", "warning", "error"], width=15).grid(
            row=3, column=1, sticky="w", padx=(10, 0), pady=5)
    
    def choose_text_color(self):
        """选择文字颜色"""
        color = colorchooser.askcolor(color=self.text_color_var.get())[1]
        if color:
            self.text_color_var.set(color)
    
    
    def create_custom_theme(self):
        """创建自定义主题"""
        theme_name = self.custom_theme_name_var.get()
        if theme_name:
            # 这里可以打开一个主题编辑器
            messagebox.showinfo("创建主题", f"正在创建主题: {theme_name}")
    
    def import_config(self):
        """导入配置"""
        from tkinter import filedialog
        file_path = filedialog.askopenfilename(
            title="导入配置文件",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path:
            if self.config_manager.import_config(file_path):
                messagebox.showinfo("导入成功", "配置文件已导入")
            else:
                messagebox.showerror("导入失败", "配置文件导入失败")
    
    def export_config(self):
        """导出配置"""
        from tkinter import filedialog
        file_path = filedialog.asksaveasfilename(
            title="导出配置文件",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path:
            if self.config_manager.export_config(file_path):
                messagebox.showinfo("导出成功", "配置文件已导出")
            else:
                messagebox.showerror("导出失败", "配置文件导出失败")
    
    def reset_config(self):
        """重置配置"""
        if messagebox.askyesno("重置配置", "确定要重置为默认配置吗？"):
            self.config_manager.reset_to_default()
            messagebox.showinfo("重置成功", "配置已重置为默认值")
    
    def apply_config(self):
        """应用配置"""
        # 应用外观配置
        self.config_manager.set_font_config(
            self.font_family_var.get(),
            self.font_size_var.get()
        )
        
        self.config_manager.set_node_config(
            width=self.node_width_var.get(),
            height=self.node_height_var.get(),
            spacing_x=self.spacing_x_var.get(),
            spacing_y=self.spacing_y_var.get(),
            margin_inner=self.margin_inner_var.get(),
            margin_outer=self.margin_outer_var.get(),
            spouse_extra_height=self.spouse_extra_height_var.get(),
            badge_font_size=self.badge_font_size_var.get()
        )
        
        self.config_manager.set_color_config(
            text_color=self.text_color_var.get()
        )
        
        # 应用连线配置
        self.config_manager.set_line_config(
            length_multiplier=self.line_length_var.get(),
            line_width=self.line_width_var.get()
        )
        
        # 应用系统配置
        self.config_manager.set_display_config(
            window_size=self.window_size_var.get(),
            scale_factor=self.scale_factor_var.get()
        )
        
        self.config_manager.set_performance_config(
            auto_save=self.auto_save_var.get(),
            auto_save_interval=self.auto_save_interval_var.get()
        )
        
        # 应用UI配置
        self.config_manager.set_ui_config("toolbar", 
            enabled=self.toolbar_enabled_var.get(),
            position=self.toolbar_position_var.get()
        )
        
        self.config_manager.set_ui_config("statusbar",
            enabled=self.statusbar_enabled_var.get(),
            show_node_count=self.show_node_count_var.get(),
            show_zoom_level=self.show_zoom_level_var.get()
        )
        
        self.config_manager.set_ui_config("info_panel",
            enabled=self.info_panel_enabled_var.get(),
            width=self.info_panel_width_var.get()
        )
        
        # 应用无障碍配置
        self.config_manager.set_accessibility_config(
            high_contrast=self.high_contrast_var.get(),
            large_fonts=self.large_fonts_var.get(),
            keyboard_navigation=self.keyboard_navigation_var.get(),
            color_blind_friendly=self.color_blind_friendly_var.get()
        )
        
        # 应用高级配置
        self.config_manager.set_advanced_config(
            debug_mode=self.debug_mode_var.get(),
            performance_monitoring=self.performance_monitoring_var.get(),
            experimental_features=self.experimental_features_var.get(),
            logging_level=self.logging_level_var.get()
        )
        
        # 保存配置到文件
        self.config_manager.save_config()
    
    def configure_node_colors(self):
        """配置节点颜色"""
        # 创建节点颜色配置对话框
        color_dialog = tk.Toplevel()
        color_dialog.title("节点颜色配置")
        color_dialog.geometry("500x400")
        color_dialog.transient(self.parent)
        color_dialog.grab_set()
        
        # 居中显示
        color_dialog.update_idletasks()
        x = (color_dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (color_dialog.winfo_screenheight() // 2) - (400 // 2)
        color_dialog.geometry(f"500x400+{x}+{y}")
        
        # 获取当前节点颜色配置
        node_colors = self.config_manager.config["appearance"]["colors"]["node_colors"]
        
        # 创建颜色选择器
        color_vars = []
        for i, color in enumerate(node_colors):
            frame = ttk.Frame(color_dialog)
            frame.pack(fill=tk.X, padx=20, pady=5)
            
            ttk.Label(frame, text=f"第{i+1}级颜色:").pack(side=tk.LEFT)
            color_var = tk.StringVar(value=color)
            color_vars.append(color_var)
            
            color_button = tk.Button(frame, text="选择颜色", 
                                   command=lambda v=color_var: self.choose_color(v))
            color_button.pack(side=tk.RIGHT, padx=10)
            
            # 显示当前颜色
            color_preview = tk.Label(frame, text="    ", bg=color, width=3)
            color_preview.pack(side=tk.RIGHT)
        
        # 按钮
        button_frame = ttk.Frame(color_dialog)
        button_frame.pack(fill=tk.X, padx=20, pady=20)
        
        def save_colors():
            new_colors = [var.get() for var in color_vars]
            self.config_manager.config["appearance"]["colors"]["node_colors"] = new_colors
            color_dialog.destroy()
        
        ttk.Button(button_frame, text="确定", command=save_colors).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="取消", command=color_dialog.destroy).pack(side=tk.RIGHT)
    
    def choose_color(self, color_var):
        """选择颜色"""
        color = tk.colorchooser.askcolor(title="选择颜色", color=color_var.get())[1]
        if color:
            color_var.set(color)
    
    def save_and_close(self):
        """保存并关闭"""
        self.apply_config()
        self.config_manager.save_config()
        self.result = True
        # 关闭对话框
        self.dialog.destroy()


# 全局配置管理器
config_manager = DeploymentConfigManager()


def get_config_manager():
    """获取配置管理器实例"""
    return config_manager
