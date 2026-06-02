#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
智能测试框架使用指南
"""

import os

def show_features():
    """显示框架特性"""
    print("SMART TESTING FRAMEWORK FEATURES:")
    print("   - Code analysis and unit test generation")
    print("   - Visual UI automation testing")
    print("   - API documentation driven testing")
    print("   - Requirement-driven test case generation")
    print("   - Multi-AI model support (OpenAI & DeepSeek)")

def show_configuration():
    """显示当前配置"""
    from config import Config
    print(f"CURRENT CONFIGURATION:")
    print(f"   - AI Provider: {Config.AI_PROVIDER}")
    if Config.AI_PROVIDER == "deepseek":
        print(f"   - Model Name: {Config.DEEPSEEK_MODEL_NAME}")
        print(f"   - API Key Set: {bool(Config.DEEPSEEK_API_KEY)}")
    else:
        print(f"   - Model Name: {Config.MODEL_NAME}")
        print(f"   - API Key Set: {bool(Config.OPENAI_API_KEY)}")

def show_usage():
    """显示使用方法"""
    print("USAGE INSTRUCTIONS:")
    print("   1. Switch AI providers by setting environment variable:")
    print("      - For OpenAI: export AI_PROVIDER=openai")
    print("      - For DeepSeek: export AI_PROVIDER=deepseek")
    print("")
    print("   2. Set the corresponding API key:")
    print("      - For OpenAI: export OPENAI_API_KEY=your_key")
    print("      - For DeepSeek: export DEEPSEEK_API_KEY=your_key")
    print("")
    print("   3. Use in your Python code:")
    print("      from smart_ui_test_agent import SmartUITestAgent")
    print("      agent = SmartUITestAgent()")
    print("")
    print("   4. Example with sample code:")
    print("      sample_code = 'def hello(): return \"world\"'")
    print("      result = agent.test_agent.analyze_and_generate_tests(sample_code)")

def demo_deepseek():
    """演示DeepSeek模式"""
    print("DEMONSTRATING DEEPSEEK MODE:")

    # Set environment to DeepSeek
    os.environ['AI_PROVIDER'] = 'deepseek'

    # Import and create agent
    from smart_ui_test_agent import SmartUITestAgent
    from config import Config

    agent = SmartUITestAgent()
    print(f"   - Smart agent initialized with {Config.AI_PROVIDER} provider")
    print(f"   - Ready to use {Config.DEEPSEEK_MODEL_NAME} model")

    return agent

def demo_openai():
    """演示OpenAI模式（仅配置）"""
    print("OPENAI MODE CONFIGURATION:")
    print("   - Set AI_PROVIDER=openai to use OpenAI models")
    print("   - Remember to set OPENAI_API_KEY with your actual key")
    print("   - Both providers share the same interface")

def main():
    print("SMART TESTING FRAMEWORK STARTUP GUIDE")
    print("="*60)

    show_features()
    show_configuration()
    show_usage()

    # Demonstrate DeepSeek mode
    agent = demo_deepseek()

    # Show OpenAI info
    demo_openai()

    print(f"\nFRAMEWORK IS READY FOR AUTOMATED TESTING!")
    print(f"   The system can seamlessly switch between AI providers")
    print(f"   based on your environment configuration.")


if __name__ == "__main__":
    main()