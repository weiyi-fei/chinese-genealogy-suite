#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
家族数据生成器图形界面
用于灵活配置不同族群的生成参数
可以设定始祖名字、姓氏、生成代数、起始年份和数据库文件名
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import random
from datetime import datetime
import os


class FamilyGeneratorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("家族数据生成器")
        self.root.geometry("500x400")
        self.root.resizable(True, True)
        
        # 设置样式
        self.setup_styles()
        
        # 创建界面
        self.create_widgets()
        
    def setup_styles(self):
        """设置界面样式"""
        style = ttk.Style()
        style.configure("TFrame", background="#f0f0f0")
        style.configure("TLabel", background="#f0f0f0", font=("微软雅黑", 10))
        style.configure("TButton", font=("微软雅黑", 10))
        style.configure("TEntry", font=("微软雅黑", 10))
        style.configure("TCombobox", font=("微软雅黑", 10))
        
    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="家族数据生成器", 
                               font=("微软雅黑", 16, "bold"))
        title_label.pack(pady=(0, 20))
        
        # 配置框架
        config_frame = ttk.LabelFrame(main_frame, text="生成参数配置", padding="15")
        config_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 姓氏配置
        ttk.Label(config_frame, text="姓氏:").grid(row=0, column=0, sticky="w", pady=5)
        self.surname_var = tk.StringVar(value="韦")
        surname_entry = ttk.Entry(config_frame, textvariable=self.surname_var, width=15)
        surname_entry.grid(row=0, column=1, sticky="w", pady=5, padx=(10, 0))
        
        # 始祖名字配置
        ttk.Label(config_frame, text="始祖名字:").grid(row=1, column=0, sticky="w", pady=5)
        self.ancestor_name_var = tk.StringVar(value="方文")
        ancestor_entry = ttk.Entry(config_frame, textvariable=self.ancestor_name_var, width=15)
        ancestor_entry.grid(row=1, column=1, sticky="w", pady=5, padx=(10, 0))
        
        # 辈分字配置
        ttk.Label(config_frame, text="辈分字(用逗号分隔):").grid(row=2, column=0, sticky="w", pady=5)
        self.generation_chars_var = tk.StringVar(value="繁,荣,富,强,国,泰,民,安")
        generation_entry = ttk.Entry(config_frame, textvariable=self.generation_chars_var, width=30)
        generation_entry.grid(row=2, column=1, sticky="w", pady=5, padx=(10, 0))
        
        # 生成代数配置
        ttk.Label(config_frame, text="生成代数:").grid(row=3, column=0, sticky="w", pady=5)
        self.generations_var = tk.IntVar(value=8)
        generations_spinbox = ttk.Spinbox(config_frame, from_=2, to=20, 
                                         textvariable=self.generations_var, width=10)
        generations_spinbox.grid(row=3, column=1, sticky="w", pady=5, padx=(10, 0))
        
        # 起始年份配置
        ttk.Label(config_frame, text="起始年份:").grid(row=4, column=0, sticky="w", pady=5)
        self.start_year_var = tk.IntVar(value=1500)
        year_spinbox = ttk.Spinbox(config_frame, from_=1000, to=2000, 
                                  textvariable=self.start_year_var, width=10)
        year_spinbox.grid(row=4, column=1, sticky="w", pady=5, padx=(10, 0))
        
        # 数据库文件名配置
        ttk.Label(config_frame, text="数据库文件名:").grid(row=5, column=0, sticky="w", pady=5)
        file_frame = ttk.Frame(config_frame)
        file_frame.grid(row=5, column=1, sticky="w", pady=5, padx=(10, 0))
        
        self.filename_var = tk.StringVar(value="family_data.db")
        filename_entry = ttk.Entry(file_frame, textvariable=self.filename_var, width=20)
        filename_entry.pack(side=tk.LEFT)
        
        browse_btn = ttk.Button(file_frame, text="浏览", command=self.browse_file, width=8)
        browse_btn.pack(side=tk.LEFT, padx=(5, 0))
        
        # 才俊概率配置
        ttk.Label(config_frame, text="才俊概率(%):").grid(row=6, column=0, sticky="w", pady=5)
        self.talented_prob_var = tk.IntVar(value=10)
        talented_spinbox = ttk.Spinbox(config_frame, from_=0, to=100, 
                                      textvariable=self.talented_prob_var, width=10)
        talented_spinbox.grid(row=6, column=1, sticky="w", pady=5, padx=(10, 0))
        
        # 肖像图片配置
        ttk.Label(config_frame, text="使用肖像图片:").grid(row=7, column=0, sticky="w", pady=5)
        self.use_portraits_var = tk.BooleanVar(value=True)
        portraits_check = ttk.Checkbutton(config_frame, variable=self.use_portraits_var)
        portraits_check.grid(row=7, column=1, sticky="w", pady=5, padx=(10, 0))
        
        # 村落（居住地）配置
        ttk.Label(config_frame, text="村落（居住地）:").grid(row=8, column=0, sticky="w", pady=5)
        self.location_var = tk.StringVar(value="广西壮族自治区南宁市")
        location_entry = ttk.Entry(config_frame, textvariable=self.location_var, width=30)
        location_entry.grid(row=8, column=1, sticky="w", pady=5, padx=(10, 0))
        
        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=20)
        
        # 生成按钮
        generate_btn = ttk.Button(button_frame, text="生成家族数据", 
                                 command=self.generate_family_data, width=15)
        generate_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # 重置按钮
        reset_btn = ttk.Button(button_frame, text="重置参数", 
                              command=self.reset_parameters, width=10)
        reset_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # 退出按钮
        exit_btn = ttk.Button(button_frame, text="退出", 
                             command=self.root.quit, width=10)
        exit_btn.pack(side=tk.LEFT)
        
        # 状态标签
        self.status_var = tk.StringVar(value="准备生成家族数据...")
        status_label = ttk.Label(main_frame, textvariable=self.status_var, 
                                foreground="blue", font=("微软雅黑", 9))
        status_label.pack(pady=(10, 0))
        
    def browse_file(self):
        """浏览选择数据库文件"""
        filename = filedialog.asksaveasfilename(
            title="选择数据库文件",
            defaultextension=".db",
            filetypes=[("SQLite数据库文件", "*.db"), ("所有文件", "*.*")]
        )
        if filename:
            self.filename_var.set(filename)
    
    def reset_parameters(self):
        """重置参数为默认值"""
        self.surname_var.set("韦")
        self.ancestor_name_var.set("方文")
        self.generation_chars_var.set("繁,荣,富,强,国,泰,民,安")
        self.generations_var.set(8)
        self.start_year_var.set(1500)
        self.filename_var.set("family_data.db")
        self.talented_prob_var.set(10)
        self.use_portraits_var.set(True)
        self.location_var.set("广西壮族自治区南宁市")
        self.status_var.set("参数已重置为默认值")
    
    def validate_parameters(self):
        """验证输入参数"""
        try:
            # 验证姓氏
            surname = self.surname_var.get().strip()
            if not surname:
                messagebox.showerror("错误", "姓氏不能为空")
                return False
            
            # 验证始祖名字
            ancestor_name = self.ancestor_name_var.get().strip()
            if not ancestor_name:
                messagebox.showerror("错误", "始祖名字不能为空")
                return False
            
            # 验证辈分字
            generation_chars = self.generation_chars_var.get().strip()
            if not generation_chars:
                messagebox.showerror("错误", "辈分字不能为空")
                return False
            
            generation_list = [char.strip() for char in generation_chars.split(",")]
            if len(generation_list) < 2:
                messagebox.showerror("错误", "至少需要2个辈分字")
                return False
            
            # 验证生成代数
            generations = self.generations_var.get()
            if generations < 2 or generations > 20:
                messagebox.showerror("错误", "生成代数必须在2-20之间")
                return False
            
            # 验证起始年份
            start_year = self.start_year_var.get()
            if start_year < 1000 or start_year > 2000:
                messagebox.showerror("错误", "起始年份必须在1000-2000之间")
                return False
            
            # 验证数据库文件名
            filename = self.filename_var.get().strip()
            if not filename:
                messagebox.showerror("错误", "数据库文件名不能为空")
                return False
            
            return True
            
        except ValueError as e:
            messagebox.showerror("错误", f"参数格式错误: {str(e)}")
            return False
        except Exception as e:
            messagebox.showerror("错误", f"参数验证失败: {str(e)}")
            return False
    
    def generate_family_data(self):
        """生成家族数据"""
        if not self.validate_parameters():
            return
        
        try:
            self.status_var.set("正在生成家族数据...")
            self.root.update()
            
            # 获取参数
            surname = self.surname_var.get().strip()
            ancestor_name = self.ancestor_name_var.get().strip()
            generation_chars = [char.strip() for char in self.generation_chars_var.get().split(",")]
            generations = self.generations_var.get()
            start_year = self.start_year_var.get()
            filename = self.filename_var.get().strip()
            
            # 获取才俊概率、肖像图片和村落配置
            talented_prob = self.talented_prob_var.get()
            use_portraits = self.use_portraits_var.get()
            location = self.location_var.get().strip()
            
            # 创建生成器实例
            generator = FlexibleFamilyGenerator(
                surname=surname,
                ancestor_name=ancestor_name,
                generation_chars=generation_chars,
                generations=generations,
                start_year=start_year,
                db_path=filename,
                talented_prob=talented_prob,
                use_portraits=use_portraits,
                location=location
            )
            
            # 生成数据
            total_persons, actual_sizes, talented_count = generator.generate_family_tree()
            
            # 显示结果
            result_message = f"家族数据生成完成！\n\n"
            result_message += f"姓氏: {surname}\n"
            result_message += f"始祖: {ancestor_name}\n"
            result_message += f"辈分字: {', '.join(generation_chars)}\n"
            result_message += f"计划繁衍代数: {generations}\n"
            result_message += f"起始年份: {start_year}\n"
            result_message += f"村落: {location if location else '广西壮族自治区南宁市'}\n"
            result_message += f"数据库文件: {filename}\n\n"
            result_message += f"总共生成 {total_persons} 个家族成员\n"
            
            # 计算才俊占比
            talented_percentage = (talented_count / total_persons * 100) if total_persons > 0 else 0
            result_message += f"其中才俊 {talented_count} 人，占比 {talented_percentage:.1f}% (预期: {talented_prob}%)\n\n"
            
            result_message += "各代人数统计:\n"
            for i, actual in enumerate(actual_sizes):
                result_message += f"第{i+1}代: {actual}人\n"
            
            messagebox.showinfo("生成完成", result_message)
            self.status_var.set("家族数据生成完成！")
            
        except Exception as e:
            messagebox.showerror("错误", f"生成家族数据时出错: {str(e)}")
            self.status_var.set("生成失败")


