#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
肖像图片路径处理工具
统一管理肖像图片的存储路径，确保所有图片都保存在 images/ 目录下
"""

import os
import shutil
import uuid
from pathlib import Path


def normalize_portrait_path(portrait_url, person_name=None):
    """
    标准化肖像图片路径，确保图片保存在 images/ 目录下
    
    Args:
        portrait_url: 原始图片路径（可能是绝对路径、相对路径或URL）
        person_name: 人物姓名，用于生成文件名（可选）
    
    Returns:
        str: 标准化后的相对路径，格式为 "images/filename.ext"
        如果输入为空或无效，返回 None
    """
    if not portrait_url or not portrait_url.strip():
        return None
    
    portrait_url = portrait_url.strip()
    
    # 如果是网络URL，暂时不支持，返回None
    if portrait_url.startswith(('http://', 'https://', 'ftp://')):
        print(f"警告：不支持网络图片URL: {portrait_url}")
        return None
    
    # 确保 images 目录存在
    images_dir = Path("images")
    images_dir.mkdir(exist_ok=True)
    
    # 获取原始文件信息
    original_path = Path(portrait_url)
    
    # 如果文件不存在，返回None
    if not original_path.exists():
        print(f"警告：图片文件不存在: {portrait_url}")
        return None
    
    # 生成新的文件名
    if person_name:
        # 使用人物姓名作为文件名，清理特殊字符
        safe_name = "".join(c for c in person_name if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_name = safe_name.replace(' ', '_')
        new_filename = f"{safe_name}_{original_path.suffix}"
    else:
        # 使用UUID生成唯一文件名
        new_filename = f"{uuid.uuid4().hex}{original_path.suffix}"
    
    # 目标路径
    target_path = images_dir / new_filename
    
    # 如果目标文件已存在，生成唯一名称
    counter = 1
    while target_path.exists():
        name_part = target_path.stem
        if person_name:
            new_filename = f"{safe_name}_{counter}{original_path.suffix}"
        else:
            new_filename = f"{uuid.uuid4().hex}_{counter}{original_path.suffix}"
        target_path = images_dir / new_filename
        counter += 1
    
    try:
        # 复制文件到目标位置
        shutil.copy2(original_path, target_path)
        print(f"图片已复制: {portrait_url} -> {target_path}")
        
        # 返回相对路径
        return str(target_path)
        
    except Exception as e:
        print(f"错误：复制图片失败 {portrait_url} -> {target_path}: {e}")
        return None


def get_portrait_absolute_path(relative_path):
    """
    将相对路径转换为绝对路径
    
    Args:
        relative_path: 相对路径，如 "images/portrait.jpg" 或 "images\\portrait.jpg"
    
    Returns:
        str: 绝对路径，如果文件不存在返回None
    """
    if not relative_path:
        return None
    
    # 标准化路径分隔符，确保跨平台兼容
    normalized_path = relative_path.replace('\\', '/')
    
    # 确保是相对路径且以images/开头
    if not normalized_path.startswith("images/"):
        print(f"警告：路径不是images目录下的文件: {relative_path}")
        return None
    
    # 使用Path处理路径，自动处理跨平台问题
    absolute_path = Path(relative_path).resolve()
    
    if absolute_path.exists():
        return str(absolute_path)
    else:
        print(f"警告：肖像图片文件不存在: {relative_path}")
        return None


def cleanup_unused_portraits():
    """
    清理未使用的肖像图片文件
    扫描 images/ 目录，删除不在数据库中引用的图片文件
    """
    try:
        from database import FamilyTreeDB
        
        # 获取数据库中所有使用的肖像路径
        db = FamilyTreeDB()
        used_paths = set()
        
        # 查询所有非空的portrait_url
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT portrait_url FROM persons WHERE portrait_url IS NOT NULL AND portrait_url != ''")
        
        for row in cursor.fetchall():
            if row[0]:
                used_paths.add(row[0])
        
        conn.close()
        
        # 扫描 images 目录
        images_dir = Path("images")
        if not images_dir.exists():
            return
        
        deleted_count = 0
        for file_path in images_dir.iterdir():
            if file_path.is_file():
                relative_path = str(file_path.relative_to(Path.cwd()))
                if relative_path not in used_paths:
                    try:
                        file_path.unlink()
                        deleted_count += 1
                        print(f"删除未使用的图片: {relative_path}")
                    except Exception as e:
                        print(f"删除文件失败 {relative_path}: {e}")
        
        print(f"清理完成，删除了 {deleted_count} 个未使用的图片文件")
        
    except Exception as e:
        print(f"清理肖像图片时出错: {e}")


def validate_portrait_path(portrait_url):
    """
    验证肖像图片路径是否有效
    
    Args:
        portrait_url: 图片路径
    
    Returns:
        bool: 路径是否有效
    """
    if not portrait_url:
        return False
    
    # 标准化路径分隔符
    normalized_path = portrait_url.replace('\\', '/')
    
    # 检查是否为相对路径
    if not normalized_path.startswith("images/"):
        return False
    
    # 检查文件是否存在
    return Path(portrait_url).exists()


if __name__ == "__main__":
    # 测试功能
    print("测试肖像路径处理...")
    
    # 测试路径标准化
    test_paths = [
        "/home/user/photo.jpg",
        "C:\\Users\\User\\Pictures\\portrait.png",
        "images/existing.jpg",
        "http://example.com/image.jpg",
        "",
        None
    ]
    
    for path in test_paths:
        normalized = normalize_portrait_path(path, "测试人物")
        print(f"原始: {path} -> 标准化: {normalized}")
    
    # 测试清理功能
    print("\n测试清理功能...")
    cleanup_unused_portraits()

