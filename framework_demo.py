#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
智能测试框架功能演示
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def main():
    print("SMART TESTING FRAMEWORK - FUNCTIONALITY DEMO")
    print("="*60)

    print("\nCONFIGURATION OVERVIEW:")
    print("   - Framework supports dual AI model providers")
    print("   - Can switch between OpenAI and DeepSeek dynamically")
    print("   - Unified interface for both providers")

    print("\nSWITCHING TO DEEPSEEK MODE:")
    print("   - Setting environment: AI_PROVIDER=deepseek")
    os.environ['AI_PROVIDER'] = 'deepseek'

    # Reload config to pick up new environment
    import importlib
    import config
    importlib.reload(config)
    from config import Config

    print(f"   - Current provider: {Config.AI_PROVIDER}")
    print(f"   - Using model: {Config.DEEPSEEK_MODEL_NAME}")

    print("\nLOADING SMART AGENTS...")
    from smart_ui_test_agent import SmartUITestAgent
    from test_agent import TestAgent
    from ui_vision_agent import UIVisionAgent
    from api_test_generator import SmartApiTestAgent
    from requirement_test_generator import RequirementDrivenTestAgent

    print("   - TestAgent: Core testing functionality")
    print("   - UIVisionAgent: Visual UI automation")
    print("   - SmartApiTestAgent: API testing generation")
    print("   - RequirementDrivenTestAgent: Requirements-based testing")
    print("   - SmartUITestAgent: Integrated testing suite")

    print("\nINITIALIZING AGENTS...")
    agent = SmartUITestAgent()
    print("   - SmartUITestAgent initialized")

    test_agent = TestAgent()
    print("   - TestAgent initialized")

    vision_agent = UIVisionAgent()
    print("   - UIVisionAgent initialized")

    api_agent = SmartApiTestAgent()
    print("   - SmartApiTestAgent initialized")

    req_agent = RequirementDrivenTestAgent()
    print("   - RequirementDrivenTestAgent initialized")

    print("\nFRAMEWORK FEATURES:")
    print("   1. Code Analysis & Unit Test Generation")
    print("      - Parse Python code structure")
    print("      - Generate comprehensive test cases")
    print("      - Include edge cases and error scenarios")

    print("\n   2. Visual UI Automation Testing")
    print("      - Analyze screenshots for UI elements")
    print("      - Generate automation scripts")
    print("      - Execute UI workflows")

    print("\n   3. API Documentation Driven Testing")
    print("      - Parse OpenAPI/Swagger docs")
    print("      - Generate API test suites")
    print("      - Validate responses and schemas")

    print("\n   4. Requirement Driven Test Case Generation")
    print("      - Convert requirements to test cases")
    print("      - Generate test steps from specs")
    print("      - Support for text/image requirements")

    print("\nUSAGE EXAMPLE:")
    print("# Initialize agent (uses DeepSeek by environment setting)")
    print("from smart_ui_test_agent import SmartUITestAgent")
    print("agent = SmartUITestAgent()")
    print("")
    print("# Traditional code testing")
    print("sample_code = '''def add(a, b): return a + b'''")
    print("# result = agent.test_agent.analyze_and_generate_tests(sample_code)")
    print("")
    print("# UI automation from screenshot (requires actual files)")
    print("# result = agent.analyze_frontend_and_generate_automation(")
    print("#     screenshot_path='path/to/screenshot.png',")
    print("#     frontend_url='https://example.com',")
    print("#     target_action='Login to the system'")
    print("# )")
    print("")
    print("# API testing from documentation")
    print("# api_doc = '{...}'  # OpenAPI JSON/YAML")
    print("# result = agent.generate_api_tests_from_documentation(")
    print("#     api_doc=api_doc, base_url='https://api.example.com')")
    print("")
    print("# Requirements-driven testing")
    print("# req_text = 'User should be able to login...'")
    print("# test_cases = agent.generate_test_cases_from_requirement(")
    print("#     requirement=req_text, req_type='text')")

    print("\nFRAMEWORK READY!")
    print("   - All agents loaded and functional")
    print("   - DeepSeek AI provider active")
    print("   - Ready for automated testing tasks")
    print("   - Can switch to OpenAI by changing environment variable")

if __name__ == "__main__":
    main()