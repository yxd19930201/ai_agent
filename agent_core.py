# Agent Core — Autonomous Testing Agent
# Implements the full agentic loop: Plan → Execute → Observe → Reflect → Iterate

from __future__ import annotations
import json
import threading
import time
import uuid
import re
import random
import string
from dataclasses import dataclass, field
from typing import Optional, Callable
from urllib.parse import urlparse

from openai import OpenAI
from config import Config

from agent_memory import SessionContext, LongTermMemory, TestResult
from agent_planner import MissionPlanner, TestPlan, TestObjective
from agent_judge import Judge, Observation, Judgment, TestCaseVerdict
from ui_automation_executor import UIAutomationExecutor


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class MissionReport:
    mission_id: str
    mission: str
    status: str  # running | completed | aborted | error
    plan: Optional[TestPlan] = None
    summary: dict = field(default_factory=dict)
    thinking_log: list[str] = field(default_factory=list)
    findings: list[str] = field(default_factory=list)
    screenshot_b64: Optional[str] = None


# ---------------------------------------------------------------------------
# Helper: build OpenAI client from config
# ---------------------------------------------------------------------------

def _build_client() -> tuple[OpenAI, str]:
    if Config.AI_PROVIDER == "deepseek":
        client = OpenAI(
            api_key=Config.DEEPSEEK_API_KEY,
            base_url=Config.DEEPSEEK_BASE_URL,
        )
        return client, Config.DEEPSEEK_MODEL_NAME
    client = OpenAI(api_key=Config.OPENAI_API_KEY)
    return client, Config.MODEL_NAME


# ---------------------------------------------------------------------------
# Core agent
# ---------------------------------------------------------------------------

