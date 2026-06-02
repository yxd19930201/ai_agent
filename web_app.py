from flask import Flask, render_template, request, jsonify, Response
import os
import sys
import uuid
import threading
import json
import time
from pathlib import Path

os.environ["AI_PROVIDER"] = "deepseek"

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from smart_ui_test_agent import SmartUITestAgent
from agent_core import TestingAgent, MissionReport

app = Flask(__name__)
agent = SmartUITestAgent()

_missions = {}
_missions_lock = threading.Lock()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/generate-unit-tests", methods=["POST"])
def generate_unit_tests():
    try:
        data = request.json
        code = data.get("code", "")
        if not code:
            return jsonify({"error": "代码不能为空"}), 400
        result = agent.test_agent.analyze_and_generate_tests(code)
        return jsonify({"success": True, "analysis": result["analysis"], "summary": result["summary"], "test_cases": [str(tc.description) for tc in result["test_cases"]]})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/generate-api-tests", methods=["POST"])
def generate_api_tests():
    try:
        data = request.json
        api_doc = data.get("api_doc", "")
        base_url = data.get("base_url", "http://localhost:8000")
        if not api_doc:
            return jsonify({"error": "API文档不能为空"}), 400
        result = agent.generate_api_tests_from_documentation(api_doc=api_doc, doc_format="json", base_url=base_url)
        return jsonify({"success": True, "summary": result["summary"], "test_code": result.get("test_code", "")})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/generate-requirement-tests", methods=["POST"])
def generate_requirement_tests():
    try:
        data = request.json
        requirement = data.get("requirement", "")
        req_type = data.get("req_type", "text")
        image_data = data.get("image_data", "")
        if req_type == "image" and not image_data:
            return jsonify({"error": "图片数据不能为空"}), 400
        if req_type == "text" and not requirement:
            return jsonify({"error": "需求描述不能为空"}), 400
        test_cases = agent.generate_test_cases_from_requirement(requirement=requirement, req_type=req_type, image_data=image_data)
        return jsonify({"success": True, "test_cases": [{"id": tc.id, "title": tc.title, "description": tc.description, "priority": tc.priority, "steps": [{"action": step.action, "element": step.element, "data": step.data, "expected": step.expected} for step in tc.steps]} for tc in test_cases]})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


def _run_mission_thread(testing_agent, mission_id, mission, target_url, auto_execute, report):
    def publish_log(message):
        report.thinking_log.append(message)

    try:
        report.thinking_log.append("任务已提交，正在初始化智能体...")
        completed = testing_agent.run_mission(
            mission_id=mission_id,
            mission=mission,
            target_url=target_url,
            auto_execute=auto_execute,
            on_log=publish_log,
        )
        report.status = completed.status
        report.plan = completed.plan
        report.summary = completed.summary
        report.findings = completed.findings
        report.screenshot_b64 = completed.screenshot_b64
    except Exception as e:
        report.status = "error"
        report.summary = {"error": str(e)}
        report.thinking_log.append(f"任务线程出错: {e}")


@app.route("/api/agent/mission", methods=["POST"])
def submit_mission():
    data = request.json or {}
    mission = data.get("mission", "").strip()
    if not mission:
        return jsonify({"error": "任务描述不能为空"}), 400
    target_url = data.get("target_url", "").strip() or None
    auto_execute = bool(data.get("auto_execute", True))
    mission_id = str(uuid.uuid4())
    testing_agent = TestingAgent()
    report = MissionReport(mission_id=mission_id, mission=mission, status="running")
    with _missions_lock:
        _missions[mission_id] = {"report": report, "agent": testing_agent}
    t = threading.Thread(target=_run_mission_thread, args=(testing_agent, mission_id, mission, target_url, auto_execute, report), daemon=True)
    t.start()
    return jsonify({"mission_id": mission_id, "status": "running"})


@app.route("/api/agent/mission/<mission_id>/status", methods=["GET"])
def mission_status(mission_id):
    with _missions_lock:
        entry = _missions.get(mission_id)
    if not entry:
        return jsonify({"error": "任务不存在"}), 404
    report = entry["report"]
    plan_data = None
    if report.plan:
        plan_data = {"objectives": [{"id": o.id, "description": o.description, "type": o.type, "priority": o.priority} for o in report.plan.objectives], "risk_areas": report.plan.risk_areas, "estimated_steps": report.plan.estimated_steps}
    return jsonify({"mission_id": mission_id, "status": report.status, "thinking_log": report.thinking_log, "plan": plan_data, "summary": report.summary, "findings": report.findings})


@app.route("/api/agent/mission/<mission_id>/screenshot", methods=["GET"])
def mission_screenshot(mission_id):
    with _missions_lock:
        entry = _missions.get(mission_id)
    if not entry:
        return jsonify({"error": "任务不存在"}), 404
    return jsonify({"screenshot": entry["report"].screenshot_b64})


@app.route("/api/agent/mission/<mission_id>/abort", methods=["POST"])
def abort_mission(mission_id):
    with _missions_lock:
        entry = _missions.get(mission_id)
    if not entry:
        return jsonify({"error": "任务不存在"}), 404
    entry["agent"].abort(mission_id)
    entry["report"].status = "aborted"
    return jsonify({"mission_id": mission_id, "status": "aborted"})


@app.route("/api/agent/mission/<mission_id>/report", methods=["GET"])
def mission_report(mission_id):
    with _missions_lock:
        entry = _missions.get(mission_id)
    if not entry:
        return jsonify({"error": "任务不存在"}), 404
    report = entry["report"]
    plan_data = None
    if report.plan:
        plan_data = {"objectives": [{"id": o.id, "description": o.description, "type": o.type, "priority": o.priority} for o in report.plan.objectives], "risk_areas": report.plan.risk_areas}
    return jsonify({"mission_id": mission_id, "mission": report.mission, "status": report.status, "plan": plan_data, "summary": report.summary, "findings": report.findings, "thinking_log": report.thinking_log})


@app.route("/api/agent/mission/<mission_id>/stream", methods=["GET"])
def mission_stream(mission_id):
    def generate():
        sent_index = 0
        while True:
            with _missions_lock:
                entry = _missions.get(mission_id)
            if not entry:
                yield 'data: {"error": "not found"}\n\n'
                break
            report = entry["report"]
            logs = report.thinking_log
            while sent_index < len(logs):
                msg = json.dumps({"log": logs[sent_index]}, ensure_ascii=False)
                yield f"data: {msg}\n\n"
                sent_index += 1
            if report.status in ("completed", "aborted", "error"):
                yield f"data: {json.dumps({'done': True, 'status': report.status})}\n\n"
                break
            time.sleep(0.5)
    return Response(generate(), mimetype="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    app.run(debug=True, port=port)
    print(f"Web application started on port {port}")
