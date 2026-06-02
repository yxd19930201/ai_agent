# 项目配置和依赖文件

# requirements.txt - 项目依赖
requirements_content = """
openai>=1.0.0
pytest>=7.0.0
pytest-html>=3.0.0
pytest-cov>=4.0.0
requests>=2.28.0
tqdm>=4.64.0
pydantic>=1.10.0
python-dotenv>=0.19.0
Jinja2>=3.1.0
click>=8.0.0
"""

# .env.example - 环境变量示例
env_example_content = """
# OpenAI API密钥
OPENAI_API_KEY=your_openai_api_key_here

# 可选的其他配置
MODEL_NAME=gpt-3.5-turbo
TEMPERATURE=0.7
MAX_TOKENS=1000
"""

# config.py - 配置管理
config_content = """
import os
from dotenv import load_dotenv
from typing import Optional

load_dotenv()

class Config:
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    MODEL_NAME: str = os.getenv("MODEL_NAME", "gpt-3.5-turbo")
    TEMPERATURE: float = float(os.getenv("TEMPERATURE", "0.7"))
    MAX_TOKENS: int = int(os.getenv("MAX_TOKENS", "1000"))

    @classmethod
    def validate(cls):
        if not cls.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required in environment variables")
"""

# test_runner.py - 测试执行器增强版
test_runner_content = """
import subprocess
import tempfile
import os
import json
from typing import Dict, Any, List
from pathlib import Path
import pytest

class AdvancedTestRunner:
    def __init__(self):
        self.results_cache = {}

    def run_pytest_with_coverage(self, test_code: str, source_code: str = None) -> Dict[str, Any]:
        '''运行带覆盖率的pytest'''
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = Path(temp_dir) / "test_generated.py"
            test_file.write_text(test_code)

            cmd = [
                'python', '-m', 'pytest',
                str(test_file),
                '--cov-report', 'json',
                '--cov-report', 'term-missing',
                '--cov-config=.coveragerc',
                '-v'
            ]

            if source_code:
                # 如果提供了源码，添加源码路径
                src_file = Path(temp_dir) / "temp_src.py"
                src_file.write_text(source_code)
                cmd.insert(4, str(src_file))

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)

            return {
                'returncode': result.returncode,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'passed': result.returncode == 0
            }

    def run_parametrized_tests(self, test_functions: List[str], param_data: List[Dict]) -> Dict[str, Any]:
        '''运行参数化测试'''
        # 组合测试函数和参数
        combined_tests = []
        for func_str in test_functions:
            for params in param_data:
                # 用参数替换占位符或创建新的测试变体
                parametrized_func = self._inject_params(func_str, params)
                combined_tests.append(parametrized_func)

        # 执行所有参数化测试
        results = []
        for test in combined_tests:
            result = self.run_single_test(test)
            results.append(result)

        return {
            'total': len(results),
            'passed': sum(1 for r in results if r['passed']),
            'failed': sum(1 for r in results if not r['passed']),
            'results': results
        }

    def _inject_params(self, func_code: str, params: Dict) -> str:
        '''将参数注入测试函数'''
        # 这里实现参数注入逻辑
        # 根据参数修改函数内容
        return func_code

    def run_single_test(self, test_code: str) -> Dict[str, Any]:
        '''运行单个测试'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(test_code)
            temp_file = f.name

        try:
            result = subprocess.run([
                'python', '-c', f'exec(open("{temp_file}").read())'
            ], capture_output=True, text=True, timeout=30)

            return {
                'passed': result.returncode == 0,
                'stdout': result.stdout,
                'stderr': result.stderr
            }
        except subprocess.TimeoutExpired:
            return {
                'passed': False,
                'stdout': '',
                'stderr': 'Test execution timed out'
            }
        finally:
            os.unlink(temp_file)
"""

# Create all files
with open('C:\\Users\\PC\\Desktop\\agent_ai\\requirements.txt', 'w') as f:
    f.write(requirements_content.strip())

with open('C:\\Users\\PC\\Desktop\\agent_ai\\.env.example', 'w') as f:
    f.write(env_example_content.strip())

with open('C:\\Users\\PC\\Desktop\\agent_ai\\config.py', 'w') as f:
    f.write(config_content.strip())

with open('C:\\Users\\PC\\Desktop\\agent_ai\\test_runner.py', 'w') as f:
    f.write(test_runner_content.strip())