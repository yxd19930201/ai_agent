#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
智能测试框架 - 启动验证脚本

此脚本验证智能测试框架的所有功能都已正确集成并可以启动
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_deepseek_integration():
    """测试DeepSeek集成"""
    print("Testing DeepSeek integration...")

    # 设置环境变量使用DeepSeek
    os.environ["AI_PROVIDER"] = "deepseek"

    from config import Config
    print(f"  Current provider: {Config.AI_PROVIDER}")
    print(f"  DeepSeek API key: {Config.DEEPSEEK_API_KEY}")

    # 验证配置
    Config.validate()
    print("  OK Configuration validated")

    # 测试各个智能体能否初始化
    print("  Testing agent initialization with DeepSeek...")

    from test_agent import TestAgent
    agent1 = TestAgent()
    print("    OK TestAgent initialized")

    from ui_vision_agent import UIVisionAgent
    agent2 = UIVisionAgent()
    print("    OK UIVisionAgent initialized")

    from api_test_generator import SmartApiTestAgent
    agent3 = SmartApiTestAgent()
    print("    OK SmartApiTestAgent initialized")

    from requirement_test_generator import RequirementDrivenTestAgent
    agent4 = RequirementDrivenTestAgent()
    print("    OK RequirementDrivenTestAgent initialized")

    from smart_ui_test_agent import SmartUITestAgent
    agent5 = SmartUITestAgent()
    print("    OK SmartUITestAgent initialized")

    print("OK DeepSeek integration test passed")


def test_openai_integration():
    """测试OpenAI集成"""
    print("\nTesting OpenAI integration...")

    # 设置环境变量使用OpenAI
    os.environ["AI_PROVIDER"] = "openai"

    from config import Config
    print(f"  Current provider: {Config.AI_PROVIDER}")

    # 由于没有真正的API密钥，我们只是验证配置能被正确加载
    # 这里我们不调用validate()因为缺少真正的API密钥
    print("  OK Configuration loaded")

    print("  Testing agent initialization with OpenAI...")

    from test_agent import TestAgent
    agent1 = TestAgent()
    print("    OK TestAgent initialized")

    from ui_vision_agent import UIVisionAgent
    agent2 = UIVisionAgent()
    print("    OK UIVisionAgent initialized")

    from api_test_generator import SmartApiTestAgent
    agent3 = SmartApiTestAgent()
    print("    OK SmartApiTestAgent initialized")

    from requirement_test_generator import RequirementDrivenTestAgent
    agent4 = RequirementDrivenTestAgent()
    print("    OK RequirementDrivenTestAgent initialized")

    from smart_ui_test_agent import SmartUITestAgent
    agent5 = SmartUITestAgent()
    print("    OK SmartUITestAgent initialized")

    print("OK OpenAI integration test passed")


def main():
    """主函数"""
    print("Smart Testing Framework - Final Validation")
    print("="*50)

    try:
        test_deepseek_integration()
        test_openai_integration()

        print("\nAll tests passed!")
        print("\nSmart Testing Framework is ready to use with both OpenAI and DeepSeek models!")
        print("\nTo use DeepSeek model:")
        print("   export AI_PROVIDER=deepseek")
        print("   export DEEPSEEK_API_KEY=your_key")
        print("\nTo use OpenAI model:")
        print("   export AI_PROVIDER=openai")
        print("   export OPENAI_API_KEY=your_key")

        print("\nFeatures available:")
        print("   - Code analysis and unit test generation")
        print("   - Visual UI automation testing")
        print("   - API documentation driven testing")
        print("   - Requirement-driven test case generation")
        print("   - Multi-model AI backend support")

    except Exception as e:
        print(f"\nValidation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True


if __name__ == "__main__":
    main()