class FlexibleFamilyGenerator:
    """灵活的家族数据生成器"""
    
    def __init__(self, surname, ancestor_name, generation_chars, generations, 
                 start_year, db_path, talented_prob=10, use_portraits=True, location=None):
        self.surname = surname
        self.ancestor_name = ancestor_name
        self.generation_chars = generation_chars
        self.generations = generations + 1  # 包括始祖代
        self.start_year = start_year
        self.db_path = db_path
        self.talented_prob = talented_prob / 100.0  # 转换为概率值
        self.use_portraits = use_portraits
        
        # 获取图片文件列表
        self.image_files = self.get_image_files()
        
        # 设置始祖居住地（可以由用户指定，否则使用默认值）
        self.ancestor_location = location if location else "广西壮族自治区南宁市"
        
        # 从文件中加载中华字经和百家姓
        self.chinese_chars = self.load_chinese_chars()
        self.family_names = self.load_family_names()
        
        # 初始化数据库
        self.init_database()
    
    def load_chinese_chars(self):
        """从中华字经.txt加载汉字"""
        file_path = "images/中华字经.txt"
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            # 提取所有汉字（去除数字、标点符号等）
            chars = []
            for char in content:
                if '\u4e00' <= char <= '\u9fff':  # 判断是否为汉字
                    chars.append(char)
            # 去重并保持顺序
            unique_chars = []
            seen = set()
            for char in chars:
                if char not in seen:
                    seen.add(char)
                    unique_chars.append(char)
            print(f"从中华字经加载了 {len(unique_chars)} 个不重复的汉字")
            return ''.join(unique_chars)
        except Exception as e:
            print(f"警告：无法加载中华字经.txt: {e}")
            # 使用默认字库
            return "德仁义礼智信忠孝勇刚毅文武明亮昌盛荣华贵福寿康安和平顺达兴隆宝玉金银山海天地日月星辰云雨风雷电霜雪露晶光辉耀灿烁焕彩虹霓"
    
    def load_family_names(self):
        """从百家姓.txt加载姓氏"""
        file_path = "images/百家姓.txt"
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            # 提取所有汉字作为姓氏
            surnames = []
            for char in content:
                if '\u4e00' <= char <= '\u9fff':  # 判断是否为汉字
                    surnames.append(char)
            print(f"从百家姓加载了 {len(surnames)} 个姓氏")
            return surnames
        except Exception as e:
            print(f"警告：无法加载百家姓.txt: {e}")
            # 使用默认姓氏
            return list("赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨朱秦尤许何吕施张孔曹严华金魏陶姜戚谢邹喻柏水窦章云苏潘葛奚范彭郎鲁韦昌马苗凤花方俞任袁柳")
    
    def get_image_files(self):
        """获取images目录中的图片文件列表"""
        images_dir = "images"
        if not os.path.exists(images_dir):
            return []
        
        image_extensions = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif'}
        image_files = []
        
        for filename in os.listdir(images_dir):
            if any(filename.lower().endswith(ext) for ext in image_extensions):
                image_files.append(os.path.join(images_dir, filename))
        
        return image_files
    
    def get_random_portrait(self):
        """随机获取一个肖像图片路径"""
        if not self.image_files or not self.use_portraits:
            return None
        # 返回相对路径，确保在images目录下
        portrait_path = random.choice(self.image_files)
        # 确保返回相对路径
        if os.path.isabs(portrait_path):
            return os.path.relpath(portrait_path)
        return portrait_path
    
    def is_talented(self):
        """判断是否为才俊（根据概率）"""
        return random.random() < self.talented_prob
    
    def init_database(self):
        """初始化数据库表结构"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 清空现有表
        cursor.execute('DROP TABLE IF EXISTS relationships')
        cursor.execute('DROP TABLE IF EXISTS persons')
        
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
                biography TEXT,
                portrait_url TEXT,
                tree_level INTEGER DEFAULT 0,
                tree_order INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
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
        
        conn.commit()
        conn.close()
    
    def add_person(self, name, gender, birth_year, death_year=None, 
                   location=None, biography=None, tree_level=0, tree_order=0,
                   talented=None, portrait_url=None):
        """添加人物"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 如果未指定才俊状态，根据概率随机决定
        if talented is None:
            talented = 1 if self.is_talented() else 0
        
        # 只有才俊才设置肖像图片和生平介绍
        if talented == 1:
            # 如果未指定肖像图片，随机获取一个
            if portrait_url is None and self.use_portraits:
                portrait_url = self.get_random_portrait()
            # 保留传入的biography
        else:
            # 非才俊不设置肖像和生平
            portrait_url = None
            biography = None
        
        cursor.execute('''
            INSERT INTO persons (name, gender, birth_year, death_year, 
                               location, biography, tree_level, tree_order,
                               talented, portrait_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (name, gender, birth_year, death_year, location, biography, 
              tree_level, tree_order, talented, portrait_url))
        
        person_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return person_id, talented  # 返回ID和才俊状态
    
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
    
    def generate_chinese_name(self, generation_index, person_index):
        """生成中文姓名（两个字，不含姓氏），最后一个字从中华字经随机获取"""
        if generation_index == 0:
            # 第一代始祖
            return self.ancestor_name
        else:
            # 后续世代使用辈分字
            generation_char = self.generation_chars[generation_index - 1]
            
            # 从中华字经随机选取第二个字
            name_char = random.choice(self.chinese_chars)
            
            return f"{generation_char}{name_char}"
    
    def generate_spouse_name(self):
        """生成配偶姓名，姓从百家姓随机获取，名从中华字经随机获取"""
        # 从百家姓随机选一个姓
        surname = random.choice(self.family_names)
        
        # 从中华字经随机选一个字作为名
        given_name = random.choice(self.chinese_chars)
        
        return f"{surname}{given_name}"
    
    def calculate_lifespan(self, birth_year):
        """计算寿命"""
        # 平均寿命约50-80岁
        lifespan = random.randint(50, 80)
        death_year = birth_year + lifespan
        return death_year
    
    def generate_location(self, generation_index):
        """生成居住地（跟随始祖，固定不变）"""
        # 所有人都使用始祖的居住地
        return self.ancestor_location
    
    def generate_biography(self, name, generation_index, birth_year):
        """生成生平介绍"""
        if generation_index == 0:
            return f"{self.surname}氏家族始祖{name}，生于{self.start_year}年，开创{self.surname}氏家族基业。"
        else:
            occupations = ["务农", "经商", "读书", "教书", "行医", "为官", "从军"]
            occupation = random.choice(occupations)
            return f"{self.surname}氏家族第{generation_index+1}代{name}，生于{birth_year}年，一生{occupation}，为家族发展做出贡献。"
    
    def generate_family_tree(self):
        """生成完整的家族树（自然繁衍模式）"""
        print(f"开始生成{self.surname}氏家族繁衍数据...")
        print(f"计划繁衍代数: {self.generations}")
        print(f"才俊概率: {self.talented_prob * 100:.1f}%")
        
        # 存储每代人物信息
        generations = [[] for _ in range(self.generations)]
        total_persons = 0
        talented_count = 0  # 统计才俊数量
        
        # 第一代：始祖（始祖永远是才俊）
        birth_year = self.start_year
        death_year = self.calculate_lifespan(birth_year)
        location = self.generate_location(0)
        full_name = self.ancestor_name
        biography = self.generate_biography(full_name, 0, birth_year)
        
        first_gen_id, _ = self.add_person(
            name=full_name,
            gender="男",
            birth_year=birth_year,
            death_year=death_year,
            location=location,
            biography=biography,
            tree_level=0,
            tree_order=0,
            talented=1  # 始祖永远是才俊
        )
        talented_count += 1
        
        # 为第一代添加配偶（始祖配偶也是才俊）
        spouse_name = self.generate_spouse_name()
        spouse_birth_year = birth_year + random.randint(-5, 5)  # 配偶年龄相差不大
        spouse_death_year = self.calculate_lifespan(spouse_birth_year)
        spouse_location = self.generate_location(0)
        spouse_biography = f"{self.surname}氏家族始祖{full_name}之妻{spouse_name}，生于{spouse_birth_year}年，相夫教子，贤良淑德。"
        
        spouse_id, _ = self.add_person(
            name=spouse_name,
            gender="女",
            birth_year=spouse_birth_year,
            death_year=spouse_death_year,
            location=spouse_location,
            biography=spouse_biography,
            tree_level=0,
            tree_order=1,
            talented=1  # 始祖配偶也是才俊
        )
        talented_count += 1
        
        # 添加配偶关系
        self.add_relationship(first_gen_id, spouse_id, '配偶')
        self.add_relationship(spouse_id, first_gen_id, '配偶')
        
        generations[0].append({
            'id': first_gen_id,
            'name': full_name,
            'birth_year': birth_year,
            'death_year': death_year,
            'spouse_id': spouse_id
        })
        total_persons += 2
        print(f"第一代：{full_name} (ID: {first_gen_id}) [才俊] - 配偶: {spouse_name} (ID: {spouse_id}) [才俊]")
        
        # 生成后续世代
        for gen in range(1, self.generations):
            print(f"\n生成第{gen+1}代...")
            parent_gen = generations[gen-1]
            current_gen_people = []
            person_order = 0
            
            parent_count = len(parent_gen)
            
            if parent_count == 0:
                print(f"提示：第{gen}代没有父母（家族断代），繁衍结束")
                break
            
            print(f"父母数量: {parent_count}")
            
            for parent_index, parent in enumerate(parent_gen):
                # 每个家庭随机生成0-4个子女
                children_count = random.randint(0, 6)
                
                # 计算第一个孩子的出生年份（父亲25岁之前）
                parent_birth_year = parent['birth_year']
                first_child_birth_year = parent_birth_year + random.randint(18, 25)
                
                for child_index in range(children_count):
                    # 计算当前孩子的出生年份
                    if child_index == 0:
                        child_birth_year = first_child_birth_year
                    else:
                        # 后续孩子与上一个孩子相隔2-3年
                        child_birth_year = first_child_birth_year + child_index * random.randint(2, 3)
                    
                    # 随机决定性别（50%概率）
                    is_male = random.random() < 0.5
                    gender = "男" if is_male else "女"
                    
                    death_year = self.calculate_lifespan(child_birth_year)
                    location = self.generate_location(gen)
                    name = self.generate_chinese_name(gen, person_order)
                    biography = self.generate_biography(name, gen, child_birth_year)
                    
                    # 添加子女
                    child_id, child_talented = self.add_person(
                        name=name,
                        gender=gender,
                        birth_year=child_birth_year,
                        death_year=death_year,
                        location=location,
                        biography=biography,
                        tree_level=gen,
                        tree_order=person_order
                    )
                    if child_talented:
                        talented_count += 1
                    
                    # 添加父子/父女关系
                    relationship_type = '儿子' if is_male else '女儿'
                    self.add_relationship(child_id, parent['id'], '父亲')
                    self.add_relationship(parent['id'], child_id, relationship_type)
                    
                    # 为子女随机添加配偶（80%的概率）
                    if random.random() < 0.8:
                        if is_male:
                            # 儿子的妻子
                            spouse_name = self.generate_spouse_name()
                            spouse_gender = "女"
                            spouse_biography = f"{self.surname}氏家族第{gen+1}代{name}之妻{spouse_name}，生于{child_birth_year + random.randint(-5, 5)}年，相夫教子，贤良淑德。"
                        else:
                            # 女儿的丈夫（从百家姓取姓，冠夫姓）
                            husband_surname = random.choice(self.family_names)
                            husband_name_char = random.choice(self.chinese_chars)
                            spouse_name = f"{husband_surname}{husband_name_char}"
                            spouse_gender = "男"
                            spouse_biography = f"{spouse_name}为{self.surname}氏家族第{gen+1}代{name}之夫，生于{child_birth_year + random.randint(-5, 5)}年。"
                        
                        spouse_birth_year = child_birth_year + random.randint(-5, 5)
                        spouse_death_year = self.calculate_lifespan(spouse_birth_year)
                        spouse_location = self.generate_location(gen)
                        
                        spouse_id, spouse_talented = self.add_person(
                            name=spouse_name,
                            gender=spouse_gender,
                            birth_year=spouse_birth_year,
                            death_year=spouse_death_year,
                            location=spouse_location,
                            biography=spouse_biography,
                            tree_level=gen,
                            tree_order=person_order + 1000  # 配偶使用不同的排序
                        )
                        if spouse_talented:
                            talented_count += 1
                        
                        # 添加配偶关系
                        self.add_relationship(child_id, spouse_id, '配偶')
                        self.add_relationship(spouse_id, child_id, '配偶')
                        
                        # 只有儿子才能成为下一代的父母（女儿不生后代）
                        if is_male:
                            current_gen_people.append({
                                'id': child_id,
                                'name': name,
                                'birth_year': child_birth_year,
                                'death_year': death_year,
                                'spouse_id': spouse_id
                            })
                        
                        total_persons += 2
                        child_tag = "[才俊]" if child_talented else ""
                        spouse_tag = "[才俊]" if spouse_talented else ""
                        spouse_desc = "妻" if is_male else "夫"
                        print(f"  {name} ({gender}) (ID: {child_id}) {child_tag} - 父亲: {parent['name']} - {spouse_desc}: {spouse_name} (ID: {spouse_id}) {spouse_tag}")
                    else:
                        # 只有儿子才能成为下一代的父母（女儿不生后代）
                        if is_male:
                            current_gen_people.append({
                                'id': child_id,
                                'name': name,
                                'birth_year': child_birth_year,
                                'death_year': death_year
                            })
                        
                        total_persons += 1
                        child_tag = "[才俊]" if child_talented else ""
                        print(f"  {name} ({gender}) (ID: {child_id}) {child_tag} - 父亲: {parent['name']} (未婚)")
                    
                    person_order += 1
                    
            generations[gen] = current_gen_people
        
        # 统计各代人数
        print("\n各代人数统计:")
        actual_sizes = []
        for i, gen in enumerate(generations):
            actual_size = len(gen)
            actual_sizes.append(actual_size)
            print(f"第{i+1}代: {actual_size}人")
        
        talented_percentage = (talented_count / total_persons * 100) if total_persons > 0 else 0
        print(f"\n总共生成 {total_persons} 个人物")
        print(f"其中才俊 {talented_count} 人，占比 {talented_percentage:.1f}% (预期: {self.talented_prob * 100:.1f}%)")
        return total_persons, actual_sizes, talented_count


def main():
    """主函数"""
    root = tk.Tk()
    app = FamilyGeneratorGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
