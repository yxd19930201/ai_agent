# Agent Mission Planner
# Decomposes high-level user missions into structured test objectives

from __future__ import annotations
import json
from dataclasses import dataclass, field
from typing import Optional
from openai import OpenAI
from config import Config


@dataclass
class TestObjective:
    id: str
    description: str
    type: str  # functional | regression | exploratory | boundary | fault_tolerance
    priority: str  # high | medium | low
    dependencies: list[str] = field(default_factory=list)


@dataclass
class TestPlan:
    mission: str
    target_url: Optional[str]
    objectives: list[TestObjective]
    estimated_steps: int
    risk_areas: list[str]


class MissionPlanner:
    """Decomposes a high-level test mission into structured objectives using AI."""

    def __init__(self, client: OpenAI, model_name: str):
        self.client = client
        self.model_name = model_name

    def plan(self, mission: str, target_url: Optional[str] = None,
             scope_hints: Optional[dict] = None,
             page_snapshot: str = "") -> TestPlan:
        scope_hints = scope_hints or {}
        prompt = self._build_prompt(mission, target_url, scope_hints, page_snapshot)

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": (
                        "You are an expert QA architect. Given a test mission, decompose it into "
                        "concrete, actionable test objectives. Always respond with valid JSON only. "
                        "All user-facing text values in the JSON, including objective descriptions "
                        "and risk areas, must be written in Simplified Chinese."
                    )},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=2000,
            )
            raw = response.choices[0].message.content.strip()
            # Strip markdown code fences if present
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            data = json.loads(raw)
            return self._parse_plan(mission, target_url, data)
        except Exception:
            return self._fallback_plan(mission, target_url)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_prompt(self, mission: str, target_url: Optional[str],
                      scope_hints: dict, page_snapshot: str = "") -> str:
        url_hint = f"\nTarget URL: {target_url}" if target_url else ""
        hints_str = json.dumps(scope_hints, ensure_ascii=False) if scope_hints else "{}"
        snapshot_section = ""
        if page_snapshot:
            snapshot_section = f"\n\nLive page snapshot (use this to generate accurate element locators):\n{page_snapshot}"
        return f"""Test Mission: {mission}{url_hint}
Scope hints: {hints_str}{snapshot_section}

Decompose this mission into 3-7 test objectives. Return JSON with this exact structure. Keep all JSON keys and enum values unchanged, but write all display text, including description and risk_areas values, in Simplified Chinese:
{{
  "objectives": [
    {{
      "id": "OBJ-1",
      "description": "...",
      "type": "functional|regression|exploratory|boundary|fault_tolerance",
      "priority": "high|medium|low",
      "dependencies": []
    }}
  ],
  "estimated_steps": <integer>,
  "risk_areas": ["...", "..."]
}}"""

    def _parse_plan(self, mission: str, target_url: Optional[str],
                    data: dict) -> TestPlan:
        objectives = [
            TestObjective(
                id=obj.get("id", f"OBJ-{i+1}"),
                description=obj.get("description", ""),
                type=obj.get("type", "functional"),
                priority=obj.get("priority", "medium"),
                dependencies=obj.get("dependencies", []),
            )
            for i, obj in enumerate(data.get("objectives", []))
        ]
        return TestPlan(
            mission=mission,
            target_url=target_url,
            objectives=objectives,
            estimated_steps=data.get("estimated_steps", len(objectives) * 5),
            risk_areas=data.get("risk_areas", []),
        )

    def _fallback_plan(self, mission: str, target_url: Optional[str], error: str = "") -> TestPlan:
        return TestPlan(
            mission=mission,
            target_url=target_url,
            objectives=[
                TestObjective(
                    id="OBJ-1",
                    description=f"执行任务: {mission}",
                    type="functional",
                    priority="high",
                )
            ],
            estimated_steps=5,
            risk_areas=[],
        )
