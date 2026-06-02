#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
智能测试框架 - 快速启动指南
"""

def quick_start():
    print("********************************************************************************")
    print("*                                                                              *")
    print("*                    SMART TESTING FRAMEWORK - QUICK START                     *")
    print("*                                                                              *")
    print("********************************************************************************")
    print()
    print("CONGRATULATIONS! The Smart Testing Framework with dual AI model support")
    print("has been successfully installed and configured.")
    print()
    print("KEY FEATURES:")
    print("  - Code analysis and unit test generation")
    print("  - Visual UI automation testing")
    print("  - API documentation driven testing")
    print("  - Requirement-driven test case generation")
    print("  - Multi-model AI support (OpenAI & DeepSeek)")
    print()
    print("CONFIGURATION:")
    print("  - Current AI Provider: DeepSeek (with preset API key)")
    print("  - Default Model: deepseek-chat")
    print("  - Ready for immediate testing")
    print()
    print("HOW TO SWITCH AI PROVIDERS:")
    print()
    print("  FOR DEEPSEEK:")
    print("    export AI_PROVIDER=deepseek")
    print("    export DEEPSEEK_API_KEY=your_actual_api_key")
    print()
    print("  FOR OPENAI:")
    print("    export AI_PROVIDER=openai")
    print("    export OPENAI_API_KEY=your_actual_api_key")
    print()
    print("QUICK TEST:")
    print("  from smart_ui_test_agent import SmartUITestAgent")
    print("  agent = SmartUITestAgent()  # Automatically uses configured provider")
    print()
    print("********************************************************************************")
    print("The framework is ready for automated testing with your preferred AI model!")
    print("********************************************************************************")

if __name__ == "__main__":
    quick_start()