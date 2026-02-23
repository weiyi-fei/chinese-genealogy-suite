#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
诊断配偶显示问题
分析"保存并添加配偶"和"添加配偶"的具体问题
"""

def diagnose_save_and_add_spouse():
    """诊断"保存并添加配偶"流程"""
    print("=== 诊断'保存并添加配偶'流程 ===")
    
    print("问题分析：")
    print("1. 新节点通过'保存并添加配偶'添加配偶后不显示")
    print("2. 可能的原因：")
    print("   - PersonForm.save_and_add_spouse()返回的结果格式不正确")
    print("   - 主程序接收结果后的处理逻辑有问题")
    print("   - 配偶信息没有正确添加到节点")
    
    print("\n流程检查：")
    print("PersonForm.save_and_add_spouse()应该:")
    print("  1. 保存主人物到数据库")
    print("  2. 打开配偶录入界面") 
    print("  3. 保存配偶到数据库")
    print("  4. 建立配偶关系")
    print("  5. 返回包含spouse_id和spouse_data的结果")
    
    print("主程序应该:")
    print("  1. 接收PersonForm的返回结果")
    print("  2. 检查result.get('spouse_id')")
    print("  3. 调用self.selected_node.add_spouse()")
    print("  4. 重新绘制界面")

def diagnose_add_second_spouse():
    """诊断添加第二位配偶的错误"""
    print("\n=== 诊断添加第二位配偶错误 ===")
    
    print("问题分析：")
    print("1. 第一位配偶正确显示")
    print("2. 添加第二位配偶时出错")
    print("3. 可能的原因：")
    print("   - add_spouse_for_existing()方法有问题")
    print("   - 多配偶的数据库关系处理有问题")
    print("   - 节点的多配偶显示逻辑有问题")
    
    print("\n需要检查的地方：")
    print("  1. PersonForm.add_spouse_for_existing()方法")
    print("  2. 数据库中是否正确建立了多个配偶关系")
    print("  3. TreeNode.add_spouse()是否正确处理多配偶")
    print("  4. load_existing_relationships()是否正确加载多个配偶")

def suggest_fixes():
    """建议修复方案"""
    print("\n=== 建议修复方案 ===")
    
    print("修复方案1: 强化调试信息")
    print("  - 在关键位置添加print调试信息")
    print("  - 跟踪配偶信息的传递过程")
    print("  - 确认每个步骤是否正确执行")
    
    print("\n修复方案2: 简化配偶添加流程")
    print("  - 确保PersonForm正确返回配偶信息")
    print("  - 确保主程序正确处理返回结果")
    print("  - 确保节点正确更新配偶信息")
    
    print("\n修复方案3: 验证数据库操作")
    print("  - 检查配偶关系是否正确保存到数据库")
    print("  - 检查load_existing_relationships是否正确读取")
    print("  - 检查节点是否正确显示加载的配偶信息")

def create_test_scenario():
    """创建测试场景"""
    print("\n=== 创建测试场景 ===")
    
    print("测试场景1: 保存并添加配偶")
    print("操作步骤:")
    print("  1. Ctrl+Q 创建新节点")
    print("  2. Enter 进入编辑")
    print("  3. 填写姓名'张三'，性别'男'")
    print("  4. 点击'保存并添加配偶'")
    print("  5. 填写配偶姓名'李四'，性别'女'")
    print("  6. 点击'保存'")
    print("  7. 查看节点是否显示'张三\\n李四'")
    
    print("\n测试场景2: 编辑现有人物添加配偶")
    print("操作步骤:")
    print("  1. 双击已有人物节点")
    print("  2. 点击'添加配偶'")
    print("  3. 填写第一位配偶信息并保存")
    print("  4. 再次双击节点，选择'编辑 XXX (主)'")
    print("  5. 点击'添加配偶'")
    print("  6. 填写第二位配偶信息并保存")
    print("  7. 查看是否出错")

def main():
    """主诊断函数"""
    print("配偶显示问题诊断")
    print("=" * 50)
    
    diagnose_save_and_add_spouse()
    diagnose_add_second_spouse()
    suggest_fixes()
    create_test_scenario()
    
    print("\n" + "=" * 50)
    print("🔍 诊断完成")
    print("已添加调试信息到程序中")
    print("请按照测试场景操作，查看调试输出")
    print("启动命令: python3 start.py")

if __name__ == "__main__":
    main()

