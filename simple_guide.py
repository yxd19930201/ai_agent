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

def show_usage():
    """显示使用方法"""
    print("\nUSAGE INSTRUCTIONS:")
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

def show_deepseek_demo():
    """演示如何使用DeepSeek模式"""
    print("\nTO USE DEEPSEEK MODE:")
    print("   - Set environment: AI_PROVIDER=deepseek")
    print("   - The system will use DeepSeek model with the preset API key")
    print("   - No need to set a custom API key if using the preset one")

def show_openai_demo():
    """演示如何使用OpenAI模式"""
    print("\nTO USE OPENAI MODE:")
    print("   - Set environment: AI_PROVIDER=openai")
    print("   - Set your OpenAI API key: OPENAI_API_KEY=your_actual_key")
    print("   - The system will use OpenAI model")

def show_current_config():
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

def main():
    print("SMART TESTING FRAMEWORK STARTUP GUIDE")
    print("="*60)

    show_features()
    show_current_config()
    show_usage()
    show_deepseek_demo()
    show_openai_demo()

    print(f"\nFRAMEWORK IS READY FOR AUTOMATED TESTING!")
    print(f"The system can seamlessly switch between AI providers")
    print(f"based on your environment configuration.")
    print(f"\nFor immediate testing with DeepSeek:")
    print(f"   set AI_PROVIDER=deepseek in your environment")


if __name__ == "__main__":
    main()