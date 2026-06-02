#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
智能UI自动化测试框架 - 完整使用示例

此脚本演示如何使用智能UI自动化测试框架的各种功能，
包括传统的代码测试和基于视觉的UI自动化测试。
"""

import os
import sys
import time
from pathlib import Path
from typing import Dict, List

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from smart_ui_test_agent import SmartUITestAgent
from test_agent import TestAgent
from config import Config


def check_dependencies():
    """检查必要的依赖是否安装"""
    missing_deps = []

    try:
        import openai
    except ImportError:
        missing_deps.append("openai")

    try:
        import selenium
    except ImportError:
        missing_deps.append("selenium")

    try:
        import cv2
    except ImportError:
        missing_deps.append("opencv-python")

    try:
        import pytesseract
    except ImportError:
        missing_deps.append("pytesseract")

    try:
        import bs4
    except ImportError:
        missing_deps.append("beautifulsoup4")

    if missing_deps:
        print("缺少以下依赖，请先安装:")
        for dep in missing_deps:
            print(f"  - {dep}")
        print("\n安装命令: pip install -r requirements.txt")
        return False

    return True


def check_api_key():
    """检查API密钥配置"""
    if not Config.OPENAI_API_KEY or Config.OPENAI_API_KEY == "your_openai_api_key_here":
        print("❌ OpenAI API密钥未配置")
        print("请按以下步骤配置:")
        print("1. 复制 .env.example 到 .env")
        print("2. 编辑 .env 文件，填入你的OpenAI API密钥")
        print("3. 重新运行此脚本")
        return False

    print("✅ OpenAI API密钥已配置")
    return True


def demo_code_testing():
    """演示传统的代码测试功能"""
    print("\n" + "="*60)
    print("演示1: 传统代码测试功能")
    print("="*60)

    try:
        agent = TestAgent(api_key=Config.OPENAI_API_KEY)

        # 示例函数：计算折扣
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

        print("📝 正在分析代码...")
        result = agent.analyze_and_generate_tests(sample_code)
        print(f"✅ {result['summary']}")

        # 显示一些生成的测试用例
        if result['test_cases']:
            print("\n📋 生成的测试用例示例:")
            for i, test_case in enumerate(result['test_cases'][:3]):  # 显示前3个
                print(f"   {i+1}. {test_case.name}")
                print(f"      描述: {test_case.description}")

        print("\n🧪 正在执行测试...")
        report = agent.execute_and_report(result['test_cases'][:2])  # 执行前2个测试
        print(f"📊 测试结果: {report['passed_tests']}/{report['total_tests']} 通过 "
              f"({report['success_rate']*100:.1f}%)")

    except Exception as e:
        print(f"❌ 代码测试演示出错: {e}")


def demo_ui_automation_simulation():
    """演示UI自动化功能（模拟模式）"""
    print("\n" + "="*60)
    print("演示2: UI自动化功能（模拟模式）")
    print("="*60)

    print("ℹ️  UI自动化功能需要:")
    print("   - 截图文件")
    print("   - 前端URL")
    print("   - 配置好的ChromeDriver")
    print("")
    print("📝 模拟执行以下操作:")
    print("   1. 从截图中识别UI元素")
    print("   2. 分析前端页面结构")
    print("   3. 生成UI自动化步骤")
    print("   4. 执行自动化操作")

    # 模拟预期的自动化步骤
    mock_steps = [
        {"action": "打开页面", "locator": "https://example.com/login", "description": "导航到登录页面"},
        {"action": "识别元素", "locator": "用户名输入框", "description": "通过视觉识别找到用户名输入框"},
        {"action": "输入文本", "locator": "#username", "description": "在用户名输入框中输入测试用户名"},
        {"action": "识别元素", "locator": "密码输入框", "description": "通过视觉识别找到密码输入框"},
        {"action": "输入文本", "locator": "#password", "description": "在密码输入框中输入测试密码"},
        {"action": "识别元素", "locator": "登录按钮", "description": "通过视觉识别找到登录按钮"},
        {"action": "点击", "locator": "button.login-btn", "description": "点击登录按钮"}
    ]

    print(f"\n🔄 预期生成 {len(mock_steps)} 个自动化步骤:")
    for i, step in enumerate(mock_steps, 1):
        print(f"   {i:2d}. {step['action']:12s} | {step['description']}")

    print("\n💡 实际使用方法:")
    print("   # 创建智能UI测试代理")
    print("   agent = SmartUITestAgent(api_key='your-api-key')")
    print("   ")
    print("   # 分析截图和URL，生成UI自动化")
    print("   result = agent.analyze_frontend_and_generate_automation(")
    print("       screenshot_path='path/to/screenshot.png',")
    print("       frontend_url='https://example.com',")
    print("       target_action='用户登录',")
    print("       auto_execute=True")
    print("   )")


def demo_multi_scenario_testing():
    """演示多场景测试功能"""
    print("\n" + "="*60)
    print("演示3: 多场景UI测试")
    print("="*60)

    scenarios = [
        "用户登录",
        "商品搜索",
        "添加到购物车",
        "结账流程",
        "用户注册"
    ]

    print(f"🎯 演示多场景测试: {', '.join(scenarios)}")
    print("\n🔄 预期为每个场景生成对应的UI自动化流程:")

    for i, scenario in enumerate(scenarios, 1):
        print(f"   {i}. {scenario:12s} -> 识别相关UI元素 -> 生成操作步骤 -> 执行测试")

    print("\n📋 实际使用方法:")
    print("   # 定义测试场景列表")
    print("   scenarios = ['用户登录', '商品搜索', '添加到购物车']")
    print("   ")
    print("   # 为多个场景生成测试")
    print("   results = agent.generate_visual_test_cases(")
    print("       screenshot_path='path/to/app_screenshot.png',")
    print("       frontend_url='https://shop.example.com',")
    print("       test_scenarios=scenarios")
    print("   )")


def show_architecture_overview():
    """显示架构概述"""
    print("\n" + "="*60)
    print("架构概述")
    print("="*60)

    architecture = {
        "核心组件": [
            "UI视觉智能体 - 基于截图和URL生成UI自动化",
            "代码分析器 - 解析源代码结构",
            "测试生成器 - AI驱动的测试用例生成",
            "UI自动化执行器 - 执行浏览器操作",
            "测试执行引擎 - 运行测试并收集结果"
        ],
        "关键技术": [
            "OpenAI GPT - 代码理解和测试生成",
            "Selenium - 浏览器自动化",
            "OpenCV - 图像处理和元素检测",
            "Tesseract OCR - 文本识别",
            "BeautifulSoup - DOM解析"
        ],
        "工作流程": [
            "1. 用户提供截图和前端URL",
            "2. 视觉智能体分析截图中的UI元素",
            "3. DOM分析器解析页面结构",
            "4. AI生成合适的自动化步骤",
            "5. 执行器运行UI自动化测试",
            "6. 生成详细的测试报告"
        ]
    }

    for category, items in architecture.items():
        print(f"\n📁 {category}:")
        for item in items:
            print(f"   • {item}")


def main():
    """主函数"""
    print("🚀 智能UI自动化测试框架 - 使用示例")
    print("=========================================")

    # 检查依赖
    if not check_dependencies():
        return

    # 检查API密钥
    if not check_api_key():
        return

    print("✅ 所有依赖和配置检查通过")

    # 运行各个演示
    demo_code_testing()
    demo_ui_automation_simulation()
    demo_multi_scenario_testing()
    show_architecture_overview()

    print("\n" + "="*60)
    print("快速开始指南")
    print("="*60)
    print("1. 安装依赖: pip install -r requirements.txt")
    print("2. 配置API密钥: 编辑 .env 文件")
    print("3. 准备ChromeDriver")
    print("4. 运行完整演示: python -c \"from demo_full import main; main()\"")
    print("\n📝 更多信息请查看 README.md 文件")


if __name__ == "__main__":
    main()