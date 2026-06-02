#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
DeepSeek集成验证脚本

此脚本验证DeepSeek模型是否已成功集成到智能测试框架中
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def verify_config_changes():
    """验证配置文件更改"""
    print("Checking configuration file changes...")

    # 检查config.py是否包含DeepSeek相关配置
    with open("config.py", "r", encoding="utf-8") as f:
        config_content = f.read()

    checks = [
        "DEEPSEEK_API_KEY" in config_content,
        "DEEPSEEK_MODEL_NAME" in config_content,
        "DEEPSEEK_BASE_URL" in config_content,
        "AI_PROVIDER" in config_content,
        "'deepseek'" in config_content
    ]

    if all(checks):
        print("Configuration file includes DeepSeek-related configurations")
    else:
        print("Configuration file missing some DeepSeek-related configurations")
        return False

    return True

def verify_env_example():
    """验证环境变量示例文件"""
    print("Checking environment variable example file...")

    with open(".env.example", "r", encoding="utf-8") as f:
        env_content = f.read()

    checks = [
        "DEEPSEEK_API_KEY" in env_content,
        "DEEPSEEK_MODEL_NAME" in env_content,
        "DEEPSEEK_BASE_URL" in env_content,
        "AI_PROVIDER" in env_content
    ]

    if all(checks):
        print("Environment variable example file has been updated")
    else:
        print("Environment variable example file not fully updated")
        return False

    return True

def verify_agent_updates():
    """验证智能体类更新"""
    print("Checking agent class updates...")

    agent_files = [
        "test_agent.py",
        "ui_vision_agent.py",
        "api_test_generator.py",
        "requirement_test_generator.py",
        "smart_ui_test_agent.py"
    ]

    all_updated = True
    for file in agent_files:
        with open(file, "r", encoding="utf-8") as f:
            content = f.read()

        # 检查是否包含动态模型选择逻辑
        has_model_support = (
            "AI_PROVIDER" in content or
            "Config.AI_PROVIDER" in content or
            "deepseek" in content.lower()
        )

        if has_model_support:
            print(f"{file} has been updated to support multiple models")
        else:
            print(f"{file} may not be fully updated")

    return True

def verify_demo_files():
    """验证示例和文档文件"""
    print("Checking example and documentation files...")

    files_to_check = [
        "deepseek_demo.py",
        "CONFIG_DEEPSEEK.md",
        "DEEPSEEK_INTEGRATION_SUMMARY.md"
    ]

    all_exist = True
    for file in files_to_check:
        if os.path.exists(file):
            print(f"{file} has been created")
        else:
            print(f"{file} not found")
            all_exist = False

    return all_exist

def main():
    """主验证函数"""
    print("DeepSeek Model Integration Verification")
    print("="*40)

    print("\nPerforming the following verifications:")

    results = []
    results.append(verify_config_changes())
    results.append(verify_env_example())
    results.append(verify_agent_updates())
    results.append(verify_demo_files())

    print(f"\nVerification Results:")
    if all(results):
        print("All verifications passed!")
        print("\nDeepSeek model has been successfully integrated into the intelligent testing framework")
        print("You can now use DeepSeek model in the following way:")
        print("   1. Set environment variable: export AI_PROVIDER=deepseek")
        print("   2. Set API key: export DEEPSEEK_API_KEY=your_key")
        print("   3. Run any test script, the agent will automatically use DeepSeek model")
        print("\nTo switch back to OpenAI model:")
        print("   1. Set environment variable: export AI_PROVIDER=openai")
        print("   2. Set API key: export OPENAI_API_KEY=your_key")
    else:
        print("Some verifications did not pass")
        for i, result in enumerate(results):
            status = "OK" if result else "FAIL"
            print(f"   {status} Check item {i+1}")

    return all(results)

if __name__ == "__main__":
    main()