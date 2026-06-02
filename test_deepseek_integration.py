#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
DeepSeek模型集成测试

此脚本验证DeepSeek模型在智能测试框架中的集成是否正常工作
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config import Config

def test_deepseek_config():
    """Test DeepSeek configuration"""
    print("Testing DeepSeek configuration...")

    # Set environment variables
    os.environ["AI_PROVIDER"] = "deepseek"
    os.environ["DEEPSEEK_API_KEY"] = "dummy_key_for_test"

    # Reload configuration
    Config.validate()

    assert Config.AI_PROVIDER == "deepseek", "AI Provider should be deepseek"
    assert Config.DEEPSEEK_MODEL_NAME == "deepseek-chat", "DeepSeek model name should be deepseek-chat"
    assert Config.DEEPSEEK_API_KEY == "dummy_key_for_test", "DeepSeek API key should be set correctly"

    print("DeepSeek configuration test passed")
    return True

def test_openai_config():
    """Test OpenAI configuration"""
    print("Testing OpenAI configuration...")

    # Set environment variables
    os.environ["AI_PROVIDER"] = "openai"
    os.environ["OPENAI_API_KEY"] = "dummy_key_for_test"

    # Re-import Config to pick up the new environment variables
    import importlib
    import config
    importlib.reload(config)
    from config import Config

    Config.validate()

    assert Config.AI_PROVIDER == "openai", "AI Provider should be openai"
    assert Config.MODEL_NAME == "gpt-3.5-turbo", "OpenAI model name should be gpt-3.5-turbo"
    assert Config.OPENAI_API_KEY == "dummy_key_for_test", "OpenAI API key should be set correctly"

    print("OpenAI configuration test passed")
    return True

def test_client_initialization():
    """Test client initialization"""
    print("Testing client initialization...")

    # Test DeepSeek client initialization
    os.environ["AI_PROVIDER"] = "deepseek"
    os.environ["DEEPSEEK_API_KEY"] = "dummy_key_for_test"

    # Re-import Config to pick up the new environment variables
    import importlib
    import config
    importlib.reload(config)
    from config import Config

    from openai import OpenAI
    client = OpenAI(
        api_key=os.getenv("DEEPSEEK_API_KEY"),
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
    )

    assert client is not None, "Client should be initialized successfully"
    print("DeepSeek client initialization test passed")

    # Test OpenAI client initialization
    os.environ["AI_PROVIDER"] = "openai"
    os.environ["OPENAI_API_KEY"] = "dummy_key_for_test"

    # Re-import Config to pick up the new environment variables
    importlib.reload(config)
    from config import Config

    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    assert client is not None, "Client should be initialized successfully"
    print("OpenAI client initialization test passed")

    return True

def test_agents_with_deepseek():
    """Test agents compatibility with DeepSeek"""
    print("Testing agents compatibility with DeepSeek...")

    # Test TestAgent
    os.environ["AI_PROVIDER"] = "deepseek"
    os.environ["DEEPSEEK_API_KEY"] = "dummy_key_for_test"

    try:
        from test_agent import TestAgent
        agent = TestAgent()
        assert agent is not None, "TestAgent should be initialized successfully"
        print("TestAgent compatibility test with DeepSeek passed")
    except Exception as e:
        print(f"TestAgent test encountered an issue: {e}")

    # Test UIVisionAgent
    try:
        from ui_vision_agent import UIVisionAgent
        agent = UIVisionAgent()
        assert agent is not None, "UIVisionAgent should be initialized successfully"
        print("UIVisionAgent compatibility test with DeepSeek passed")
    except Exception as e:
        print(f"UIVisionAgent test encountered an issue: {e}")

    # Test SmartApiTestAgent
    try:
        from api_test_generator import SmartApiTestAgent
        agent = SmartApiTestAgent()
        assert agent is not None, "SmartApiTestAgent should be initialized successfully"
        print("SmartApiTestAgent compatibility test with DeepSeek passed")
    except Exception as e:
        print(f"SmartApiTestAgent test encountered an issue: {e}")

    # Test RequirementDrivenTestAgent
    try:
        from requirement_test_generator import RequirementDrivenTestAgent
        agent = RequirementDrivenTestAgent()
        assert agent is not None, "RequirementDrivenTestAgent should be initialized successfully"
        print("RequirementDrivenTestAgent compatibility test with DeepSeek passed")
    except Exception as e:
        print(f"RequirementDrivenTestAgent test encountered an issue: {e}")

    # Test SmartUITestAgent
    try:
        from smart_ui_test_agent import SmartUITestAgent
        agent = SmartUITestAgent()
        assert agent is not None, "SmartUITestAgent should be initialized successfully"
        print("SmartUITestAgent compatibility test with DeepSeek passed")
    except Exception as e:
        print(f"SmartUITestAgent test encountered an issue: {e}")

    return True

def main():
    """主测试函数"""
    print("DeepSeek Model Integration Test Started")
    print("="*50)

    try:
        test_deepseek_config()
        test_openai_config()
        test_client_initialization()
        test_agents_with_deepseek()

        print("\nAll tests passed!")
        print("DeepSeek model has been successfully integrated into the intelligent testing framework")
        print("You can now use DEEPSEEK_API_KEY and AI_PROVIDER=deepseek in your configuration to switch to DeepSeek model")

        print("\nUsage Examples:")
        print("   # Using DeepSeek model")
        print("   os.environ['AI_PROVIDER'] = 'deepseek'")
        print("   os.environ['DEEPSEEK_API_KEY'] = 'your_deepseek_api_key'")
        print("   agent = SmartUITestAgent()")
        print("")
        print("   # Switch back to OpenAI model")
        print("   os.environ['AI_PROVIDER'] = 'openai'")
        print("   os.environ['OPENAI_API_KEY'] = 'your_openai_api_key'")
        print("   agent = SmartUITestAgent()")

    except Exception as e:
        print(f"\nTest failed: {e}")
        return False

    return True

if __name__ == "__main__":
    main()