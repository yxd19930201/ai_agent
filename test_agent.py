# 软件测试智能体实现示例

import openai
try:
    from openai import OpenAI
except ImportError:
    from openai import OpenAI
import ast
import inspect
import pytest
import unittest
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import json
import os
from pathlib import Path
import cv2
from PIL import Image
import pytesseract
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import base64
import requests
from bs4 import BeautifulSoup
from config import Config

@dataclass
class TestCase:
    """测试用例数据类"""
    name: str
    description: str
    code: str
    priority: str = "medium"
    tags: List[str] = None

class CodeAnalyzer:
    """代码分析器"""

    def __init__(self):
        self.functions = []
        self.classes = []
        self.imports = []

    def analyze_python_code(self, code: str) -> Dict[str, Any]:
        """分析Python代码结构"""
        try:
            tree = ast.parse(code)
            analysis = {
                'functions': [],
                'classes': [],
                'imports': [],
                'docstrings': {},
                'complexity': 0
            }

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    func_info = {
                        'name': node.name,
                        'args': [arg.arg for arg in node.args.args],
                        'returns': self._get_return_annotation(node),
                        'docstring': ast.get_docstring(node)
                    }
                    analysis['functions'].append(func_info)

                elif isinstance(node, ast.ClassDef):
                    class_info = {
                        'name': node.name,
                        'methods': [n.name for n in node.body if isinstance(n, ast.FunctionDef)]
                    }
                    analysis['classes'].append(class_info)

                elif isinstance(node, ast.Import) or isinstance(node, ast.ImportFrom):
                    analysis['imports'].append(ast.unparse(node))

            # 计算圈复杂度（简单版本）
            analysis['complexity'] = len([n for n in ast.walk(tree) if isinstance(n, (ast.If, ast.While, ast.For, ast.Try))])

            return analysis
        except SyntaxError as e:
            return {'error': f'Syntax error: {str(e)}'}

    def _get_return_annotation(self, node):
        """获取函数返回值注解"""
        if hasattr(node, 'returns') and node.returns:
            return ast.unparse(node.returns)
        return None

class TestGenerator:
    """测试生成器"""

    def __init__(self, client, model_name="gpt-3.5-turbo"):
        self.client = client
        self.model_name = model_name
        self.analyzer = CodeAnalyzer()

    def generate_unit_tests(self, function_code: str, function_name: str) -> List[TestCase]:
        """为指定函数生成单元测试"""
        # 分析函数
        analysis = self.analyzer.analyze_python_code(function_code)

        # 使用AI生成测试用例
        prompt = f"""
        为以下Python函数生成全面的单元测试：
        ```python
        {function_code}
        ```

        函数信息：{json.dumps(analysis, indent=2)}

        请生成包含以下情况的测试用例：
        1. 正常输入情况
        2. 边界条件测试
        3. 异常输入处理
        4. 参数类型验证

        返回格式为Python代码，使用pytest风格。
        """

        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1000
        )

        test_code = response.choices[0].message.content

        # 解析AI生成的测试用例
        test_cases = self._parse_generated_tests(test_code, function_name)

        return test_cases

    def _parse_generated_tests(self, test_code: str, function_name: str) -> List[TestCase]:
        """解析AI生成的测试代码"""
        test_cases = []

        try:
            tree = ast.parse(test_code)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'):
                    test_case = TestCase(
                        name=node.name,
                        description=ast.get_docstring(node) or f"Test for {function_name}",
                        code=ast.unparse(node),
                        priority="medium",
                        tags=["auto-generated"]
                    )
                    test_cases.append(test_case)
        except SyntaxError:
            # 如果解析失败，将整个代码块作为一个测试
            test_cases.append(TestCase(
                name=f"test_{function_name}_auto",
                description=f"Auto-generated tests for {function_name}",
                code=test_code,
                priority="medium",
                tags=["auto-generated", "raw-response"]
            ))

        return test_cases

class TestExecutionEngine:
    """测试执行引擎"""

    def __init__(self):
        self.results = {}

    def execute_pytest(self, test_code: str, test_file_path: str = None) -> Dict[str, Any]:
        """执行pytest测试"""
        if test_file_path is None:
            # 创建临时测试文件
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(test_code)
                test_file_path = f.name

        try:
            # 执行测试并捕获结果
            import subprocess
            result = subprocess.run(
                ['python', '-m', 'pytest', test_file_path, '-v', '--tb=short'],
                capture_output=True,
                text=True,
                timeout=30
            )

            return {
                'returncode': result.returncode,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'passed': result.returncode == 0
            }
        except subprocess.TimeoutExpired:
            return {
                'returncode': -1,
                'stdout': '',
                'stderr': 'Test execution timed out',
                'passed': False
            }
        finally:
            # 清理临时文件
            if test_file_path and not test_file_path.startswith('/tmp'):
                try:
                    os.remove(test_file_path)
                except:
                    pass

    def execute_unittest(self, test_code: str) -> Dict[str, Any]:
        """执行unittest测试"""
        # 类似上面的实现
        pass

