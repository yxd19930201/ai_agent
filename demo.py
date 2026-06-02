# 示例使用脚本 - 展示如何运行测试智能体

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def demo_test_agent():
    """演示测试智能体的功能"""

    print("=== 软件测试智能体演示 ===\n")

    # 尝试导入必要的模块
    try:
        from test_agent import TestAgent, CodeAnalyzer
        from config import Config
    except ImportError as e:
        print(f"导入错误: {e}")
        print("请确保已安装所有依赖项: pip install -r requirements.txt")
        return

    # 检查API密钥配置
    if not Config.OPENAI_API_KEY or Config.OPENAI_API_KEY == "your_openai_api_key_here":
        print("警告: 未配置OpenAI API密钥")
        print("请按以下步骤设置:")
        print("1. 编辑 .env 文件")
        print("2. 将 'your_openai_api_key_here' 替换为你的实际API密钥")
        print("3. 重新运行此脚本\n")
        return

    print("✓ 配置验证成功\n")

    # 创建示例函数用于测试
    sample_functions = {
        "计算折扣": '''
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
''',

        "验证邮箱": '''
import re

def validate_email(email):
    """
    验证电子邮件地址格式
    :param email: 待验证的邮箱地址
    :return: True 如果邮箱格式有效，否则 False
    """
    if not email or not isinstance(email, str):
        return False

    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))
''',

        "查找最大值": '''
def find_max_value(numbers):
    """
    在数字列表中找到最大值
    :param numbers: 数字列表
    :return: 最大值
    :raises: ValueError 如果列表为空或包含非数字元素
    """
    if not numbers:
        raise ValueError("列表不能为空")

    if not all(isinstance(x, (int, float)) for x in numbers):
        raise ValueError("列表必须只包含数字")

    return max(numbers)
'''
    }

    print("正在初始化测试智能体...")
    try:
        agent = TestAgent(api_key=Config.OPENAI_API_KEY)
        print("✓ 测试智能体初始化成功\n")
    except Exception as e:
        print(f"✗ 测试智能体初始化失败: {e}\n")
        return

    for name, code in sample_functions.items():
        print(f"--- 测试函数: {name} ---")

        try:
            # 分析代码
            print("1. 正在分析代码...")
            analyzer = CodeAnalyzer()
            analysis = analyzer.analyze_python_code(code)

            if 'error' in analysis:
                print(f"   分析错误: {analysis['error']}")
                continue

            print(f"   ✓ 发现 {len(analysis['functions'])} 个函数")
            print(f"   ✓ 发现 {len(analysis['classes'])} 个类")
            print(f"   ✓ 圈复杂度: {analysis['complexity']}")

            # 生成测试
            print("2. 正在生成测试用例...")
            result = agent.analyze_and_generate_tests(code)
            print(f"   ✓ 生成了 {len(result['test_cases'])} 个测试用例")

            # 显示部分生成的测试
            if result['test_cases']:
                print("   示例测试用例:")
                for i, tc in enumerate(result['test_cases'][:2]):  # 只显示前2个
                    print(f"     测试 {i+1}: {tc.name}")
                    print(f"       描述: {tc.description}")

            print()

        except Exception as e:
            print(f"   ✗ 处理 {name} 时出错: {e}\n")

    print("=== 演示完成 ===")
    print("\n要实际运行测试，需要:")
    print("1. 配置有效的OpenAI API密钥")
    print("2. 安装所有依赖项: pip install -r requirements.txt")
    print("3. 运行: python -c \"from demo import demo_test_agent; demo_test_agent()\"")

def run_demo():
    """运行演示"""
    demo_test_agent()

if __name__ == "__main__":
    run_demo()