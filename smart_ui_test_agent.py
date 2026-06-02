# 智能UI自动化测试主程序

import os
import sys
from pathlib import Path
from typing import Dict, List, Any

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from test_agent import TestAgent
from ui_vision_agent import UIVisionAgent, ElementInfo, ActionStep
from ui_automation_executor import UIAutomationExecutor
from api_test_generator import SmartApiTestAgent
from requirement_test_generator import RequirementDrivenTestAgent, TestCase
from config import Config

class SmartUITestAgent:
    """智能UI测试代理 - 整合所有功能"""

    def __init__(self, api_key: str = None):
        self.config = Config

        # 验证配置
        Config.validate()

        self.test_agent = TestAgent(api_key)
        self.ui_vision_agent = UIVisionAgent(api_key)
        self.api_test_agent = SmartApiTestAgent(api_key)
        self.requirement_test_agent = RequirementDrivenTestAgent(api_key)
        self.executor = UIAutomationExecutor()


    def analyze_frontend_and_generate_automation(self,
                                               screenshot_path: str,
                                               frontend_url: str,
                                               target_action: str = None,
                                               auto_execute: bool = False) -> Dict[str, Any]:
        """
        分析前端并生成自动化测试

        Args:
            screenshot_path: 截图路径
            frontend_url: 前端URL
            target_action: 目标操作描述
            auto_execute: 是否自动执行生成的测试

        Returns:
            包含分析结果、生成的步骤和执行结果的字典
        """
        print(f"开始分析: {frontend_url}")
        print(f"使用截图: {screenshot_path}")
        if target_action:
            print(f"目标操作: {target_action}")
        print("-" * 50)

        # 1. 生成UI自动化步骤
        print("步骤1: 从截图和URL生成UI自动化步骤...")
        automation_steps = self.ui_vision_agent.generate_ui_automation_from_screenshot(
            screenshot_path=screenshot_path,
            frontend_url=frontend_url,
            target_action=target_action
        )

        print(f"✓ 生成了 {len(automation_steps)} 个自动化步骤")
        for i, step in enumerate(automation_steps):
            print(f"  {i+1}. {step.description}")

        # 2. 如果要求自动执行，则执行测试
        execution_results = None
        if auto_execute and automation_steps:
            print("\n步骤2: 执行UI自动化测试...")

            # 转换步骤格式以兼容执行器
            step_dicts = []
            for step in automation_steps:
                step_dict = {
                    'action_type': step.action_type,
                    'element_locator': step.element_locator,
                    'element_type': step.element_type,
                    'action_params': step.action_params,
                    'description': step.description
                }
                step_dicts.append(step_dict)

            try:
                execution_results = self.executor.execute_automation_steps(
                    steps=step_dicts,
                    base_url=frontend_url
                )

                print(f"✓ 执行完成，{len(execution_results)} 个步骤")
                for i, result in enumerate(execution_results):
                    status = "✓" if result['success'] else "✗"
                    print(f"  {status} 步骤 {i+1}: {result['step']['description']}")
                    if not result['success']:
                        print(f"    错误: {result['message']}")

            except Exception as e:
                print(f"✗ 执行过程中出现错误: {e}")

        # 3. 返回完整结果
        return {
            'frontend_url': frontend_url,
            'screenshot_path': screenshot_path,
            'target_action': target_action,
            'automation_steps': automation_steps,
            'execution_results': execution_results,
            'summary': {
                'total_steps': len(automation_steps),
                'executed_steps': len(execution_results) if execution_results else 0,
                'successful_executions': sum(1 for r in execution_results if r['success']) if execution_results else 0
            }
        }

    def generate_api_tests_from_documentation(self,
                                           api_doc: str,
                                           doc_format: str = 'auto',
                                           base_url: str = "http://localhost:8000") -> Dict[str, Any]:
        """
        根据API文档生成自动化测试

        Args:
            api_doc: API文档内容
            doc_format: 文档格式 ('json', 'yaml', 'openapi', 'swagger', 'auto')
            base_url: API基础URL

        Returns:
            包含生成的测试代码和相关信息的字典
        """
        print(f"开始分析API文档并生成测试代码...")
        print(f"文档格式: {doc_format}")
        print(f"基础URL: {base_url}")
        print("-" * 50)

        try:
            # 生成API测试
            result = self.api_test_agent.generate_api_tests(
                api_doc=api_doc,
                doc_format=doc_format,
                base_url=base_url
            )

            print(f"OK Generated API test code")
            print(f"OK Parsed {result['summary']['total_endpoints']} API endpoints")

            return result
        except Exception as e:
            print(f"ERROR Generating API tests: {e}")
            return {
                'test_code': '',
                'endpoints': [],
                'summary': {},
                'error': str(e)
            }

    def generate_test_cases_from_requirement(self,
                                          requirement: str,
                                          req_type: str = "text",
                                          image_data: str = "") -> List[TestCase]:
        """
        根据需求描述生成测试用例

        Args:
            requirement: 需求描述（文本或图片路径）
            req_type: 需求类型 ("text" 或 "image")
            image_data: base64编码的图片数据（当req_type为image时使用）

        Returns:
            生成的测试用例列表
        """
        print(f"开始根据{'文本' if req_type == 'text' else '图片'}需求生成测试用例...")

        try:
            test_cases = self.requirement_test_agent.generate_test_cases(
                requirement,
                req_type,
                image_data
            )

            print(f"OK Generated {len(test_cases)} test cases")
            for i, tc in enumerate(test_cases):
                print(f"  {i+1}. {tc.title} (Priority: {tc.priority})")

            return test_cases

        except Exception as e:
            print(f"ERROR Generating test cases: {e}")
            return []

    def execute_test_case(self, test_case: TestCase) -> Dict[str, Any]:
        """
        执行单个测试用例

        Args:
            test_case: 要执行的测试用例

        Returns:
            执行结果
        """
        try:
            result = self.requirement_test_agent.execute_test_case(test_case)
            return result
        except Exception as e:
            print(f"✗ 执行测试用例时出现错误: {e}")
            return {'error': str(e)}

    def modify_test_case(self, test_case: TestCase, modifications: Dict[str, Any]) -> TestCase:
        """
        修改测试用例

        Args:
            test_case: 原始测试用例
            modifications: 修改内容

        Returns:
            修改后的测试用例
        """
        try:
            modified_case = self.requirement_test_agent.modify_test_case(
                test_case,
                modifications
            )
            print(f"✓ 测试用例 {test_case.id} 已修改")
            return modified_case
        except Exception as e:
            print(f"✗ 修改测试用例时出现错误: {e}")
            return test_case

    def save_test_cases(self, test_cases: List[TestCase], filepath: str):
        """
        保存测试用例到文件

        Args:
            test_cases: 测试用例列表
            filepath: 保存路径
        """
        try:
            self.requirement_test_agent.save_test_cases(test_cases, filepath)
            print(f"✓ 测试用例已保存到 {filepath}")
        except Exception as e:
            print(f"✗ 保存测试用例时出现错误: {e}")

    def load_test_cases(self, filepath: str) -> List[TestCase]:
        """
        从文件加载测试用例

        Args:
            filepath: 文件路径

        Returns:
            测试用例列表
        """
        try:
            test_cases = self.requirement_test_agent.load_test_cases(filepath)
            print(f"✓ 从 {filepath} 加载了 {len(test_cases)} 个测试用例")
            return test_cases
        except Exception as e:
            print(f"✗ 加载测试用例时出现错误: {e}")
            return []

    def generate_visual_test_cases(self,
                                 screenshot_path: str,
                                 frontend_url: str,
                                 test_scenarios: List[str]) -> Dict[str, Any]:
        """
        为多个测试场景生成UI自动化测试

        Args:
            screenshot_path: 截图路径
            frontend_url: 前端URL
            test_scenarios: 测试场景列表

        Returns:
            包含所有场景结果的字典
        """
        results = {
            'frontend_url': frontend_url,
            'screenshot_path': screenshot_path,
            'scenarios': {}
        }

        for scenario in test_scenarios:
            print(f"\n处理测试场景: {scenario}")
            scenario_result = self.analyze_frontend_and_generate_automation(
                screenshot_path=screenshot_path,
                frontend_url=frontend_url,
                target_action=scenario,
                auto_execute=False  # 不自动执行，只生成步骤
            )
            results['scenarios'][scenario] = scenario_result

        return results

    def close(self):
        """清理资源"""
        self.executor.close_driver()

