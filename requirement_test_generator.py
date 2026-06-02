# 需求驱动的测试用例生成器

import json
import re
import base64
import tempfile
import os
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
import openai
try:
    from openai import OpenAI
except ImportError:
    from openai import OpenAI
from jinja2 import Template
import yaml
from config import Config


@dataclass
class TestCaseStep:
    """测试用例步骤"""
    action: str
    element: str
    data: str
    expected: str
    description: str


@dataclass
class TestCase:
    """测试用例"""
    id: str
    title: str
    description: str
    steps: List[TestCaseStep]
    precondition: str
    postcondition: str
    priority: str
    tags: List[str]
    status: str = "draft"  # draft, ready, executed, passed, failed
    expected_result: str = ""


class RequirementAnalyzer:
    """需求分析器"""

    def __init__(self, client, model_name="gpt-3.5-turbo"):
        self.client = client
        self.model_name = model_name

    def analyze_requirement_text(self, requirement_text: str) -> List[Dict[str, Any]]:
        """
        分析需求文本并提取测试场景

        Args:
            requirement_text: 需求描述文本

        Returns:
            测试场景列表
        """
        prompt = f"""
请从以下需求描述中提取出所有可能的测试场景，返回严格JSON数组格式。

需求描述：
{requirement_text}

请严格按照以下JSON数组格式返回（不要添加markdown代码块标记，直接返回JSON）：
[
  {{
    "name": "测试场景名称",
    "description": "场景描述",
    "precondition": "前置条件",
    "postcondition": "后置条件",
    "priority": "high|medium|low",
    "tags": ["标签1", "标签2"],
    "expected_result": "预期结果",
    "steps": [
      {{
        "action": "操作类型（如：点击、输入、选择、等待、验证）",
        "element": "目标元素（如：按钮、输入框、下拉框）",
        "data": "测试数据",
        "expected": "单步预期结果",
        "description": "步骤描述"
      }}
    ]
  }}
]

重点关注以下方面，每个方面至少生成一个测试场景：
- 正常业务流程（主流程、分支流程）
- 异常情况处理（超时、中断、失败重试）
- 边界条件（最大值、最小值、空值、超限值）
- 输入验证（格式、长度、类型、必填）
- 权限控制（无权限、部分权限、越权操作）
- 数据一致性（跨系统同步、回滚、补偿）
- 并发与性能（并发操作、大数据量、响应时间）

务必返回可解析的JSON数组，不要添加 ```json 或 ``` 标记。
"""

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=4000,
                temperature=0.3
            )

            content = response.choices[0].message.content.strip()
            scenarios = self._extract_json_scenarios(content)
            if scenarios:
                return scenarios
        except Exception as e:
            print(f"AI分析请求失败: {e}")

        # AI失败或返回空时，使用基于规则的fallback
        return self._rule_based_analysis(requirement_text)

    def _extract_json_scenarios(self, content: str) -> List[Dict[str, Any]]:
        """从AI响应中提取JSON格式的测试场景"""
        # 1. 尝试从markdown代码块中提取JSON
        md_match = re.search(r'```(?:json)?\s*(\[.*?)```', content, re.DOTALL)
        if md_match:
            try:
                return json.loads(md_match.group(1).strip())
            except json.JSONDecodeError:
                pass

        # 2. 尝试直接匹配JSON数组
        json_match = re.search(r'(\[.*\])', content, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1).strip())
            except json.JSONDecodeError:
                pass

        # 3. 尝试逐行修复常见的JSON格式问题
        try:
            # 清理AI可能添加的注释或非JSON前缀
            clean_content = re.sub(r'^[^{\[]*', '', content)
            clean_content = re.sub(r'[^}\]]*$', '', clean_content)
            return json.loads(clean_content)
        except json.JSONDecodeError:
            pass

        return []

    def _rule_based_analysis(self, requirement_text: str) -> List[Dict[str, Any]]:
        """基于规则的需求分析方法（当AI失败时使用）"""
        scenarios = []
        text = requirement_text.lower()

        # 调拨/库存管理相关
        if any(kw in text for kw in ['调拨', '库存', '转移', '移库']):
            scenarios.append({
                "name": "正常调拨流程测试",
                "description": "验证完整的正常调拨业务流程",
                "precondition": "总仓操作员已登录，源仓库有充足库存",
                "postcondition": "调拨完成，目标仓库库存增加，源仓库库存减少",
                "priority": "high",
                "tags": ["normal", "transfer", "main-flow"],
                "expected_result": "调拨申请创建成功，后续流程正常执行",
                "steps": [
                    {"action": "点击", "element": "创建调拨申请按钮", "data": "", "expected": "打开调拨申请页面", "description": "发起调拨申请"},
                    {"action": "输入", "element": "目标仓库选择框", "data": "目标仓库", "expected": "仓库选择成功", "description": "选择目标仓库"},
                    {"action": "输入", "element": "物料信息", "data": "有效物料编码", "expected": "物料信息加载成功", "description": "输入调拨物料"},
                    {"action": "输入", "element": "调拨数量", "data": "有效数量", "expected": "数量校验通过", "description": "输入调拨数量"},
                    {"action": "点击", "element": "保存并提交按钮", "data": "", "expected": "申请提交成功", "description": "提交调拨申请"}
                ]
            })
            scenarios.append({
                "name": "调拨数量边界值测试",
                "description": "验证调拨数量边界条件处理",
                "precondition": "系统正常运行，源仓库有库存",
                "postcondition": "边界值正确处理或给出明确提示",
                "priority": "high",
                "tags": ["boundary", "transfer", "quantity"],
                "expected_result": "系统正确处理边界数量值",
                "steps": [
                    {"action": "输入", "element": "调拨数量", "data": "0", "expected": "提示数量必须大于0", "description": "测试数量为0"},
                    {"action": "输入", "element": "调拨数量", "data": "-1", "expected": "提示数量不能为负数", "description": "测试数量为负数"},
                    {"action": "输入", "element": "调拨数量", "data": "超过库存数量", "expected": "提示库存不足", "description": "测试超库存数量"},
                    {"action": "输入", "element": "调拨数量", "data": "最大整数值", "expected": "提示数量超出范围", "description": "测试超大数量"}
                ]
            })
            scenarios.append({
                "name": "调拨异常处理测试",
                "description": "验证调拨流程中的异常情况处理",
                "precondition": "系统正常运行",
                "postcondition": "异常情况被捕获并给出明确提示",
                "priority": "medium",
                "tags": ["exception", "transfer", "error-handling"],
                "expected_result": "系统正确处理异常情况",
                "steps": [
                    {"action": "点击", "element": "创建调拨申请", "data": "", "expected": "页面加载成功", "description": "进入调拨申请"},
                    {"action": "点击", "element": "提交按钮", "data": "", "expected": "提示必填项未填写", "description": "提交空表单验证"},
                    {"action": "输入", "element": "物料编码", "data": "不存在的编码", "expected": "提示物料不存在", "description": "测试无效物料"},
                    {"action": "输入", "element": "目标仓库", "data": "无权限仓库", "expected": "提示无操作权限", "description": "测试权限控制"}
                ]
            })

        # 审批流程相关
        if any(kw in text for kw in ['审批', '审核', '复核', '批准', '驳回']):
            scenarios.append({
                "name": "正常审批流程测试",
                "description": "验证审批流程的正常流转",
                "precondition": "存在待审批的申请，审批人有审批权限",
                "postcondition": "审批状态正确更新，流程继续流转",
                "priority": "high",
                "tags": ["normal", "approval", "workflow"],
                "expected_result": "审批通过，申请状态更新为已批准",
                "steps": [
                    {"action": "点击", "element": "待审批列表", "data": "", "expected": "显示待审批申请", "description": "查看待审批列表"},
                    {"action": "点击", "element": "审批按钮", "data": "", "expected": "打开审批详情页", "description": "打开审批详情"},
                    {"action": "选择", "element": "审批结果", "data": "通过", "expected": "通过选项被选中", "description": "选择审批通过"},
                    {"action": "输入", "element": "审批意见", "data": "同意调拨", "expected": "意见输入成功", "description": "输入审批意见"},
                    {"action": "点击", "element": "确认审批按钮", "data": "", "expected": "审批提交成功", "description": "提交审批结果"}
                ]
            })
            scenarios.append({
                "name": "审批驳回流程测试",
                "description": "验证审批驳回后的流程处理",
                "precondition": "存在待审批的申请",
                "postcondition": "申请被驳回，状态更新，可重新提交",
                "priority": "medium",
                "tags": ["reject", "approval", "workflow"],
                "expected_result": "审批驳回成功，申请状态更新为已驳回",
                "steps": [
                    {"action": "点击", "element": "待审批列表", "data": "", "expected": "显示待审批申请", "description": "查看待审批列表"},
                    {"action": "选择", "element": "审批结果", "data": "驳回", "expected": "驳回选项被选中", "description": "选择驳回"},
                    {"action": "输入", "element": "驳回原因", "data": "库存不足", "expected": "原因输入成功", "description": "输入驳回原因"},
                    {"action": "点击", "element": "确认按钮", "data": "", "expected": "驳回提交成功", "description": "提交驳回结果"},
                    {"action": "验证", "element": "申请状态", "data": "", "expected": "状态显示已驳回", "description": "验证状态更新"}
                ]
            })

        # 数据同步/推送相关
        if any(kw in text for kw in ['推送', '同步', '下发', '传输']):
            scenarios.append({
                "name": "数据同步测试",
                "description": "验证系统间数据同步的准确性",
                "precondition": "源系统有有效数据，网络连接正常",
                "postcondition": "目标系统数据与源系统一致",
                "priority": "high",
                "tags": ["sync", "integration", "data"],
                "expected_result": "数据成功同步到目标系统，数据一致性校验通过",
                "steps": [
                    {"action": "验证", "element": "源系统数据", "data": "", "expected": "源数据存在且有效", "description": "确认源数据"},
                    {"action": "等待", "element": "同步触发", "data": "", "expected": "同步任务执行", "description": "等待同步执行"},
                    {"action": "验证", "element": "目标系统数据", "data": "", "expected": "目标数据与源一致", "description": "验证目标数据"},
                    {"action": "验证", "element": "同步日志", "data": "", "expected": "同步成功记录", "description": "检查同步日志"}
                ]
            })
            scenarios.append({
                "name": "同步失败重试测试",
                "description": "验证同步失败时的重试机制",
                "precondition": "目标系统暂时不可用",
                "postcondition": "同步失败被记录，重试机制触发或人工介入",
                "priority": "medium",
                "tags": ["sync", "retry", "error"],
                "expected_result": "同步失败后正确记录错误，支持重试",
                "steps": [
                    {"action": "模拟", "element": "目标系统故障", "data": "", "expected": "目标系统不可用", "description": "模拟目标故障"},
                    {"action": "触发", "element": "同步任务", "data": "", "expected": "同步执行", "description": "触发同步"},
                    {"action": "验证", "element": "错误日志", "data": "", "expected": "记录同步失败", "description": "验证错误记录"},
                    {"action": "恢复", "element": "目标系统", "data": "", "expected": "目标系统恢复", "description": "恢复目标系统"},
                    {"action": "点击", "element": "重试按钮", "data": "", "expected": "同步成功", "description": "执行重试"}
                ]
            })

        # 权限相关
        if any(kw in text for kw in ['权限', '角色', '操作员', '用户']):
            scenarios.append({
                "name": "权限控制测试",
                "description": "验证不同角色的操作权限控制",
                "precondition": "存在不同角色的测试账号",
                "postcondition": "权限控制正确生效",
                "priority": "high",
                "tags": ["permission", "security", "role"],
                "expected_result": "无权限用户无法执行受限操作",
                "steps": [
                    {"action": "登录", "element": "系统", "data": "普通操作员账号", "expected": "登录成功", "description": "普通用户登录"},
                    {"action": "尝试", "element": "管理员操作", "data": "", "expected": "提示无权限", "description": "测试越权操作"},
                    {"action": "登录", "element": "系统", "data": "管理员账号", "expected": "登录成功", "description": "管理员登录"},
                    {"action": "执行", "element": "管理操作", "data": "", "expected": "操作成功", "description": "验证管理员权限"}
                ]
            })

        # 通用正常流程兜底
        if not scenarios or any(kw in text for kw in ['创建', '添加', '保存', '提交', '发起']):
            scenarios.append({
                "name": "正常业务流程测试",
                "description": "验证核心业务流程的正常执行",
                "precondition": "系统正常运行，用户已登录并具有操作权限",
                "postcondition": "业务操作成功完成，数据状态正确更新",
                "priority": "high",
                "tags": ["normal", "main-flow"],
                "expected_result": "业务流程成功完成",
                "steps": [
                    {"action": "点击", "element": "功能入口", "data": "", "expected": "页面加载成功", "description": "进入功能页面"},
                    {"action": "输入", "element": "必填字段", "data": "有效数据", "expected": "数据输入成功", "description": "输入业务数据"},
                    {"action": "点击", "element": "提交按钮", "data": "", "expected": "提交成功提示", "description": "提交业务申请"},
                    {"action": "验证", "element": "结果页面", "data": "", "expected": "数据状态正确", "description": "验证操作结果"}
                ]
            })

        # 通用异常流程兜底
        scenarios.append({
            "name": "异常处理与边界测试",
            "description": "验证系统对异常输入和边界条件的处理",
            "precondition": "系统正常运行",
            "postcondition": "异常情况被正确处理，系统保持稳定",
            "priority": "medium",
            "tags": ["exception", "boundary", "validation"],
            "expected_result": "系统给出明确的错误提示，不崩溃",
            "steps": [
                {"action": "输入", "element": "必填字段", "data": "空值", "expected": "提示必填", "description": "测试空值提交"},
                {"action": "输入", "element": "数值字段", "data": "超大值", "expected": "提示超出范围", "description": "测试数值上限"},
                {"action": "输入", "element": "文本字段", "data": "特殊字符", "expected": "正确接受或过滤", "description": "测试特殊字符"},
                {"action": "点击", "element": "重复提交", "data": "", "expected": "防止重复提交", "description": "测试重复提交"}
            ]
        })

        return scenarios

    def analyze_requirement_image(self, image_data: str) -> str:
        """
        分析需求截图并提取需求信息

        Args:
            image_data: base64编码的图片数据

        Returns:
            需求描述文本
        """
        # 保存base64图片到临时文件，用于OCR降级方案
        try:
            image_bytes = base64.b64decode(image_data)
            temp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
            temp_file.write(image_bytes)
            temp_file.close()
            image_path = temp_file.name
        except Exception:
            image_path = None

        # 优先使用AI视觉模型分析图片
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "请仔细分析这张需求图片，提取其中所有的功能需求、业务规则和约束条件。请用结构化的文字描述返回，包含：1. 功能描述 2. 业务规则 3. 输入输出要求 4. 约束条件"
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{image_data}"
                            }
                        }
                    ]
                }],
                max_tokens=2000,
                temperature=0.3
            )
            result = response.choices[0].message.content
            # 清理临时文件
            if image_path:
                try: os.unlink(image_path)
                except: pass
            return result
        except Exception as e:
            # AI视觉模型不可用时，尝试OCR降级
            print(f"AI视觉分析失败({e})，尝试OCR降级方案...")
            ocr_text = self._ocr_fallback(image_path) if image_path else ""
            if image_path:
                try: os.unlink(image_path)
                except: pass
            return ocr_text or "无法识别图片内容，请使用文字描述需求"

    def _ocr_fallback(self, image_path: str) -> str:
        """OCR降级方案：使用pytesseract识别图片文字"""
        try:
            import pytesseract
            from PIL import Image
            img = Image.open(image_path)
            text = pytesseract.image_to_string(img, lang='chi_sim+eng')
            return text.strip() if text.strip() else ""
        except Exception as e:
            print(f"OCR识别失败: {e}")
            return ""


