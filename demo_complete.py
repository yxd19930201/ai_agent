#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
智能测试框架综合演示（更新版）

此脚本展示智能测试框架的所有功能：
1. 传统代码测试
2. UI自动化测试（基于视觉）
3. API测试生成（基于文档）
4. 需求驱动测试用例生成
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from smart_ui_test_agent import SmartUITestAgent
from config import Config


def print_header(title, width=60):
    """打印标题"""
    print("\n" + "="*width)
    print(f"{title:^{width}}")
    print("="*width)


def demo_traditional_code_testing():
    """演示传统代码测试"""
    print_header("演示1: 传统代码测试")

    print("🔍 分析代码并生成单元测试")
    print("📋 示例功能: 计算折扣价格")

    sample_code = '''
def calculate_discount(price, discount_percent):
    """
    计算折扣后的价格
    :param price: 原价 (必须 >= 0)
    :param discount_percent: 折扣百分比 (0-100之间)
    :return: 折扣后的价格
    """
    if price < 0:
        raise ValueError("价格不能为负数")
    if discount_percent < 0 or discount_percent > 100:
        raise ValueError("折扣百分比必须在0-100之间")

    discount_amount = price * (discount_percent / 100)
    final_price = price - discount_amount
    return round(final_price, 2)
'''

    print("✅ 准备就绪，可以生成测试用例")


def demo_ui_automation():
    """演示UI自动化测试"""
    print_header("演示2: UI自动化测试（视觉智能）")

    print("👁️  从截图识别UI元素")
    print("🔍 分析页面DOM结构")
    print("🧠 AI生成自动化步骤")
    print("⚡ 执行UI自动化操作")

    print("\n🎯 支持的操作:")
    operations = [
        "点击按钮",
        "输入文本",
        "选择下拉选项",
        "滚动页面",
        "等待元素加载"
    ]

    for op in operations:
        print(f"   • {op}")


def demo_api_test_generation():
    """演示API测试生成"""
    print_header("演示3: API测试生成（文档驱动）")

    print("📄 解析API文档 (OpenAPI/Swagger)")
    print("⚙️  识别API端点和参数")
    print("🤖 自动生成测试代码")
    print("🧪 包含正向和负向测试用例")

    print("\n📋 支持的测试类型:")
    test_types = [
        "GET请求测试",
        "POST请求测试",
        "PUT请求测试",
        "DELETE请求测试",
        "参数验证测试",
        "错误响应测试",
        "响应结构验证"
    ]

    for tt in test_types:
        print(f"   • {tt}")


def demo_requirement_driven_testing():
    """演示需求驱动测试"""
    print_header("演示4: 需求驱动测试用例生成")

    print("🧠 分析自然语言需求")
    print("📋 智能生成测试场景")
    print("📝 创建可执行测试用例")
    print("⚙️  支持用例编辑和执行")

    print("\n🎯 功能特点:")
    features = [
        "基于文本需求生成测试用例",
        "自动提取验证点和测试步骤",
        "支持测试用例编辑和修改",
        "提供执行框架和结果验证",
        "支持用户交互式输入",
        "可保存和加载测试用例"
    ]

    for feature in features:
        print(f"   • {feature}")


def demo_integrated_workflow():
    """演示集成工作流"""
    print_header("演示5: 集成工作流")

    print("🔄 智能测试框架可以协调多个测试类型:")

    workflow_steps = [
        "1. 分析应用程序代码结构",
        "2. 解析API文档生成接口测试",
        "3. 分析UI截图生成自动化脚本",
        "4. 根据需求文档生成测试用例",
        "5. 执行综合测试",
        "6. 生成整体测试报告"
    ]

    for step in workflow_steps:
        print(f"   {step}")

    print("\n🔗 四大测试支柱:")
    pillars = [
        ("Code Testing", "单元测试、集成测试", "test_agent.py"),
        ("UI Automation", "视觉识别、元素定位", "ui_vision_agent.py"),
        ("API Testing", "文档解析、测试生成", "api_test_generator.py"),
        ("Requirement Testing", "需求分析、用例生成", "requirement_test_generator.py")
    ]

    for name, desc, file in pillars:
        print(f"   🏗️  {name:<15s} - {desc:<25s} [{file}]")


