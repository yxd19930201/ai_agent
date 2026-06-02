#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
智能测试框架启动和使用指南
"""

import os
from smart_ui_test_agent import SmartUITestAgent

def main():
    print("SMART TESTING FRAMEWORK LAUNCHED SUCCESSFULLY!")
    print("="*50)

    print("\nFEATURES AVAILABLE:")
    print("   - Code analysis and unit test generation")
    print("   - Visual UI automation testing")
    print("   - API documentation driven testing")
    print("   - Requirement-driven test case generation")

    print("\nCURRENT CONFIGURATION:")
    from config import Config
    print(f"   - AI Provider: {Config.AI_PROVIDER}")
    print(f"   - Model Name: {Config.DEEPSEEK_MODEL_NAME if Config.AI_PROVIDER == 'deepseek' else Config.MODEL_NAME}")

    print("\nUSAGE METHODS:")
    print("   1. Set environment variable to select AI provider:")
    print("      - For OpenAI: export AI_PROVIDER=openai")
    print("      - For DeepSeek: export AI_PROVIDER=deepseek")
    print("")
    print("   2. Set corresponding API key:")
    print("      - For OpenAI: export OPENAI_API_KEY=your_key")
    print("      - For DeepSeek: export DEEPSEEK_API_KEY=your_key")
    print("")
    print("   3. Use agents in your code:")
    print("      from smart_ui_test_agent import SmartUITestAgent")
    print("      agent = SmartUITestAgent()")

    print("\nMULTI-MODEL SUPPORT ACTIVATED:")
    print("   - Default uses preset DeepSeek API key")
    print("   - Can switch to OpenAI or other models anytime")

    print("\nINITIALIZING SMART AGENT...")

    # Initialize the agent to demonstrate it works
    agent = SmartUITestAgent()
    print("   OK - Smart agent initialized successfully")

    print("\nREADY TO PERFORM AUTOMATED TESTING!")

if __name__ == "__main__":
    main()