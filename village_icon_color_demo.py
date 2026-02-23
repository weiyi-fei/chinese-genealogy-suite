#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
村落图标和颜色功能演示脚本
展示如何为村落设置图标和颜色，用于在主程序画布上显示角标
"""

from database import FamilyTreeDB

def demo_village_icon_color():
    """演示村落图标和颜色功能"""
    print("=== 村落图标和颜色功能演示 ===\n")
    
    # 初始化数据库
    db = FamilyTreeDB()
    
    # 1. 添加几个示例村落，带有不同的图标和颜色
    villages_data = [
        {
            "name": "韦家村",
            "latitude": 39.9042,
            "longitude": 116.4074,
            "population": 500,
            "introduction": "韦氏家族发源地",
            "icon": "🏘️",
            "color": "#4CAF50"  # 绿色
        },
        {
            "name": "李家村",
            "latitude": 39.9142,
            "longitude": 116.4174,
            "population": 300,
            "introduction": "李氏家族聚居地",
            "icon": "🏡",
            "color": "#2196F3"  # 蓝色
        },
        {
            "name": "王家村",
            "latitude": 39.9242,
            "longitude": 116.4274,
            "population": 400,
            "introduction": "王氏家族村落",
            "icon": "🏚️",
            "color": "#FF9800"  # 橙色
        }
    ]
    
    print("1. 添加示例村落...")
    village_ids = []
    for village_data in villages_data:
        village_id = db.add_village(**village_data)
        village_ids.append(village_id)
        print(f"   添加村落: {village_data['name']} (ID: {village_id})")
    
    print("\n2. 获取所有村落信息...")
    all_villages = db.list_villages()
    for village in all_villages:
        print(f"   村落: {village['name']}")
        print(f"   图标: {village.get('icon', '无')}")
        print(f"   颜色: {village.get('color', '无')}")
        print(f"   介绍: {village.get('introduction', '无')}")
        print()
    
    print("3. 获取带有图标和颜色的村落...")
    villages_with_icons = db.get_villages_with_icon_color()
    for village in villages_with_icons:
        print(f"   {village['name']}: {village['icon']} (颜色: {village['color']})")
    
    print("\n4. 更新村落图标和颜色...")
    # 更新韦家村的图标和颜色
    db.set_village_icon_color(village_ids[0], icon="🏰", color="#9C27B0")
    print("   已更新韦家村的图标为🏰，颜色为紫色")
    
    # 验证更新
    updated_village = db.get_village(village_ids[0])
    print(f"   更新后的韦家村: {updated_village['icon']} (颜色: {updated_village['color']})")
    
    print("\n5. 根据名称查找村落...")
    village = db.get_village_by_name("李家村")
    if village:
        print(f"   找到村落: {village['name']}")
        print(f"   图标: {village.get('icon', '无')}")
        print(f"   颜色: {village.get('color', '无')}")
    
    print("\n=== 演示完成 ===")
    print("\n使用说明:")
    print("- 在主程序中，可以通过人物的location字段匹配村落名称")
    print("- 使用村落的icon和color字段在画布上为人物节点添加角标")
    print("- 角标可以显示在人物节点的右上角或左上角")
    print("- 图标可以是emoji或Unicode字符")
    print("- 颜色使用十六进制格式，如#FF5722")

if __name__ == "__main__":
    demo_village_icon_color()