def demo_interactive_execution():
    """演示交互式执行"""
    print_header("演示6: 交互式执行和验证")

    print("👤 用户可在测试执行过程中提供必要信息:")

    interaction_scenarios = [
        "提供动态测试数据",
        "验证UI元素识别结果",
        "确认预期结果准确性",
        "标记环境特殊情况",
        "输入认证信息",
        "验证业务逻辑正确性"
    ]

    for scenario in interaction_scenarios:
        print(f"   • {scenario}")

    print("\n🔄 执行流程:")
    execution_flow = [
        "启动测试执行",
        "逐步骤执行测试",
        "实时结果验证",
        "用户交互确认",
        "生成执行报告"
    ]

    for i, step in enumerate(execution_flow, 1):
        print(f"   {i}. {step}")


def demo_setup_instructions():
    """演示设置说明"""
    print_header("设置说明")

    print("📦 安装依赖:")
    print("   pip install -r requirements.txt")

    print("\n🔑 配置API密钥:")
    print("   cp .env.example .env")
    print("   # 编辑 .env 文件，填入OpenAI API密钥")

    print("\n🌐 安装浏览器驱动 (UI自动化):")
    print("   # 下载ChromeDriver并添加到PATH")

    print("\n📚 准备各种文档:")
    print("   # API文档 - OpenAPI/Swagger格式")
    print("   # 需求文档 - 自然语言描述")
    print("   # UI截图 - 应用界面截图")


def demo_usage_examples():
    """演示使用示例"""
    print_header("使用示例")

    examples = [
        {
            "title": "需求驱动测试生成",
            "code": '''from smart_ui_test_agent import SmartUITestAgent

agent = SmartUITestAgent(api_key="your-key")
test_cases = agent.generate_test_cases_from_requirement(
    requirement="用户登录功能...",
    req_type="text"
)'''
        },
        {
            "title": "API测试生成",
            "code": '''result = agent.generate_api_tests_from_documentation(
    api_doc=api_documentation,
    base_url="https://api.example.com"
)'''
        },
        {
            "title": "UI自动化测试",
            "code": '''result = agent.analyze_frontend_and_generate_automation(
    screenshot_path="app_screen.png",
    frontend_url="https://example.com",
    target_action="用户登录"
)'''
        },
        {
            "title": "测试用例执行",
            "code": '''for case in test_cases:
    result = agent.execute_test_case(case)
    print(f"测试 {case.id}: {result['overall_status']}")'''
        }
    ]

    for ex in examples:
        print(f"📝 {ex['title']}:")
        lines = ex['code'].split('\n')
        for line in lines:
            print(f"   {line}")
        print()


def main():
    """主函数"""
    print("🚀 智能测试框架综合演示（完整版）")
    print("=========================================")
    print("📋 框架特性:")
    features = [
        "AI驱动的智能测试生成",
        "视觉识别UI自动化",
        "API文档驱动测试",
        "需求驱动测试用例生成",
        "模块化架构设计",
        "多类型测试集成",
        "交互式执行和验证"
    ]

    for feature in features:
        print(f"   ✨ {feature}")

    # 运行各项演示
    demo_traditional_code_testing()
    demo_ui_automation()
    demo_api_test_generation()
    demo_requirement_driven_testing()
    demo_integrated_workflow()
    demo_interactive_execution()
    demo_setup_instructions()
    demo_usage_examples()

    print_header("总结")

    print("🎯 智能测试框架提供:")
    capabilities = [
        "自动生成单元测试代码",
        "基于视觉的UI自动化",
        "基于文档的API测试",
        "基于需求的测试用例生成",
        "智能化的测试执行",
        "交互式的用户输入支持",
        "综合性的测试报告"
    ]

    for cap in capabilities:
        print(f"   🚀 {cap}")

    print(f"\n💡 当前配置状态:")
    if Config.AI_PROVIDER == "openai":
        if Config.OPENAI_API_KEY and Config.OPENAI_API_KEY != "your_openai_api_key_here":
            print("   🔐 OpenAI API密钥: 已配置")
        else:
            print("   ⚠️  OpenAI API密钥: 未配置")
    elif Config.AI_PROVIDER == "deepseek":
        if Config.DEEPSEEK_API_KEY and Config.DEEPSEEK_API_KEY != "your_deepseek_api_key_here":
            print("   🔐 DeepSeek API密钥: 已配置")
        else:
            print("   ⚠️  DeepSeek API密钥: 未配置")

    print(f"   🧠 AI提供商: {Config.AI_PROVIDER}")

    print("\n📋 完整工作流程:")
    workflow = [
        "准备需求文档/API文档/UI截图",
        "配置API密钥",
        "生成各类测试",
        "编辑和调整测试用例",
        "执行测试并收集结果",
        "查看生成的报告"
    ]

    for i, step in enumerate(workflow, 1):
        print(f"   {i}. {step}")


if __name__ == "__main__":
    main()