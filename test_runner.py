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
        '''Run generated tests with pytest and coverage.'''
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = Path(temp_dir) / "test_generated.py"
            test_file.write_text(test_code, encoding="utf-8")

            cmd = [
                'python', '-m', 'pytest',
                str(test_file),
                '--cov-report', 'json',
                '--cov-report', 'term-missing',
                '--cov-config=.coveragerc',
                '-v'
            ]

            if source_code:
                src_file = Path(temp_dir) / "temp_src.py"
                src_file.write_text(source_code, encoding="utf-8")
                cmd.insert(4, str(src_file))

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)

            return {
                'returncode': result.returncode,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'passed': result.returncode == 0
            }

    def run_parametrized_tests(self, test_functions: List[str], param_data: List[Dict]) -> Dict[str, Any]:
        '''Run parameterized tests.'''
        combined_tests = []
        for func_str in test_functions:
            for params in param_data:
                parametrized_func = self._inject_params(func_str, params)
                combined_tests.append(parametrized_func)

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
        '''Inject parameters into a test function.'''
        return func_code

    def run_single_test(self, test_code: str) -> Dict[str, Any]:
        '''Run a single test.'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding="utf-8") as f:
            f.write(test_code)
            temp_file = f.name

        try:
            result = subprocess.run([
                'python', '-c', f'exec(open({temp_file!r}, encoding="utf-8").read())'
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