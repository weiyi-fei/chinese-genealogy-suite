#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命令行版本的Freeplane转换器
快速将.mm文件转换为数据库文件
"""

import sys
import os
import argparse
from freeplane_converter import FreeplaneConverter


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='将Freeplane的.mm文件转换为族谱数据库文件')
    parser.add_argument('input_file', help='输入的.mm文件路径')
    parser.add_argument('-o', '--output', help='输出的数据库文件路径（可选）')
    parser.add_argument('-p', '--preview', action='store_true', help='仅预览结构，不转换')
    parser.add_argument('-v', '--verbose', action='store_true', help='显示详细信息')
    
    args = parser.parse_args()
    
    # 检查输入文件
    if not os.path.exists(args.input_file):
        print(f"错误: 输入文件不存在 - {args.input_file}")
        sys.exit(1)
    
    if not args.input_file.endswith('.mm'):
        print("警告: 输入文件可能不是Freeplane文件（.mm）")
    
    # 设置输出文件
    if args.output:
        output_file = args.output
    else:
        base_name = os.path.splitext(args.input_file)[0]
        output_file = f"{base_name}_converted.db"
    
    print(f"Freeplane转换器 - 命令行版本")
    print(f"输入文件: {args.input_file}")
    print(f"输出文件: {output_file}")
    print("-" * 50)
    
    # 创建转换器
    converter = FreeplaneConverter()
    
    try:
        # 加载文件
        print("正在加载.mm文件...")
        success = converter.load_mm_file(args.input_file)
        
        if not success:
            print("文件加载失败")
            sys.exit(1)
        
        print(f"成功加载 {len(converter.all_nodes)} 个节点")
        
        # 如果只是预览
        if args.preview:
            print("\n文件结构预览:")
            print("=" * 30)
            converter.print_tree_structure()
            print("=" * 30)
            print("预览完成")
            return
        
        # 检查输出文件是否存在
        if os.path.exists(output_file):
            response = input(f"输出文件已存在，是否覆盖？ (y/N): ")
            if response.lower() not in ['y', 'yes']:
                print("转换已取消")
                return
        
        # 开始转换
        print("\n正在转换到数据库...")
        db = converter.convert_to_database(output_file)
        
        print(f"\n转换完成！")
        print(f"输出文件: {output_file}")
        
        # 显示统计信息
        persons = db.get_all_persons()
        relationships = db.get_all_relationships()
        
        print(f"\n统计信息:")
        print(f"- 人物记录: {len(persons)} 个")
        print(f"- 关系记录: {len(relationships)} 个")
        
        if args.verbose:
            print(f"\n详细信息:")
            for person in persons[:10]:  # 显示前10个
                print(f"- {person['name']} (第{person.get('tree_level', 0)}代)")
            if len(persons) > 10:
                print(f"- ... 还有 {len(persons) - 10} 个人物")
    
    except Exception as e:
        print(f"转换失败: {str(e)}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()


