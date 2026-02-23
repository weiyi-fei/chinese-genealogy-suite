#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
调试配偶显示问题
检查配偶信息是否正确加载到节点中
"""

import tkinter as tk
from main import FamilyTreeApp, TreeNode
from database import FamilyTreeDB

def debug_spouse_loading():
    """调试配偶加载过程"""
    print("=== 调试配偶加载过程 ===")
    
    # 创建应用
    app = FamilyTreeApp()
    canvas = app.canvas
    db = canvas.db
    
    # 清空现有节点
    canvas.root_node.children.clear()
    canvas.nodes = [canvas.root_node]
    
    # 创建测试数据
    husband_id = db.add_person("张三", "男", (1980, 1, 1), None, "北京市", "工程师")
    wife_id = db.add_person("李四", "女", (1982, 5, 15), None, "北京市", "教师")
    
    # 建立配偶关系
    db.add_relationship(husband_id, wife_id, '配偶')
    db.add_relationship(wife_id, husband_id, '配偶')
    
    print(f"✓ 数据库中创建夫妻: 张三(ID:{husband_id}) ↔ 李四(ID:{wife_id})")
    
    # 创建节点并设置person_id
    test_node = TreeNode(person_id=husband_id, name="张三", level=1)
    canvas.root_node.add_child(test_node)
    canvas.nodes.append(test_node)
    
    print(f"✓ 创建节点: {test_node.name} (person_id: {test_node.person_id})")
    
    # 手动调用加载关系方法
    print("调试加载关系过程...")
    
    # 检查节点的person_id
    print(f"节点person_id: {test_node.person_id}")
    
    if test_node.person_id:
        # 查找配偶关系
        relationships = db.get_relationships(test_node.person_id)
        print(f"查询到的关系: {relationships}")
        
        for rel in relationships:
            if rel['relationship_type'] == '配偶':
                print(f"找到配偶关系: {rel['related_name']} (ID: {rel['related_person_id']})")
                # 手动添加配偶
                test_node.add_spouse(rel['related_person_id'], rel['related_name'])
                print(f"添加配偶到节点: {rel['related_name']}")
    
    # 检查节点状态
    print(f"\n节点状态检查:")
    print(f"  配偶列表: {test_node.spouses}")
    print(f"  是否有配偶: {test_node.has_spouse()}")
    print(f"  配偶数量: {test_node.get_spouse_count()}")
    print(f"  显示文本: '{test_node.get_display_text()}'")
    print(f"  节点尺寸: {test_node.width} x {test_node.height}")
    
    # 测试load_existing_relationships方法
    print(f"\n测试load_existing_relationships方法:")
    canvas.load_existing_relationships()
    
    print(f"  加载后配偶列表: {test_node.spouses}")
    print(f"  加载后显示文本: '{test_node.get_display_text()}'")
    
    if test_node.has_spouse():
        print("✅ 配偶信息加载成功")
    else:
        print("❌ 配偶信息加载失败")
    
    # 绘制测试
    canvas.update_layout()
    canvas.draw_tree()
    
    return app

def main():
    """主调试函数"""
    print("配偶显示问题调试")
    print("=" * 50)
    
    app = debug_spouse_loading()
    
    print("\n" + "=" * 50)
    print("调试完成！")
    print("如果配偶信息加载成功但界面不显示，")
    print("可能是绘制或字体问题。")
    
    choice = input("\n是否启动图形界面查看实际效果？(y/n): ")
    if choice.lower() == 'y':
        print("启动图形界面...")
        try:
            app.run()
        except KeyboardInterrupt:
            print("程序已退出")

if __name__ == "__main__":
    main()


