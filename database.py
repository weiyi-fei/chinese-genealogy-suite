#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
族谱数据库模块
创建和管理SQLite数据库表结构
"""

import sqlite3
import os
import json
from datetime import datetime


class FamilyTreeDB:
    def __init__(self, db_path="family_tree.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """初始化数据库表结构"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 人物表（家族成员基本信息）
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS persons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                gender TEXT CHECK(gender IN ('男', '女')),
                talented INTEGER DEFAULT 0,
                birth_year INTEGER,
                birth_month INTEGER,
                birth_day INTEGER,
                death_year INTEGER,
                death_month INTEGER,
                death_day INTEGER,
                location TEXT,
                village_id INTEGER,
                biography TEXT,
                portrait_url TEXT,
                portrait_gallery TEXT,
                tree_level INTEGER DEFAULT 0,
                tree_order INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (village_id) REFERENCES villages (id)
            )
        ''')

        # 迁移：为已有数据库补充缺失的字段
        try:
            cursor.execute("PRAGMA table_info(persons)")
            columns_info = cursor.fetchall()
            existing_columns = {col[1] for col in columns_info}
            
            # 添加talented字段
            if 'talented' not in existing_columns:
                cursor.execute("ALTER TABLE persons ADD COLUMN talented INTEGER DEFAULT 0")
            
            # 添加village_id字段
            if 'village_id' not in existing_columns:
                cursor.execute("ALTER TABLE persons ADD COLUMN village_id INTEGER")
            
            # 添加portrait_gallery字段
            if 'portrait_gallery' not in existing_columns:
                cursor.execute("ALTER TABLE persons ADD COLUMN portrait_gallery TEXT")
                
        except Exception:
            pass
        
        # 关系表（成员间关系）
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS relationships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                person_id INTEGER NOT NULL,
                related_person_id INTEGER NOT NULL,
                relationship_type TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (person_id) REFERENCES persons (id),
                FOREIGN KEY (related_person_id) REFERENCES persons (id),
                UNIQUE(person_id, related_person_id, relationship_type)
            )
        ''')
        
        # 村落表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS villages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                latitude REAL,
                longitude REAL,
                population INTEGER DEFAULT 0,
                origin_location TEXT,
                image_url TEXT,
                image_gallery TEXT,
                introduction TEXT,
                icon TEXT,
                color TEXT,
                first_migrant_name TEXT,
                first_migrant_generation INTEGER,
                generations_in_village INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # 迁移：为已有数据库补充缺失的字段
        try:
            cursor.execute("PRAGMA table_info(villages)")
            v_columns_info = cursor.fetchall()
            v_existing_columns = {col[1] for col in v_columns_info}
            
            # 添加introduction字段
            if 'introduction' not in v_existing_columns:
                cursor.execute("ALTER TABLE villages ADD COLUMN introduction TEXT")
            
            # 添加icon字段
            if 'icon' not in v_existing_columns:
                cursor.execute("ALTER TABLE villages ADD COLUMN icon TEXT")
            
            # 添加color字段
            if 'color' not in v_existing_columns:
                cursor.execute("ALTER TABLE villages ADD COLUMN color TEXT")
            
            # 添加first_migrant_name字段
            if 'first_migrant_name' not in v_existing_columns:
                cursor.execute("ALTER TABLE villages ADD COLUMN first_migrant_name TEXT")
            
            # 添加first_migrant_generation字段
            if 'first_migrant_generation' not in v_existing_columns:
                cursor.execute("ALTER TABLE villages ADD COLUMN first_migrant_generation INTEGER")
            
            # 添加generations_in_village字段
            if 'generations_in_village' not in v_existing_columns:
                cursor.execute("ALTER TABLE villages ADD COLUMN generations_in_village INTEGER")
            
            # 添加image_gallery字段
            if 'image_gallery' not in v_existing_columns:
                cursor.execute("ALTER TABLE villages ADD COLUMN image_gallery TEXT")
                
        except Exception:
            pass
        
        conn.commit()
        conn.close()
    
    def _serialize_portrait_gallery(self, gallery):
        """将肖像列表序列化为JSON字符串"""
        if not gallery:
            return None
        if isinstance(gallery, str):
            return gallery
        try:
            return json.dumps(list(gallery), ensure_ascii=False)
        except (TypeError, ValueError):
            return None

    def _serialize_gallery_list(self, gallery):
        """将图片列表序列化为JSON字符串"""
        if not gallery:
            return None
        if isinstance(gallery, str):
            # 若传入已是JSON字符串则尝试解析，否则作为单个路径保存为列表
            try:
                parsed = json.loads(gallery)
                if isinstance(parsed, list):
                    return json.dumps(parsed, ensure_ascii=False)
            except Exception:
                pass
            return json.dumps([gallery], ensure_ascii=False)
        try:
            return json.dumps(list(gallery), ensure_ascii=False)
        except (TypeError, ValueError):
            return None

    def _deserialize_gallery(self, gallery_json):
        """将JSON字符串反序列化为列表"""
        if not gallery_json:
            return []
        if isinstance(gallery_json, (list, tuple)):
            return list(gallery_json)
        if isinstance(gallery_json, str):
            try:
                parsed = json.loads(gallery_json)
                if isinstance(parsed, list):
                    return parsed
            except Exception:
                return [gallery_json]
        return []

    def _normalize_village_record(self, village):
        """规范化村落记录，解析图片列表"""
        if not village:
            return None
        normalized = dict(village)
        normalized['image_gallery'] = self._deserialize_gallery(normalized.get('image_gallery'))
        return normalized
    
    def add_person(self, name, gender=None, birth_date=None, death_date=None, 
                   location=None, village_id=None, biography=None, portrait_url=None, talented=0,
                   tree_level=0, tree_order=0, portrait_gallery=None):
        """添加人物"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 解析日期
        birth_year = birth_month = birth_day = None
        if birth_date:
            birth_year, birth_month, birth_day = birth_date
            
        death_year = death_month = death_day = None
        if death_date:
            death_year, death_month, death_day = death_date
        
        gallery_json = self._serialize_portrait_gallery(portrait_gallery)
        
        cursor.execute('''
            INSERT INTO persons (name, gender, talented, birth_year, birth_month, birth_day,
                               death_year, death_month, death_day, location, village_id, biography,
                               portrait_url, portrait_gallery, tree_level, tree_order)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (name, gender, talented, birth_year, birth_month, birth_day,
              death_year, death_month, death_day, location, village_id, biography,
              portrait_url, gallery_json, tree_level, tree_order))
        
        person_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return person_id
    
    def add_relationship(self, person_id, related_person_id, relationship_type):
        """添加关系"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO relationships (person_id, related_person_id, relationship_type)
                VALUES (?, ?, ?)
            ''', (person_id, related_person_id, relationship_type))
            conn.commit()
        except sqlite3.IntegrityError:
            pass  # 关系已存在
        finally:
            conn.close()
    
    def get_person(self, person_id):
        """获取人物信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM persons WHERE id = ?', (person_id,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            columns = [desc[0] for desc in cursor.description]
            return dict(zip(columns, result))
        return None
    
    def get_person_by_name(self, name):
        """根据姓名获取人物信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM persons WHERE name = ?', (name,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            columns = [desc[0] for desc in cursor.description]
            return dict(zip(columns, result))
        return None
    
    def get_all_persons(self):
        """获取所有人物"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM persons ORDER BY tree_level, tree_order')
        results = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        
        persons = []
        for row in results:
            persons.append(dict(zip(columns, row)))
        
        conn.close()
        return persons
    
    def get_relationships(self, person_id):
        """获取某人的所有关系"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT r.*, p.name as related_name
            FROM relationships r
            JOIN persons p ON r.related_person_id = p.id
            WHERE r.person_id = ?
        ''', (person_id,))
        
        results = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        
        relationships = []
        for row in results:
            relationships.append(dict(zip(columns, row)))
        
        conn.close()
        return relationships
    
    def update_person(self, person_id, **kwargs):
        """更新人物信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 构建更新语句
        update_fields = []
        values = []
        
        for field, value in kwargs.items():
            if field in ['name', 'gender', 'talented', 'birth_year', 'birth_month', 'birth_day',
                        'death_year', 'death_month', 'death_day', 'location', 'village_id',
                        'biography', 'portrait_url', 'portrait_gallery', 'tree_level', 'tree_order']:
                if field == 'portrait_gallery':
                    value = self._serialize_portrait_gallery(value)
                update_fields.append(f"{field} = ?")
                values.append(value)
        
        if update_fields:
            update_fields.append("updated_at = CURRENT_TIMESTAMP")
            values.append(person_id)
            
            sql = f"UPDATE persons SET {', '.join(update_fields)} WHERE id = ?"
            cursor.execute(sql, values)
            conn.commit()
        
        conn.close()
    
    def get_all_relationships(self):
        """获取所有关系"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM relationships')
        results = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        
        relationships = []
        for row in results:
            relationships.append(dict(zip(columns, row)))
        
        conn.close()
        return relationships

    # --- 村落信息 CRUD ---
    def add_village(self, name, latitude=None, longitude=None, population=0,
                    origin_location=None, image_url=None, image_gallery=None, introduction=None, icon=None, color=None,
                    first_migrant_name=None, first_migrant_generation=None, generations_in_village=None):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        gallery_json = self._serialize_gallery_list(image_gallery)
        # 回填封面图，兼容旧字段
        if not image_url and image_gallery:
            gallery_list = self._deserialize_gallery(image_gallery)
            image_url = gallery_list[0] if gallery_list else image_url
        cursor.execute('''
            INSERT INTO villages (name, latitude, longitude, population, origin_location, image_url, image_gallery, introduction, icon, color,
                                first_migrant_name, first_migrant_generation, generations_in_village)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (name, latitude, longitude, population, origin_location, image_url, gallery_json, introduction, icon, color,
              first_migrant_name, first_migrant_generation, generations_in_village))
        village_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return village_id

    def update_village(self, village_id, **kwargs):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        update_fields = []
        values = []
        for field, value in kwargs.items():
            if field in ['name', 'latitude', 'longitude', 'population', 'origin_location', 'image_url', 'image_gallery', 'introduction', 'icon', 'color',
                         'first_migrant_name', 'first_migrant_generation', 'generations_in_village']:
                if field == 'image_gallery':
                    value = self._serialize_gallery_list(value)
                    # 没有显式封面时回填为第一张
                    if 'image_url' not in kwargs or not kwargs.get('image_url'):
                        gallery_list = self._deserialize_gallery(value)
                        if gallery_list and ('image_url' not in kwargs or not kwargs.get('image_url')):
                            update_fields.append("image_url = ?")
                            values.append(gallery_list[0])
                update_fields.append(f"{field} = ?")
                values.append(value)
        if update_fields:
            update_fields.append("updated_at = CURRENT_TIMESTAMP")
            values.append(village_id)
            sql = f"UPDATE villages SET {', '.join(update_fields)} WHERE id = ?"
            cursor.execute(sql, values)
            conn.commit()
        conn.close()

    def get_village(self, village_id):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM villages WHERE id = ?', (village_id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return None
        columns = [desc[0] for desc in cursor.description]
        conn.close()
        return self._normalize_village_record(dict(zip(columns, row)))

    def list_villages(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM villages ORDER BY id DESC')
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        conn.close()
        return [self._normalize_village_record(dict(zip(columns, r))) for r in rows]
    
    def get_village_by_name(self, name):
        """根据村落名称获取村落信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM villages WHERE name = ?', (name,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return None
        columns = [desc[0] for desc in cursor.description]
        conn.close()
        return self._normalize_village_record(dict(zip(columns, row)))
    
    def set_village_icon_color(self, village_id, icon=None, color=None):
        """设置村落的图标和颜色"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        update_fields = []
        values = []
        
        if icon is not None:
            update_fields.append("icon = ?")
            values.append(icon)
        
        if color is not None:
            update_fields.append("color = ?")
            values.append(color)
        
        if update_fields:
            update_fields.append("updated_at = CURRENT_TIMESTAMP")
            values.append(village_id)
            sql = f"UPDATE villages SET {', '.join(update_fields)} WHERE id = ?"
            cursor.execute(sql, values)
            conn.commit()
        
        conn.close()
    
    def get_villages_with_icon_color(self):
        """获取所有带有图标和颜色信息的村落"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, name, icon, color 
            FROM villages 
            WHERE icon IS NOT NULL OR color IS NOT NULL
            ORDER BY name
        ''')
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        conn.close()
        return [dict(zip(columns, r)) for r in rows]
    
    def get_persons_by_village(self, village_id):
        """获取指定村落的所有人物"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM persons 
            WHERE village_id = ?
            ORDER BY tree_level, tree_order
        ''', (village_id,))
        results = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
        
        persons = []
        for row in results:
            persons.append(dict(zip(columns, row)))
        
        conn.close()
        return persons
    
    def update_person_village(self, person_id, village_id):
        """更新人物的村落关联"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if village_id:
            # 获取村落名称
            village = self.get_village(village_id)
            if village:
                village_name = village['name']
            else:
                village_name = None
        else:
            # 清空村落关联
            village_name = None
        
        cursor.execute('''
            UPDATE persons 
            SET village_id = ?, location = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (village_id, village_name, person_id))
        
        conn.commit()
        conn.close()
    
    def update_village_name(self, village_id, new_name):
        """更新村落名称，同时更新所有相关人物的location字段"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 更新村落名称
        cursor.execute('''
            UPDATE villages 
            SET name = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (new_name, village_id))
        
        # 更新所有相关人物的location字段
        cursor.execute('''
            UPDATE persons 
            SET location = ?, updated_at = CURRENT_TIMESTAMP
            WHERE village_id = ?
        ''', (new_name, village_id))
        
        conn.commit()
        conn.close()
    
    def sync_person_locations(self):
        """同步人物表的location字段与村落表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 获取所有有village_id的人物
        cursor.execute('''
            SELECT p.id, p.village_id, v.name as village_name
            FROM persons p
            JOIN villages v ON p.village_id = v.id
            WHERE p.village_id IS NOT NULL
        ''')
        
        results = cursor.fetchall()
        for person_id, village_id, village_name in results:
            cursor.execute('''
                UPDATE persons 
                SET location = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (village_name, person_id))
        
        conn.commit()
        conn.close()
    
    def delete_person(self, person_id):
        """删除人物及其关系"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 删除相关关系
        cursor.execute('DELETE FROM relationships WHERE person_id = ? OR related_person_id = ?', 
                      (person_id, person_id))
        # 删除人物
        cursor.execute('DELETE FROM persons WHERE id = ?', (person_id,))
        
        conn.commit()
        conn.close()


if __name__ == "__main__":
    # 测试数据库
    db = FamilyTreeDB()
    print("数据库初始化完成")
    
    # 添加测试数据
    person_id = db.add_person("张三", "男", (1950, 3, 15), None, "北京市", "家族长辈")
    print(f"添加人物成功，ID: {person_id}")
    
    # 测试村落图标和颜色功能
    village_id = db.add_village("韦家村", latitude=39.9042, longitude=116.4074, 
                               population=500, introduction="韦氏家族发源地", 
                               icon="🏘️", color="#4CAF50")
    print(f"添加村落成功，ID: {village_id}")
    
    # 测试设置村落图标和颜色
    db.set_village_icon_color(village_id, icon="🏡", color="#FF5722")
    print("设置村落图标和颜色成功")
    
    # 获取村落信息
    village = db.get_village(village_id)
    print(f"村落信息: {village}")
    
    # 获取所有带图标颜色的村落
    villages_with_icons = db.get_villages_with_icon_color()
    print(f"带图标颜色的村落: {villages_with_icons}")