class TestingAgent:
    """Autonomous testing agent that runs a full agentic loop."""

    def __init__(self):
        self.client, self.model_name = _build_client()
        self.planner = MissionPlanner(self.client, self.model_name)
        self.judge = Judge(self.client, self.model_name)
        self.long_term_memory = LongTermMemory()
        self._abort_flags: dict[str, bool] = {}
        self._last_input_values: list[str] = []

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def run_mission(
        self,
        mission_id: str,
        mission: str,
        target_url: Optional[str] = None,
        auto_execute: bool = True,
        on_log: Optional[Callable[[str], None]] = None,
    ) -> MissionReport:
        """Run a full test mission and return the report."""
        self._abort_flags[mission_id] = False
        if not target_url:
            target_url = self._extract_target_url(mission)
        report = MissionReport(mission_id=mission_id, mission=mission, status="running")
        ctx = SessionContext(mission=mission, target_url=target_url)
        executor = UIAutomationExecutor()

        def log(msg: str) -> None:
            ctx.log(msg)
            report.thinking_log.append(msg)
            if on_log:
                on_log(msg)

        try:
            # 1. Plan — optionally with a live page snapshot for better step generation
            log("正在分析任务并制定测试计划...")
            page_snapshot = ""
            if target_url:
                try:
                    executor.initialize_driver(headless=False)
                    log(f"已启动浏览器，正在访问 {target_url}")
                    executor.driver.get(target_url)
                    time.sleep(3)
                    page_title = executor.driver.title
                    log(f"浏览器就绪，当前页面: {page_title}")
                    # For SPAs: wait for JS to render meaningful content
                    try:
                        from selenium.webdriver.support.ui import WebDriverWait
                        from selenium.webdriver.common.by import By
                        WebDriverWait(executor.driver, 10).until(
                            lambda d: len(d.execute_script(
                                "return document.body ? document.body.innerText : ''"
                            ).strip()) > 10
                        )
                        log("页面内容已加载完成")
                    except Exception:
                        log("等待页面内容超时，继续执行")
                    # Build a compact page snapshot for the planner
                    try:
                        dom_text = executor.driver.execute_script(
                            "return document.body ? document.body.innerText : '';"
                        ) or ""
                        imgs = executor.driver.execute_script(
                            "return Array.from(document.querySelectorAll('img'))"
                            ".map(e=>e.getAttribute('src')||'').filter(s=>s).join(', ');"
                        ) or ""
                        inputs_info = executor.driver.execute_script(
                            "return Array.from(document.querySelectorAll('input,button,a'))"
                            ".map(e=>e.tagName+'[type='+e.type+'] '+e.placeholder+' '+e.innerText)"
                            ".filter(s=>s.trim()).slice(0,20).join(' | ');"
                        ) or ""
                        page_snapshot = (
                            f"Page title: {page_title}\n"
                            f"Visible text: {dom_text[:300]}\n"
                            f"Images: {imgs[:200]}\n"
                            f"Interactive elements: {inputs_info[:300]}"
                        )
                    except Exception:
                        page_snapshot = f"Page title: {page_title}"
                except Exception as e:
                    log(f"浏览器启动失败: {e}，将在无浏览器模式下继续")
                    executor.driver = None

            plan = self.planner.plan(mission, target_url, page_snapshot=page_snapshot)
            ctx.page_snapshot = page_snapshot  # make snapshot available to test case generator
            report.plan = plan
            log(f"已制定 {len(plan.objectives)} 个测试目标: " +
                ", ".join(o.description[:30] for o in plan.objectives))

            if plan.risk_areas:
                log(f"风险区域: {', '.join(plan.risk_areas)}")

            # 2. Execute the user's mission once as an autonomous flow.
            # The high-level plan is retained for display, but execution uses the
            # DeepSeek semantic intent planner over the original mission so it does
            # not drift into generated side cases or hard-coded selectors.
            if auto_execute:
                if self._abort_flags.get(mission_id):
                    log("任务已中止")
                else:
                    execution_objective = TestObjective(
                        id="OBJ-1",
                        description=f"执行任务: {mission}",
                        type="functional",
                        priority="high",
                    )
                    self._execute_objective(
                        execution_objective, ctx, executor, report, log, mission_id
                    )

                # Capture final screenshot
                report.screenshot_b64 = executor.take_screenshot_b64()

            # 3. Finalise
            summary = ctx.summary()
            report.summary = summary
            report.findings = summary.get("findings", [])
            report.status = "completed"
            log(f"任务完成 — 共 {summary['total_cases']} 个用例, "
                f"通过 {summary['passed']}, 失败 {summary['failed']}, "
                f"通过率 {summary['pass_rate']}%")

            self.long_term_memory.save_test_run(mission, summary)

        except Exception as e:
            report.status = "error"
            report.summary = {"error": str(e)}
            log(f"任务执行出错: {e}")
        finally:
            executor.close_driver()
            self._abort_flags.pop(mission_id, None)

        return report

    def abort(self, mission_id: str) -> None:
        self._abort_flags[mission_id] = True

    # ------------------------------------------------------------------
    # Mission helpers
    # ------------------------------------------------------------------

    def _extract_target_url(self, mission: str) -> Optional[str]:
        match = re.search(r"https?://[^\s，,。；;、)）]+", mission)
        if not match:
            return None
        url = match.group(0).rstrip(".。")
        parsed = urlparse(url)
        return url if parsed.scheme and parsed.netloc else None

    # ------------------------------------------------------------------
    # Objective execution
    # ------------------------------------------------------------------

    def _execute_objective(
        self,
        obj: TestObjective,
        ctx: SessionContext,
        executor: UIAutomationExecutor,
        report: MissionReport,
        log: Callable,
        mission_id: str,
    ) -> None:
        log(f"▶ 开始目标 [{obj.id}]: {obj.description} (优先级: {obj.priority})")
        ctx.current_goal = obj.description

        # Mission-level execution should follow the user's original ordered
        # instructions instead of letting generated exploratory cases change scope.
        if obj.description.startswith("执行任务:"):
            test_cases = self._fallback_test_cases(obj, ctx)
        else:
            test_cases = self._generate_test_cases(obj, ctx)
        log(f"  生成了 {len(test_cases)} 个测试用例")

        for tc in test_cases:
            if self._abort_flags.get(mission_id):
                break
            if tc.get("mode") == "autonomous" or any(step.get("action") == "autonomous" for step in tc.get("steps", [])):
                verdict = self._run_autonomous_test_case(tc, ctx, executor, log)
            else:
                verdict = self._run_test_case(tc, ctx, executor, log)
            ctx.add_test_result(TestResult(
                test_case_id=tc.get("id", str(uuid.uuid4())[:8]),
                title=tc.get("title", obj.description),
                verdict=verdict.verdict,
                findings=verdict.findings,
            ))
            log(f"  用例 [{tc.get('title', '?')}]: {verdict.verdict} "
                f"({verdict.pass_count}✓ {verdict.fail_count}✗)")

    # ------------------------------------------------------------------
    # Test case execution
    # ------------------------------------------------------------------

    def _run_test_case(
        self,
        tc: dict,
        ctx: SessionContext,
        executor: UIAutomationExecutor,
        log: Callable,
    ) -> TestCaseVerdict:
        steps = tc.get("steps", [])
        judgments: list[Judgment] = []

        # Reset browser state before each test case so steps start from a clean page
        if executor.driver and ctx.target_url:
            try:
                executor.driver.get(ctx.target_url)
                time.sleep(2)
            except Exception:
                pass

        for i, step in enumerate(steps):
            log(f"    步骤 {i+1}: {step.get('action', '')} {step.get('element', '')}")
            obs = self._execute_step_with_retry(step, ctx, executor, log)
            judgment = self.judge.judge_step(step, obs)
            judgments.append(judgment)

            if judgment.verdict == "FAIL":
                log(f"    ✗ 失败: {judgment.reason}")
                if judgment.suggested_fix:
                    log(f"    建议修复: {judgment.suggested_fix}")
                # Update long-term memory with failure pattern
                self.long_term_memory.remember_failure_pattern(
                    pattern=judgment.failure_category,
                    context=f"{step.get('action')} on {step.get('element')}",
                )
            else:
                log(f"    ✓ {judgment.verdict}")

        return self.judge.judge_test_case(tc, judgments)

    def _execute_step_with_retry(
        self,
        step: dict,
        ctx: SessionContext,
        executor: UIAutomationExecutor,
        log: Callable,
        max_retries: int = 2,
    ) -> Observation:
        """Execute a step, retrying once on failure with a recovery action."""
        if not executor.driver:
            # No browser available — build a synthetic observation so the Judge
            # can still render a verdict (PASS for pure verify steps, FAIL for
            # interaction steps that require a real browser).
            action_type = step.get("action", "").lower()
            if action_type in ("click", "input", "select", "scroll"):
                return Observation(
                    page_url=ctx.target_url or "",
                    error_message="No browser available for interaction step",
                )
            # For verify/navigate steps, return a neutral observation with
            # enough context for the Judge to decide.
            return Observation(
                page_url=ctx.target_url or "",
                page_title="(no browser)",
                dom_snippet=f"No browser session. Target: {ctx.target_url or 'unknown'}",
                error_message="",
            )

        for attempt in range(max_retries + 1):
            try:
                action_type = step.get("action", "").lower()
                element = step.get("element", "")
                data = step.get("data", "")

                selenium_step = {
                    "action_type": action_type if action_type in
                        ("click", "input", "select", "scroll", "wait", "navigate", "verify") else "click",
                    "element_locator": element,
                    "action_params": {"url": element} if action_type == "navigate" else (
                        {"seconds": int(data or 1)} if action_type == "wait" else ({"text": data} if data else {})
                    ),
                }
                executor._execute_single_step(selenium_step)
                obs = executor.observe_after_action(step)
                ctx.add_action(action_type, element, "success", url=obs.page_url)
                ctx.add_visited_url(obs.page_url)
                # ── Write back to long-term memory: this locator worked ──
                if element and ctx.target_url:
                    self.long_term_memory.remember_locator(
                        url=ctx.target_url,
                        description=step.get("expected", element),
                        locator=element,
                        worked=True,
                    )
                return obs
            except Exception as e:
                error_str = str(e)
                ctx.add_action(step.get("action", ""), step.get("element", ""),
                               "failure", error=error_str)
                # ── Write back to long-term memory: this locator failed ──
                element = step.get("element", "")
                if element and ctx.target_url:
                    self.long_term_memory.remember_locator(
                        url=ctx.target_url,
                        description=step.get("expected", element),
                        locator=element,
                        worked=False,
                    )
                if attempt < max_retries:
                    recovery = executor.recover_from_failure(step, error_str)
                    log(f"    重试 {attempt+1}: {recovery.get('description', '')}")
                    try:
                        executor._execute_single_step(recovery)
                    except Exception:
                        pass
                else:
                    return Observation(error_message=error_str)

        return Observation(error_message="Max retries exceeded")

    # ------------------------------------------------------------------
    # Test case generation via AI
    # ------------------------------------------------------------------

    def _generate_test_cases(self, obj: TestObjective, ctx: SessionContext) -> list[dict]:
        """Ask AI to generate test cases for a given objective."""
        # ── Long-term memory injection ──────────────────────────────────
        ltm_context = self.long_term_memory.get_context_for_prompt(
            url=ctx.target_url,
            description=obj.description,
        )

        prompt = f"""Generate 2-3 test cases for this objective:
Objective: {obj.description}
Type: {obj.type}
Context: {ctx.to_prompt()}"""

        if ctx.page_snapshot:
            prompt += f"\n\nLive page snapshot:\n{ctx.page_snapshot}"

        if ltm_context:
            prompt += f"\n\nLong-term memory (learned from past runs):\n{ltm_context}"

        prompt += """

IMPORTANT execution rules:
- Generate actions from the mission semantics and live page snapshot; do not assume a fixed business flow.
- Prefer stable CSS selectors from visible/semantic attributes: id, name, placeholder, aria-label, title, type, href, src, class.
- For requested clicks, choose elements whose visible text, value, aria-label, title, alt, or nearby text matches the requested target.
- For requested inputs, choose fields by matching the requested field meaning to label text, placeholder, name, id, aria-label, or type.
- If a step depends on a condition, express it as an action only when the page snapshot shows the relevant element.

Return JSON array:
[
  {{
    "id": "TC-1",
    "title": "...",
    "steps": [
      {{"action": "click|input|navigate|verify", "element": "CSS_SELECTOR_HERE", "data": "...", "expected": "..."}}
    ]
  }}
]"""
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content":
                        "You are a QA engineer. Generate test cases as valid JSON only."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=1500,
            )
            raw = response.choices[0].message.content.strip()
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            import json
            return json.loads(raw)
        except Exception as e:
            return self._fallback_test_cases(obj, ctx)

    def _fallback_test_cases(self, obj: TestObjective, ctx: SessionContext) -> list[dict]:
        mission_text = ctx.mission if ctx.mission and ctx.mission in obj.description else f"{ctx.mission} {obj.description}"
        target_url = ctx.target_url or self._extract_target_url(mission_text)
        steps = []
        if target_url:
            steps.append({"action": "navigate", "element": target_url, "data": "", "expected": "打开目标页面"})
        steps.append({
            "action": "autonomous",
            "element": "page",
            "data": mission_text,
            "expected": "根据任务语义自主规划、执行并根据页面反馈调整",
        })
        return [{
            "id": "TC-1",
            "title": f"自主执行: {obj.description}",
            "mode": "autonomous",
            "steps": steps,
        }]

    def _plan_semantic_intents_with_ai(self, mission_text: str, ctx: SessionContext) -> list[dict]:
        prompt = f"""你是浏览器测试智能体的语义规划器。请把用户任务拆成严格按原文顺序执行的浏览器意图。

用户任务：{self._strip_fallback_prefix(mission_text)}
目标 URL：{ctx.target_url or ""}
页面快照：{ctx.page_snapshot[:1200] if ctx.page_snapshot else ""}

只返回 JSON 数组，不要解释。每项格式：
{{"action":"navigate|click|input","target":"语义目标或URL","value":"输入值，可为空"}}

规则：
- 必须保持用户描述的先后顺序，不要重排步骤。
- 每一个用户明确要求的动作都要拆成独立意图；不要合并多个点击、多个输入或点击和输入。
- 看到“点击/选择/切换/打开”等语义时，规划为 click；看到“输入/填写/设置为”等语义时，规划为 input；看到 URL 时，规划为 navigate。
- 条件步骤也要保留为意图，由执行阶段根据当前页面是否能找到匹配元素决定。
- 不要编造页面中没有出现、用户也没有要求的业务步骤。
"""
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "你只输出合法 JSON。所有规划必须忠实于用户任务语义和顺序。"},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.1,
                max_tokens=1000,
            )
            raw = response.choices[0].message.content.strip()
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            data = json.loads(raw)
            if not isinstance(data, list):
                return []
            intents = []
            for item in data:
                if not isinstance(item, dict):
                    continue
                action = item.get("action", "")
                target = str(item.get("target", "")).strip()
                value = str(item.get("value", "")).strip()
                if action in ("navigate", "click", "input") and target:
                    intent = {"action": action, "target": target}
                    if value:
                        intent["value"] = value
                    intents.append(intent)
            return self._deduplicate_intents(intents)
        except Exception:
            return []

    def _semantic_intents_from_mission(self, text: str) -> list[dict]:
        """Extract generic user intents from natural-language mission text in original order."""
        normalised_text = self._strip_fallback_prefix(text)
        patterns = [
            ("navigate", re.compile(r"https?://[^\s，,。；;、)）]+", re.IGNORECASE)),
            ("click", re.compile(r"(?:点击|click)\s*[【\[\(（]?([^】\]\)），,。；;]+)[】\]\)）]?", re.IGNORECASE)),
            ("click", re.compile(r"(?:切换(?:成|到|为)|选择|打开)\s*([^，,。；;]+)", re.IGNORECASE)),
            ("input_when", re.compile(
                r"(?:需要|要求)?输入\s*([^，,。；;\s时]{1,24})\s*时[，,。；;\s]*(?:输入)?\s*[:：]?\s*([^，,。；;\s]+)",
                re.IGNORECASE,
            )),
            ("input_label", re.compile(
                r"(?:^|[，,。；;\s])([^，,。；;\s]{1,16})\s*(?:为|是|:|：|=)\s*([^，,。；;\s]+)",
                re.IGNORECASE,
            )),
        ]

        matches: list[tuple[int, dict]] = []
        for kind, pattern in patterns:
            for match in pattern.finditer(normalised_text):
                if kind == "navigate":
                    matches.append((match.start(), {"action": "navigate", "target": match.group(0).rstrip(".。")}))
                    continue
                if kind == "click":
                    target = match.group(1).strip()
                    if target and not target.startswith("http"):
                        matches.append((match.start(), {"action": "click", "target": target}))
                    continue
                label = match.group(1).strip("'\"“”‘’【】[]()（）")
                value = match.group(2).strip("'\"“”‘’")
                if label and value and not value.startswith("http"):
                    matches.append((match.start(), {"action": "input", "target": label, "value": value}))

        matches.sort(key=lambda item: item[0])
        return self._deduplicate_intents([intent for _, intent in matches])

    def _normalise_runtime_intents(self, intents: list[dict], mission_text: str) -> list[dict]:
        normalised = []
        for intent in intents:
            if not isinstance(intent, dict):
                continue
            action = intent.get("action", "")
            target = str(intent.get("target", "")).strip()
            value = str(intent.get("value", "")).strip()
            if not target:
                continue
            if action != "input" and self._is_wait_target(target):
                action = "wait"
            elif action not in ("input", "navigate") and self._is_verify_target(target):
                action = "verify"
            if action == "verify" and value and self._looks_like_input_field(target):
                action = "input"
            if action not in ("navigate", "click", "input", "wait", "verify"):
                continue
            if action == "input":
                target = self._normalise_input_target(target, mission_text)
                if self._is_random_value_request(value or target):
                    value = self._random_value_for_target(target)
            normalised_intent = {"action": action, "target": target}
            if value:
                normalised_intent["value"] = value
            normalised.append(normalised_intent)
        return self._deduplicate_intents(normalised)

    def _normalise_input_target(self, target: str, mission_text: str) -> str:
        cleaned = re.sub(r"^(?:请|需要|要求)?(?:在页面)?(?:输入|填写|设置)", "", target).strip()
        cleaned = re.sub(r"(?:文本框|输入框|字段|内容|数据)$", "", cleaned).strip()
        if not cleaned:
            return target
        # Keep the most specific short field phrase when the planner included surrounding context.
        for sep in ("的", "：", ":", "为", "是"):
            if sep in cleaned and len(cleaned) > 8:
                tail = cleaned.split(sep)[-1].strip()
                if tail:
                    cleaned = tail
        return cleaned or target

    def _is_random_value_request(self, value: str) -> bool:
        return any(word in self._normalise_text(value) for word in ("随机", "random", "任意"))

    def _is_wait_target(self, value: str) -> bool:
        norm = self._normalise_text(value)
        return bool(re.search(r"(?:等待|wait)\s*\d+\s*(?:秒|s|second)?", norm))

    def _wait_seconds_from_target(self, value: str) -> int:
        match = re.search(r"(?:等待|wait)\s*(\d+)\s*(?:秒|s|second)?", self._normalise_text(value))
        if not match:
            return 1
        return max(1, min(int(match.group(1)), 30))

    def _is_verify_target(self, value: str) -> bool:
        norm = self._normalise_text(value)
        return any(word in norm for word in ("断言", "验证", "检查", "确认是否", "assert", "verify"))

    def _is_dropdown_target(self, value: str) -> bool:
        norm = self._normalise_text(value)
        return any(word in norm for word in ("下拉框", "下拉", "选择", "select", "dropdown", "combobox"))

    def _is_confirm_target(self, value: str) -> bool:
        norm = self._normalise_text(value)
        return any(word in norm for word in ("确认", "确定", "提交", "保存", "confirm", "submit", "save"))

    def _is_modal_followup_target(self, value: str) -> bool:
        norm = self._normalise_text(value)
        return any(word in norm for word in ("弹窗", "对话框", "下拉框", "下拉选项", "确认按钮", "确定按钮", "modal", "dialog", "dropdown"))

    def _looks_like_input_field(self, value: str) -> bool:
        norm = self._normalise_text(value)
        return any(word in norm for word in ("输入", "填写", "文本框", "输入框", "字段", "验证码", "用户名", "密码", "账号"))

    def _random_value_for_target(self, target: str) -> str:
        norm = self._normalise_text(target)
        suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
        if any(word in norm for word in ("手机", "电话", "phone", "mobile")):
            return "13" + ''.join(random.choices(string.digits, k=9))
        if any(word in norm for word in ("邮箱", "email")):
            return f"test_{suffix}@example.com"
        if any(word in norm for word in ("数量", "金额", "价格", "number", "num")):
            return str(random.randint(1, 999))
        return f"测试{suffix}"

    def _strip_fallback_prefix(self, text: str) -> str:
        return re.sub(r"(?:^|[，,。；;\s])执行任务\s*[:：]\s*", "", text)

    def _deduplicate_intents(self, intents: list[dict]) -> list[dict]:
        seen = set()
        unique = []
        for intent in intents:
            target = intent.get("target", "")
            if target.startswith("执行任务") or target.startswith("在浏览器输入"):
                continue
            key = (intent.get("action"), target, intent.get("value", ""))
            if key not in seen:
                seen.add(key)
                unique.append(intent)
        return unique

    def _run_autonomous_test_case(
        self,
        tc: dict,
        ctx: SessionContext,
        executor: UIAutomationExecutor,
        log: Callable,
    ) -> TestCaseVerdict:
        if not executor.driver:
            judgment = Judgment(
                verdict="FAIL",
                reason="No browser available for autonomous execution",
                failure_category="environment",
            )
            return self.judge.judge_test_case(tc, [judgment])

        mission_text = tc.get("steps", [{}])[-1].get("data") or ctx.mission
        intents = self._plan_semantic_intents_with_ai(mission_text, ctx) or self._semantic_intents_from_mission(mission_text)
        intents = self._normalise_runtime_intents(intents, mission_text)
        if not intents and ctx.target_url:
            intents = [{"action": "navigate", "target": ctx.target_url}]

        judgments: list[Judgment] = []
        used_inputs: set[str] = set()
        modal_form_handled = False
        self._last_input_values = []
        log(f"    DeepSeek语义规划得到 {len(intents)} 个执行意图")

        for index, intent in enumerate(intents, start=1):
            action = intent.get("action", "verify")
            target = intent.get("target", "")
            value = intent.get("value", "")
            if modal_form_handled and action in ("click", "input") and self._is_modal_followup_target(target):
                judgment = Judgment(
                    verdict="PASS",
                    reason="弹窗表单已按弹窗级流程填写并确认，跳过后续弹窗字段子步骤",
                )
                judgments.append(judgment)
                log(f"    自主步骤 {index}: {action} {target}" + (f" = {value}" if value else ""))
                log("    ✓ 自主步骤 PASS")
                continue
            log(f"    自主步骤 {index}: {action} {target}" + (f" = {value}" if value else ""))

            try:
                if action == "navigate":
                    step = {"action": "navigate", "element": target, "data": "", "expected": f"访问 {target}"}
                    obs = self._execute_step_with_retry(step, ctx, executor, log, max_retries=1)
                elif action == "wait":
                    seconds = self._wait_seconds_from_target(target)
                    step = {"action": "wait", "element": "", "data": str(seconds), "expected": f"等待 {seconds} 秒"}
                    obs = self._execute_step_with_retry(step, ctx, executor, log, max_retries=0)
                elif action == "verify":
                    expected_data = value or (self._last_input_values[-1] if self._last_input_values else "")
                    step = {"action": "verify", "element": target, "data": expected_data, "expected": f"断言 {target}"}
                    obs = executor.observe_after_action(step)
                else:
                    element = self._choose_element_with_wait(executor, intent, used_inputs, ctx, log)
                    if not element:
                        if action == "input" and used_inputs:
                            log("      未找到新的精确输入框，先等待页面更新后重新观察")
                            time.sleep(1)
                            element = self._choose_element_for_intent(executor, intent, used_inputs, ctx)
                        if not element:
                            raise RuntimeError(f"未能根据语义找到匹配元素: {target}")
                    locator = element["selector"]
                    if action == "input":
                        used_inputs.add(locator)
                        if value:
                            self._last_input_values.append(value)
                    if action == "click" and self._is_confirm_target(target):
                        filled = self._fill_remaining_modal_fields(executor, used_inputs, log)
                        if filled:
                            log(f"      弹窗内已补充填写 {filled} 个字段")
                            refreshed = self._choose_element_for_intent(executor, intent, used_inputs, ctx)
                            if refreshed:
                                element = refreshed
                                locator = element["selector"]
                    step = {
                        "action": action,
                        "element": locator,
                        "data": value,
                        "expected": f"根据语义执行 {action}: {target}",
                    }
                    log(f"      匹配元素: {element.get('summary', locator)}")
                    obs = self._execute_step_with_retry(step, ctx, executor, log, max_retries=1)
                    if action == "click":
                        self._wait_for_page_ready(executor)
                    if action == "click" and self._is_dropdown_target(target):
                        selected = self._select_open_dropdown_option(executor)
                        if selected:
                            log(f"      已选择下拉选项: {selected}")
                            obs = executor.observe_after_action(step)
                    elif action == "click" and not self._is_confirm_target(target):
                        if self._handle_active_modal_form(executor, used_inputs, log):
                            modal_form_handled = True
                            obs = executor.observe_after_action(step)
                judgment = self.judge.judge_step(step, obs)
            except Exception as e:
                judgment = Judgment(
                    verdict="FAIL",
                    reason=str(e),
                    failure_category="locator_outdated",
                    suggested_fix="检查页面可见元素与任务语义是否匹配",
                )

            judgments.append(judgment)
            if judgment.verdict == "FAIL":
                log(f"    ✗ 自主步骤失败: {judgment.reason}")
            else:
                log(f"    ✓ 自主步骤 {judgment.verdict}")

        if not judgments:
            judgments.append(Judgment(
                verdict="FAIL",
                reason="任务中没有可执行语义意图",
                failure_category="unknown",
            ))
        return self.judge.judge_test_case(tc, judgments)

    def _wait_for_page_ready(self, executor: UIAutomationExecutor, timeout_seconds: float = 8.0) -> None:
        if not executor.driver:
            return
        deadline = time.time() + timeout_seconds
        last_signature = ""
        stable_count = 0
        while time.time() < deadline:
            try:
                signature = executor.driver.execute_script(
                    "return [document.readyState, document.body ? document.body.innerText.length : 0, "
                    "document.querySelectorAll('input,button,a,[role=button],[role=combobox]').length].join('|');"
                ) or ""
                if signature == last_signature and "complete" in signature:
                    stable_count += 1
                    if stable_count >= 2:
                        return
                else:
                    stable_count = 0
                    last_signature = signature
            except Exception:
                return
            time.sleep(0.3)

    def _choose_element_with_wait(
        self,
        executor: UIAutomationExecutor,
        intent: dict,
        used_inputs: set[str],
        ctx: Optional[SessionContext],
        log: Callable,
        timeout_seconds: float = 8.0,
    ) -> Optional[dict]:
        deadline = time.time() + timeout_seconds
        attempt = 0
        while True:
            element = self._choose_element_for_intent(executor, intent, used_inputs, ctx)
            if element:
                return element
            if time.time() >= deadline:
                return None
            attempt += 1
            if attempt == 1:
                log("      目标元素尚未渲染，等待页面加载后重试")
            time.sleep(0.8)

    def _choose_element_for_intent(
        self,
        executor: UIAutomationExecutor,
        intent: dict,
        used_inputs: set[str],
        ctx: Optional[SessionContext] = None,
    ) -> Optional[dict]:
        action = intent.get("action", "")
        target = intent.get("target", "")
        modal_context = self._observe_modal_context(executor)
        if action == "click":
            direct_match = None
            if not modal_context:
                direct_match = self._find_click_element_by_semantics(executor, target)
            if direct_match:
                return direct_match

        elements = self._observe_interactive_elements(executor)
        search_intent = intent
        if action == "click" and not modal_context and not self._has_positive_match(elements, intent):
            adapted_target = self._adapt_click_target_with_ai(target, elements, ctx)
            if adapted_target and adapted_target != target:
                search_intent = {**intent, "target": adapted_target}
                direct_match = self._find_click_element_by_semantics(executor, adapted_target, allow_nearby=True)
                if direct_match:
                    return direct_match

        if action == "input":
            modal_input = self._pick_input_from_modal(modal_context, target, used_inputs)
            if modal_input:
                return modal_input
        if action == "click":
            modal_click = self._pick_click_from_modal(modal_context, target)
            if modal_click:
                return modal_click

        candidates = []
        fallback_candidates = []
        for element in elements:
            if action == "input" and element.get("selector") in used_inputs:
                continue
            if action == "input" and element.get("tag") not in ("input", "textarea", "select"):
                continue
            if action == "click" and element.get("tag") not in ("button", "a", "img", "div", "span", "input", "label"):
                continue
            if action == "click" and element.get("tag") in ("div", "span", "label") and not element.get("clickable"):
                continue
            if action == "input" and element.get("selector") and element.get("selector") in used_inputs:
                continue
            score = self._score_element_for_intent(element, search_intent)
            if action == "input" and element.get("selector") in used_inputs:
                continue
            if action == "input" and element.get("tag") in ("input", "textarea", "select") and (score <= 0 or not self._is_element_match_acceptable(element, search_intent, score)):
                fallback_candidates.append(element)
                continue
            if score > 0 and self._is_element_match_acceptable(element, search_intent, score):
                candidates.append((score, element))
            elif action == "input":
                fallback_candidates.append(element)
        if not candidates:
            if action == "input" and fallback_candidates:
                for fallback in fallback_candidates:
                    if fallback.get("tag") in ("input", "textarea", "select"):
                        return fallback
                return fallback_candidates[0]
            if action == "click":
                loose_match = self._find_click_element_by_semantics(executor, search_intent.get("target", ""), allow_nearby=True)
                if loose_match:
                    return loose_match
            return None
        candidates.sort(key=lambda item: item[0], reverse=True)
        return candidates[0][1]

    def _observe_modal_context(self, executor: UIAutomationExecutor) -> list[dict]:
        if not executor.driver:
            return []
        script = r'''
        function cssPath(el) {
            if (el.getAttribute('data-agent-modal-field')) return '[data-agent-modal-field="' + el.getAttribute('data-agent-modal-field') + '"]';
            if (el.id) return '#' + CSS.escape(el.id);
            const parts = [];
            while (el && el.nodeType === Node.ELEMENT_NODE && parts.length < 5) {
                let part = el.nodeName.toLowerCase();
                if (el.name) { part += '[name="' + CSS.escape(el.name) + '"]'; parts.unshift(part); break; }
                if (el.getAttribute('type')) part += '[type="' + CSS.escape(el.getAttribute('type')) + '"]';
                const parent = el.parentElement;
                if (parent) {
                    const same = Array.from(parent.children).filter(e => e.nodeName === el.nodeName);
                    if (same.length > 1) part += ':nth-of-type(' + (same.indexOf(el) + 1) + ')';
                }
                parts.unshift(part);
                el = parent;
            }
            return parts.join(' > ');
        }
        function visible(el) {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && style.display !== 'none';
        }
        function shortText(value, limit) {
            const text = String(value || '').replace(/\s+/g, ' ').trim();
            if (!text) return '';
            return text.length <= limit ? text : text.slice(0, limit);
        }
        function isModal(el) {
            if (!el || !visible(el)) return false;
            const cls = String(el.className || '').toLowerCase();
            const role = String(el.getAttribute('role') || '').toLowerCase();
            const aria = String(el.getAttribute('aria-modal') || '').toLowerCase();
            const text = shortText(el.innerText || '', 800);
            return role === 'dialog' || aria === 'true' || /modal|dialog|drawer|popover|popup/.test(cls) ||
                (text && /确定|确认|取消|提交|保存/.test(text) && el.querySelector('input, textarea, select, button, [role="button"], [role="combobox"]'));
        }
        function scoreModal(el) {
            const cls = String(el.className || '').toLowerCase();
            let score = 0;
            if (el.getAttribute('role') === 'dialog' || el.getAttribute('aria-modal') === 'true') score += 50;
            if (/modal|dialog|drawer|popover|popup/.test(cls)) score += 30;
            score += Math.min(20, el.querySelectorAll('input, textarea, select, button, [role="button"], [role="combobox"]').length);
            return score;
        }
        function isClickable(el) {
            if (!el || !visible(el)) return false;
            const tag = el.tagName.toLowerCase();
            const type = (el.getAttribute('type') || '').toLowerCase();
            const role = (el.getAttribute('role') || '').toLowerCase();
            const style = window.getComputedStyle(el);
            return tag === 'button' || tag === 'a' || role === 'button' || role === 'combobox' ||
                el.onclick || style.cursor === 'pointer' ||
                (tag === 'input' && ['button', 'submit', 'image'].includes(type));
        }
        function nearbyText(el) {
            const parts = [];
            const id = el.id;
            const labelled = id ? document.querySelector('label[for="' + CSS.escape(id) + '"]') : null;
            if (labelled && visible(labelled)) parts.push(labelled.innerText || '');
            for (const sib of [el.previousElementSibling, el.nextElementSibling]) {
                if (sib && visible(sib)) parts.push(sib.innerText || sib.getAttribute('aria-label') || '');
            }
            let parent = el.parentElement;
            for (let i = 0; parent && i < 2; i++, parent = parent.parentElement) {
                const labels = Array.from(parent.querySelectorAll('label, span, div')).filter(visible)
                    .map(item => item.innerText || '').filter(text => text && text.length <= 40);
                if (labels.length) parts.push(labels.slice(0, 4).join(' '));
            }
            return shortText(parts.join(' '), 160);
        }
        const roots = Array.from(document.querySelectorAll('[role="dialog"], [aria-modal="true"], .ant-modal, .modal, .dialog, .drawer, .popover, .popup, body > div'))
            .filter(isModal)
            .sort((a, b) => scoreModal(b) - scoreModal(a));
        const root = roots[0];
        if (!root) return [];
        return Array.from(root.querySelectorAll('input, textarea, select, button, a, [role="button"], [role="combobox"]'))
            .filter(visible)
            .slice(0, 80)
            .map(el => ({
                selector: cssPath(el),
                tag: el.tagName.toLowerCase(),
                type: (el.getAttribute('type') || '').toLowerCase(),
                role: el.getAttribute('role') || '',
                disabled: Boolean(el.disabled || el.getAttribute('disabled')),
                readonly: Boolean(el.readOnly || el.getAttribute('readonly')),
                text: shortText(el.innerText || el.value || el.getAttribute('aria-label') || el.getAttribute('title') || el.getAttribute('placeholder') || '', 120),
                placeholder: el.getAttribute('placeholder') || '',
                name: el.getAttribute('name') || '',
                id: el.id || '',
                className: el.className || '',
                aria: el.getAttribute('aria-label') || '',
                title: el.getAttribute('title') || '',
                nearby: nearbyText(el),
                clickable: isClickable(el),
                inModal: true,
            }));
        '''
        try:
            elements = executor.driver.execute_script(script) or []
        except Exception:
            return []
        for element in elements:
            parts = [
                element.get("tag", ""),
                element.get("type", ""),
                element.get("role", ""),
                element.get("text", ""),
                element.get("placeholder", ""),
                element.get("name", ""),
                element.get("id", ""),
                element.get("aria", ""),
                element.get("title", ""),
                element.get("nearby", ""),
            ]
            element["summary"] = " ".join(str(p) for p in parts if p).strip()[:160]
        return elements

    def _pick_input_from_modal(self, modal_elements: list[dict], target: str, used_inputs: set[str]) -> Optional[dict]:
        if not modal_elements:
            return None
        wants_dropdown = any(word in self._normalise_text(target) for word in ("下拉框", "选择", "下拉"))
        candidates = []
        for element in modal_elements:
            if element.get("selector") in used_inputs:
                continue
            tag = element.get("tag")
            role = element.get("role")
            input_type = element.get("type")
            if element.get("disabled") or element.get("readonly"):
                continue
            if wants_dropdown:
                if tag == "select" or role == "combobox" or input_type in ("button", ""):
                    candidates.append(element)
            elif tag in ("input", "textarea") and input_type not in ("button", "submit", "hidden", "checkbox", "radio"):
                candidates.append(element)
        for element in candidates:
            text = self._normalise_text(" ".join(str(element.get(k, "")) for k in ("text", "placeholder", "aria", "title", "nearby", "className")))
            if not any(word in text for word in ("刷新", "编码", "code", "disabled", "readonly")):
                return element
        return candidates[0] if candidates else None

    def _pick_click_from_modal(self, modal_elements: list[dict], target: str) -> Optional[dict]:
        if not modal_elements:
            return None
        norm_target = self._normalise_text(target)
        wants_dropdown = any(word in norm_target for word in ("下拉框", "选择", "下拉"))
        wants_confirm = any(word in norm_target for word in ("确认", "确定", "提交", "保存"))
        candidates = []
        for element in modal_elements:
            tag = element.get("tag")
            role = element.get("role")
            text = self._normalise_text(" ".join(str(element.get(k, "")) for k in ("text", "aria", "title", "nearby", "placeholder")))
            if wants_dropdown and (tag == "select" or role == "combobox" or (tag != "button" and "请选择" in text)):
                if not any(word in text for word in ("关闭", "close", "取消", "确定", "确认")):
                    return element
            if wants_confirm and (tag == "button" or role == "button"):
                if any(word in text for word in ("确定", "确认", "提交", "保存")):
                    return element
            if tag == "button" or role == "button" or element.get("clickable"):
                candidates.append(element)
        if wants_confirm:
            return candidates[-1] if candidates else None
        return None

    def _handle_active_modal_form(self, executor: UIAutomationExecutor, used_inputs: set[str], log: Callable) -> bool:
        fields = self._observe_fillable_modal_fields(executor)
        if not fields:
            return False
        log(f"      检测到弹窗，开始按弹窗级流程处理 {len(fields)} 个字段")
        filled = self._fill_remaining_modal_fields(executor, used_inputs, log)
        filled += self._try_fill_required_dropdowns(executor, log)
        unresolved = self._unresolved_modal_fields(executor)
        if unresolved:
            labels = ", ".join((item.get("label") or item.get("summary") or item.get("selector") or "未知字段")[:30] for item in unresolved[:5])
            log(f"      弹窗仍有未完成字段，暂不点击确认: {labels}")
            return filled > 0
        confirm = self._find_modal_confirm_button(executor)
        if not confirm:
            log("      弹窗字段处理完成，但未找到确认按钮")
            return filled > 0
        try:
            log(f"      弹窗确认按钮: {confirm.get('summary') or confirm.get('selector')}")
            self._perform_modal_click(executor, confirm["selector"])
            time.sleep(0.5)
            return True
        except Exception as e:
            log(f"      弹窗确认失败: {e}")
            return filled > 0

    def _find_modal_confirm_button(self, executor: UIAutomationExecutor) -> Optional[dict]:
        if not executor.driver:
            return None
        script = r'''
        function visible(el) {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && style.display !== 'none';
        }
        function textOf(el) {
            return String(el.innerText || el.textContent || el.value || el.getAttribute('aria-label') || el.getAttribute('title') || '').replace(/\s+/g, ' ').trim();
        }
        function numericZ(el) {
            let best = 0;
            for (let node = el; node && node.nodeType === Node.ELEMENT_NODE; node = node.parentElement) {
                const z = window.getComputedStyle(node).zIndex;
                const parsed = Number.parseInt(z, 10);
                if (!Number.isNaN(parsed)) best = Math.max(best, parsed);
            }
            return best;
        }
        function isModal(el) {
            if (!el || !visible(el)) return false;
            const cls = String(el.className || '').toLowerCase();
            const role = String(el.getAttribute('role') || '').toLowerCase();
            const aria = String(el.getAttribute('aria-modal') || '').toLowerCase();
            const text = textOf(el).slice(0, 800);
            const fieldCount = el.querySelectorAll('input, textarea, select, button, [role="button"], [role="combobox"], [aria-haspopup="listbox"], .ant-select, .el-select, [class*="select"]').length;
            if (!fieldCount) return false;
            return role === 'dialog' || aria === 'true' || /modal|dialog|drawer|popover|popup/.test(cls) ||
                (text && /确定|确认|取消|提交|保存/.test(text));
        }
        function scoreModal(el) {
            const cls = String(el.className || '').toLowerCase();
            const rect = el.getBoundingClientRect();
            let score = numericZ(el) * 10;
            if (el.getAttribute('role') === 'dialog' || el.getAttribute('aria-modal') === 'true') score += 1000;
            if (/modal|dialog|drawer|popover|popup/.test(cls)) score += 500;
            if (/mask|backdrop|overlay/.test(cls)) score -= 300;
            score += Math.min(100, el.querySelectorAll('input, textarea, select, button, [role="button"], [role="combobox"]').length * 5);
            score += Math.min(100, rect.top + rect.left) / 100;
            return score;
        }
        const roots = Array.from(document.querySelectorAll('[role="dialog"], [aria-modal="true"], .ant-modal:not(.ant-modal-hidden), .ant-modal-content, .el-dialog, .modal, .dialog, .drawer, .popover, .popup, body > div'))
            .filter(isModal)
            .sort((a, b) => scoreModal(b) - scoreModal(a));
        const root = roots[0];
        if (!root) return null;
        const buttons = Array.from(root.querySelectorAll('button, [role="button"], input[type="button"], input[type="submit"]'))
            .filter(visible)
            .map(el => {
                const rect = el.getBoundingClientRect();
                const text = textOf(el);
                const cls = String(el.className || '').toLowerCase();
                let score = 0;
                if (/^(确定|确认|提交|保存|ok|confirm|submit|save)$/i.test(text)) score += 80;
                else if (/确定|确认|提交|保存|ok|confirm|submit|save/i.test(text)) score += 45;
                if (/primary|confirm|submit|save/.test(cls)) score += 20;
                if (/取消|关闭|返回|重置|cancel|close|reset/i.test(text)) score -= 100;
                score += Math.min(20, Math.max(0, rect.left / 100));
                score += Math.min(20, Math.max(0, rect.top / 100));
                return {el, text, score, left: rect.left, top: rect.top};
            })
            .filter(item => item.score > 0)
            .sort((a, b) => b.score - a.score || b.left - a.left || b.top - a.top);
        if (!buttons.length) return null;
        const item = buttons[0];
        const token = 'confirm-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 8);
        item.el.setAttribute('data-agent-modal-field', token);
        return {selector: '[data-agent-modal-field="' + token + '"]', summary: textOf(item.el).slice(0, 120), score: item.score};
        '''
        try:
            return executor.driver.execute_script(script)
        except Exception:
            return None

    def _perform_modal_input(self, executor: UIAutomationExecutor, selector: str, value: str) -> bool:
        if not executor.driver:
            return False
        script = r'''
        const selector = arguments[0];
        const value = arguments[1];
        const el = document.querySelector(selector);
        if (!el) throw new Error('modal field not found: ' + selector);
        const rect = el.getBoundingClientRect();
        const style = window.getComputedStyle(el);
        if (rect.width <= 0 || rect.height <= 0 || style.visibility === 'hidden' || style.display === 'none') {
            throw new Error('modal field is not visible: ' + selector);
        }
        if (!el.getAttribute('data-agent-modal-field')) {
            throw new Error('refusing non-modal-scoped field: ' + selector);
        }
        function setNativeValue(node, nextValue) {
            const proto = node instanceof HTMLTextAreaElement ? window.HTMLTextAreaElement.prototype : window.HTMLInputElement.prototype;
            const setter = Object.getOwnPropertyDescriptor(proto, 'value')?.set;
            if (setter) setter.call(node, nextValue);
            else node.value = nextValue;
        }
        el.scrollIntoView({block: 'center'});
        el.focus();
        if ('value' in el) {
            setNativeValue(el, '');
            el.dispatchEvent(new Event('input', {bubbles: true}));
            setNativeValue(el, value);
            el.dispatchEvent(new Event('input', {bubbles: true}));
            el.dispatchEvent(new Event('change', {bubbles: true}));
            el.blur();
            return String(el.value || '') === String(value);
        }
        el.textContent = value;
        el.dispatchEvent(new Event('input', {bubbles: true}));
        return String(el.textContent || '').includes(String(value));
        '''
        ok = bool(executor.driver.execute_script(script, selector, value))
        time.sleep(0.2)
        return ok

    def _modal_field_value(self, executor: UIAutomationExecutor, selector: str) -> str:
        if not executor.driver:
            return ""
        script = r'''
        const el = document.querySelector(arguments[0]);
        if (!el) return '';
        const tag = el.tagName.toLowerCase();
        const role = el.getAttribute('role') || '';
        const cls = String(el.className || '').toLowerCase();
        if (tag === 'select') {
            return el.options && el.selectedIndex >= 0 ? String(el.options[el.selectedIndex].text || '') : '';
        }
        if (role === 'combobox' || el.getAttribute('aria-haspopup') === 'listbox' || cls.includes('select')) {
            const selectedItems = Array.from(el.querySelectorAll('.ant-select-selection-item:not(.ant-select-selection-placeholder), .el-select__tags-text, [class*="selection-item"]:not([class*="placeholder"]), [class*="selected-value"]'))
                .filter(item => {
                    const rect = item.getBoundingClientRect();
                    const style = window.getComputedStyle(item);
                    return rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && style.display !== 'none';
                })
                .map(item => item.innerText || item.textContent || item.getAttribute('title') || '')
                .filter(Boolean);
            if (selectedItems.length) return String(selectedItems.join(' ')).replace(/\s+/g, ' ').trim();
            const valueNode = el.matches('input') ? el : el.querySelector('input');
            if (valueNode && valueNode.value && valueNode.getAttribute('readonly') !== null) return String(valueNode.value || '').trim();
            return String(el.value || '').trim();
        }
        return String(el.value || '').trim();
        '''
        try:
            return str(executor.driver.execute_script(script, selector) or "").strip()
        except Exception:
            return ""

    def _dropdown_has_value(self, executor: UIAutomationExecutor, selector: str) -> bool:
        value = self._modal_field_value(executor, selector)
        return bool(value and not re.search(r"^(请选择|选择|select|please select|choose|未选择|--|-)", value.strip(), re.I))

    def _try_fill_required_dropdowns(self, executor: UIAutomationExecutor, log: Callable) -> int:
        filled = 0
        for _ in range(8):
            target = None
            for field in self._observe_fillable_modal_fields(executor):
                if field.get("isDropdown") and field.get("required") and not self._modal_field_has_value(field):
                    target = field
                    break
            if not target:
                break
            selector = target.get("selector", "")
            label = target.get("label") or target.get("summary") or selector
            if not selector:
                break
            selected = ""
            for _attempt in range(3):
                before_value = self._modal_field_value(executor, selector)
                self._perform_modal_click(executor, selector)
                selected = self._select_open_dropdown_option(
                    executor,
                    prefer_portal=True,
                    skip_texts={before_value} if before_value and not target.get("multiple") else None,
                    anchor_selector=selector,
                    allow_selected=bool(target.get("multiple")),
                )
                time.sleep(0.3)
                self._close_open_dropdown(executor, selector)
                if selected and self._dropdown_has_value(executor, selector):
                    log(f"      弹窗必填下拉补选: {label[:40]} = {self._modal_field_value(executor, selector) or selected}")
                    filled += 1
                    break
            else:
                log(f"      弹窗必填下拉仍未选择: {label[:40]}")
                break
        return filled

    def _perform_modal_click(self, executor: UIAutomationExecutor, selector: str) -> None:
        if not executor.driver:
            return
        script = r'''
        const selector = arguments[0];
        const el = document.querySelector(selector);
        if (!el) throw new Error('modal element not found: ' + selector);
        const rect = el.getBoundingClientRect();
        const style = window.getComputedStyle(el);
        if (rect.width <= 0 || rect.height <= 0 || style.visibility === 'hidden' || style.display === 'none') {
            throw new Error('modal element is not visible: ' + selector);
        }
        if (!el.getAttribute('data-agent-modal-field')) {
            throw new Error('refusing non-modal-scoped element: ' + selector);
        }
        el.scrollIntoView({block: 'center'});
        el.click();
        return true;
        '''
        executor.driver.execute_script(script, selector)
        time.sleep(0.3)

    def _modal_field_key(self, field: dict) -> str:
        raw = field.get("fieldKey") or field.get("label") or field.get("summary") or field.get("selector") or ""
        return self._normalise_text(str(raw))

    def _modal_field_has_value(self, field: dict) -> bool:
        value = str(field.get("displayValue") or "").strip()
        if not value:
            return False
        return not re.search(r"^(请选择|选择|select|please select|choose|未选择|--|-)", value, re.I)

    def _unresolved_modal_fields(self, executor: UIAutomationExecutor) -> list[dict]:
        unresolved = []
        for field in self._observe_fillable_modal_fields(executor):
            if field.get("required") and not self._modal_field_has_value(field):
                unresolved.append(field)
        return unresolved

    def _close_open_dropdown(self, executor: UIAutomationExecutor, anchor_selector: str = "") -> None:
        if not executor.driver or not anchor_selector:
            return
        script = r'''
        const anchor = document.querySelector(arguments[0]);
        if (!anchor) return true;
        const input = anchor.matches('input, textarea') ? anchor : anchor.querySelector('input, textarea');
        const target = input || anchor;
        for (const type of ['keydown', 'keyup']) {
            target.dispatchEvent(new KeyboardEvent(type, {
                key: 'Escape', code: 'Escape', keyCode: 27, which: 27,
                bubbles: false, cancelable: true
            }));
        }
        if (input && input.blur) input.blur();
        if (anchor.blur) anchor.blur();
        return true;
        '''
        try:
            executor.driver.execute_script(script, anchor_selector)
            time.sleep(0.2)
        except Exception:
            pass

    def _fill_remaining_modal_fields(self, executor: UIAutomationExecutor, used_inputs: set[str], log: Callable) -> int:
        filled = 0
        processed_field_keys: set[str] = set()
        failed_field_keys: set[str] = set()
        for _ in range(30):
            fields = self._observe_fillable_modal_fields(executor)
            next_field = None
            for field in fields:
                selector = field.get("selector", "")
                field_key = self._modal_field_key(field)
                if not selector or selector in used_inputs or (field_key and field_key in processed_field_keys) or (field_key and field_key in failed_field_keys):
                    continue
                if field.get("isDropdown") and field.get("required") and not self._modal_field_has_value(field):
                    next_field = field
                    break
                if field.get("hasValue") or self._modal_field_has_value(field):
                    if not field.get("required"):
                        used_inputs.add(selector)
                        if field_key:
                            processed_field_keys.add(field_key)
                    continue
                next_field = field
                break
            if not next_field:
                break

            selector = next_field["selector"]
            field_key = self._modal_field_key(next_field)
            label = next_field.get("label") or next_field.get("summary") or selector
            try:
                if next_field.get("isDropdown"):
                    selected = ""
                    selected_committed = False
                    for attempt in range(3):
                        before_value = self._modal_field_value(executor, selector)
                        self._perform_modal_click(executor, selector)
                        selected = self._select_open_dropdown_option(
                            executor,
                            prefer_portal=True,
                            skip_texts={before_value} if before_value and not next_field.get("multiple") else None,
                            anchor_selector=selector,
                            allow_selected=bool(next_field.get("multiple")),
                        )
                        time.sleep(0.3)
                        after_value = self._modal_field_value(executor, selector)
                        selected_committed = bool(
                            selected and after_value and self._dropdown_has_value(executor, selector)
                            and (
                                bool(next_field.get("multiple"))
                                or self._normalise_text(after_value) != self._normalise_text(before_value)
                            )
                        )
                        self._close_open_dropdown(executor, selector)
                        if selected_committed:
                            break
                    if not selected_committed:
                        log(f"      弹窗字段选择失败，稍后重试: {label[:40]}")
                        self._close_open_dropdown(executor, selector)
                        if field_key:
                            failed_field_keys.add(field_key)
                        continue
                    log(f"      弹窗字段选择: {label[:40]} = {self._modal_field_value(executor, selector) or selected}")
                    used_inputs.add(selector)
                    if field_key:
                        processed_field_keys.add(field_key)
                    filled += 1
                else:
                    value = self._random_value_for_target(label)
                    if not self._perform_modal_input(executor, selector, value):
                        time.sleep(0.2)
                        if self._modal_field_value(executor, selector) != value:
                            used_inputs.add(selector)
                            if field_key:
                                processed_field_keys.add(field_key)
                            continue
                    log(f"      弹窗字段填写: {label[:40]} = {value}")
                    used_inputs.add(selector)
                    if field_key:
                        processed_field_keys.add(field_key)
                    self._last_input_values.append(value)
                    filled += 1
            except Exception:
                used_inputs.add(selector)
                if field_key:
                    processed_field_keys.add(field_key)
        return filled

    def _observe_fillable_modal_fields(self, executor: UIAutomationExecutor) -> list[dict]:
        if not executor.driver:
            return []
        script = r'''
        function visible(el) {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && style.display !== 'none';
        }
        function shortText(value, limit) {
            const text = String(value || '').replace(/\s+/g, ' ').trim();
            return text.length <= limit ? text : text.slice(0, limit);
        }
        function numericZ(el) {
            let best = 0;
            for (let node = el; node && node.nodeType === Node.ELEMENT_NODE; node = node.parentElement) {
                const z = window.getComputedStyle(node).zIndex;
                const parsed = Number.parseInt(z, 10);
                if (!Number.isNaN(parsed)) best = Math.max(best, parsed);
            }
            return best;
        }
        function isModal(el) {
            if (!el || !visible(el)) return false;
            const cls = String(el.className || '').toLowerCase();
            const role = String(el.getAttribute('role') || '').toLowerCase();
            const aria = String(el.getAttribute('aria-modal') || '').toLowerCase();
            const text = shortText(el.innerText || '', 800);
            const fieldCount = el.querySelectorAll('input, textarea, select, button, [role="button"], [role="combobox"], [aria-haspopup="listbox"], .ant-select, .el-select, [class*="select"]').length;
            if (!fieldCount) return false;
            return role === 'dialog' || aria === 'true' || /modal|dialog|drawer|popover|popup/.test(cls) ||
                (text && /确定|确认|取消|提交|保存/.test(text));
        }
        function scoreModal(el) {
            const cls = String(el.className || '').toLowerCase();
            const rect = el.getBoundingClientRect();
            let score = numericZ(el) * 10;
            if (el.getAttribute('role') === 'dialog' || el.getAttribute('aria-modal') === 'true') score += 1000;
            if (/modal|dialog|drawer|popover|popup/.test(cls)) score += 500;
            if (/mask|backdrop|overlay/.test(cls)) score -= 300;
            score += Math.min(100, el.querySelectorAll('input, textarea, select, [role="combobox"], [aria-haspopup="listbox"], .ant-select, .el-select, [class*="select"]').length * 5);
            score += Math.min(100, rect.top + rect.left) / 100;
            return score;
        }
        function labelFor(el) {
            const parts = [];
            const formItem = el.closest('.ant-form-item, .el-form-item, [class*="form-item"], [class*="form_item"], [class*="field"], .form-group');
            if (formItem) {
                const explicitLabels = Array.from(formItem.querySelectorAll('label, .ant-form-item-label, .el-form-item__label, [class*="label"]'))
                    .filter(visible)
                    .map(item => item.innerText || item.textContent || '')
                    .filter(text => text && text.length <= 80 && !/请选择|确定|确认|取消/.test(text));
                if (explicitLabels.length) parts.push(explicitLabels.slice(0, 2).join(' '));
            }
            if (el.id) {
                const label = document.querySelector('label[for="' + CSS.escape(el.id) + '"]');
                if (label && visible(label)) parts.push(label.innerText || '');
            }
            const innerInput = el.matches('input, textarea, select') ? null : el.querySelector('input, textarea, select');
            for (const attr of ['placeholder', 'aria-label', 'title', 'name', 'id']) {
                parts.push(el.getAttribute(attr) || '');
                if (innerInput) parts.push(innerInput.getAttribute(attr) || '');
            }
            for (const sib of [el.previousElementSibling, el.nextElementSibling]) {
                if (sib && visible(sib)) parts.push(sib.innerText || sib.getAttribute('aria-label') || '');
            }
            let parent = el.parentElement;
            for (let i = 0; parent && i < 5; i++, parent = parent.parentElement) {
                const labels = Array.from(parent.querySelectorAll(':scope > label, :scope > span, :scope > div'))
                    .filter(node => visible(node) && !node.contains(el))
                    .map(item => item.innerText || '')
                    .filter(text => text && text.length <= 60 && !/请选择|确定|确认|取消/.test(text));
                if (labels.length) parts.push(labels.slice(0, 3).join(' '));
            }
            return shortText(parts.join(' '), 140);
        }
        function placeholderLike(value) {
            return /^(请选择|选择|select|please select|choose|未选择|--|-)/.test(String(value || '').replace(/\s+/g, ' ').trim().toLowerCase());
        }
        function requiredFor(el, label) {
            if (el.required || el.getAttribute('required') !== null || el.getAttribute('aria-required') === 'true') return true;
            const formItem = el.closest('.ant-form-item, .el-form-item, [class*="form-item"], [class*="form_item"], .form-group');
            for (let node = el; node && node !== document.body; node = node.parentElement) {
                const cls = String(node.className || '').toLowerCase();
                if (/required/.test(cls) || node.querySelector('.ant-form-item-required, .el-form-item__label.is-required, [class*="required"]')) {
                    const text = shortText(node.innerText || '', 240);
                    if (text.includes('*') || /required|必填/.test(text) || cls.includes('required')) return true;
                }
                if (node === formItem || node.contains(formItem)) break;
            }
            if (formItem) {
                const cls = String(formItem.className || '').toLowerCase();
                const labelNode = formItem.querySelector('label, .ant-form-item-label, .el-form-item__label, [class*="label"]');
                const text = shortText((labelNode ? labelNode.innerText : formItem.innerText) || '', 240);
                if (/required|is-required/.test(cls) || text.includes('*') || /必填|required/i.test(text)) return true;
            }
            return /\*|必填|required/i.test(label || '');
        }
        function isDropdownElement(el) {
            const tag = el.tagName.toLowerCase();
            const role = String(el.getAttribute('role') || '').toLowerCase();
            const cls = String(el.className || '').toLowerCase();
            return tag === 'select' || role === 'combobox' || el.getAttribute('aria-haspopup') === 'listbox' || /(^|\s|-)select(\s|-|_|$)/.test(cls) || cls.includes('ant-select') || cls.includes('el-select');
        }
        function clickableFieldRoot(el) {
            if (!el) return el;
            const wrapper = el.closest('.ant-select, .el-select, [role="combobox"], [aria-haspopup="listbox"]');
            if (wrapper && visible(wrapper)) return wrapper;
            return el;
        }
        function displayValueFor(el, isDropdown) {
            const tag = el.tagName.toLowerCase();
            if (tag === 'select') return el.options && el.selectedIndex >= 0 ? el.options[el.selectedIndex].text : '';
            if (!isDropdown) return el.value || '';
            const selectedItems = Array.from(el.querySelectorAll('.ant-select-selection-item:not(.ant-select-selection-placeholder), .el-select__tags-text, [class*="selection-item"]:not([class*="placeholder"]), [class*="selected-value"]'))
                .filter(visible)
                .map(item => item.innerText || item.textContent || item.getAttribute('title') || '')
                .filter(Boolean);
            if (selectedItems.length) return selectedItems.join(' ');
            const placeholder = el.querySelector('.ant-select-selection-placeholder, .el-select__placeholder, [class*="placeholder"]');
            if (placeholder && visible(placeholder)) return placeholder.innerText || placeholder.textContent || '';
            const input = el.matches('input') ? el : el.querySelector('input');
            return input ? (input.value || input.getAttribute('placeholder') || '') : '';
        }
        const roots = Array.from(document.querySelectorAll('[role="dialog"], [aria-modal="true"], .ant-modal:not(.ant-modal-hidden), .ant-modal-content, .el-dialog, .modal, .dialog, .drawer, .popover, .popup, body > div'))
            .filter(isModal)
            .sort((a, b) => scoreModal(b) - scoreModal(a));
        const root = roots[0];
        if (!root) return [];
        const rawFields = Array.from(root.querySelectorAll('input, textarea, select, [role="combobox"], [aria-haspopup="listbox"], .ant-select, .el-select, [class*="select"]'))
            .map(clickableFieldRoot)
            .filter(el => el && root.contains(el) && visible(el))
            .filter(el => !el.closest('[role="listbox"], [role="menu"], .ant-select-dropdown, .el-select-dropdown, .select-dropdown, .dropdown-menu'));
        const seenFields = new Set();
        return rawFields
            .filter(el => {
                if (seenFields.has(el)) return false;
                seenFields.add(el);
                return true;
            })
            .filter(el => !rawFields.some(other => other !== el && other.contains(el) && isDropdownElement(other)))
            .map((el, index) => {
                const tag = el.tagName.toLowerCase();
                const type = (el.getAttribute('type') || '').toLowerCase();
                const role = el.getAttribute('role') || '';
                const label = labelFor(el);
                const stableKey = shortText([
                    el.getAttribute('name') || '',
                    el.id || '',
                    el.getAttribute('aria-label') || '',
                    el.getAttribute('placeholder') || '',
                    label
                ].filter(Boolean).join(' '), 180);
                const cls = String(el.className || '').toLowerCase();
                const isDropdown = isDropdownElement(el);
                const disabled = Boolean(el.disabled || el.getAttribute('disabled') || el.getAttribute('aria-disabled') === 'true' || cls.includes('disabled'));
                const readonly = Boolean((el.readOnly || el.getAttribute('readonly')) && !isDropdown);
                const inputValue = el.querySelector('input')?.value || '';
                const multiple = Boolean(
                    el.getAttribute('aria-multiselectable') === 'true' ||
                    el.getAttribute('multiple') !== null ||
                    cls.includes('multiple') || cls.includes('tags') ||
                    el.querySelector('.ant-select-selection-overflow, .ant-select-selection-item-remove, .el-select__tags')
                );
                const displayValue = displayValueFor(el, isDropdown);
                const required = requiredFor(el, label);
                const hasValue = Boolean(String(displayValue || '').trim() && !placeholderLike(displayValue));
                let token = el.getAttribute('data-agent-modal-field');
                if (!token) {
                    token = 'field-' + Date.now().toString(36) + '-' + index + '-' + Math.random().toString(36).slice(2, 8);
                    el.setAttribute('data-agent-modal-field', token);
                }
                return {
                    selector: '[data-agent-modal-field="' + token + '"]',
                    tag,
                    type,
                    role,
                    className: el.className || '',
                    label,
                    fieldKey: stableKey,
                    summary: shortText([tag, type, role, label].join(' '), 160),
                    disabled,
                    readonly,
                    isDropdown,
                    multiple,
                    required,
                    displayValue: shortText(displayValue, 120),
                    hasValue,
                };
            })
            .filter(item => !item.disabled && !item.readonly)
            .filter(item => item.isDropdown || (['input', 'textarea'].includes(item.tag) && !['button', 'submit', 'hidden', 'checkbox', 'radio', 'file'].includes(item.type)))
            .filter(item => !/(编码|刷新|搜索|查询|filter|search|\bcode\b)/i.test(item.label || ''))
            .slice(0, 40);
        '''
        try:
            return executor.driver.execute_script(script) or []
        except Exception:
            return []

    def _select_open_dropdown_option(self, executor: UIAutomationExecutor, prefer_portal: bool = False, skip_texts: Optional[set[str]] = None, anchor_selector: str = "", allow_selected: bool = False) -> str:
        if not executor.driver:
            return ""
        skip_texts = {self._normalise_text(text) for text in (skip_texts or set()) if text}
        script = r'''
        const preferPortal = Boolean(arguments[0]);
        const skipTexts = new Set((arguments[1] || []).map(value => String(value || '').replace(/\s+/g, '').toLowerCase()).filter(Boolean));
        const anchor = arguments[2] ? document.querySelector(arguments[2]) : null;
        const allowSelected = Boolean(arguments[3]);
        const anchorRect = anchor ? anchor.getBoundingClientRect() : null;
        const activeId = anchor ? (anchor.getAttribute('aria-controls') || anchor.getAttribute('aria-owns') || '') : '';
        function normaliseText(value) {
            return String(value || '').replace(/\s+/g, '').toLowerCase();
        }
        function visible(el) {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && style.display !== 'none';
        }
        function textOf(el) {
            return String(el.innerText || el.textContent || el.getAttribute('title') || el.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim();
        }
        function numericZ(el) {
            let best = 0;
            for (let node = el; node && node.nodeType === Node.ELEMENT_NODE; node = node.parentElement) {
                const z = window.getComputedStyle(node).zIndex;
                const parsed = Number.parseInt(z, 10);
                if (!Number.isNaN(parsed)) best = Math.max(best, parsed);
            }
            return best;
        }
        function optionRoot(el) {
            return el.closest('[role="listbox"], [role="menu"], .ant-select-dropdown, .el-select-dropdown, .select-dropdown, .dropdown-menu, .menu, .popover, .popup') || el.parentElement;
        }
        function distanceToAnchor(root) {
            if (!anchorRect || !root) return 0;
            const rect = root.getBoundingClientRect();
            const dx = Math.abs((rect.left + rect.width / 2) - (anchorRect.left + anchorRect.width / 2));
            const verticalGap = Math.min(Math.abs(rect.top - anchorRect.bottom), Math.abs(rect.bottom - anchorRect.top));
            return dx + Math.max(0, verticalGap) * 2;
        }
        function candidateScore(el) {
            const rect = el.getBoundingClientRect();
            const root = optionRoot(el);
            const rootCls = String(root?.className || '').toLowerCase();
            let score = numericZ(root || el) * 10;
            if (root && visible(root)) score += 100;
            if (/select|dropdown|listbox|menu|popover|popup/.test(rootCls)) score += 200;
            if (activeId && root && (root.id === activeId || root.querySelector('#' + CSS.escape(activeId)))) score += 1000;
            if (preferPortal && root && !root.closest('[role="dialog"], [aria-modal="true"], .ant-modal, .modal, .dialog, .drawer')) score += 80;
            if (anchorRect && root) score += Math.max(0, 600 - distanceToAnchor(root));
            score += Math.max(0, 1000 - rect.top) / 1000;
            return score;
        }
        function clickOption(el) {
            const target = el.firstElementChild && textOf(el.firstElementChild) === textOf(el) ? el.firstElementChild : el;
            target.scrollIntoView({block: 'center'});
            target.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true, cancelable: true, view: window}));
            target.dispatchEvent(new MouseEvent('mousedown', {bubbles: true, cancelable: true, view: window}));
            target.dispatchEvent(new PointerEvent('pointerup', {bubbles: true, cancelable: true, view: window}));
            target.dispatchEvent(new MouseEvent('mouseup', {bubbles: true, cancelable: true, view: window}));
            target.click();
        }
        const selector = [
            '[role="option"]',
            '[aria-selected]',
            '.ant-select-item-option:not(.ant-select-item-option-grouped)',
            '.ant-select-dropdown .ant-select-item-option-content',
            '.ant-cascader-menu-item',
            '.el-select-dropdown__item',
            '.select-option',
            '.dropdown-menu li',
            '[role="listbox"] li',
            '[role="menuitem"]'
        ].join(', ');
        const candidates = Array.from(document.querySelectorAll(selector))
            .filter(el => visible(el) && textOf(el))
            .map(el => {
                const root = optionRoot(el);
                const option = el.closest('[role="option"], .ant-select-item-option, .el-select-dropdown__item, .ant-cascader-menu-item, li, [role="menuitem"]') || el;
                const text = textOf(el);
                const cls = String(option.className || el.className || '').toLowerCase();
                const disabled = option.getAttribute('aria-disabled') === 'true' || option.disabled || cls.includes('disabled');
                const selected = option.getAttribute('aria-selected') === 'true' || cls.includes('selected');
                return {el: option, text, disabled, selected, score: candidateScore(option), root};
            })
            .filter(item => !item.disabled)
            .filter(item => allowSelected || !item.selected)
            .filter(item => !/请选择|无数据|暂无|取消|确定|确认|关闭|close/i.test(item.text))
            .filter(item => !skipTexts.has(normaliseText(item.text)))
            .filter(item => item.text.length <= 120)
            .sort((a, b) => b.score - a.score || Number(a.selected) - Number(b.selected));
        const seen = new Set();
        for (const item of candidates) {
            const key = normaliseText(item.text) + '|' + item.score;
            if (seen.has(key)) continue;
            seen.add(key);
            clickOption(item.el);
            return item.text.slice(0, 120);
        }
        return '';
        '''
        try:
            selected = executor.driver.execute_script(script, prefer_portal, list(skip_texts), anchor_selector, allow_selected) or ""
            if selected:
                time.sleep(0.5)
            return selected
        except Exception:
            return ""

    def _has_positive_match(self, elements: list[dict], intent: dict) -> bool:
        for element in elements:
            score = self._score_element_for_intent(element, intent)
            if score > 0 and self._is_element_match_acceptable(element, intent, score):
                return True
        return False

    def _adapt_click_target_with_ai(self, target: str, elements: list[dict], ctx: Optional[SessionContext]) -> str:
        visible = []
        for element in elements[:40]:
            summary = element.get("summary", "")
            if summary:
                visible.append(summary)
        if not target or not visible:
            return target
        prompt = f"""你是通用浏览器测试智能体。当前要点击的语义目标是：{target}
用户完整任务：{ctx.mission if ctx else ""}
当前页面可交互元素摘要：
{chr(10).join(visible[:30])}

如果页面中有与目标语义等价或能切换到目标状态的可见元素，请只返回该元素摘要中最关键的可见文本或属性词；如果没有合适元素，返回原目标。不要解释，不要返回 JSON。"""
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "你只输出一个短语，用于在当前页面匹配可点击元素。"},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.1,
                max_tokens=50,
            )
            adapted = response.choices[0].message.content.strip().strip('"“”`')
            if adapted and len(adapted) <= 40:
                return adapted
        except Exception:
            return target
        return target

    def _is_element_match_acceptable(self, element: dict, intent: dict, score: int) -> bool:
        action = intent.get("action", "")
        target = self._normalise_text(intent.get("target", ""))
        direct_text = self._normalise_text(" ".join(str(element.get(k, "")) for k in (
            "text", "placeholder", "name", "id", "aria", "title", "alt", "href", "src"
        )))
        local_text = self._normalise_text(" ".join(str(element.get(k, "")) for k in (
            "text", "placeholder", "name", "id", "aria", "title", "alt", "href", "src", "nearby", "siblingText"
        )))
        if action == "click":
            if target and target in direct_text:
                return True
            if target and target in local_text and len(local_text) <= 120:
                return True
            direct_token_score = sum(1 for token in self._semantic_tokens(target) if token and token in direct_text)
            if direct_token_score >= 2:
                return True
            local_token_score = sum(1 for token in self._semantic_tokens(target) if token and token in local_text)
            return local_token_score >= 2 and len(local_text) <= 120
        if action == "input" and score >= 30:
            return True
        if action == "input":
            target_tokens = self._semantic_tokens(target)
            if any(token and token in direct_text for token in target_tokens):
                return True
            if any(word in target for word in ("密码", "password", "pwd")) and element.get("type") == "password":
                return True
            if any(word in target for word in ("邮箱", "email")) and element.get("type") == "email":
                return True
        return False

    def _find_click_element_by_semantics(self, executor: UIAutomationExecutor, target: str, allow_nearby: bool = False) -> Optional[dict]:
        if not executor.driver or not target:
            return None
        script = r'''
        const target = arguments[0].replace(/\s+/g, '').toLowerCase();
        const allowNearby = Boolean(arguments[1]);
        function cssPath(el) {
            if (el.getAttribute('data-agent-modal-field')) return '[data-agent-modal-field="' + el.getAttribute('data-agent-modal-field') + '"]';
            if (el.id) return '#' + CSS.escape(el.id);
            const parts = [];
            while (el && el.nodeType === Node.ELEMENT_NODE && parts.length < 4) {
                let part = el.nodeName.toLowerCase();
                if (el.getAttribute('type')) part += '[type="' + CSS.escape(el.getAttribute('type')) + '"]';
                const parent = el.parentElement;
                if (parent) {
                    const same = Array.from(parent.children).filter(e => e.nodeName === el.nodeName);
                    if (same.length > 1) part += ':nth-of-type(' + (same.indexOf(el) + 1) + ')';
                }
                parts.unshift(part);
                el = parent;
            }
            return parts.join(' > ');
        }
        function visible(el) {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && style.display !== 'none';
        }
        function norm(value) { return String(value || '').replace(/\s+/g, '').toLowerCase(); }
        function ownText(el) {
            return norm([
                el.innerText,
                el.value,
                el.getAttribute('aria-label'),
                el.getAttribute('title'),
                el.getAttribute('alt')
            ].join(' '));
        }
        function targetTokens(value) {
            const cleaned = norm(value).replace(/按钮|菜单|一级|二级|弹窗|中的|输入框|文本框|下拉框|确认/g, '');
            const tokens = [];
            for (let i = 0; i < cleaned.length - 1; i++) tokens.push(cleaned.slice(i, i + 2));
            return Array.from(new Set(tokens.filter(Boolean)));
        }
        function tokenScore(text) {
            const tokens = targetTokens(target);
            if (!tokens.length) return 0;
            return tokens.filter(token => text.includes(token)).length;
        }
        function localText(el) {
            const parts = [ownText(el)];
            const parentText = el.parentElement ? norm(el.parentElement.innerText) : '';
            if (parentText && parentText.length <= 80) parts.push(parentText);
            for (const sib of [el.previousElementSibling, el.nextElementSibling]) {
                if (sib && visible(sib)) {
                    const text = norm(sib.innerText || sib.getAttribute('aria-label') || sib.getAttribute('title') || sib.getAttribute('alt'));
                    if (text && text.length <= 80) parts.push(text);
                }
            }
            return parts.join(' ');
        }
        function isClickable(el) {
            if (!el || !visible(el)) return false;
            const tag = el.tagName.toLowerCase();
            const type = (el.getAttribute('type') || '').toLowerCase();
            const role = (el.getAttribute('role') || '').toLowerCase();
            const style = window.getComputedStyle(el);
            return tag === 'button' || tag === 'a' || tag === 'img' || role === 'button' ||
                el.onclick || style.cursor === 'pointer' ||
                (tag === 'input' && ['button', 'submit', 'image'].includes(type));
        }
        function nearestClickable(el) {
            let current = el;
            for (let depth = 0; current && depth < 4; depth++, current = current.parentElement) {
                const text = norm(current.innerText || '');
                if (isClickable(current)) {
                    if (current !== el && text.length > 120) break;
                    return current;
                }
                if (text.length > 120) break;
            }
            const parent = el.parentElement;
            if (!parent) return null;
            const options = [];
            for (const sib of [el.previousElementSibling, el.nextElementSibling]) {
                if (sib && isClickable(sib)) options.push(sib);
                if (sib) options.push(...Array.from(sib.querySelectorAll('*')).filter(isClickable));
            }
            options.push(...Array.from(parent.querySelectorAll('button, a, img, [role="button"], [onclick], input[type="button"], input[type="submit"], input[type="image"]')).filter(isClickable));
            return options[0] || null;
        }
        function descriptor(el) {
            return {
                el,
                text: ownText(el),
                local: localText(el),
                score: 0,
            };
        }
        const clickableSelector = 'button, a, img, [role="button"], [onclick], input[type="button"], input[type="submit"], input[type="image"]';
        const clickables = Array.from(document.querySelectorAll(clickableSelector)).filter(isClickable);
        let candidates = clickables.map(descriptor).filter(item => item.text && item.text.includes(target));
        candidates.forEach(item => item.score = 1000 - item.text.length);
        if (!candidates.length && allowNearby) {
            candidates = clickables.map(descriptor).filter(item => item.local && item.local.includes(target) && item.local.length <= 120);
            candidates.forEach(item => item.score = 700 - item.local.length);
        }
        if (!candidates.length && allowNearby) {
            candidates = clickables
                .map(descriptor)
                .filter(item => item.local && item.local.length <= 120 && tokenScore(item.local) >= 2);
            candidates.forEach(item => item.score = 500 + tokenScore(item.local) * 20 - item.local.length);
        }
        if (!candidates.length && allowNearby) {
            const textNodes = Array.from(document.querySelectorAll('label, span, div, p, li, strong, em'))
                .filter(el => visible(el))
                .map(el => ({label: el, text: ownText(el)}))
                .filter(item => item.text && item.text.length <= 80 && (item.text.includes(target) || tokenScore(item.text) >= 2));
            for (const item of textNodes) {
                const clickable = nearestClickable(item.label);
                if (clickable) candidates.push({el: clickable, text: ownText(clickable), local: item.text, score: 600 + tokenScore(item.text) * 20 - item.text.length});
            }
        }
        if (!candidates.length) return null;
        candidates.sort((a, b) => b.score - a.score);
        const el = candidates[0].el;
        const parentText = el.parentElement ? norm(el.parentElement.innerText || '') : '';
        const siblingText = [el.previousElementSibling, el.nextElementSibling]
            .map(sib => sib && visible(sib) ? (sib.innerText || sib.getAttribute('aria-label') || sib.getAttribute('title') || sib.getAttribute('alt') || '').trim() : '')
            .filter(Boolean)
            .join(' ')
            .slice(0, 120);
        return {
            selector: cssPath(el),
            tag: el.tagName.toLowerCase(),
            type: (el.getAttribute('type') || '').toLowerCase(),
            text: (el.innerText || el.value || '').trim(),
            placeholder: el.getAttribute('placeholder') || '',
            name: el.getAttribute('name') || '',
            id: el.id || '',
            className: el.className || '',
            aria: el.getAttribute('aria-label') || '',
            title: el.getAttribute('title') || '',
            alt: el.getAttribute('alt') || '',
            src: el.getAttribute('src') || '',
            href: el.getAttribute('href') || '',
            nearby: parentText.length <= 80 ? parentText : '',
            siblingText: siblingText,
            summary: [el.tagName.toLowerCase(), (el.innerText || el.value || el.getAttribute('aria-label') || el.getAttribute('title') || el.getAttribute('alt') || '').trim(), siblingText].filter(Boolean).join(' ').slice(0, 160)
        };
        '''
        try:
            return executor.driver.execute_script(script, target, allow_nearby)
        except Exception:
            return None

    def _observe_interactive_elements(self, executor: UIAutomationExecutor) -> list[dict]:
        if not executor.driver:
            return []
        script = r'''
        function cssPath(el) {
            if (el.getAttribute('data-agent-modal-field')) return '[data-agent-modal-field="' + el.getAttribute('data-agent-modal-field') + '"]';
            if (el.id) return '#' + CSS.escape(el.id);
            const parts = [];
            while (el && el.nodeType === Node.ELEMENT_NODE && parts.length < 4) {
                let part = el.nodeName.toLowerCase();
                if (el.name) { part += '[name="' + CSS.escape(el.name) + '"]'; parts.unshift(part); break; }
                if (el.getAttribute('type')) part += '[type="' + CSS.escape(el.getAttribute('type')) + '"]';
                const parent = el.parentElement;
                if (parent) {
                    const same = Array.from(parent.children).filter(e => e.nodeName === el.nodeName);
                    if (same.length > 1) part += ':nth-of-type(' + (same.indexOf(el) + 1) + ')';
                }
                parts.unshift(part);
                el = parent;
            }
            return parts.join(' > ');
        }
        function visible(el) {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && style.display !== 'none';
        }
        function shortText(value, limit) {
            const text = String(value || '').replace(/\s+/g, ' ').trim();
            if (!text) return '';
            return text.length <= limit ? text : '';
        }
        function ownText(el) {
            return shortText(el.innerText || el.value || el.getAttribute('aria-label') || el.getAttribute('title') || el.getAttribute('alt') || '', 120);
        }
        function siblingText(el) {
            const parts = [];
            for (const sib of [el.previousElementSibling, el.nextElementSibling]) {
                if (!sib || !visible(sib)) continue;
                const text = shortText(sib.innerText || sib.getAttribute('aria-label') || sib.getAttribute('title') || sib.getAttribute('alt') || '', 80);
                if (text) parts.push(text);
            }
            return parts.join(' ').slice(0, 120);
        }
        function nearbyText(el) {
            const id = el.id;
            const labelled = id ? document.querySelector('label[for="' + CSS.escape(id) + '"]') : null;
            const text = ownText(el);
            const parentText = el.parentElement ? shortText(el.parentElement.innerText || '', 80) : '';
            if (labelled && labelled.innerText) return shortText(labelled.innerText, 120);
            if (text) return '';
            return parentText;
        }
        function isClickable(el) {
            if (!el || !visible(el)) return false;
            const tag = el.tagName.toLowerCase();
            const type = (el.getAttribute('type') || '').toLowerCase();
            const role = (el.getAttribute('role') || '').toLowerCase();
            const style = window.getComputedStyle(el);
            return tag === 'button' || tag === 'a' || tag === 'img' || role === 'button' ||
                el.onclick || style.cursor === 'pointer' ||
                (tag === 'input' && ['button', 'submit', 'image'].includes(type));
        }
        const selectors = 'input, textarea, select, button, a, img, [role="button"], [onclick], div, span, label';
        return Array.from(document.querySelectorAll(selectors))
            .filter(el => {
                if (!visible(el)) return false;
                const tag = el.tagName.toLowerCase();
                if (['input', 'textarea', 'select', 'button', 'a', 'img', 'label'].includes(tag)) return true;
                if (isClickable(el)) return true;
                return Boolean(shortText(el.innerText || el.getAttribute('aria-label') || el.getAttribute('title') || el.getAttribute('alt') || '', 80));
            })
            .slice(0, 120)
            .map(el => ({
                selector: cssPath(el),
                tag: el.tagName.toLowerCase(),
                type: (el.getAttribute('type') || '').toLowerCase(),
                role: el.getAttribute('role') || '',
                disabled: Boolean(el.disabled || el.getAttribute('disabled')),
                readonly: Boolean(el.readOnly || el.getAttribute('readonly')),
                text: shortText(el.innerText || el.value || el.getAttribute('aria-label') || el.getAttribute('title') || el.getAttribute('placeholder') || '', 120),
                placeholder: el.getAttribute('placeholder') || '',
                name: el.getAttribute('name') || '',
                id: el.id || '',
                className: el.className || '',
                aria: el.getAttribute('aria-label') || '',
                title: el.getAttribute('title') || '',
                alt: el.getAttribute('alt') || '',
                src: el.getAttribute('src') || '',
                href: el.getAttribute('href') || '',
                nearby: nearbyText(el),
                siblingText: siblingText(el),
                clickable: isClickable(el),
            }));
        '''
        try:
            elements = executor.driver.execute_script(script) or []
        except Exception:
            return []
        for element in elements:
            parts = [
                element.get("tag", ""),
                element.get("type", ""),
                element.get("text", ""),
                element.get("placeholder", ""),
                element.get("name", ""),
                element.get("id", ""),
                element.get("aria", ""),
                element.get("title", ""),
                element.get("alt", ""),
                element.get("nearby", ""),
                element.get("siblingText", ""),
            ]
            element["summary"] = " ".join(str(p) for p in parts if p).strip()[:160]
        return elements

    def _score_element_for_intent(self, element: dict, intent: dict) -> int:
        target = self._normalise_text(intent.get("target", ""))
        action = intent.get("action", "")
        haystack = self._normalise_text(" ".join(str(element.get(k, "")) for k in (
            "text", "placeholder", "name", "id", "className", "aria", "title", "alt", "src", "href", "nearby", "siblingText"
        )))
        score = 0
        if target and target in haystack:
            score += 100
        for token in self._semantic_tokens(target):
            if token and token in haystack:
                score += 20
        if action == "input":
            if element.get("tag") in ("input", "textarea", "select"):
                score += 10
            if element.get("disabled") or element.get("readonly"):
                score -= 100
            input_type = element.get("type", "")
            if any(word in target for word in ("密码", "password", "pwd")) and input_type == "password":
                score += 80
            if any(word in target for word in ("邮箱", "email")) and input_type == "email":
                score += 50
            if any(word in target for word in ("电话", "手机", "phone", "mobile")) and input_type in ("tel", "number"):
                score += 30
            if input_type in ("text", "", "search", "email", "tel", "number", "password"):
                score += 5
        if action == "click":
            if element.get("tag") in ("button", "a") or element.get("type") in ("button", "submit"):
                score += 20
            if element.get("text") or element.get("aria") or element.get("title") or element.get("alt"):
                score += 5
        return score

    def _normalise_text(self, value: str) -> str:
        return re.sub(r"\s+", "", str(value).lower())

    def _semantic_tokens(self, value: str) -> list[str]:
        value = self._normalise_text(value)
        value = re.sub(r"按钮|菜单|一级|二级|弹窗|中的|输入框|文本框|下拉框|确认", "", value)
        tokens = re.split(r"[^a-z0-9\u4e00-\u9fff]+", value)
        tokens.extend(value[i:i + 2] for i in range(max(len(value) - 1, 0)))
        return [token for token in tokens if token]
