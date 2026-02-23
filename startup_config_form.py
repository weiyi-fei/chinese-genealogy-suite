#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
起点人物配置表单
用于设置族谱系统的启动中心人物
"""

import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
from datetime import datetime


class StartupConfigForm:
    """起点人物配置表单"""
    
    def __init__(self, parent=None):
        self.parent = parent
        self.config_file = "startup_config.json"
        self.config_data = self.load_config()
        
        # 创建窗口
        self.window = tk.Toplevel(parent) if parent else tk.Tk()
        self.window.title("设置起点人物")
        self.window.geometry("600x500")
        self.window.resizable(True, True)
        self.window.minsize(500, 400)
        
        # 设置窗口居中
        self.center_window()
        
        # 创建界面
        self.create_widgets()
        
        # 加载当前配置
        self.load_current_config()
    
    def center_window(self):
        """窗口居中显示"""
        self.window.update_idletasks()
        width = self.window.winfo_width()
        height = self.window.winfo_height()
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="设置族谱起点人物", 
                               font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 20))
        
        # 说明文字
        info_text = """设置系统启动时显示的中心人物。系统将以这个人为起点显示族谱关系。
这个设置通常只需要配置一次，除非需要更换起点人物。"""
        
        info_label = ttk.Label(main_frame, text=info_text, 
                              font=("Arial", 10), foreground="gray")
        info_label.pack(pady=(0, 20))
        
        # 表单框架
        form_frame = ttk.LabelFrame(main_frame, text="起点人物信息", padding="15")
        form_frame.pack(fill=tk.X, pady=(0, 20))
        
        # 姓名
        ttk.Label(form_frame, text="姓名：", font=("Arial", 11, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 10))
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(form_frame, textvariable=self.name_var, 
                                   font=("Arial", 11), width=30)
        self.name_entry.grid(row=0, column=1, sticky="ew", pady=(0, 10), padx=(10, 0))
        
        # 村落/生活地
        ttk.Label(form_frame, text="村落/生活地：", font=("Arial", 11, "bold")).grid(
            row=1, column=0, sticky="w", pady=(0, 10))
        self.village_var = tk.StringVar()
        self.village_entry = ttk.Entry(form_frame, textvariable=self.village_var, 
                                      font=("Arial", 11), width=30)
        self.village_entry.grid(row=1, column=1, sticky="ew", pady=(0, 10), padx=(10, 0))
        
        # 第几代
        ttk.Label(form_frame, text="第几代：", font=("Arial", 11, "bold")).grid(
            row=2, column=0, sticky="w", pady=(0, 10))
        self.generation_var = tk.StringVar()
        self.generation_entry = ttk.Entry(form_frame, textvariable=self.generation_var, 
                                         font=("Arial", 11), width=30)
        self.generation_entry.grid(row=2, column=1, sticky="ew", pady=(0, 10), padx=(10, 0))
        
        # 配置网格权重
        form_frame.columnconfigure(1, weight=1)
        
        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        # 按钮
        ttk.Button(button_frame, text="保存配置", 
                  command=self.save_config).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="重置", 
                  command=self.reset_form).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="关闭", 
                  command=self.close_window).pack(side=tk.RIGHT)
        
        # 状态标签
        self.status_label = ttk.Label(main_frame, text="", font=("Arial", 10))
        self.status_label.pack(pady=(10, 0))
    
    def load_config(self):
        """加载配置文件"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"加载配置文件失败: {e}")
        
        # 返回默认配置
        return {
            "startup_person": {
                "name": "",
                "village": "",
                "generation": "",
                "person_id": None
            },
            "last_updated": None
        }
    
    def save_config(self):
        """保存配置"""
        name = self.name_var.get().strip()
        village = self.village_var.get().strip()
        generation = self.generation_var.get().strip()
        
        if not name:
            messagebox.showerror("错误", "请输入姓名")
            return
        
        if not village:
            messagebox.showwarning("警告", "建议填写村落/生活地信息")
        
        if not generation:
            messagebox.showwarning("警告", "建议填写第几代信息")
        
        # 更新配置
        self.config_data["startup_person"] = {
            "name": name,
            "village": village,
            "generation": generation,
            "person_id": None  # 将在系统启动时自动匹配
        }
        self.config_data["last_updated"] = datetime.now().isoformat()
        
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config_data, f, ensure_ascii=False, indent=2)
            
            self.status_label.config(text="配置保存成功！", foreground="green")
            messagebox.showinfo("成功", "起点人物配置已保存")
            
        except Exception as e:
            self.status_label.config(text=f"保存失败: {str(e)}", foreground="red")
            messagebox.showerror("错误", f"保存配置失败：{str(e)}")
    
    def load_current_config(self):
        """加载当前配置到表单"""
        startup_person = self.config_data.get("startup_person", {})
        self.name_var.set(startup_person.get("name", ""))
        self.village_var.set(startup_person.get("village", ""))
        self.generation_var.set(startup_person.get("generation", ""))
    
    def reset_form(self):
        """重置表单"""
        self.name_var.set("")
        self.village_var.set("")
        self.generation_var.set("")
        self.status_label.config(text="")
    
    def close_window(self):
        """关闭窗口"""
        self.window.destroy()
    
    def show(self):
        """显示窗口"""
        self.window.mainloop()


def get_startup_config():
    """获取起点人物配置"""
    config_file = "startup_config.json"
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载起点配置失败: {e}")
    
    return None


def set_startup_person(name, village="", generation=""):
    """设置起点人物"""
    config_data = {
        "startup_person": {
            "name": name,
            "village": village,
            "generation": generation,
            "person_id": None
        },
        "last_updated": datetime.now().isoformat()
    }
    
    try:
        with open("startup_config.json", 'w', encoding='utf-8') as f:
            json.dump(config_data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"保存起点配置失败: {e}")
        return False


if __name__ == "__main__":
    # 测试配置表单
    app = StartupConfigForm()
    app.show()

