#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
需求驱动测试用例生成器 - 演示脚本

此脚本演示如何使用需求驱动的测试用例生成器功能，
基于需求描述自动生成测试用例并执行。
"""

import os
import sys
import json
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from requirement_test_generator import RequirementDrivenTestAgent
from config import Config


def demo_requirement_analysis():
    """演示需求分析功能"""
    print("\n" + "="*60)
    print("演示: 需求驱动测试用例生成")
    print("="*60)

    # 示例需求描述
    sample_requirement = """
    用户登录功能需求：

    1. 用户可以在登录页面输入用户名和密码
    2. 系统验证用户名和密码的正确性
    3. 验证通过后跳转到首页
    4. 验证失败显示错误信息
    5. 密码错误超过3次锁定账号15分钟
    6. 用户名或密码为空时提示相应错误信息
    7. 支持记住登录状态功能
    8. 提供忘记密码功能链接
    9. 登录页面应有验证码验证机制

    业务规则：
    - 用户名长度3-20个字符
    - 密码长度6-20个字符，至少包含数字和字母
    - 验证码有效期5分钟
    - 连续错误登录5次后IP被暂时封禁
    """

    print("📝 示例需求描述已加载")
    print(f"   需求字数: {len(sample_requirement)} 字符")

    try:
        print("\n🔧 正在初始化需求驱动测试生成器...")

        # 检查API密钥配置
        if not Config.OPENAI_API_KEY or Config.OPENAI_API_KEY == "your_openai_api_key_here":
            print("⚠️  警告: 未配置OpenAI API密钥")
            print("   演示将使用模拟数据")

            # 模拟生成结果
            print("\n🔄 模拟测试用例生成...")
            print("✅ 识别了登录功能的多个测试场景")
            print("✅ 生成了正向和异常测试用例")
            print("✅ 包含边界值和错误处理测试")

            # 显示模拟的测试用例结构
            print("\n📋 生成的测试用例示例:")
            print("   TC001: 用户名密码正确登录测试")
            print("     - 前置条件: 用户已注册，系统正常运行")
            print("     - 步骤1: 输入正确的用户名")
            print("     - 步骤2: 输入正确的密码")
            print("     - 步骤3: 点击登录按钮")
            print("     - 预期: 成功跳转到首页")
            print("   ")
            print("   TC002: 用户名错误登录测试")
            print("     - 前置条件: 用户名不存在")
            print("     - 步骤1: 输入不存在的用户名")
            print("     - 步骤2: 输入任意密码")
            print("     - 步骤3: 点击登录按钮")
            print("     - 预期: 显示'用户名不存在'错误信息")
            print("   ")
            print("   TC003: 密码错误登录测试")
            print("     - 前置条件: 用户名存在")
            print("     - 步骤1: 输入存在的用户名")
            print("     - 步骤2: 输入错误的密码")
            print("     - 步骤3: 点击登录按钮")
            print("     - 预期: 显示'密码错误'信息")
            print("   ")
            print("   ... 更多测试用例")

        else:
            print("   API密钥已配置，可以生成真实测试用例")

            # 实际初始化智能需求测试代理
            agent = RequirementDrivenTestAgent(Config.OPENAI_API_KEY)

            print("\n🔄 正在分析需求并生成测试用例...")

            # 生成测试用例
            test_cases = agent.generate_test_cases(sample_requirement, "text")

            print(f"✅ 成功生成 {len(test_cases)} 个测试用例!")

            # 显示生成的测试用例
            for i, tc in enumerate(test_cases[:3]):  # 只显示前3个
                print(f"\n   测试用例 {tc.id}: {tc.title}")
                print(f"     优先级: {tc.priority}")
                print(f"     标签: {', '.join(tc.tags)}")
                print(f"     步骤数: {len(tc.steps)}")
                print(f"     描述: {tc.description}")

    except Exception as e:
        print(f"❌ 演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


def demo_test_case_modification():
    """演示测试用例修改功能"""
    print("\n" + "-"*50)
    print("测试用例修改功能:")
    print("-"*50)

    print("📋 支持的修改操作:")
    modifications = [
        "修改测试用例标题和描述",
        "调整测试步骤",
        "更改优先级等级",
        "添加或移除标签",
        "更新前置和后置条件",
        "编辑步骤中的操作和预期结果"
    ]

    for mod in modifications:
        print(f"   • {mod}")

    print("\n🔄 修改流程:")
    print("   1. 加载现有测试用例")
    print("   2. 指定需要修改的字段")
    print("   3. 应用修改")
    print("   4. 验证修改结果")


def demo_test_execution():
    """演示测试执行功能"""
    print("\n" + "-"*50)
    print("测试执行功能:")
    print("-"*50)

    print("🏃‍♂️  执行流程:")
    execution_steps = [
        "1. 依次执行测试用例中的每个步骤",
        "2. 在执行过程中收集实际结果",
        "3. 将实际结果与预期结果对比",
        "4. 记录每个步骤的通过/失败状态",
        "5. 生成整体测试报告"
    ]

    for step in execution_steps:
        print(f"   {step}")

    print("\n🎯 执行特性:")
    features = [
        "实时执行状态跟踪",
        "步骤级别的结果验证",
        "执行日志记录",
        "失败步骤自动截图（UI测试）",
        "用户输入获取机制",
        "灵活的断言机制"
    ]

    for feature in features:
        print(f"   • {feature}")


def demo_user_interaction():
    """演示用户交互功能"""
    print("\n" + "-"*50)
    print("用户交互功能:")
    print("-"*50)

    print("👤 用户可在以下环节提供输入:")
    interaction_points = [
        "执行过程中提供动态数据",
        "确认预期结果的准确性",
        "标记特殊的测试环境配置",
        "在执行中断时提供解决指导",
        "验证UI元素的识别结果",
        "调整测试数据的准确性"
    ]

    for point in interaction_points:
        print(f"   • {point}")

    print("\n💬 交互方式:")
    methods = [
        "命令行提示输入",
        "GUI界面（计划中）",
        "配置文件预设",
        "API接口调用"
    ]

    for method in methods:
        print(f"   • {method}")


def demo_integration_with_main_agent():
    """演示与主智能体的集成"""
    print("\n" + "-"*50)
    print("与主智能体集成:")
    print("-"*50)

    print("🔗 现在可以通过SmartUITestAgent使用需求驱动测试:")
    print("   from smart_ui_test_agent import SmartUITestAgent")
    print("   agent = SmartUITestAgent(api_key='your-key')")
    print("")
    print("   # 根据需求生成测试用例")
    print("   test_cases = agent.generate_test_cases_from_requirement(")
    print("       requirement=requirement_text,")
    print("       req_type='text'")
    print("   )")
    print("")
    print("   # 修改测试用例")
    print("   modified_case = agent.modify_test_case(")
    print("       test_cases[0],")
    print("       {'priority': 'high', 'tags': ['login', 'critical']}")
    print("   )")
    print("")
    print("   # 执行测试用例")
    print("   result = agent.execute_test_case(test_cases[0])")
    print("")
    print("   # 保存测试用例")
    print("   agent.save_test_cases(test_cases, 'test_cases.json')")
    print("")
    print("   # 加载测试用例")
    print("   loaded_cases = agent.load_test_cases('test_cases.json')")


def main():
    """主函数"""
    print("🚀 需求驱动测试用例生成器 - 功能演示")
    print("=========================================")

    print("📋 功能简介:")
    features = [
        "基于自然语言需求生成测试用例",
        "智能分析需求中的测试场景",
        "自动生成测试步骤和验证点",
        "支持测试用例的编辑和修改",
        "提供测试执行框架",
        "支持用户在执行过程中提供输入"
    ]

    for feature in features:
        print(f"   ✨ {feature}")

    # 运行各项演示
    demo_requirement_analysis()
    demo_test_case_modification()
    demo_test_execution()
    demo_user_interaction()
    demo_integration_with_main_agent()

    print("\n" + "="*60)
    print("使用指南")
    print("="*60)
    print("1. 准备需求文档 (文本形式)")
    print("2. 配置OpenAI API密钥")
    print("3. 调用generate_test_cases_from_requirement方法")
    print("4. 审核和修改生成的测试用例")
    print("5. 执行测试用例并查看结果")
    print("\n💡 提示: 详细的需求描述能生成更全面的测试用例。")


if __name__ == "__main__":
    main()