class TestCaseGenerator:
    """测试用例生成器"""

    def __init__(self, client, model_name="gpt-3.5-turbo"):
        self.client = client
        self.model_name = model_name
        self.requirement_analyzer = RequirementAnalyzer(client, model_name)

    def generate_test_cases_from_requirement(self, requirement: str, req_type: str = "text", image_data: str = "") -> List[TestCase]:
        """
        根据需求生成测试用例

        Args:
            requirement: 需求描述（文本或图片路径）
            req_type: 需求类型 ("text" 或 "image")
            image_data: base64编码的图片数据（当req_type为image时使用）

        Returns:
            测试用例列表
        """
        if req_type == "text":
            scenarios = self.requirement_analyzer.analyze_requirement_text(requirement)
        elif req_type == "image":
            req_text = self.requirement_analyzer.analyze_requirement_image(image_data)
            scenarios = self.requirement_analyzer.analyze_requirement_text(req_text)
        else:
            raise ValueError(f"不支持的需求类型: {req_type}")

        test_cases = []
        for i, scenario in enumerate(scenarios):
            steps = [TestCaseStep(
                action=step.get('action', ''),
                element=step.get('element', ''),
                data=step.get('data', ''),
                expected=step.get('expected', ''),
                description=step.get('description', step.get('action', ''))
            ) for step in scenario.get('steps', [])]

            test_case = TestCase(
                id=f"TC{i+1:03d}",
                title=scenario.get('name', f'测试用例 {i+1}'),
                description=scenario.get('description', scenario.get('name', '')),
                steps=steps,
                precondition=scenario.get('precondition', '无特殊前置条件'),
                postcondition=scenario.get('postcondition', '无特殊后置条件'),
                priority=scenario.get('priority', 'medium'),
                tags=scenario.get('tags', []),
                expected_result=scenario.get('expected_result', '操作成功完成')
            )
            test_cases.append(test_case)

        return test_cases

    def modify_test_case(self, test_case: TestCase, modifications: Dict[str, Any]) -> TestCase:
        """
        修改测试用例

        Args:
            test_case: 原始测试用例
            modifications: 修改内容

        Returns:
            修改后的测试用例
        """
        # 更新基本属性
        for attr, value in modifications.items():
            if hasattr(test_case, attr):
                setattr(test_case, attr, value)

        return test_case


