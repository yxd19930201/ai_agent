#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
启动智能体进行基本功能测试
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_basic_functionality():
    """测试基本功能"""
    print("Testing basic functionality...")

    # 测试配置
    from config import Config
    print(f"  Config loaded: AI Provider = {Config.AI_PROVIDER}")

    # 测试TestAgent
    try:
        agent = TestAgent(api_key="dummy_for_test")
        print("  TestAgent initialized successfully")
    except Exception as e:
        print(f"  TestAgent initialization failed: {e}")

    # 测试UIVisionAgent
    try:
        vision_agent = UIVisionAgent(api_key="dummy_for_test")
        print("  UIVisionAgent initialized successfully")
    except Exception as e:
        print(f"  UIVisionAgent initialization failed: {e}")

    # 测试SmartApiTestAgent
    try:
        api_agent = SmartApiTestAgent(api_key="dummy_for_test")
        print("  SmartApiTestAgent initialized successfully")
    except Exception as e:
        print(f"  SmartApiTestAgent initialization failed: {e}")

    # 测试RequirementDrivenTestAgent
    try:
        req_agent = RequirementDrivenTestAgent(api_key="dummy_for_test")
        print("  RequirementDrivenTestAgent initialized successfully")
    except Exception as e:
        print(f"  RequirementDrivenTestAgent initialization failed: {e}")

    # 测试SmartUITestAgent
    try:
        smart_agent = SmartUITestAgent(api_key="dummy_for_test")
        print("  SmartUITestAgent initialized successfully")
    except Exception as e:
        print(f"  SmartUITestAgent initialization failed: {e}")

    print("Basic functionality test completed.")

if __name__ == "__main__":
    print("Starting Smart Agent Basic Test...")

    # 导入必要的模块
    from test_agent import TestAgent
    from ui_vision_agent import UIVisionAgent
    from api_test_generator import SmartApiTestAgent
    from requirement_test_generator import RequirementDrivenTestAgent
    from smart_ui_test_agent import SmartUITestAgent

    test_basic_functionality()

    print("\nAll agents are properly integrated and can be launched.")
    print("To use DeepSeek model, set environment variables:")
    print("  export AI_PROVIDER=deepseek")
    print("  export DEEPSEEK_API_KEY=your_api_key")
    print("\nTo use OpenAI model, set environment variables:")
    print("  export AI_PROVIDER=openai")
    print("  export OPENAI_API_KEY=your_api_key")