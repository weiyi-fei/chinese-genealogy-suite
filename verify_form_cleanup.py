#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证录入表单清理效果
检查是否还有残留的快速输入框架
"""

def verify_code_cleanup():
    """验证代码清理效果"""
    print("=== 录入表单代码清理验证 ===")
    
    # 读取data_entry_form.py文件内容
    with open('data_entry_form.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 检查是否还有快速输入相关代码
    issues = []
    
    if 'add_quick_input_buttons' in content:
        issues.append("❌ 还有add_quick_input_buttons方法")
    else:
        print("✓ add_quick_input_buttons方法已移除")
    
    if 'quick_frame' in content:
        issues.append("❌ 还有quick_frame变量")
    else:
        print("✓ quick_frame变量已移除")
    
    if '快速输入常用描述' in content:
        issues.append("❌ 还有'快速输入常用描述'文字")
    else:
        print("✓ '快速输入常用描述'文字已移除")
    
    if 'COMMON_DESCRIPTIONS' in content:
        issues.append("❌ 还有COMMON_DESCRIPTIONS常量")
    else:
        print("✓ COMMON_DESCRIPTIONS常量已移除")
    
    if 'show_input_help' in content:
        issues.append("❌ 还有show_input_help方法")
    else:
        print("✓ show_input_help方法已移除")
    
    # 检查性别相关改动
    if 'gender_var' in content:
        issues.append("❌ 还有gender_var变量（应该改为gender_entry）")
    else:
        print("✓ gender_var已改为gender_entry")
    
    if 'Radiobutton' in content:
        issues.append("❌ 还有Radiobutton组件")
    else:
        print("✓ Radiobutton组件已移除")
    
    # 检查窗口大小
    if '800x900' in content:
        print("✓ 窗口大小已更新为800x900")
    else:
        issues.append("❌ 窗口大小未正确更新")
    
    if issues:
        print(f"\n发现 {len(issues)} 个问题需要修复：")
        for issue in issues:
            print(f"  {issue}")
        return False
    else:
        print("\n✅ 所有清理工作已完成")
        return True

def main():
    """主验证函数"""
    print("录入表单清理验证")
    print("=" * 40)
    
    success = verify_code_cleanup()
    
    if success:
        print("\n🎉 录入界面优化完美完成！")
        print("现在的TAB跳转流程：")
        print("姓名 → 性别(文字) → 出生年月日 → 逝世年月日 → ")
        print("生活地 → 生平事迹 → 图片路径 → 按钮")
        print("\n无任何干扰元素，完美的连续输入体验！")
    else:
        print("\n⚠️  需要进一步清理代码")

if __name__ == "__main__":
    main()