class TestAgent:
    """主测试智能体类"""

    def __init__(self, api_key: str = None):
        # 如果提供了api_key，将其作为OpenAI的key存储
        if api_key:
            # 创建配置实例并更新API_KEY
            import builtins
            if not hasattr(builtins, 'config_modified'):
                Config.OPENAI_API_KEY = api_key
                builtins.config_modified = True

        # 验证配置
        Config.validate()

        # 根据配置选择AI提供商
        if Config.AI_PROVIDER == "deepseek":
            from openai import OpenAI
            self.client = OpenAI(
                api_key=Config.DEEPSEEK_API_KEY,
                base_url=Config.DEEPSEEK_BASE_URL
            )
            self.model_name = Config.DEEPSEEK_MODEL_NAME
        else:  # 默认使用OpenAI
            from openai import OpenAI
            self.client = OpenAI(api_key=Config.OPENAI_API_KEY)
            self.model_name = Config.MODEL_NAME

        self.generator = TestGenerator(self.client, self.model_name)
        self.executor = TestExecutionEngine()
        self.knowledge_base = {}
        # 注意：UIVisionAgent需要单独更新以支持多模型

    def analyze_and_generate_tests(self, code: str, requirements: str = None) -> Dict[str, Any]:
        """分析代码并生成测试"""
        # 分析代码
        analyzer = CodeAnalyzer()
        analysis = analyzer.analyze_python_code(code)

        # 生成测试
        test_cases = []
        for func in analysis.get('functions', []):
            func_code = self._extract_function_code(code, func['name'])
            generated_tests = self.generator.generate_unit_tests(func_code, func['name'])
            test_cases.extend(generated_tests)

        return {
            'analysis': analysis,
            'test_cases': test_cases,
            'summary': f"Generated {len(test_cases)} test cases for {len(analysis.get('functions', []))} functions"
        }

    def generate_ui_automation_from_screenshot(self,
                                             screenshot_path: str,
                                             frontend_url: str,
                                             target_action: str = None) -> List[Dict[str, Any]]:
        """根据截图和前端链接生成UI自动化流程"""
        return self.ui_vision_agent.generate_ui_automation_from_screenshot(
            screenshot_path,
            frontend_url,
            target_action
        )

    def execute_and_report(self, test_cases: List[TestCase]) -> Dict[str, Any]:
        """执行测试并生成报告"""
        results = []

        for test_case in test_cases:
            result = self.executor.execute_pytest(test_case.code)
            results.append({
                'test_name': test_case.name,
                'result': result,
                'priority': test_case.priority
            })

        # 生成汇总报告
        passed_count = sum(1 for r in results if r['result']['passed'])
        total_count = len(results)

        report = {
            'total_tests': total_count,
            'passed_tests': passed_count,
            'failed_tests': total_count - passed_count,
            'success_rate': passed_count / total_count if total_count > 0 else 0,
            'detailed_results': results
        }

        return report

    def _extract_function_code(self, full_code: str, func_name: str) -> str:
        """从完整代码中提取特定函数的定义"""
        try:
            tree = ast.parse(full_code)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name == func_name:
                    # 获取函数及其周围的上下文
                    start_line = node.lineno - 1
                    end_line = getattr(node, 'end_lineno', start_line)  # Python 3.8+

                    lines = full_code.split('\n')
                    func_lines = lines[start_line:end_line+1]

                    return '\n'.join(func_lines)
        except:
            # 如果提取失败，返回原代码
            return full_code

        return full_code

# 使用示例
def example_usage():
    """使用示例"""
    # 初始化智能体
    # agent = TestAgent(api_key="your-api-key")

    # 示例函数
    sample_code = '''
def calculate_discount(price, discount_percent):
    """
    计算折扣后的价格
    :param price: 原价
    :param discount_percent: 折扣百分比 (0-100)
    :return: 折扣后的价格
    """
    if price < 0:
        raise ValueError("价格不能为负数")
    if discount_percent < 0 or discount_percent > 100:
        raise ValueError("折扣百分比必须在0-100之间")

    discount_amount = price * (discount_percent / 100)
    return price - discount_amount
'''

    # 生成测试
    # result = agent.analyze_and_generate_tests(sample_code)
    # print(result['summary'])
    #
    # # 执行测试
    # report = agent.execute_and_report(result['test_cases'])
    # print(f"成功率: {report['success_rate']*100:.2f}%")

if __name__ == "__main__":
    example_usage()