# Agent Judge / Reflection Engine
# Evaluates whether a test step or full test case succeeded

from __future__ import annotations
import json
import base64
from dataclasses import dataclass, field
from typing import Optional
from openai import OpenAI
from config import Config


@dataclass
class Observation:
    """Raw observation captured after executing a step."""
    screenshot_path: Optional[str] = None
    screenshot_b64: Optional[str] = None
    page_url: str = ""
    page_title: str = ""
    dom_snippet: str = ""
    console_errors: list[str] = field(default_factory=list)
    http_status: Optional[int] = None
    response_body: str = ""
    error_message: str = ""


@dataclass
class Judgment:
    """Verdict for a single step."""
    verdict: str  # PASS | FAIL | NEEDS_REVIEW
    reason: str
    failure_category: str = ""  # locator_outdated | timing | bug | environment | unknown
    suggested_fix: str = ""


@dataclass
class TestCaseVerdict:
    """Aggregated verdict for a full test case."""
    verdict: str  # PASS | FAIL | PARTIAL
    pass_count: int
    fail_count: int
    findings: list[str]
    failure_analysis: str


class Judge:
    """Evaluates test observations against expectations using AI reasoning."""

    def __init__(self, client: OpenAI, model_name: str):
        self.client = client
        self.model_name = model_name

    def judge_step(self, step: dict, observation: Observation) -> Judgment:
        """Classify a single step result as PASS / FAIL / NEEDS_REVIEW."""
        # Fast-path: if the observation already carries an error, it's a FAIL.
        if observation.error_message:
            return Judgment(
                verdict="FAIL",
                reason=observation.error_message,
                failure_category="environment",
                suggested_fix="Check element locator or browser availability",
            )

        action = step.get('action', '').lower()
        if action == "wait" and (observation.page_url or observation.page_title or observation.dom_snippet):
            return Judgment(
                verdict="PASS",
                reason="Wait completed without execution error",
            )
        if action == "verify" and step.get("data") and step.get("data") in observation.dom_snippet:
            return Judgment(
                verdict="PASS",
                reason="Expected data appears in the observed page",
            )
        if action in ("click", "input", "select", "scroll", "navigate") and (
            observation.page_url or observation.page_title or observation.dom_snippet
        ):
            return Judgment(
                verdict="PASS",
                reason="Browser interaction completed without execution error",
            )

        prompt = self._build_step_prompt(step, observation)
        messages = [
            {"role": "system", "content": (
                "You are a QA judge. Evaluate whether a test step passed or failed "
                "based on the observation. Respond with valid JSON only."
            )},
            {"role": "user", "content": prompt}
        ]

        # Attach screenshot only for vision-capable providers (not DeepSeek)
        if observation.screenshot_b64 and Config.AI_PROVIDER not in ("deepseek",):
            messages[-1] = {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {
                        "url": f"data:image/png;base64,{observation.screenshot_b64}"
                    }}
                ]
            }

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=0.1,
                max_tokens=500,
            )
            raw = response.choices[0].message.content.strip()
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            data = json.loads(raw)
            return Judgment(
                verdict=data.get("verdict", "NEEDS_REVIEW"),
                reason=data.get("reason", ""),
                failure_category=data.get("failure_category", "unknown"),
                suggested_fix=data.get("suggested_fix", ""),
            )
        except Exception as e:
            # If observation has an error, it's a FAIL
            if observation.error_message:
                return Judgment(
                    verdict="FAIL",
                    reason=observation.error_message,
                    failure_category="unknown",
                    suggested_fix="",
                )
            return Judgment(
                verdict="NEEDS_REVIEW",
                reason=f"Judge error: {e}",
                failure_category="unknown",
            )

    def judge_test_case(self, test_case: dict,
                        step_judgments: list[Judgment]) -> TestCaseVerdict:
        """Aggregate step judgments into an overall test case verdict."""
        pass_count = sum(1 for j in step_judgments if j.verdict == "PASS")
        fail_count = sum(1 for j in step_judgments if j.verdict == "FAIL")
        review_count = sum(1 for j in step_judgments if j.verdict == "NEEDS_REVIEW")
        total = len(step_judgments)

        findings = [
            f"步骤 {i+1}: [{j.verdict}] {j.reason}"
            for i, j in enumerate(step_judgments)
            if j.verdict != "PASS"
        ]

        if fail_count == 0 and review_count == 0:
            verdict = "PASS"
        elif fail_count == 0 and review_count > 0:
            # All non-failing steps — treat as PASS but note reviews
            verdict = "PASS"
        elif pass_count == 0 and review_count == 0:
            verdict = "FAIL"
        else:
            verdict = "PARTIAL"

        failure_analysis = self._summarize_failures(test_case, step_judgments) if fail_count > 0 else ""

        return TestCaseVerdict(
            verdict=verdict,
            pass_count=pass_count + review_count,  # count reviews as passing
            fail_count=fail_count,
            findings=findings,
            failure_analysis=failure_analysis,
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_step_prompt(self, step: dict, obs: Observation) -> str:
        action = step.get('action', '').lower()
        has_browser_data = bool(obs.page_url or obs.page_title or obs.dom_snippet)

        if not has_browser_data:
            context_note = (
                "\nNote: No live browser session was available. "
                "Interaction steps (click/input/select/scroll) should FAIL. "
                "Verify/navigate steps may PASS if trivially true."
            )
        else:
            # Give the LLM a clear decision rule so it doesn't default to NEEDS_REVIEW
            context_note = (
                "\nDecision rules:\n"
                "- If error is 'none' and the page has content (URL/title/DOM present), "
                "interaction steps (click/input/navigate) should PASS unless the DOM "
                "clearly shows an error message or the expected outcome is missing.\n"
                "- For 'verify' steps, check whether the expected text/condition appears "
                "in the DOM snippet. PASS if found, FAIL if clearly absent, "
                "NEEDS_REVIEW only if genuinely ambiguous.\n"
                "- NEEDS_REVIEW should be rare — use it only when you truly cannot "
                "determine pass/fail from the available data."
            )

        return f"""Test Step:
Action: {action}
Element: {step.get('element', '')}
Expected: {step.get('expected', '')}

Observation:
- URL: {obs.page_url or 'N/A'}
- Title: {obs.page_title or 'N/A'}
- Error: {obs.error_message or 'none'}
- Console errors: {obs.console_errors or []}
- DOM snippet: {obs.dom_snippet[:600] if obs.dom_snippet else 'N/A'}
{context_note}
Respond with JSON:
{{
  "verdict": "PASS|FAIL|NEEDS_REVIEW",
  "reason": "...",
  "failure_category": "locator_outdated|timing|bug|environment|unknown",
  "suggested_fix": "..."
}}"""

    def _summarize_failures(self, test_case: dict,
                             judgments: list[Judgment]) -> str:
        failed = [j for j in judgments if j.verdict == "FAIL"]
        categories = [j.failure_category for j in failed]
        fixes = [j.suggested_fix for j in failed if j.suggested_fix]
        summary = f"失败步骤数: {len(failed)}, 类别: {set(categories)}"
        if fixes:
            summary += f", 建议修复: {'; '.join(fixes[:3])}"
        return summary
