#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置启动器
在程序启动时应用配置设置
"""

import tkinter as tk
from tkinter import ttk
import os
import sys
from config_manager import get_config_manager


class ConfigLauncher:
    """配置启动器"""
    
    def __init__(self):
        self.config_manager = get_config_manager()
        self.applied_config = {}
    
    def apply_startup_config(self, root_window, canvas=None):
        """应用启动配置"""
        try:
            # 检查窗口是否仍然有效
            if not root_window.winfo_exists():
                print("窗口已被销毁，跳过配置应用")
                return False
            
            # 应用显示配置
            self.apply_display_config(root_window)
            
            # 应用外观配置
            if canvas and hasattr(canvas, 'winfo_exists') and canvas.winfo_exists():
                self.apply_appearance_config(canvas)
            
            # 应用UI配置
            self.apply_ui_config(root_window)
            
            # 应用无障碍配置
            self.apply_accessibility_config(root_window)
            
            # 应用高级配置
            self.apply_advanced_config()
            
            print("部署配置已应用，部分设置可能需要重启程序才能完全生效")
            return True
        except Exception as e:
            print(f"应用启动配置失败: {e}")
            return False
    
    def apply_display_config(self, root_window):
        """应用显示配置"""
        try:
            display_config = self.config_manager.get_display_config()
            
            # 设置窗口大小和位置
            window_size = display_config.get("window_size", "1200x800")
            window_position = display_config.get("window_position", "center")
            
            if window_position == "center":
                # 居中显示
                root_window.update_idletasks()
                width, height = map(int, window_size.split('x'))
                x = (root_window.winfo_screenwidth() // 2) - (width // 2)
                y = (root_window.winfo_screenheight() // 2) - (height // 2)
                root_window.geometry(f"{window_size}+{x}+{y}")
            else:
                root_window.geometry(window_size)
            
            # 设置全屏模式
            if display_config.get("fullscreen", False):
                root_window.state('zoomed')  # Windows
                try:
                    root_window.attributes('-zoomed', True)  # Linux
                except:
                    pass
            
            # 应用DPI缩放
            scale_factor = display_config.get("scale_factor", 1.0)
            if scale_factor != 1.0:
                try:
                    # 设置DPI感知
                    root_window.tk.call('tk', 'scaling', scale_factor)
                except:
                    pass
        except Exception as e:
            print(f"应用显示配置时出错: {e}")
    
    def apply_appearance_config(self, canvas):
        """应用外观配置"""
        try:
            if not canvas:
                return
            
            # 应用画布背景
            canvas_bg = self.config_manager.config["appearance"]["canvas"]["background"]
            canvas.config(bg=canvas_bg)
            
            # 应用节点配置
            node_config = self.config_manager.get_node_config()
            if hasattr(canvas, 'node_spacing_x'):
                canvas.node_spacing_x = node_config.get("spacing_x", 200)
            if hasattr(canvas, 'node_spacing_y'):
                canvas.node_spacing_y = node_config.get("spacing_y", 60)
            
            # 应用颜色配置
            color_config = self.config_manager.get_color_config()
            
            # 更新所有节点的颜色
            if hasattr(canvas, 'nodes'):
                for node in canvas.nodes:
                    if hasattr(node, 'colors'):
                        node.colors = color_config.get("level_colors", ["#FFE6E6", "#E6F3FF", "#E6FFE6", "#FFF0E6", "#F0E6FF"])
                        node.color = node.colors[node.level % len(node.colors)]
            
            # 应用字体配置
            font_config = self.config_manager.get_font_config()
            if hasattr(canvas, 'font_family'):
                canvas.font_family = font_config.get("family", "Microsoft YaHei")
            if hasattr(canvas, 'font_size'):
                canvas.font_size = font_config.get("size", 12)
        except Exception as e:
            print(f"应用外观配置时出错: {e}")
    
    def apply_ui_config(self, root_window):
        """应用UI配置"""
        try:
            ui_config = self.config_manager.get_ui_config()
            
            # 应用菜单样式
            menu_config = ui_config.get("menu", {})
            if menu_config.get("style") == "modern":
                # 设置现代菜单样式
                try:
                    style = ttk.Style()
                    style.theme_use('clam')  # 使用现代主题
                except:
                    pass
            
            # 应用工具栏配置
            toolbar_config = ui_config.get("toolbar", {})
            if not toolbar_config.get("enabled", True):
                # 隐藏工具栏（需要在主程序中实现）
                pass
            
            # 应用状态栏配置
            statusbar_config = ui_config.get("statusbar", {})
            if not statusbar_config.get("enabled", True):
                # 隐藏状态栏（需要在主程序中实现）
                pass
            
            # 应用信息面板配置
            info_panel_config = ui_config.get("info_panel", {})
            if not info_panel_config.get("enabled", True):
                # 隐藏信息面板（需要在主程序中实现）
                pass
        except Exception as e:
            print(f"应用UI配置时出错: {e}")
    
    def apply_accessibility_config(self, root_window):
        """应用无障碍配置"""
        try:
            acc_config = self.config_manager.get_accessibility_config()
            
            # 应用高对比度模式
            if acc_config.get("high_contrast", False):
                try:
                    style = ttk.Style()
                    style.configure("HighContrast.TLabel", 
                                   foreground="white", background="black")
                    style.configure("HighContrast.TButton", 
                                   foreground="white", background="black")
                except:
                    pass
            
            # 应用大字体模式
            if acc_config.get("large_fonts", False):
                try:
                    # 增加默认字体大小
                    default_font = tk.font.nametofont("TkDefaultFont")
                    current_size = default_font['size']
                    default_font.configure(size=current_size + 2)
                except:
                    pass
            
            # 应用键盘导航
            if acc_config.get("keyboard_navigation", True):
                # 启用Tab键导航
                root_window.focus_set()
        except Exception as e:
            print(f"应用无障碍配置时出错: {e}")
    
    def apply_advanced_config(self):
        """应用高级配置"""
        try:
            adv_config = self.config_manager.get_advanced_config()
            
            # 应用调试模式
            if adv_config.get("debug_mode", False):
                # 启用调试输出
                import logging
                logging.basicConfig(level=logging.DEBUG)
            
            # 应用性能监控
            if adv_config.get("performance_monitoring", False):
                # 启用性能监控（需要在主程序中实现）
                pass
            
            # 应用实验性功能
            if adv_config.get("experimental_features", False):
                # 启用实验性功能（需要在主程序中实现）
                pass
        except Exception as e:
            print(f"应用高级配置时出错: {e}")
    
    def create_config_menu(self, parent):
        """创建配置菜单"""
        config_menu = tk.Menu(parent, tearoff=0)
        config_menu.add_command(label="外观设置", command=self.open_appearance_dialog)
        config_menu.add_command(label="系统配置", command=self.open_system_dialog)
        config_menu.add_command(label="主题设置", command=self.open_theme_dialog)
        config_menu.add_separator()
        config_menu.add_command(label="导入配置", command=self.import_config)
        config_menu.add_command(label="导出配置", command=self.export_config)
        config_menu.add_separator()
        config_menu.add_command(label="重置配置", command=self.reset_config)
        return config_menu
    
    def open_appearance_dialog(self):
        """打开外观设置对话框"""
        from appearance_settings import AppearanceDialog
        dialog = AppearanceDialog(self.parent, self.config_manager, self.canvas)
        dialog.show()
    
    def open_system_dialog(self):
        """打开系统配置对话框"""
        from config_manager import DeploymentConfigDialog
        dialog = DeploymentConfigDialog(self.parent, self.config_manager)
        dialog.show()
    
    def open_theme_dialog(self):
        """打开主题设置对话框"""
        # 创建主题选择对话框
        theme_dialog = tk.Toplevel(self.parent)
        theme_dialog.title("主题设置")
        theme_dialog.geometry("400x300")
        theme_dialog.transient(self.parent)
        theme_dialog.grab_set()
        
        # 居中显示
        theme_dialog.update_idletasks()
        x = (theme_dialog.winfo_screenwidth() // 2) - (400 // 2)
        y = (theme_dialog.winfo_screenheight() // 2) - (300 // 2)
        theme_dialog.geometry(f"400x300+{x}+{y}")
        
        # 主题选择
        ttk.Label(theme_dialog, text="选择主题:", font=("Microsoft YaHei", 12)).pack(pady=20)
        
        theme_var = tk.StringVar()
        themes = self.config_manager.get_available_themes()
        
        for theme in themes:
            ttk.Radiobutton(theme_dialog, text=theme, variable=theme_var, value=theme).pack(pady=5)
        
        # 应用按钮
        def apply_theme():
            selected_theme = theme_var.get()
            if selected_theme:
                self.config_manager.apply_theme(selected_theme)
                messagebox.showinfo("主题应用", f"主题 '{selected_theme}' 已应用")
                theme_dialog.destroy()
        
        ttk.Button(theme_dialog, text="应用主题", command=apply_theme).pack(pady=20)
        ttk.Button(theme_dialog, text="取消", command=theme_dialog.destroy).pack()
    
    def import_config(self):
        """导入配置"""
        from tkinter import filedialog
        file_path = filedialog.askopenfilename(
            title="导入配置文件",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path:
            if self.config_manager.import_config(file_path):
                messagebox.showinfo("导入成功", "配置文件已导入，请重启程序以应用设置")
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
            messagebox.showinfo("重置成功", "配置已重置为默认值，请重启程序以应用设置")
    
    def set_parent_and_canvas(self, parent, canvas):
        """设置父窗口和画布引用"""
        self.parent = parent
        self.canvas = canvas


# 全局配置启动器
config_launcher = ConfigLauncher()


def get_config_launcher():
    """获取配置启动器实例"""
    return config_launcher








