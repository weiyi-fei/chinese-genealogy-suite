#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
人物重复检测图形界面
独立运行的查重工具，提供友好的用户界面
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import sys
from duplicate_detector import DuplicateDetectorGUI


class DuplicateDetectorLauncher:
    """查重工具启动器"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("人物重复检测工具")
        self.root.geometry("600x400")
        self.root.minsize(500, 300)  # 允许拉伸，设置最小尺寸
        
        self.db_path = ""
        self.setup_ui()
        
    def setup_ui(self):
        """设置启动界面"""
        # 标题
        title_label = ttk.Label(self.root, text="人物重复检测工具", 
                               font=("Arial", 16, "bold"))
        title_label.pack(pady=20)
        
        # 说明文字
        desc_text = """
此工具用于检测族谱数据库中的重复人物记录。

功能特点：
• 自动排除配偶身份人物（如李氏、韦氏等）
• 多种查重算法：姓名匹配、相似度检测、出生信息对比
• 人工确认删除，避免误删重要数据
• 显示人物详细信息和关系网络
• 支持批量处理重复记录

使用说明：
1. 选择要检测的数据库文件
2. 点击"开始检测"进行重复分析
3. 逐个检查重复组，人工决定保留或删除
4. 系统会自动处理删除操作
"""
        
        desc_label = ttk.Label(self.root, text=desc_text, justify=tk.LEFT)
        desc_label.pack(pady=10, padx=20)
        
        # 数据库选择区域
        db_frame = ttk.LabelFrame(self.root, text="选择数据库文件")
        db_frame.pack(fill=tk.X, padx=20, pady=10)
        
        db_select_frame = ttk.Frame(db_frame)
        db_select_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.db_path_var = tk.StringVar()
        self.db_entry = ttk.Entry(db_select_frame, textvariable=self.db_path_var, 
                                 state="readonly", width=50)
        self.db_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        ttk.Button(db_select_frame, text="浏览...", 
                  command=self.select_database).pack(side=tk.RIGHT)
        
        # 按钮区域
        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill=tk.X, padx=20, pady=20)
        
        ttk.Button(button_frame, text="开始检测", 
                  command=self.start_detection).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="退出", 
                  command=self.root.quit).pack(side=tk.RIGHT)
        
        # 自动检测当前目录的数据库文件
        self.auto_detect_database()
    
    def auto_detect_database(self):
        """自动检测当前目录的数据库文件"""
        current_dir = os.getcwd()
        db_files = []
        
        # 查找常见的数据库文件
        for file in os.listdir(current_dir):
            if file.endswith('.db') and os.path.isfile(file):
                db_files.append(file)
        
        if db_files:
            # 优先选择 family_tree.db
            if 'family_tree.db' in db_files:
                self.db_path = os.path.join(current_dir, 'family_tree.db')
            else:
                self.db_path = os.path.join(current_dir, db_files[0])
            
            self.db_path_var.set(self.db_path)
    
    def select_database(self):
        """选择数据库文件"""
        file_path = filedialog.askopenfilename(
            title="选择族谱数据库文件",
            filetypes=[("SQLite数据库", "*.db"), ("所有文件", "*.*")]
        )
        
        if file_path:
            self.db_path = file_path
            self.db_path_var.set(file_path)
    
    def start_detection(self):
        """开始检测"""
        if not self.db_path:
            messagebox.showwarning("警告", "请先选择数据库文件")
            return
        
        if not os.path.exists(self.db_path):
            messagebox.showerror("错误", "数据库文件不存在")
            return
        
        try:
            # 关闭启动窗口
            self.root.withdraw()
            
            # 启动检测界面
            detector_gui = DuplicateDetectorGUI(self.db_path)
            detector_gui.run()
            
            # 检测完成后重新显示启动窗口
            self.root.deiconify()
            
        except Exception as e:
            messagebox.showerror("错误", f"启动检测工具失败: {e}")
            self.root.deiconify()
    
    def run(self):
        """运行启动器"""
        self.root.mainloop()


def main():
    """主函数"""
    # 检查命令行参数
    if len(sys.argv) > 1:
        db_path = sys.argv[1]
        if os.path.exists(db_path):
            # 直接启动检测界面
            detector_gui = DuplicateDetectorGUI(db_path)
            detector_gui.run()
            return
    
    # 启动启动器界面
    launcher = DuplicateDetectorLauncher()
    launcher.run()


if __name__ == "__main__":
    main()
