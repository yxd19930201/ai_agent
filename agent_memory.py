# Agent Memory System
# Provides session-level and long-term memory for the testing agent

from __future__ import annotations
import json
import os
import time
from dataclasses import dataclass, field, asdict
from typing import Any, Optional
from pathlib import Path


@dataclass
class ActionRecord:
    timestamp: float
    action: str
    element: str
    result: str  # success | failure
    error: str = ""
    url: str = ""


@dataclass
class TestResult:
    test_case_id: str
    title: str
    verdict: str  # PASS | FAIL | PARTIAL
    findings: list[str]
    timestamp: float = field(default_factory=time.time)


class SessionContext:
    """In-memory context for a single agent mission run."""

    def __init__(self, mission: str, target_url: Optional[str] = None):
        self.mission = mission
        self.target_url = target_url
        self.current_goal: str = ""
        self.visited_urls: list[str] = []
        self.discovered_elements: dict[str, str] = {}  # locator -> description
        self.action_history: list[ActionRecord] = []
        self.test_results: list[TestResult] = []
        self.thinking_log: list[str] = []  # streamed to frontend
        self.start_time: float = time.time()
        self.page_snapshot: str = ""  # live page snapshot captured before planning

    # ------------------------------------------------------------------
    # Mutation helpers
    # ------------------------------------------------------------------

    def add_action(self, action: str, element: str, result: str,
                   error: str = "", url: str = "") -> None:
        self.action_history.append(ActionRecord(
            timestamp=time.time(),
            action=action,
            element=element,
            result=result,
            error=error,
            url=url,
        ))

    def add_test_result(self, result: TestResult) -> None:
        self.test_results.append(result)

    def log(self, message: str) -> None:
        """Append a thinking-log entry (shown in the frontend stream)."""
        self.thinking_log.append(message)

    def add_visited_url(self, url: str) -> None:
        if url not in self.visited_urls:
            self.visited_urls.append(url)

    def remember_element(self, locator: str, description: str) -> None:
        self.discovered_elements[locator] = description

    # ------------------------------------------------------------------
    # Context serialisation for AI prompts
    # ------------------------------------------------------------------

    def to_prompt(self) -> str:
        lines = [
            f"Mission: {self.mission}",
            f"Current goal: {self.current_goal}",
            f"Visited URLs: {self.visited_urls[-5:]}",
        ]
        if self.action_history:
            recent = self.action_history[-5:]
            lines.append("Recent actions:")
            for a in recent:
                lines.append(f"  [{a.result}] {a.action} on {a.element}")
        if self.test_results:
            lines.append(f"Test results so far: {len(self.test_results)} cases")
            for r in self.test_results[-3:]:
                lines.append(f"  {r.title}: {r.verdict}")
        return "\n".join(lines)

    def get_relevant_context(self, query: str) -> str:
        """Return context most relevant to the query (simple keyword match)."""
        q = query.lower()
        relevant = []
        for a in self.action_history:
            if q in a.action.lower() or q in a.element.lower():
                relevant.append(f"[{a.result}] {a.action} on {a.element}")
        for locator, desc in self.discovered_elements.items():
            if q in desc.lower():
                relevant.append(f"Known element: {locator} ({desc})")
        return "\n".join(relevant[:10]) if relevant else "No relevant context found."

    # ------------------------------------------------------------------
    # Summary for final report
    # ------------------------------------------------------------------

    def summary(self) -> dict:
        total = len(self.test_results)
        passed = sum(1 for r in self.test_results if r.verdict == "PASS")
        failed = sum(1 for r in self.test_results if r.verdict == "FAIL")
        partial = total - passed - failed
        return {
            "mission": self.mission,
            "total_cases": total,
            "passed": passed,
            "failed": failed,
            "partial": partial,
            "pass_rate": round(passed / total * 100, 1) if total else 0,
            "duration_seconds": round(time.time() - self.start_time, 1),
            "findings": [f for r in self.test_results for f in r.findings],
        }


