#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将persons表中的location信息迁移到villages表
确保数据一致性
"""

import sqlite3
from database import FamilyTreeDB

def migrate_locations_to_villages():
    """将persons表中的location信息迁移到villages表"""
    print("=== 将persons表中的location信息迁移到villages表 ===\n")
    
    # 连接数据库
    db = FamilyTreeDB("韦氏山涛_v2.db")
    conn = sqlite3.connect("韦氏山涛_v2.db")
    cursor = conn.cursor()
    
    print("1. 检查当前状态...")
    
    # 获取villages表中的村落
    cursor.execute('SELECT id, name FROM villages ORDER BY id')
    villages = cursor.fetchall()
    village_names = {v[1] for v in villages}
    print(f"villages表中共有 {len(villages)} 个村落")
    
    # 获取persons表中的location
    cursor.execute('SELECT DISTINCT location FROM persons WHERE location IS NOT NULL AND location != "" ORDER BY location')
    locations = cursor.fetchall()
    location_names = [l[0] for l in locations]
    print(f"persons表中有 {len(location_names)} 个不同的location")
    
    # 找出缺失的location
    missing_locations = []
    for location in location_names:
        if location not in village_names:
            missing_locations.append(location)
    
    print(f"\n2. 发现 {len(missing_locations)} 个location不在villages表中:")
    for location in missing_locations:
        print(f"  - {location}")
    
    if not missing_locations:
        print("✅ 所有location都已存在于villages表中，无需迁移")
        conn.close()
        return
    
    print(f"\n3. 开始迁移 {len(missing_locations)} 个location到villages表...")
    
    # 迁移每个缺失的location
    migrated_count = 0
    for location in missing_locations:
        try:
            # 使用数据库的add_village方法添加村落
            village_id = db.add_village(name=location)
            print(f"  ✅ 已添加村落: {location} (ID: {village_id})")
            migrated_count += 1
        except Exception as e:
            print(f"  ❌ 添加村落失败: {location} - {str(e)}")
    
    print(f"\n4. 迁移完成，成功添加 {migrated_count} 个村落")
    
    # 验证迁移结果
    print("\n5. 验证迁移结果...")
    cursor.execute('SELECT id, name FROM villages ORDER BY id')
    villages_after = cursor.fetchall()
    village_names_after = {v[1] for v in villages_after}
    
    still_missing = []
    for location in location_names:
        if location not in village_names_after:
            still_missing.append(location)
    
    if still_missing:
        print(f"❌ 仍有 {len(still_missing)} 个location未迁移:")
        for location in still_missing:
            print(f"  - {location}")
    else:
        print("✅ 所有location都已成功迁移到villages表")
    
    # 显示最终的villages表
    print(f"\n6. 最终villages表中共有 {len(villages_after)} 个村落:")
    for village in villages_after:
        print(f"  ID: {village[0]}, 名称: {village[1]}")
    
    conn.close()
    print("\n✅ 迁移完成！现在所有location都在villages表中了")

if __name__ == "__main__":
    try:
        migrate_locations_to_villages()
    except Exception as e:
        print(f"迁移过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()







