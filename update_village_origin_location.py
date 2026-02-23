#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
对比父子节点的生活地，更新村落表的来源地字段

功能说明：
1. 遍历所有人物
2. 查找每个人的父节点
3. 比较父子节点的生活地（location）
4. 如果子节点的生活地与父节点不同，且子节点有对应的村落记录，
   则将该村落的 origin_location 字段设置为父节点的生活地
"""

import sqlite3
import os
from database import FamilyTreeDB


def get_parent_location(db, person_id):
    """获取父节点的生活地"""
    conn = sqlite3.connect(db.db_path)
    cursor = conn.cursor()
    
    # 查找父节点（通过关系表，查找 relationship_type 为 '父亲' 或 '母亲' 的记录）
    # 关系表结构：person_id 是子节点，related_person_id 是父节点，relationship_type 是'父亲'或'母亲'
    cursor.execute('''
        SELECT p.location, p.name as parent_name
        FROM relationships r
        JOIN persons p ON r.related_person_id = p.id
        WHERE r.person_id = ? 
        AND r.relationship_type IN ('父亲', '母亲')
        LIMIT 1
    ''', (person_id,))
    
    result = cursor.fetchone()
    conn.close()
    
    if result:
        return result[0], result[1]  # 返回父节点的 location 和 name
    return None, None


def calculate_village_generation_info(db, village_id):
    """计算村落的迁入者和繁衍代数信息"""
    # 获取该村落的所有人物
    persons = db.get_persons_by_village(village_id)
    
    if not persons:
        return None, None, None
    
    # 过滤出有 tree_level 的人物（排除 None 值）
    valid_persons = [p for p in persons if p.get('tree_level') is not None]
    
    if not valid_persons:
        # 如果所有人物都没有 tree_level，返回 None
        return None, None, None
    
    # 找到 tree_level 最小的人（第一个迁来此地的人）
    # 如果有多个相同最小 tree_level，选择 tree_order 最小的（如果存在）
    min_level_person = min(valid_persons, 
                          key=lambda p: (p.get('tree_level', 999999), 
                                        p.get('tree_order', 999999)))
    first_migrant_name = min_level_person.get('name')
    first_migrant_generation = min_level_person.get('tree_level')
    
    # 计算繁衍代数：最大 tree_level - 最小 tree_level + 1
    levels = [p.get('tree_level') for p in valid_persons]
    max_level = max(levels)
    min_level = min(levels)
    generations_in_village = max_level - min_level + 1 if max_level >= min_level else 1
    
    return first_migrant_name, first_migrant_generation, generations_in_village


def update_village_origin_location(db_path="family_tree.db"):
    """对比父子节点的生活地，更新村落表的来源地字段，并计算迁入者和繁衍代数信息"""
    
    if not os.path.exists(db_path):
        print(f"错误：数据库文件不存在: {db_path}")
        return
    
    db = FamilyTreeDB(db_path)
    
    # 获取所有人物
    persons = db.get_all_persons()
    print(f"共找到 {len(persons)} 个人物")
    
    updated_count = 0
    skipped_count = 0
    no_parent_count = 0
    same_location_count = 0
    
    # 遍历所有人物
    for person in persons:
        person_id = person['id']
        person_name = person['name']
        person_location = person.get('location')
        village_id = person.get('village_id')
        
        # 跳过没有生活地的人物
        if not person_location:
            skipped_count += 1
            continue
        
        # 跳过没有村落关联的人物
        if not village_id:
            skipped_count += 1
            continue
        
        # 获取父节点的生活地
        parent_location, parent_name = get_parent_location(db, person_id)
        
        if not parent_location:
            no_parent_count += 1
            continue
        
        # 如果父子节点的生活地相同，跳过
        if person_location == parent_location:
            same_location_count += 1
            continue
        
        # 如果子节点的生活地与父节点不同，更新村落的 origin_location
        try:
            # 获取当前村落的 origin_location
            village = db.get_village(village_id)
            if not village:
                print(f"警告：村落 ID {village_id} 不存在")
                continue
            
            current_origin = village.get('origin_location')
            
            # 如果 origin_location 已经设置且与父节点生活地相同，跳过
            if current_origin == parent_location:
                continue
            
            # 更新村落的 origin_location
            db.update_village(village_id, origin_location=parent_location)
            updated_count += 1
            
            print(f"✓ 更新村落来源地: {village['name']} (ID: {village_id})")
            print(f"  子节点: {person_name} ({person_location})")
            print(f"  父节点: {parent_name} ({parent_location})")
            print(f"  来源地: {current_origin or '(空)'} -> {parent_location}")
            print()
            
        except Exception as e:
            print(f"错误：更新村落 {village_id} 的来源地失败: {e}")
            import traceback
            traceback.print_exc()
    
    # 更新所有村落的迁入者和繁衍代数信息
    print("=" * 60)
    print("开始计算村落的迁入者和繁衍代数信息...")
    print()
    
    villages = db.list_villages()
    generation_updated_count = 0
    
    for village in villages:
        village_id = village['id']
        village_name = village['name']
        
        try:
            # 计算迁入者和繁衍代数信息
            first_migrant_name, first_migrant_generation, generations_in_village = \
                calculate_village_generation_info(db, village_id)
            
            if first_migrant_name is not None:
                # 更新村落信息
                update_fields = {}
                if first_migrant_name != village.get('first_migrant_name'):
                    update_fields['first_migrant_name'] = first_migrant_name
                if first_migrant_generation != village.get('first_migrant_generation'):
                    update_fields['first_migrant_generation'] = first_migrant_generation
                if generations_in_village != village.get('generations_in_village'):
                    update_fields['generations_in_village'] = generations_in_village
                
                if update_fields:
                    db.update_village(village_id, **update_fields)
                    generation_updated_count += 1
                    
                    print(f"✓ 更新村落信息: {village_name} (ID: {village_id})")
                    print(f"  第一个迁来此地的人: {first_migrant_name}")
                    print(f"  他在族谱里是第 {first_migrant_generation} 代")
                    print(f"  当前村落繁衍了 {generations_in_village} 代")
                    print()
            else:
                print(f"⚠ 村落 {village_name} (ID: {village_id}) 没有关联的人物")
                print()
                
        except Exception as e:
            print(f"错误：更新村落 {village_id} 的迁入者信息失败: {e}")
            import traceback
            traceback.print_exc()
    
    # 输出统计信息
    print("=" * 60)
    print("更新完成！统计信息：")
    print(f"  总人物数: {len(persons)}")
    print(f"  已更新村落来源地数: {updated_count}")
    print(f"  已更新村落迁入者信息数: {generation_updated_count}")
    print(f"  跳过（无生活地或无村落）: {skipped_count}")
    print(f"  无父节点: {no_parent_count}")
    print(f"  父子生活地相同: {same_location_count}")
    print("=" * 60)


if __name__ == "__main__":
    import sys
    
    # 支持命令行参数指定数据库路径
    if len(sys.argv) > 1:
        db_path = sys.argv[1]
    else:
        # 默认使用 family_tree.db
        db_path = "family_tree.db"
    
    print(f"使用数据库: {db_path}")
    print()
    
    update_village_origin_location(db_path)

