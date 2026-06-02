#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
DeepSeek模型使用示例

此脚本演示如何配置和使用DeepSeek模型进行智能测试
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from smart_ui_test_agent import SmartUITestAgent
from config import Config

def setup_deepseek_config():
    """设置使用DeepSeek模型的配置"""
    # 设置环境变量来切换到DeepSeek
    os.environ["AI_PROVIDER"] = "deepseek"

    # 确保已经设置了DEEPSEEK_API_KEY环境变量
    if not os.getenv("DEEPSEEK_API_KEY"):
        print("⚠️  请先设置DEEPSEEK_API_KEY环境变量")
        print("在命令行中运行: export DEEPSEEK_API_KEY=your_deepseek_api_key")
        return False

    return True

def demo_deepseek_traditional_testing():
    """演示使用DeepSeek进行传统代码测试"""
    print("\n🧪 使用DeepSeek模型进行传统代码测试")
    print("="*50)

    # 初始化使用DeepSeek的智能体
    agent = SmartUITestAgent()

    sample_code = '''
def calculate_discount(price, discount_percent):
    """
    计算折扣后的价格
    :param price: 原价
    :param discount_percent: 折扣百分比 (0-100)
    :return: 折扣后的价格
    """
    if price < 0:
        raise ValueError("价格不能为负数")
    if discount_percent < 0 or discount_percent > 100:
        raise ValueError("折扣百分比必须在0-100之间")

    discount_amount = price * (discount_percent / 100)
    return price - discount_amount
'''

    print("📝 分析代码并生成测试用例...")
    result = agent.test_agent.analyze_and_generate_tests(sample_code)
    print(f"✅ {result['summary']}")

    # 执行测试
    print("\n🚀 执行生成的测试用例...")
    report = agent.test_agent.execute_and_report(result['test_cases'])
    print(f"📊 成功率: {report['success_rate']*100:.2f}%")

def demo_deepseek_api_testing():
    """演示使用DeepSeek进行API测试生成"""
    print("\n⚙️  使用DeepSeek模型进行API测试生成")
    print("="*50)

    # 初始化使用DeepSeek的智能体
    agent = SmartUITestAgent()

    # 示例API文档
    api_doc = '''
{
  "openapi": "3.0.0",
  "info": {
    "title": "User Management API",
    "version": "1.0.0"
  },
  "paths": {
    "/users": {
      "post": {
        "summary": "创建用户",
        "requestBody": {
          "required": true,
          "content": {
            "application/json": {
              "schema": {
                "type": "object",
                "properties": {
                  "name": {"type": "string"},
                  "email": {"type": "string", "format": "email"}
                },
                "required": ["name", "email"]
              }
            }
          }
        },
        "responses": {
          "201": {
            "description": "用户创建成功"
          }
        }
      }
    }
  }
}
'''

    print("📝 解析API文档并生成测试代码...")
    result = agent.generate_api_tests_from_documentation(
        api_doc=api_doc,
        doc_format='json',
        base_url='https://api.example.com'
    )

    print(f"✅ 成功解析 {result['summary']['total_endpoints']} 个API端点")
    print(f"📋 方法统计: {result['summary']['methods']}")

def demo_deepseek_requirement_testing():
    """演示使用DeepSeek进行需求驱动测试"""
    print("\n📋 使用DeepSeek模型进行需求驱动测试生成")
    print("="*50)

    # 初始化使用DeepSeek的智能体
    agent = SmartUITestAgent()

    # 示例需求描述
    requirement_text = '''
    用户登录功能需求：
    1. 用户可以在登录页面输入用户名和密码
    2. 系统验证用户名和密码的正确性
    3. 验证通过后跳转到首页
    4. 验证失败显示错误信息
    5. 密码错误超过3次锁定账号
    '''

    print("📝 根据需求描述生成测试用例...")
    test_cases = agent.generate_test_cases_from_requirement(
        requirement=requirement_text,
        req_type="text"
    )

    print(f"✅ 生成了 {len(test_cases)} 个测试用例")

    # 显示第一个测试用例的信息
    if test_cases:
        first_case = test_cases[0]
        print(f"🏷️  测试用例1: {first_case.title}")
        print(f"📊 描述: {first_case.description}")
        print(f"🔺 优先级: {first_case.priority}")

def main():
    """主函数"""
    print("🚀 智能测试框架 - DeepSeek模型使用示例")
    print("="*60)
    print("📋 当前支持的AI提供商: OpenAI, DeepSeek")
    print("🔧 要使用DeepSeek，请确保配置了以下环境变量:")
    print("   - DEEPSEEK_API_KEY: DeepSeek API密钥")
    print("   - AI_PROVIDER: 设置为 'deepseek'")

    if not setup_deepseek_config():
        print("\n❌ 无法继续演示，缺少必要的配置")
        return

    try:
        # 验证配置
        Config.validate()
        print(f"\n✅ 配置验证通过，当前使用AI提供商: {Config.AI_PROVIDER}")

        # 演示不同类型的测试
        demo_deepseek_traditional_testing()
        demo_deepseek_api_testing()
        demo_deepseek_requirement_testing()

        print(f"\n🎉 DeepSeek模型演示完成！")
        print(f"💡 提示: 您可以通过修改AI_PROVIDER环境变量在OpenAI和DeepSeek之间切换")

    except Exception as e:
        print(f"\n❌ 演示过程中出现错误: {e}")
        print("请检查您的API密钥配置是否正确")

if __name__ == "__main__":
    main()