class TestCaseExecutor:
    """测试用例执行器"""

    def __init__(self):
        self.execution_log = []
        self.current_test_case = None
        self.user_inputs = {}

    def execute_test_case(self, test_case: TestCase) -> Dict[str, Any]:
        """
        执行测试用例

        Args:
            test_case: 要执行的测试用例

        Returns:
            执行结果
        """
        self.current_test_case = test_case
        print(f"执行测试用例: {test_case.title}")
        print(f"描述: {test_case.description}")
        print(f"前置条件: {test_case.precondition}")

        results = {
            'test_case_id': test_case.id,
            'title': test_case.title,
            'steps_results': [],
            'overall_status': 'passed',
            'execution_time': 0,
            'notes': ''
        }

        for i, step in enumerate(test_case.steps):
            print(f"\n步骤 {i+1}: {step.description}")
            print(f"  操作: {step.action}")
            print(f"  元素: {step.element}")
            print(f"  数据: {step.data}")
            print(f"  预期: {step.expected}")

            # 执行步骤并验证结果
            step_result = self._execute_step(step, i)
            results['steps_results'].append(step_result)

            if not step_result['passed']:
                results['overall_status'] = 'failed'

        print(f"\n测试用例执行完成，状态: {results['overall_status']}")
        return results

    def _execute_step(self, step: TestCaseStep, step_index: int) -> Dict[str, Any]:
        """执行单个步骤"""
        # 这里应该集成实际的执行逻辑（如Selenium、Requests等）
        # 为了演示，我们模拟执行过程

        print(f"  执行操作: {step.action} on {step.element}")

        # 模拟需要用户输入的情况
        if step.element == "dynamic_input":
            user_input = self._get_user_input(f"请提供步骤 {step_index+1} 所需的数据")
            step.data = user_input

        # 模拟执行结果
        # 这里可以根据实际情况判断步骤是否通过
        passed = self._verify_step_result(step)

        result = {
            'step_index': step_index,
            'action': step.action,
            'element': step.element,
            'actual_result': f"实际结果 - {step.action} on {step.element}",
            'expected_result': step.expected,
            'passed': passed,
            'notes': ''
        }

        print(f"  预期: {step.expected}")
        print(f"  实际: {result['actual_result']}")
        print(f"  结果: {'✅ 通过' if passed else '❌ 失败'}")

        return result

    def _get_user_input(self, prompt: str) -> str:
        """获取用户输入（在实际执行中）"""
        # 在实际实现中，这里会通过某种方式（如GUI、命令行、API）获取用户输入
        # 为了演示，返回模拟数据
        return f"用户输入: {prompt}"

    def _verify_step_result(self, step: TestCaseStep) -> bool:
        """验证步骤结果"""
        # 简单的验证逻辑 - 在实际实现中，这里会进行复杂的比较
        # 模拟验证结果
        import random
        # 为了演示，随机返回通过/失败结果
        return random.choice([True, True, True, True, False])  # 80% 通过率


