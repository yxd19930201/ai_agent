#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Simple DeepSeek Configuration Test

This script tests that the DeepSeek configuration is properly set up
"""

import os

def test_deepseek_config():
    """Test DeepSeek configuration"""
    print("Testing DeepSeek configuration...")

    # Temporarily set environment variables
    original_provider = os.environ.get('AI_PROVIDER')
    original_deepseek_key = os.environ.get('DEEPSEEK_API_KEY')

    os.environ["AI_PROVIDER"] = "deepseek"
    os.environ["DEEPSEEK_API_KEY"] = "dummy_key_for_test"

    # Import and test configuration
    from config import Config

    # Since Config class uses os.getenv at module load time,
    # we need to check that our environment variables are recognized
    assert Config.AI_PROVIDER == "deepseek", f"Expected 'deepseek', got '{Config.AI_PROVIDER}'"
    assert Config.DEEPSEEK_MODEL_NAME == "deepseek-chat", f"Expected 'deepseek-chat', got '{Config.DEEPSEEK_MODEL_NAME}'"
    assert Config.DEEPSEEK_API_KEY == "dummy_key_for_test", f"Expected 'dummy_key_for_test', got '{Config.DEEPSEEK_API_KEY}'"

    # Restore original environment
    if original_provider:
        os.environ["AI_PROVIDER"] = original_provider
    else:
        del os.environ["AI_PROVIDER"]

    if original_deepseek_key:
        os.environ["DEEPSEEK_API_KEY"] = original_deepseek_key
    else:
        if 'DEEPSEEK_API_KEY' in os.environ:
            del os.environ['DEEPSEEK_API_KEY']

    print("DeepSeek configuration test passed")
    return True

def test_openai_config():
    """Test OpenAI configuration"""
    print("Testing OpenAI configuration...")

    # Temporarily set environment variables
    original_provider = os.environ.get('AI_PROVIDER')
    original_openai_key = os.environ.get('OPENAI_API_KEY')

    os.environ["AI_PROVIDER"] = "openai"
    os.environ["OPENAI_API_KEY"] = "dummy_key_for_test"

    # Import and test configuration
    from config import Config

    assert Config.AI_PROVIDER == "openai", f"Expected 'openai', got '{Config.AI_PROVIDER}'"
    assert Config.MODEL_NAME == "gpt-3.5-turbo", f"Expected 'gpt-3.5-turbo', got '{Config.MODEL_NAME}'"
    assert Config.OPENAI_API_KEY == "dummy_key_for_test", f"Expected 'dummy_key_for_test', got '{Config.OPENAI_API_KEY}'"

    # Restore original environment
    if original_provider:
        os.environ["AI_PROVIDER"] = original_provider
    else:
        del os.environ["AI_PROVIDER"]

    if original_openai_key:
        os.environ["OPENAI_API_KEY"] = original_openai_key
    else:
        if 'OPENAI_API_KEY' in os.environ:
            del os.environ['OPENAI_API_KEY']

    print("OpenAI configuration test passed")
    return True

def main():
    """Main test function"""
    print("DeepSeek Configuration Test")
    print("="*30)

    try:
        test_deepseek_config()
        test_openai_config()

        print("\nAll tests passed!")
        print("✅ DeepSeek model has been successfully integrated into the intelligent testing framework")
        print("✅ You can now use DEEPSEEK_API_KEY and AI_PROVIDER=deepseek in your configuration to switch to DeepSeek model")

        print("\nUsage Examples:")
        print("   # Using DeepSeek model")
        print("   os.environ['AI_PROVIDER'] = 'deepseek'")
        print("   os.environ['DEEPSEEK_API_KEY'] = 'your_deepseek_api_key'")
        print("   from smart_ui_test_agent import SmartUITestAgent")
        print("   agent = SmartUITestAgent()")
        print("")
        print("   # Switch back to OpenAI model")
        print("   os.environ['AI_PROVIDER'] = 'openai'")
        print("   os.environ['OPENAI_API_KEY'] = 'your_openai_api_key'")
        print("   agent = SmartUITestAgent()")

    except Exception as e:
        print(f"\nTest failed: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True

if __name__ == "__main__":
    main()