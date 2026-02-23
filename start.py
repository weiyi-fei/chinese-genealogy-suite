#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
族谱思维导图录入系统启动脚本
"""

import sys
import os

def check_python_version():
    """检查Python版本"""
    if sys.version_info < (3, 7):
        print("错误: 需要Python 3.7或更高版本")
        print(f"当前版本: Python {sys.version}")
        sys.exit(1)

def check_tkinter():
    """检查tkinter是否可用"""
    try:
        import tkinter
        return True
    except ImportError:
        print("错误: tkinter模块不可用")
        print("在Ubuntu系统上，请运行: sudo apt-get install python3-tk")
        return False

def main():
    """主启动函数"""
    print("族谱思维导图录入系统")
    print("=" * 50)
    
    # 检查Python版本
    check_python_version()
    print(f"✓ Python版本: {sys.version.split()[0]}")
    
    # 检查tkinter
    if not check_tkinter():
        sys.exit(1)
    print("✓ tkinter模块: 可用")
    
    # 检查数据库模块
    try:
        import sqlite3
        print("✓ SQLite3模块: 可用")
    except ImportError:
        print("错误: SQLite3模块不可用")
        sys.exit(1)
    
    print("=" * 50)
    print("正在启动程序...")
    
    # 启动主程序
    try:
        from main import FamilyTreeApp
        app = FamilyTreeApp()
        app.run()
    except Exception as e:
        print(f"程序启动失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()