class RequirementDrivenTestAgent:
    """需求驱动的测试智能体"""

    def __init__(self, api_key: str = None):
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
            self.client = OpenAI(api_key=Config.OPENAI_API_KEY or api_key)
            self.model_name = Config.MODEL_NAME

        self.test_case_generator = TestCaseGenerator(self.client, self.model_name)
        self.test_case_executor = TestCaseExecutor()

    def generate_test_cases(self, requirement: str, req_type: str = "text", image_data: str = "") -> List[TestCase]:
        """
        根据需求生成测试用例

        Args:
            requirement: 需求描述
            req_type: 需求类型 ("text" 或 "image")
            image_data: base64编码的图片数据

        Returns:
            生成的测试用例列表
        """
        print(f"正在根据{'文本' if req_type == 'text' else '图片'}需求生成测试用例...")
        test_cases = self.test_case_generator.generate_test_cases_from_requirement(
            requirement, req_type, image_data
        )
        print(f"成功生成 {len(test_cases)} 个测试用例")
        return test_cases

    def execute_test_case(self, test_case: TestCase) -> Dict[str, Any]:
        """
        执行单个测试用例

        Args:
            test_case: 要执行的测试用例

        Returns:
            执行结果
        """
        return self.test_case_executor.execute_test_case(test_case)

    def execute_multiple_test_cases(self, test_cases: List[TestCase]) -> List[Dict[str, Any]]:
        """
        执行多个测试用例

        Args:
            test_cases: 测试用例列表

        Returns:
            执行结果列表
        """
        results = []
        for test_case in test_cases:
            result = self.execute_test_case(test_case)
            results.append(result)
        return results

    def modify_test_case(self, test_case: TestCase, modifications: Dict[str, Any]) -> TestCase:
        """
        修改测试用例

        Args:
            test_case: 原始测试用例
            modifications: 修改内容

        Returns:
            修改后的测试用例
        """
        return self.test_case_generator.modify_test_case(test_case, modifications)

    def save_test_cases(self, test_cases: List[TestCase], filepath: str):
        """保存测试用例到文件"""
        test_cases_data = []
        for tc in test_cases:
            tc_dict = {
                'id': tc.id,
                'title': tc.title,
                'description': tc.description,
                'steps': [
                    {
                        'action': step.action,
                        'element': step.element,
                        'data': step.data,
                        'expected': step.expected,
                        'description': step.description
                    } for step in tc.steps
                ],
                'precondition': tc.precondition,
                'postcondition': tc.postcondition,
                'priority': tc.priority,
                'tags': tc.tags,
                'status': tc.status
            }
            test_cases_data.append(tc_dict)

        with open(filepath, 'w', encoding='utf-8') as f:
            if filepath.endswith('.json'):
                json.dump(test_cases_data, f, ensure_ascii=False, indent=2)
            elif filepath.endswith('.yaml') or filepath.endswith('.yml'):
                yaml.dump(test_cases_data, f, default_flow_style=False, allow_unicode=True)

    def load_test_cases(self, filepath: str) -> List[TestCase]:
        """从文件加载测试用例"""
        with open(filepath, 'r', encoding='utf-8') as f:
            if filepath.endswith('.json'):
                test_cases_data = json.load(f)
            elif filepath.endswith('.yaml') or filepath.endswith('.yml'):
                test_cases_data = yaml.safe_load(f)
            else:
                raise ValueError(f"不支持的文件格式: {filepath}")

        test_cases = []
        for tc_data in test_cases_data:
            steps = [
                TestCaseStep(
                    action=step_data['action'],
                    element=step_data['element'],
                    data=step_data['data'],
                    expected=step_data['expected'],
                    description=step_data['description']
                ) for step_data in tc_data['steps']
            ]

            test_case = TestCase(
                id=tc_data['id'],
                title=tc_data['title'],
                description=tc_data['description'],
                steps=steps,
                precondition=tc_data['precondition'],
                postcondition=tc_data['postcondition'],
                priority=tc_data['priority'],
                tags=tc_data['tags'],
                status=tc_data.get('status', 'ready')
            )
            test_cases.append(test_case)

        return test_cases


# 使用示例
def example_usage():
    """使用示例"""
    # api_key = "your-openai-api-key"
    # agent = RequirementDrivenTestAgent(api_key)
    #
    # # 根据需求文本生成测试用例
    # requirement_text = """
    # 用户登录功能需求：
    # 1. 用户可以在登录页面输入用户名和密码
    # 2. 系统验证用户名和密码的正确性
    # 3. 验证通过后跳转到首页
    # 4. 验证失败显示错误信息
    # 5. 密码错误超过3次锁定账号
    # """
    #
    # test_cases = agent.generate_test_cases(requirement_text, "text")
    #
    # # 修改某个测试用例
    # if test_cases:
    #     modified_tc = agent.modify_test_case(
    #         test_cases[0],
    #         {"priority": "high", "tags": ["login", "security"]}
    #     )
    #
    # # 执行测试用例
    # if test_cases:
    #     results = agent.execute_test_case(test_cases[0])
    #     print(f"执行结果: {results}")
    #
    # # 保存测试用例
    # agent.save_test_cases(test_cases, "generated_test_cases.json")
    #
    # # 加载测试用例
    # loaded_test_cases = agent.load_test_cases("generated_test_cases.json")


if __name__ == "__main__":
    example_usage()