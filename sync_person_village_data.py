#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
同步人物表中的location信息到villages表
为所有有location的人物设置正确的village_id
"""

import sqlite3
from database import FamilyTreeDB

def sync_person_village_data():
    """同步人物与村落数据"""
    print("=== 同步人物与村落数据 ===\n")
    
    db = FamilyTreeDB("韦氏山涛_v2.db")
    
    try:
        conn = sqlite3.connect(db.db_path)
        cursor = conn.cursor()
        
        print("1. 检查当前状态...")
        
        # 统计有location但无village_id的人物
        cursor.execute("""
            SELECT COUNT(*) FROM persons 
            WHERE location IS NOT NULL AND location != '' AND village_id IS NULL
        """)
        count_without_village = cursor.fetchone()[0]
        print(f"有location但无village_id的人物: {count_without_village}")
        
        # 统计有village_id的人物
        cursor.execute("SELECT COUNT(*) FROM persons WHERE village_id IS NOT NULL")
        count_with_village = cursor.fetchone()[0]
        print(f"有village_id的人物: {count_with_village}")
        
        if count_without_village == 0:
            print("✅ 所有人物数据已同步，无需处理")
            return
        
        print(f"\n2. 开始同步 {count_without_village} 个人物的村落信息...")
        
        # 获取所有有location但无village_id的人物
        cursor.execute("""
            SELECT id, name, location 
            FROM persons 
            WHERE location IS NOT NULL AND location != '' AND village_id IS NULL
        """)
        persons_to_sync = cursor.fetchall()
        
        synced_count = 0
        created_villages = 0
        
        for person_id, person_name, location in persons_to_sync:
            try:
                # 查找现有村落
                village = db.get_village_by_name(location)
                
                if village:
                    # 村落已存在，直接关联
                    village_id = village['id']
                else:
                    # 村落不存在，创建新村落
                    village_id = db.add_village(name=location)
                    created_villages += 1
                    print(f"  创建新村落: {location} (ID: {village_id})")
                
                # 更新人物的village_id
                cursor.execute("""
                    UPDATE persons 
                    SET village_id = ? 
                    WHERE id = ?
                """, (village_id, person_id))
                
                synced_count += 1
                
                if synced_count % 100 == 0:
                    print(f"  已同步 {synced_count} 个人物...")
                
            except Exception as e:
                print(f"  同步人物 {person_name} 失败: {e}")
                continue
        
        # 提交更改
        conn.commit()
        
        print(f"\n3. 同步完成！")
        print(f"   - 同步人物数量: {synced_count}")
        print(f"   - 创建新村落数量: {created_villages}")
        
        # 验证结果
        cursor.execute("""
            SELECT COUNT(*) FROM persons 
            WHERE location IS NOT NULL AND location != '' AND village_id IS NULL
        """)
        remaining_count = cursor.fetchone()[0]
        print(f"   - 剩余未同步人物: {remaining_count}")
        
        if remaining_count == 0:
            print("✅ 所有人物数据同步完成！")
        else:
            print(f"⚠️  仍有 {remaining_count} 个人物未同步")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ 同步失败: {str(e)}")
        import traceback
        traceback.print_exc()

def verify_sync_result():
    """验证同步结果"""
    print("\n=== 验证同步结果 ===")
    
    db = FamilyTreeDB("韦氏山涛_v2.db")
    
    try:
        conn = sqlite3.connect(db.db_path)
        cursor = conn.cursor()
        
        # 统计各种状态的人物
        cursor.execute("SELECT COUNT(*) FROM persons")
        total_persons = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM persons WHERE location IS NOT NULL AND location != ''")
        persons_with_location = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM persons WHERE village_id IS NOT NULL")
        persons_with_village = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT COUNT(*) FROM persons 
            WHERE location IS NOT NULL AND location != '' AND village_id IS NULL
        """)
        persons_without_village = cursor.fetchone()[0]
        
        print(f"总人物数: {total_persons}")
        print(f"有居住地的人物: {persons_with_location}")
        print(f"有村落关联的人物: {persons_with_village}")
        print(f"有居住地但无村落关联的人物: {persons_without_village}")
        
        # 检查数据一致性
        cursor.execute("""
            SELECT COUNT(*) FROM persons p 
            WHERE p.village_id IS NOT NULL 
            AND p.village_id NOT IN (SELECT id FROM villages)
        """)
        invalid_village_refs = cursor.fetchone()[0]
        
        if invalid_village_refs == 0:
            print("✅ 所有village_id引用都有效")
        else:
            print(f"❌ 发现 {invalid_village_refs} 个无效的village_id引用")
        
        # 显示一些同步后的数据示例
        cursor.execute("""
            SELECT p.name, p.location, v.name as village_name
            FROM persons p
            JOIN villages v ON p.village_id = v.id
            WHERE p.location IS NOT NULL
            LIMIT 5
        """)
        examples = cursor.fetchall()
        
        if examples:
            print("\n同步后的数据示例:")
            for name, location, village_name in examples:
                print(f"  {name}: {location} -> {village_name}")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ 验证失败: {str(e)}")

if __name__ == "__main__":
    try:
        sync_person_village_data()
        verify_sync_result()
        print("\n🎉 数据同步完成！")
    except Exception as e:
        print(f"同步过程中出现错误: {str(e)}")
        import traceback
        traceback.print_exc()





