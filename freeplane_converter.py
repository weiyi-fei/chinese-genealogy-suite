#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Freeplane思维导图转换器
将Freeplane的.mm文件转换为族谱系统的数据库文件
"""

import xml.etree.ElementTree as ET
import re
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
import html
from database import FamilyTreeDB


class FreeplaneNode:
    """Freeplane节点数据类"""
    
    def __init__(self, node_id, text, level=0, parent=None):
        self.id = node_id
        self.text = text
        self.level = level
        self.parent = parent
        self.children = []
        
        # 解析后的数据
        self.name = ""
        self.spouses = []  # 配偶列表
        self.gender = None
        self.birth_info = ""
        self.death_info = ""
        self.location = ""
        self.biography = ""
        
        # 解析节点文本
        self.parse_node_text()
    
    def add_child(self, child):
        """添加子节点"""
        child.parent = self
        child.level = self.level + 1
        self.children.append(child)
    
    def parse_node_text(self):
        """解析节点文本，提取姓名和配偶信息"""
        if not self.text:
            return
        
        # 处理HTML格式的富文本
        if self.text.startswith('<html>') or '<html>' in self.text:
            self.parse_html_text()
        else:
            # 处理纯文本
            self.parse_plain_text()
    
    def parse_html_text(self):
        """解析HTML格式的文本"""
        try:
            # 清理HTML，提取纯文本
            # 移除HTML标签但保留换行结构
            text_lines = []
            
            # 使用正则表达式提取<p>标签内的内容
            p_pattern = r'<p[^>]*>(.*?)</p>'
            p_matches = re.findall(p_pattern, self.text, re.DOTALL | re.IGNORECASE)
            
            for p_content in p_matches:
                # 移除span标签但保留内容
                clean_content = re.sub(r'<span[^>]*>(.*?)</span>', r'\1', p_content, flags=re.DOTALL)
                # 移除其他HTML标签
                clean_content = re.sub(r'<[^>]+>', '', clean_content)
                # 解码HTML实体
                clean_content = html.unescape(clean_content.strip())
                
                if clean_content:
                    text_lines.append(clean_content)
            
            if text_lines:
                self.extract_person_info(text_lines)
        
        except Exception as e:
            print(f"解析HTML文本失败: {e}")
            # 回退到简单文本解析
            self.name = re.sub(r'<[^>]+>', '', self.text).strip()
    
    def parse_plain_text(self):
        """解析纯文本"""
        lines = [line.strip() for line in self.text.split('\n') if line.strip()]
        self.extract_person_info(lines)
    
    def extract_person_info(self, lines):
        """从文本行中提取人物信息"""
        if not lines:
            return
        
        # 第一行通常是姓名，检查性别标注
        raw_name = lines[0].strip()
        
        # 检查名字后是否有（女）标注
        if raw_name.endswith('（女）') or raw_name.endswith('(女)'):
            # 移除性别标注，设置性别为女
            self.name = raw_name.replace('（女）', '').replace('(女)', '').strip()
            self.gender = '女'
        else:
            # 默认性别为男
            self.name = raw_name
            self.gender = '男'
        
        # 处理其他行（配偶、生卒年等信息）
        for line in lines[1:]:
            line = line.strip()
            if not line:
                continue
            
            # 检查是否是配偶信息（通常以"氏"结尾）
            if line.endswith('氏') or '配偶' in line or '妻' in line:
                # 可能是多个配偶，用空格或标点分隔
                spouses = re.split(r'[，,\s]+', line)
                for spouse in spouses:
                    spouse = spouse.strip()
                    if spouse and spouse not in self.spouses:
                        self.spouses.append(spouse)
            
            # 检查生卒年信息
            elif any(keyword in line for keyword in ['生于', '卒于', '年', '月', '日']):
                if '生于' in line or '出生' in line:
                    self.birth_info = line
                elif '卒于' in line or '去世' in line or '逝世' in line:
                    self.death_info = line
                else:
                    # 其他年份信息
                    if not self.birth_info:
                        self.birth_info = line
            
            # 检查地点信息
            elif any(keyword in line for keyword in ['县', '市', '省', '村', '镇', '乡']):
                self.location = line
            
            # 其他信息作为传记
            else:
                if self.biography:
                    self.biography += "\n" + line
                else:
                    self.biography = line
    
    def to_dict(self):
        """转换为字典格式，便于数据库存储"""
        return {
            'name': self.name,
            'gender': self.gender,
            'spouses': self.spouses,
            'birth_info': self.birth_info,
            'death_info': self.death_info,
            'location': self.location,
            'biography': self.biography,
            'level': self.level
        }


class FreeplaneConverter:
    """Freeplane转换器主类"""
    
    def __init__(self):
        self.root_node = None
        self.all_nodes = []
        self.node_map = {}  # ID到节点的映射
    
    def load_mm_file(self, file_path):
        """加载.mm文件"""
        try:
            tree = ET.parse(file_path)
            root = tree.getroot()
            
            # 查找根节点
            map_node = root.find('node')
            if map_node is None:
                raise ValueError("未找到根节点")
            
            # 解析节点树
            self.root_node = self.parse_xml_node(map_node, level=0)
            self.build_node_map(self.root_node)
            
            print(f"成功加载 {len(self.all_nodes)} 个节点")
            return True
            
        except Exception as e:
            print(f"加载.mm文件失败: {e}")
            return False
    
    def parse_xml_node(self, xml_node, level=0, parent=None):
        """递归解析XML节点"""
        # 获取节点文本
        node_text = xml_node.get('TEXT', '')
        
        # 处理富文本内容
        richcontent = xml_node.find('richcontent[@TYPE="NODE"]')
        if richcontent is not None:
            # 获取富文本HTML内容
            html_content = ET.tostring(richcontent, encoding='unicode', method='xml')
            node_text = html_content
        
        # 创建节点
        node_id = xml_node.get('ID', f'node_{len(self.all_nodes)}')
        node = FreeplaneNode(node_id, node_text, level, parent)
        
        self.all_nodes.append(node)
        
        # 递归处理子节点
        for child_xml in xml_node.findall('node'):
            child_node = self.parse_xml_node(child_xml, level + 1, node)
            node.add_child(child_node)
        
        return node
    
    def build_node_map(self, node):
        """构建节点ID映射"""
        self.node_map[node.id] = node
        for child in node.children:
            self.build_node_map(child)
    
    def convert_to_database(self, db_path):
        """转换为数据库文件"""
        if not self.root_node:
            raise ValueError("没有加载的数据")
        
        # 创建数据库
        db = FamilyTreeDB(db_path)
        
        # 递归插入节点数据
        person_id_map = {}  # 节点到person_id的映射
        self.insert_node_to_db(self.root_node, db, person_id_map)
        
        # 建立家族关系
        self.create_family_relationships(self.root_node, db, person_id_map)
        
        # 建立配偶关系
        self.create_spouse_relationships(self.root_node, db, person_id_map)
        
        print(f"成功转换 {len(person_id_map)} 个人物记录到数据库")
        return db
    
    def insert_node_to_db(self, node, db, person_id_map):
        """递归插入节点到数据库"""
        if not node.name:
            # 跳过没有姓名的节点
            for child in node.children:
                self.insert_node_to_db(child, db, person_id_map)
            return
        
        # 解析生卒年信息
        birth_date = self.parse_date_info(node.birth_info)
        death_date = self.parse_date_info(node.death_info)
        
        # 插入人物记录
        try:
            person_id = db.add_person(
                name=node.name,
                gender=node.gender,
                birth_date=birth_date,
                death_date=death_date,
                location=node.location,
                biography=node.biography,
                tree_level=node.level
            )
            
            person_id_map[node] = person_id
            print(f"插入人物: {node.name} (第{node.level}代)")
            
        except Exception as e:
            print(f"插入人物失败 {node.name}: {e}")
        
        # 递归处理子节点
        for child in node.children:
            self.insert_node_to_db(child, db, person_id_map)
    
    def create_family_relationships(self, node, db, person_id_map):
        """创建家族关系（父子关系）"""
        if node not in person_id_map:
            for child in node.children:
                self.create_family_relationships(child, db, person_id_map)
            return
        
        parent_id = person_id_map[node]
        
        for child in node.children:
            if child in person_id_map:
                child_id = person_id_map[child]
                
                try:
                    # 添加父子关系
                    # 根据父亲性别确定父子/父女关系
                    parent_gender = node.gender if hasattr(node, 'gender') and node.gender else '男'
                    child_gender = child.gender if hasattr(child, 'gender') and child.gender else '男'
                    
                    # 子女指向父母的关系
                    if parent_gender == '男':
                        db.add_relationship(child_id, parent_id, '父亲')
                    else:
                        db.add_relationship(child_id, parent_id, '母亲')
                    
                    # 父母指向子女的关系
                    if child_gender == '男':
                        db.add_relationship(parent_id, child_id, '儿子')
                    else:
                        db.add_relationship(parent_id, child_id, '女儿')
                    
                except Exception as e:
                    print(f"创建父子关系失败 {node.name}->{child.name}: {e}")
            
            # 递归处理
            self.create_family_relationships(child, db, person_id_map)
    
    def create_spouse_relationships(self, node, db, person_id_map):
        """创建配偶关系"""
        if node not in person_id_map or not node.spouses:
            for child in node.children:
                self.create_spouse_relationships(child, db, person_id_map)
            return
        
        person_id = person_id_map[node]
        
        for spouse_name in node.spouses:
            try:
                # 为配偶创建记录
                spouse_id = db.add_person(
                    name=spouse_name,
                    gender='女' if spouse_name.endswith('氏') else None,
                    tree_level=node.level  # 配偶同级
                )
                
                # 添加配偶关系
                db.add_relationship(person_id, spouse_id, '配偶')
                db.add_relationship(spouse_id, person_id, '配偶')
                
                print(f"创建配偶关系: {node.name} - {spouse_name}")
                
            except Exception as e:
                print(f"创建配偶关系失败 {node.name}-{spouse_name}: {e}")
        
        # 递归处理子节点
        for child in node.children:
            self.create_spouse_relationships(child, db, person_id_map)
    
    def parse_date_info(self, date_str):
        """解析日期信息"""
        if not date_str:
            return None
        
        # 尝试提取年月日
        year_match = re.search(r'(\d{4})', date_str)
        month_match = re.search(r'(\d{1,2})月', date_str)
        day_match = re.search(r'(\d{1,2})日', date_str)
        
        year = int(year_match.group(1)) if year_match else None
        month = int(month_match.group(1)) if month_match else None
        day = int(day_match.group(1)) if day_match else None
        
        if year:
            return (year, month, day)
        
        return None
    
    def print_tree_structure(self, node=None, indent=0):
        """打印树形结构（用于调试）"""
        if node is None:
            node = self.root_node
        
        if not node:
            return
        
        print("  " * indent + f"{node.name}")
        if node.spouses:
            print("  " * indent + f"  配偶: {', '.join(node.spouses)}")
        
        for child in node.children:
            self.print_tree_structure(child, indent + 1)


class FreeplaneConverterGUI:
    """Freeplane转换器图形界面"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Freeplane思维导图转换器")
        self.root.geometry("600x500")
        
        self.converter = FreeplaneConverter()
        self.create_widgets()
    
    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="Freeplane思维导图转换器", 
                               font=("Microsoft YaHei", 16, "bold"))
        title_label.pack(pady=(0, 20))
        
        # 说明文本
        desc_text = """
此工具可以将Freeplane的.mm思维导图文件转换为族谱系统的数据库文件。

支持的功能：
• 自动解析节点层级关系
• 提取人物姓名和配偶信息
• 识别生卒年、地点等信息
• 建立完整的家族关系网络

使用方法：
1. 选择要转换的.mm文件
2. 选择输出数据库文件位置
3. 点击开始转换
        """
        
        desc_label = ttk.Label(main_frame, text=desc_text.strip(), 
                              justify=tk.LEFT, font=("Microsoft YaHei", 9))
        desc_label.pack(pady=(0, 20), anchor="w")
        
        # 文件选择框架
        file_frame = ttk.LabelFrame(main_frame, text="文件选择", padding="10")
        file_frame.pack(fill=tk.X, pady=(0, 20))
        
        # 输入文件选择
        ttk.Label(file_frame, text="Freeplane文件 (.mm):").pack(anchor="w")
        input_frame = ttk.Frame(file_frame)
        input_frame.pack(fill=tk.X, pady=(5, 10))
        
        self.input_file_var = tk.StringVar()
        self.input_entry = ttk.Entry(input_frame, textvariable=self.input_file_var, width=50)
        self.input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        ttk.Button(input_frame, text="浏览...", 
                  command=self.select_input_file).pack(side=tk.RIGHT)
        
        # 输出文件选择
        ttk.Label(file_frame, text="输出数据库文件 (.db):").pack(anchor="w")
        output_frame = ttk.Frame(file_frame)
        output_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.output_file_var = tk.StringVar()
        self.output_entry = ttk.Entry(output_frame, textvariable=self.output_file_var, width=50)
        self.output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        ttk.Button(output_frame, text="浏览...", 
                  command=self.select_output_file).pack(side=tk.RIGHT)
        
        # 转换按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(0, 20))
        
        self.convert_btn = ttk.Button(button_frame, text="开始转换", 
                                     command=self.start_conversion)
        self.convert_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="预览结构", 
                  command=self.preview_structure).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="退出", 
                  command=self.root.quit).pack(side=tk.RIGHT)
        
        # 日志显示区域
        log_frame = ttk.LabelFrame(main_frame, text="转换日志", padding="5")
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建文本框和滚动条
        log_text_frame = ttk.Frame(log_frame)
        log_text_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = tk.Text(log_text_frame, wrap=tk.WORD, font=("Consolas", 9))
        log_scrollbar = ttk.Scrollbar(log_text_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        
        self.log_text.configure(yscrollcommand=log_scrollbar.set)
        
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 初始化日志
        self.log("Freeplane转换器已启动")
    
    def select_input_file(self):
        """选择输入文件"""
        file_path = filedialog.askopenfilename(
            title="选择Freeplane文件",
            filetypes=[("Freeplane文件", "*.mm"), ("所有文件", "*.*")]
        )
        
        if file_path:
            self.input_file_var.set(file_path)
            # 自动设置输出文件名
            base_name = os.path.splitext(os.path.basename(file_path))[0]
            output_path = os.path.join(os.path.dirname(file_path), f"{base_name}_converted.db")
            self.output_file_var.set(output_path)
    
    def select_output_file(self):
        """选择输出文件"""
        file_path = filedialog.asksaveasfilename(
            title="选择输出数据库文件",
            defaultextension=".db",
            filetypes=[("数据库文件", "*.db"), ("所有文件", "*.*")]
        )
        
        if file_path:
            self.output_file_var.set(file_path)
    
    def log(self, message):
        """添加日志消息"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_message = f"[{timestamp}] {message}\n"
        
        self.log_text.insert(tk.END, log_message)
        self.log_text.see(tk.END)
        self.root.update()
    
    def preview_structure(self):
        """预览文件结构"""
        input_file = self.input_file_var.get()
        if not input_file:
            messagebox.showwarning("警告", "请先选择输入文件")
            return
        
        if not os.path.exists(input_file):
            messagebox.showerror("错误", "输入文件不存在")
            return
        
        self.log("正在加载文件...")
        
        try:
            success = self.converter.load_mm_file(input_file)
            if success:
                self.log("文件加载成功，显示结构预览:")
                self.log("-" * 40)
                
                # 重定向print输出到日志
                import sys
                from io import StringIO
                
                old_stdout = sys.stdout
                sys.stdout = StringIO()
                
                self.converter.print_tree_structure()
                
                output = sys.stdout.getvalue()
                sys.stdout = old_stdout
                
                # 显示结构
                for line in output.split('\n'):
                    if line.strip():
                        self.log(line)
                
                self.log("-" * 40)
                self.log(f"预览完成，共 {len(self.converter.all_nodes)} 个节点")
            else:
                self.log("文件加载失败")
                
        except Exception as e:
            self.log(f"预览失败: {str(e)}")
            messagebox.showerror("错误", f"预览失败: {str(e)}")
    
    def start_conversion(self):
        """开始转换"""
        input_file = self.input_file_var.get()
        output_file = self.output_file_var.get()
        
        if not input_file or not output_file:
            messagebox.showwarning("警告", "请选择输入和输出文件")
            return
        
        if not os.path.exists(input_file):
            messagebox.showerror("错误", "输入文件不存在")
            return
        
        # 确认覆盖现有文件
        if os.path.exists(output_file):
            result = messagebox.askyesno("确认", f"输出文件已存在，是否覆盖？\n{output_file}")
            if not result:
                return
        
        self.log("开始转换...")
        self.convert_btn.config(state="disabled")
        
        try:
            # 加载文件
            self.log("正在加载Freeplane文件...")
            success = self.converter.load_mm_file(input_file)
            
            if not success:
                self.log("文件加载失败")
                return
            
            self.log(f"成功加载 {len(self.converter.all_nodes)} 个节点")
            
            # 转换到数据库
            self.log("正在转换到数据库...")
            
            # 重定向print输出到日志
            import sys
            from io import StringIO
            
            old_stdout = sys.stdout
            sys.stdout = StringIO()
            
            db = self.converter.convert_to_database(output_file)
            
            output = sys.stdout.getvalue()
            sys.stdout = old_stdout
            
            # 显示转换过程
            for line in output.split('\n'):
                if line.strip():
                    self.log(line)
            
            self.log("转换完成!")
            self.log(f"输出文件: {output_file}")
            
            messagebox.showinfo("成功", f"转换完成！\n\n输出文件: {output_file}")
            
        except Exception as e:
            self.log(f"转换失败: {str(e)}")
            messagebox.showerror("错误", f"转换失败: {str(e)}")
        
        finally:
            self.convert_btn.config(state="normal")
    
    def run(self):
        """运行GUI"""
        self.root.mainloop()


def main():
    """主函数"""
    print("Freeplane思维导图转换器")
    print("=" * 40)
    
    # 启动GUI
    app = FreeplaneConverterGUI()
    app.run()


if __name__ == "__main__":
    main()