def main():
    """主函数 - 演示智能UI测试代理的使用"""

    # 检查API密钥配置
    if not Config.OPENAI_API_KEY or Config.OPENAI_API_KEY == "your_openai_api_key_here":
        print("错误: 未配置OpenAI API密钥")
        print("请按以下步骤设置:")
        print("1. 复制 .env.example 到 .env")
        print("2. 编辑 .env 文件，填入真实的API密钥")
        print("3. 重新运行此脚本")
        return

    print("=== 智能UI自动化测试代理 ===\n")

    try:
        # 初始化智能UI测试代理
        agent = SmartUITestAgent(Config.OPENAI_API_KEY)

        print("✓ 智能UI测试代理初始化成功\n")

        # 这里是一个使用示例（需要实际的截图文件和URL）
        print("使用示例（请替换成实际文件路径和URL）:")
        print("result = agent.analyze_frontend_and_generate_automation(")
        print("    screenshot_path='path/to/your/screenshot.png',")
        print("    frontend_url='https://example.com',")
        print("    target_action='点击登录按钮并输入用户名密码',")
        print("    auto_execute=False")
        print(")")
        print("\n高级使用示例:")
        print("scenarios = ['用户登录', '商品搜索', '添加购物车']")
        print("results = agent.generate_visual_test_cases(")
        print("    screenshot_path='path/to/your/screenshot.png',")
        print("    frontend_url='https://shop.example.com',")
        print("    test_scenarios=scenarios")
        print(")")

    except Exception as e:
        print(f"初始化失败: {e}")
        print("请确保已安装所有依赖: pip install -r requirements.txt")

if __name__ == "__main__":
    main()