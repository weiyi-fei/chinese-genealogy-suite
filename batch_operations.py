#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量操作模块
提供批量编辑、批量导入导出等功能
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
import json
from datetime import datetime


class BatchEditDialog:
    """批量编辑对话框"""
    
    def __init__(self, parent, canvas):
        self.parent = parent
        self.canvas = canvas
        self.result = None
        
        # 创建对话框
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("批量操作")
        self.dialog.geometry("700x500")
        self.dialog.resizable(True, True)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # 居中显示
        self.center_window()
        
        # 创建界面
        self.create_widgets()
    
    def center_window(self):
        """窗口居中"""
        self.dialog.update_idletasks()
        x = (self.dialog.winfo_screenwidth() // 2) - (700 // 2)
        y = (self.dialog.winfo_screenheight() // 2) - (500 // 2)
        self.dialog.geometry(f"700x500+{x}+{y}")
    
    def create_widgets(self):
        """创建界面组件"""
        # 标题
        title_label = ttk.Label(self.dialog, text="批量操作工具", font=("Arial", 16, "bold"))
        title_label.pack(pady=10)
        
        # 创建笔记本控件（标签页）
        notebook = ttk.Notebook(self.dialog)
        notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # 批量重命名标签页
        self.create_rename_tab(notebook)
        
        # 批量设置标签页
        self.create_batch_set_tab(notebook)
        
        # 导入导出标签页
        self.create_import_export_tab(notebook)
        
        # 统计信息标签页
        self.create_statistics_tab(notebook)
        
        # 按钮框架
        button_frame = ttk.Frame(self.dialog)
        button_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Button(button_frame, text="关闭", command=self.close).pack(side=tk.RIGHT)
    
    def create_rename_tab(self, notebook):
        """创建批量重命名标签页"""
        rename_frame = ttk.Frame(notebook)
        notebook.add(rename_frame, text="批量重命名")
        
        # 说明
        ttk.Label(rename_frame, text="批量重命名节点", font=("Arial", 12, "bold")).pack(pady=10)
        ttk.Label(rename_frame, text="选择要重命名的节点范围和命名规则").pack(pady=(0, 20))
        
        # 范围选择
        range_frame = ttk.LabelFrame(rename_frame, text="选择范围", padding=10)
        range_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.rename_scope = tk.StringVar(value="all")
        ttk.Radiobutton(range_frame, text="所有节点", variable=self.rename_scope, value="all").pack(anchor=tk.W)
        ttk.Radiobutton(range_frame, text="当前节点及其子节点", variable=self.rename_scope, value="current_subtree").pack(anchor=tk.W)
        ttk.Radiobutton(range_frame, text="当前层级的所有节点", variable=self.rename_scope, value="current_level").pack(anchor=tk.W)
        
        # 命名规则
        rule_frame = ttk.LabelFrame(rename_frame, text="命名规则", padding=10)
        rule_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.rename_rule = tk.StringVar(value="generation")
        ttk.Radiobutton(rule_frame, text="按代数命名（第一代-1，第二代-1...）", variable=self.rename_rule, value="generation").pack(anchor=tk.W)
        ttk.Radiobutton(rule_frame, text="按顺序编号（节点1，节点2...）", variable=self.rename_rule, value="sequence").pack(anchor=tk.W)
        ttk.Radiobutton(rule_frame, text="自定义前缀", variable=self.rename_rule, value="custom").pack(anchor=tk.W)
        
        # 自定义前缀输入
        custom_frame = ttk.Frame(rule_frame)
        custom_frame.pack(fill=tk.X, pady=(5, 0))
        ttk.Label(custom_frame, text="自定义前缀:").pack(side=tk.LEFT)
        self.custom_prefix = tk.StringVar(value="成员")
        ttk.Entry(custom_frame, textvariable=self.custom_prefix, width=20).pack(side=tk.LEFT, padx=(10, 0))
        
        # 执行按钮
        ttk.Button(rename_frame, text="执行重命名", command=self.execute_rename).pack(pady=20)
    
    def create_batch_set_tab(self, notebook):
        """创建批量设置标签页"""
        batch_frame = ttk.Frame(notebook)
        notebook.add(batch_frame, text="批量设置")
        
        # 说明
        ttk.Label(batch_frame, text="批量设置节点属性", font=("Arial", 12, "bold")).pack(pady=10)
        
        # 设置选项
        set_frame = ttk.LabelFrame(batch_frame, text="批量设置选项", padding=10)
        set_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # 生活地批量设置
        location_frame = ttk.Frame(set_frame)
        location_frame.pack(fill=tk.X, pady=5)
        ttk.Label(location_frame, text="批量更新生活地:").pack(side=tk.LEFT)
        self.batch_location = tk.StringVar()
        ttk.Entry(location_frame, textvariable=self.batch_location, width=30).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Button(location_frame, text="应用", command=self.batch_set_location).pack(side=tk.LEFT, padx=(10, 0))
        
        # 添加说明文字
        location_help = ttk.Label(set_frame, 
            text="说明：先选择要更新的节点，然后输入新生活地。点击应用后选择更新到第几代子孙。", 
            font=("Arial", 9), foreground="gray")
        location_help.pack(pady=(5, 0))
        
        # 生平事迹批量添加
        bio_frame = ttk.Frame(set_frame)
        bio_frame.pack(fill=tk.X, pady=5)
        ttk.Label(bio_frame, text="批量添加描述:").pack(anchor=tk.W)
        self.batch_bio = tk.StringVar()
        ttk.Entry(bio_frame, textvariable=self.batch_bio, width=50).pack(fill=tk.X, pady=(5, 0))
        ttk.Button(bio_frame, text="添加到所有节点", command=self.batch_add_bio).pack(pady=(5, 0))
    
    def create_import_export_tab(self, notebook):
        """创建导入导出标签页"""
        io_frame = ttk.Frame(notebook)
        notebook.add(io_frame, text="导入导出")
        
        # 说明
        ttk.Label(io_frame, text="数据导入导出", font=("Arial", 12, "bold")).pack(pady=10)
        
        # 导出功能
        export_frame = ttk.LabelFrame(io_frame, text="导出数据", padding=10)
        export_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Button(export_frame, text="导出为CSV文件", command=self.export_to_csv).pack(side=tk.LEFT, padx=5)
        ttk.Button(export_frame, text="导出为JSON文件", command=self.export_to_json).pack(side=tk.LEFT, padx=5)
        ttk.Button(export_frame, text="导出结构图", command=self.export_structure).pack(side=tk.LEFT, padx=5)
        
        # 导入功能
        import_frame = ttk.LabelFrame(io_frame, text="导入数据", padding=10)
        import_frame.pack(fill=tk.X, padx=20, pady=10)
        
        ttk.Button(import_frame, text="从CSV导入", command=self.import_from_csv).pack(side=tk.LEFT, padx=5)
        ttk.Button(import_frame, text="从JSON导入", command=self.import_from_json).pack(side=tk.LEFT, padx=5)
        
        # 导入说明
        import_help = ttk.Label(io_frame, text="CSV格式: 姓名,性别,出生年,生活地,生平事迹,层级,父节点", 
                               font=("Arial", 9), foreground="gray")
        import_help.pack(pady=10)
    
    def create_statistics_tab(self, notebook):
        """创建统计信息标签页"""
        stats_frame = ttk.Frame(notebook)
        notebook.add(stats_frame, text="统计信息")
        
        # 说明
        ttk.Label(stats_frame, text="族谱统计信息", font=("Arial", 12, "bold")).pack(pady=10)
        
        # 统计信息显示
        self.stats_text = tk.Text(stats_frame, height=20, wrap=tk.WORD, font=("Arial", 10))
        stats_scroll = ttk.Scrollbar(stats_frame, orient="vertical", command=self.stats_text.yview)
        self.stats_text.configure(yscrollcommand=stats_scroll.set)
        
        stats_container = ttk.Frame(stats_frame)
        stats_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        self.stats_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, in_=stats_container)
        stats_scroll.pack(side=tk.RIGHT, fill=tk.Y, in_=stats_container)
        
        # 刷新按钮
        ttk.Button(stats_frame, text="刷新统计", command=self.refresh_statistics).pack(pady=10)
        
        # 初始化统计信息
        self.refresh_statistics()
    
    def execute_rename(self):
        """执行批量重命名"""
        scope = self.rename_scope.get()
        rule = self.rename_rule.get()
        
        # 获取要重命名的节点
        nodes_to_rename = []
        
        if scope == "all":
            nodes_to_rename = [node for node in self.canvas.nodes if node != self.canvas.root_node]
        elif scope == "current_subtree":
            nodes_to_rename = self.get_subtree_nodes(self.canvas.selected_node)
        elif scope == "current_level":
            current_level = self.canvas.selected_node.level
            nodes_to_rename = [node for node in self.canvas.nodes if node.level == current_level and node != self.canvas.root_node]
        
        if not nodes_to_rename:
            messagebox.showinfo("提示", "没有找到需要重命名的节点")
            return
        
        # 应用命名规则
        if rule == "generation":
            self.rename_by_generation(nodes_to_rename)
        elif rule == "sequence":
            self.rename_by_sequence(nodes_to_rename)
        elif rule == "custom":
            self.rename_by_custom(nodes_to_rename)
        
        # 更新显示
        self.canvas.draw_tree()
        messagebox.showinfo("完成", f"已重命名 {len(nodes_to_rename)} 个节点")
    
    def get_subtree_nodes(self, root_node):
        """获取子树的所有节点"""
        nodes = []
        
        def collect_nodes(node):
            if node != self.canvas.root_node:
                nodes.append(node)
            for child in node.children:
                collect_nodes(child)
        
        collect_nodes(root_node)
        return nodes
    
    def rename_by_generation(self, nodes):
        """按代数重命名"""
        level_counts = {}
        
        for node in sorted(nodes, key=lambda n: (n.level, n.x, n.y)):
            level = node.level
            if level not in level_counts:
                level_counts[level] = 0
            level_counts[level] += 1
            
            if level <= 10:
                generation_names = ["", "第一代", "第二代", "第三代", "第四代", "第五代", 
                                  "第六代", "第七代", "第八代", "第九代", "第十代"]
                node.name = f"{generation_names[level]}-{level_counts[level]}"
            else:
                node.name = f"第{level}代-{level_counts[level]}"
    
    def rename_by_sequence(self, nodes):
        """按顺序编号重命名"""
        for i, node in enumerate(nodes, 1):
            node.name = f"节点{i}"
    
    def rename_by_custom(self, nodes):
        """按自定义前缀重命名"""
        prefix = self.custom_prefix.get() or "成员"
        for i, node in enumerate(nodes, 1):
            node.name = f"{prefix}{i}"
    
    def batch_set_location(self):
        """批量设置生活地"""
        new_location = self.batch_location.get()
        if not new_location:
            messagebox.showwarning("警告", "请输入新的生活地")
            return
        
        # 检查是否选中节点
        if not self.canvas.selected_node or not self.canvas.selected_node.person_id:
            messagebox.showwarning("警告", "请先选择一个节点")
            return
        
        # 打开更新代数的选择对话框
        self.show_generation_selection_dialog(new_location)
    
    def show_generation_selection_dialog(self, new_location):
        """显示更新代数选择对话框"""
        dialog = tk.Toplevel(self.dialog)
        dialog.title("选择更新代数")
        dialog.geometry("400x300")
        dialog.transient(self.dialog)
        dialog.grab_set()
        
        # 居中显示
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
        y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")
        
        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="同时更新所有子孙居住地", 
                               font=("Arial", 12, "bold"))
        title_label.pack(pady=(0, 20))
        
        # 当前节点信息
        current_node = self.canvas.selected_node
        current_person = self.canvas.db.get_person(current_node.person_id)
        current_location = current_person.get('location', '无') if current_person else '无'
        
        info_frame = ttk.LabelFrame(main_frame, text="当前节点信息", padding=10)
        info_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(info_frame, text=f"节点名称: {current_node.name}").pack(anchor=tk.W)
        ttk.Label(info_frame, text=f"当前生活地: {current_location}").pack(anchor=tk.W)
        ttk.Label(info_frame, text=f"新生活地: {new_location}").pack(anchor=tk.W)
        
        # 代数选择
        generation_frame = ttk.LabelFrame(main_frame, text="选择更新到第几代", padding=10)
        generation_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(generation_frame, text="更新代数:").pack(anchor=tk.W)
        
        generation_var = tk.StringVar(value="5")  # 默认5代
        generation_spinbox = ttk.Spinbox(generation_frame, from_=1, to=20, 
                                       textvariable=generation_var, width=10)
        generation_spinbox.pack(anchor=tk.W, pady=(5, 0))
        
        ttk.Label(generation_frame, text="说明: 选择要更新到第几代子孙", 
                 font=("Arial", 9), foreground="gray").pack(anchor=tk.W, pady=(5, 0))
        
        # 预览信息
        preview_frame = ttk.LabelFrame(main_frame, text="更新预览", padding=10)
        preview_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        preview_text = tk.Text(preview_frame, height=6, wrap=tk.WORD)
        preview_scrollbar = ttk.Scrollbar(preview_frame, orient=tk.VERTICAL, command=preview_text.yview)
        preview_text.configure(yscrollcommand=preview_scrollbar.set)
        
        preview_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        preview_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        def update_preview():
            """更新预览信息"""
            try:
                max_generation = int(generation_var.get())
                nodes_to_update = self.get_nodes_to_update(current_node, max_generation)
                
                preview_text.delete(1.0, tk.END)
                preview_text.insert(tk.END, f"将更新以下 {len(nodes_to_update)} 个节点:\n\n")
                
                for i, node in enumerate(nodes_to_update[:20]):  # 只显示前20个
                    preview_text.insert(tk.END, f"{i+1}. {node.name} (第{node.level}代)\n")
                
                if len(nodes_to_update) > 20:
                    preview_text.insert(tk.END, f"... 还有 {len(nodes_to_update) - 20} 个节点")
                    
            except ValueError:
                preview_text.delete(1.0, tk.END)
                preview_text.insert(tk.END, "请输入有效的代数")
        
        # 绑定代数变化事件
        generation_var.trace('w', lambda *args: update_preview())
        update_preview()  # 初始预览
        
        # 按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        def on_confirm():
            """确认更新"""
            try:
                max_generation = int(generation_var.get())
                nodes_to_update = self.get_nodes_to_update(current_node, max_generation)
                
                if not nodes_to_update:
                    messagebox.showwarning("警告", "没有找到要更新的节点")
                    return
                
                # 最终确认
                result = messagebox.askyesno("最终确认", 
                    f"确定要更新 {len(nodes_to_update)} 个节点到第 {max_generation} 代吗？\n\n"
                    f"此操作无法撤销！")
                
                if result:
                    # 执行更新
                    count = 0
                    for node in nodes_to_update:
                        if node.person_id:
                            self.canvas.db.update_person(node.person_id, location=new_location)
                            count += 1
                    
                    messagebox.showinfo("完成", f"已为 {count} 个节点更新生活地为: {new_location}")
                    dialog.destroy()
                    
            except ValueError:
                messagebox.showerror("错误", "请输入有效的代数")
        
        ttk.Button(button_frame, text="确认更新", command=on_confirm).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="取消", command=dialog.destroy).pack(side=tk.RIGHT)
    
    def get_nodes_to_update(self, root_node, max_generation):
        """获取要更新的节点列表（递归到指定代数）"""
        nodes = []
        
        def collect_nodes(node, current_generation):
            if current_generation > max_generation:
                return
            
            if node.person_id:
                nodes.append(node)
            
            for child in node.children:
                collect_nodes(child, current_generation + 1)
        
        collect_nodes(root_node, root_node.level)
        return nodes
    
    def batch_add_bio(self):
        """批量添加生平描述"""
        bio = self.batch_bio.get()
        if not bio:
            messagebox.showwarning("警告", "请输入要添加的描述")
            return
        
        count = 0
        for node in self.canvas.nodes:
            if node.person_id:
                person = self.canvas.db.get_person(node.person_id)
                if person:
                    current_bio = person.get('biography', '') or ''
                    if current_bio:
                        new_bio = current_bio + '，' + bio
                    else:
                        new_bio = bio
                    self.canvas.db.update_person(node.person_id, biography=new_bio)
                    count += 1
        
        messagebox.showinfo("完成", f"已为 {count} 个节点添加描述")
    
    def export_to_csv(self):
        """导出为CSV文件"""
        filename = filedialog.asksaveasfilename(
            title="保存CSV文件",
            defaultextension=".csv",
            filetypes=[("CSV文件", "*.csv"), ("所有文件", "*.*")]
        )
        
        if filename:
            try:
                with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow(['姓名', '性别', '出生年', '出生月', '出生日', 
                                   '逝世年', '逝世月', '逝世日', '生活地', '生平事迹', '层级'])
                    
                    for node in self.canvas.nodes:
                        if node.person_id:
                            person = self.canvas.db.get_person(node.person_id)
                            if person:
                                writer.writerow([
                                    person.get('name', ''),
                                    person.get('gender', ''),
                                    person.get('birth_year', ''),
                                    person.get('birth_month', ''),
                                    person.get('birth_day', ''),
                                    person.get('death_year', ''),
                                    person.get('death_month', ''),
                                    person.get('death_day', ''),
                                    person.get('location', ''),
                                    person.get('biography', ''),
                                    person.get('tree_level', '')
                                ])
                        else:
                            writer.writerow([node.name, '', '', '', '', '', '', '', '', '', node.level])
                
                messagebox.showinfo("成功", f"数据已导出到 {filename}")
            except Exception as e:
                messagebox.showerror("错误", f"导出失败: {e}")
    
    def export_to_json(self):
        """导出为JSON文件"""
        filename = filedialog.asksaveasfilename(
            title="保存JSON文件",
            defaultextension=".json",
            filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")]
        )
        
        if filename:
            try:
                data = {
                    'export_time': datetime.now().isoformat(),
                    'total_nodes': len(self.canvas.nodes),
                    'nodes': []
                }
                
                for node in self.canvas.nodes:
                    node_data = {
                        'name': node.name,
                        'level': node.level,
                        'children_count': len(node.children)
                    }
                    
                    if node.person_id:
                        person = self.canvas.db.get_person(node.person_id)
                        if person:
                            node_data.update(person)
                    
                    data['nodes'].append(node_data)
                
                with open(filename, 'w', encoding='utf-8') as jsonfile:
                    json.dump(data, jsonfile, ensure_ascii=False, indent=2)
                
                messagebox.showinfo("成功", f"数据已导出到 {filename}")
            except Exception as e:
                messagebox.showerror("错误", f"导出失败: {e}")
    
    def export_structure(self):
        """导出结构图"""
        filename = filedialog.asksaveasfilename(
            title="保存结构图",
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as txtfile:
                    txtfile.write("族谱结构图\n")
                    txtfile.write("=" * 50 + "\n\n")
                    txtfile.write(self.generate_tree_structure(self.canvas.root_node, 0))
                
                messagebox.showinfo("成功", f"结构图已导出到 {filename}")
            except Exception as e:
                messagebox.showerror("错误", f"导出失败: {e}")
    
    def generate_tree_structure(self, node, indent):
        """生成树状结构文本"""
        result = ""
        prefix = "  " * indent
        
        if indent == 0:
            result += f"{node.name}\n"
        else:
            result += f"{prefix}├─ {node.name}\n"
        
        for child in node.children:
            result += self.generate_tree_structure(child, indent + 1)
        
        return result
    
    def import_from_csv(self):
        """从CSV导入"""
        messagebox.showinfo("提示", "CSV导入功能待实现")
    
    def import_from_json(self):
        """从JSON导入"""
        messagebox.showinfo("提示", "JSON导入功能待实现")
    
    def refresh_statistics(self):
        """刷新统计信息"""
        stats = self.calculate_statistics()
        
        stats_text = "族谱统计信息\n"
        stats_text += "=" * 40 + "\n\n"
        
        stats_text += f"总节点数: {stats['total_nodes']}\n"
        stats_text += f"已录入详细信息: {stats['detailed_nodes']}\n"
        stats_text += f"未录入详细信息: {stats['empty_nodes']}\n\n"
        
        stats_text += "各代人数统计:\n"
        for level, count in sorted(stats['level_counts'].items()):
            if level == 0:
                stats_text += f"  根节点: {count}\n"
            else:
                stats_text += f"  第{level}代: {count}\n"
        
        stats_text += f"\n性别统计:\n"
        stats_text += f"  男性: {stats['gender_counts'].get('男', 0)}\n"
        stats_text += f"  女性: {stats['gender_counts'].get('女', 0)}\n"
        stats_text += f"  未设置: {stats['gender_counts'].get('未设置', 0)}\n"
        
        if stats['age_stats']:
            stats_text += f"\n年龄统计:\n"
            stats_text += f"  平均年龄: {stats['age_stats']['average']:.1f}岁\n"
            stats_text += f"  最高年龄: {stats['age_stats']['max']}岁\n"
            stats_text += f"  最低年龄: {stats['age_stats']['min']}岁\n"
        
        self.stats_text.delete('1.0', tk.END)
        self.stats_text.insert('1.0', stats_text)
    
    def calculate_statistics(self):
        """计算统计信息"""
        stats = {
            'total_nodes': len(self.canvas.nodes),
            'detailed_nodes': 0,
            'empty_nodes': 0,
            'level_counts': {},
            'gender_counts': {'男': 0, '女': 0, '未设置': 0},
            'age_stats': None
        }
        
        ages = []
        
        for node in self.canvas.nodes:
            # 层级统计
            level = node.level
            if level not in stats['level_counts']:
                stats['level_counts'][level] = 0
            stats['level_counts'][level] += 1
            
            # 详细信息统计
            if node.person_id:
                stats['detailed_nodes'] += 1
                person = self.canvas.db.get_person(node.person_id)
                if person:
                    # 性别统计
                    gender = person.get('gender') or '未设置'
                    if gender in stats['gender_counts']:
                        stats['gender_counts'][gender] += 1
                    else:
                        stats['gender_counts']['未设置'] += 1
                    
                    # 年龄计算
                    birth_year = person.get('birth_year')
                    death_year = person.get('death_year')
                    if birth_year:
                        if death_year:
                            age = death_year - birth_year
                        else:
                            age = datetime.now().year - birth_year
                        
                        if 0 <= age <= 150:  # 合理年龄范围
                            ages.append(age)
            else:
                stats['empty_nodes'] += 1
        
        # 年龄统计
        if ages:
            stats['age_stats'] = {
                'average': sum(ages) / len(ages),
                'max': max(ages),
                'min': min(ages)
            }
        
        return stats
    
    def close(self):
        """关闭对话框"""
        self.dialog.destroy()
    
    def show(self):
        """显示对话框"""
        self.dialog.wait_window()


if __name__ == "__main__":
    # 测试批量操作对话框
    root = tk.Tk()
    root.withdraw()
    
    # 这里需要一个模拟的canvas对象进行测试
    print("批量操作模块已准备就绪")
    
    root.destroy()