class LongTermMemory:
    """Persistent memory stored as JSON on disk between sessions."""

    def __init__(self, storage_path: str = "agent_memory_store.json"):
        self.path = Path(storage_path)
        self._data: dict[str, Any] = self._load()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def remember_locator(self, url: str, description: str,
                         locator: str, worked: bool) -> None:
        key = f"locator:{url}:{description}"
        entry = self._data.setdefault(key, {"working": [], "failed": []})
        bucket = "working" if worked else "failed"
        if locator not in entry[bucket]:
            entry[bucket].append(locator)
        self._save()

    def get_known_locators(self, url: str, description: str) -> list[str]:
        key = f"locator:{url}:{description}"
        return self._data.get(key, {}).get("working", [])

    def remember_failure_pattern(self, pattern: str, context: str) -> None:
        patterns = self._data.setdefault("failure_patterns", [])
        entry = {"pattern": pattern, "context": context, "count": 1}
        for p in patterns:
            if p["pattern"] == pattern:
                p["count"] += 1
                self._save()
                return
        patterns.append(entry)
        self._save()

    def get_failure_patterns(self) -> list[dict]:
        return self._data.get("failure_patterns", [])

    def get_context_for_prompt(self, url: Optional[str] = None,
                               description: Optional[str] = None) -> str:
        """Serialize relevant long-term memory into a string for AI prompts.

        Includes:
        - Known working locators for the current page/element (if url+description given)
        - Top failure patterns (most frequent first)
        - Summary of the last 3 test runs
        """
        lines: list[str] = []

        # Known working locators
        if url and description:
            known = self.get_known_locators(url, description)
            if known:
                lines.append(f"Known working locators for '{description}' on {url}:")
                for loc in known[:5]:
                    lines.append(f"  - {loc}")

        # Failure patterns (sorted by frequency)
        patterns = sorted(
            self.get_failure_patterns(),
            key=lambda p: p.get("count", 0),
            reverse=True,
        )
        if patterns:
            lines.append("Past failure patterns (most frequent first):")
            for p in patterns[:5]:
                lines.append(
                    f"  - [{p['pattern']}] x{p['count']}: {p['context']}"
                )

        # Recent test runs
        runs = self._data.get("test_runs", [])
        if runs:
            lines.append("Recent test runs:")
            for run in runs[-3:]:
                s = run.get("summary", {})
                lines.append(
                    f"  - \"{run['mission'][:40]}\": "
                    f"{s.get('passed', 0)}✓ {s.get('failed', 0)}✗ "
                    f"({s.get('pass_rate', 0)}%)"
                )

        return "\n".join(lines) if lines else ""

    def save_test_run(self, mission: str, summary: dict) -> None:
        runs = self._data.setdefault("test_runs", [])
        runs.append({"mission": mission, "summary": summary,
                     "timestamp": time.time()})
        # Keep only last 50 runs
        self._data["test_runs"] = runs[-50:]
        self._save()

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _load(self) -> dict:
        if self.path.exists():
            try:
                return json.loads(self.path.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save(self) -> None:
        self.path.write_text(
            json.dumps(self._data, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )


class ChromaLongTermMemory:
    """LongTermMemory backed by a pure-Python SQLite vector store.

    Implements the same 6-method public API as LongTermMemory but adds
    semantic similarity search via bag-of-words cosine similarity — no
    native extensions required.
    """

    _DIM = 256

    # ------------------------------------------------------------------
    # Embedding helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _embed(text: str) -> list[float]:
        """Bag-of-words unit vector (256-dim, no external deps)."""
        import math
        vec = [0.0] * ChromaLongTermMemory._DIM
        for word in text.lower().split():
            vec[hash(word) % ChromaLongTermMemory._DIM] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    @staticmethod
    def _cosine(a: list[float], b: list[float]) -> float:
        return sum(x * y for x, y in zip(a, b))

    # ------------------------------------------------------------------
    # Initialisation
    # ------------------------------------------------------------------

    def __init__(self, storage_path: str = "agent_memory_store.json"):
        import sqlite3
        db_path = str(Path(storage_path).parent / "agent_vector_store.db")
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript("""
            CREATE TABLE IF NOT EXISTS locators (
                id          TEXT PRIMARY KEY,
                url         TEXT,
                description TEXT,
                working_json TEXT DEFAULT '[]',
                failed_json  TEXT DEFAULT '[]',
                embedding   TEXT
            );
            CREATE TABLE IF NOT EXISTS failure_patterns (
                id      TEXT PRIMARY KEY,
                pattern TEXT,
                context TEXT,
                count   INTEGER DEFAULT 1,
                embedding TEXT
            );
            CREATE TABLE IF NOT EXISTS test_runs (
                id           TEXT PRIMARY KEY,
                mission      TEXT,
                summary_json TEXT,
                timestamp    REAL,
                embedding    TEXT
            );
        """)
        self._conn.commit()

    # ------------------------------------------------------------------
    # Public API — locators
    # ------------------------------------------------------------------

    def remember_locator(self, url: str, description: str,
                         locator: str, worked: bool) -> None:
        doc_id = f"locator:{url}:{description}"
        row = self._conn.execute(
            "SELECT working_json, failed_json FROM locators WHERE id=?", (doc_id,)
        ).fetchone()
        if row:
            working = json.loads(row["working_json"])
            failed  = json.loads(row["failed_json"])
        else:
            working, failed = [], []
        bucket = working if worked else failed
        if locator not in bucket:
            bucket.append(locator)
        emb = json.dumps(self._embed(f"{description} on {url}"))
        self._conn.execute("""
            INSERT INTO locators (id, url, description, working_json, failed_json, embedding)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                working_json=excluded.working_json,
                failed_json=excluded.failed_json,
                embedding=excluded.embedding
        """, (doc_id, url, description,
              json.dumps(working), json.dumps(failed), emb))
        self._conn.commit()

    def get_known_locators(self, url: str, description: str) -> list[str]:
        row = self._conn.execute(
            "SELECT working_json FROM locators WHERE id=?",
            (f"locator:{url}:{description}",)
        ).fetchone()
        return json.loads(row["working_json"]) if row else []

    def _query_locators(self, query_text: str, n: int = 3) -> list[sqlite3.Row]:
        """Return top-n locator rows by cosine similarity."""
        q = self._embed(query_text)
        rows = self._conn.execute(
            "SELECT * FROM locators WHERE embedding IS NOT NULL"
        ).fetchall()
        scored = sorted(
            rows,
            key=lambda r: self._cosine(q, json.loads(r["embedding"])),
            reverse=True,
        )
        return scored[:n]

    # ------------------------------------------------------------------
    # Public API — failure patterns
    # ------------------------------------------------------------------

    def remember_failure_pattern(self, pattern: str, context: str) -> None:
        import hashlib
        doc_id = "fp:" + hashlib.md5(pattern.encode()).hexdigest()
        row = self._conn.execute(
            "SELECT count FROM failure_patterns WHERE id=?", (doc_id,)
        ).fetchone()
        count = (row["count"] + 1) if row else 1
        emb = json.dumps(self._embed(f"{pattern}: {context}"))
        self._conn.execute("""
            INSERT INTO failure_patterns (id, pattern, context, count, embedding)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                count=excluded.count,
                embedding=excluded.embedding
        """, (doc_id, pattern, context, count, emb))
        self._conn.commit()

    def get_failure_patterns(self) -> list[dict]:
        rows = self._conn.execute(
            "SELECT pattern, context, count FROM failure_patterns"
        ).fetchall()
        return [{"pattern": r["pattern"], "context": r["context"],
                 "count": r["count"]} for r in rows]

    def _query_patterns(self, query_text: str, n: int = 5) -> list[sqlite3.Row]:
        q = self._embed(query_text)
        rows = self._conn.execute(
            "SELECT * FROM failure_patterns WHERE embedding IS NOT NULL"
        ).fetchall()
        scored = sorted(
            rows,
            key=lambda r: self._cosine(q, json.loads(r["embedding"])),
            reverse=True,
        )
        return scored[:n]

    # ------------------------------------------------------------------
    # Public API — test runs
    # ------------------------------------------------------------------

    def save_test_run(self, mission: str, summary: dict) -> None:
        import uuid as _uuid
        doc_id = f"run:{_uuid.uuid4()}"
        emb = json.dumps(self._embed(mission))
        self._conn.execute("""
            INSERT INTO test_runs (id, mission, summary_json, timestamp, embedding)
            VALUES (?, ?, ?, ?, ?)
        """, (doc_id, mission, json.dumps(summary), time.time(), emb))
        self._conn.commit()
        # Keep only last 50 runs
        self._conn.execute("""
            DELETE FROM test_runs WHERE id NOT IN (
                SELECT id FROM test_runs ORDER BY timestamp DESC LIMIT 50
            )
        """)
        self._conn.commit()

    # ------------------------------------------------------------------
    # Public API — prompt context
    # ------------------------------------------------------------------

    def get_context_for_prompt(self, url: Optional[str] = None,
                                description: Optional[str] = None) -> str:
        lines: list[str] = []

        # 1. Locators: exact match first, semantic fallback
        if url and description:
            known = self.get_known_locators(url, description)
            if known:
                lines.append(f"Known working locators for '{description}' on {url}:")
                for loc in known[:5]:
                    lines.append(f"  - {loc}")
            else:
                similar = self._query_locators(f"{description} on {url}", n=3)
                if similar:
                    lines.append(
                        f"Semantically similar locators (no exact match for '{description}'):"
                    )
                    for row in similar:
                        w = json.loads(row["working_json"])
                        if w:
                            lines.append(
                                f"  - '{row['description']}' on {row['url']}: {w[:3]}"
                            )

        # 2. Failure patterns: semantic search
        query_text = description or url or "general"
        similar_fp = self._query_patterns(query_text, n=5)
        if similar_fp:
            lines.append("Relevant past failure patterns:")
            for row in similar_fp:
                lines.append(
                    f"  - [{row['pattern']}] x{row['count']}: {row['context']}"
                )

        # 3. Test runs: by recency
        runs = self._conn.execute(
            "SELECT mission, summary_json FROM test_runs ORDER BY timestamp DESC LIMIT 3"
        ).fetchall()
        if runs:
            lines.append("Recent test runs:")
            for run in runs:
                s = json.loads(run["summary_json"])
                lines.append(
                    f"  - \"{run['mission'][:40]}\": "
                    f"{s.get('passed', 0)}✓ {s.get('failed', 0)}✗ "
                    f"({s.get('pass_rate', 0)}%)"
                )

        return "\n".join(lines) if lines else ""


# ChromaLongTermMemory is the upgraded backend; rebind the public name.
LongTermMemory = ChromaLongTermMemory
