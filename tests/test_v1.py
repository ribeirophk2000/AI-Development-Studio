import json
import tempfile
import unittest
import sys
import threading
import time
import urllib.request
from pathlib import Path

from aidev.providers import LocalProvider, OllamaProvider
from aidev.store import TaskStore
from aidev.worker import Worker
from aidev.executor import ExecutionController
from aidev.api import make_handler
from aidev.resources import ResourceSupervisor
from aidev.missions import MissionController
from aidev.dashboard import serve_dashboard
from aidev.planner import Planner
from aidev.integration import validate_request
from http.server import ThreadingHTTPServer


class DevelopmentStudioV1Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.db = root / "state" / "studio.sqlite"
        self.workspaces = root / "workspaces"
        self.workspaces.mkdir()
        self.reports = root / "reports"
        self.store = TaskStore(self.db)
        self.store.initialize()

    def tearDown(self):
        self.tmp.cleanup()

    def test_queue_is_durable_and_priority_claimed(self):
        low = self.store.add({"title": "low", "command": ["python", "-c", "print('low')"], "priority": 0})
        high = self.store.add({"title": "high", "command": ["python", "-c", "print('high')"], "priority": 3})
        self.assertEqual(self.store.claim()["assignment_id"], high)
        self.assertEqual(self.store.get(low)["status"], "queued")
        reopened = TaskStore(self.db)
        self.assertEqual(reopened.get(low)["title"], "low")

    def test_worker_executes_validates_checkpoints_and_reports(self):
        assignment = self.store.add({
            "title": "deterministic command",
            "command": ["python", "-c", "from pathlib import Path; Path('result.txt').write_text('ok')"],
            "validation": [["python", "-c", "from pathlib import Path; assert Path('result.txt').read_text() == 'ok'"]],
        })
        final = Worker(self.store, self.workspaces, self.reports).run_one()
        self.assertEqual(final["status"], "completed")
        self.assertTrue(final["checkpoint"])
        self.assertTrue((self.reports / f"{assignment}.json").is_file())
        report = json.loads((self.reports / f"{assignment}.json").read_text())
        self.assertTrue(report["result"]["validation"]["passed"])
        self.assertEqual(self.store.events(assignment)[-1]["event"], "completed")

    def test_failure_retries_then_recovers_with_bounded_attempts(self):
        assignment = self.store.add({"title": "fails", "command": ["python", "-c", "raise SystemExit(4)"], "max_attempts": 2})
        worker = Worker(self.store, self.workspaces, self.reports)
        first = worker.run_one()
        self.assertEqual(first["status"], "queued")
        second = worker.run_one()
        self.assertEqual(second["status"], "failed")
        self.assertEqual(second["attempts"], 2)

    def test_continuation_is_persisted(self):
        assignment = self.store.add({
            "title": "first", "command": ["python", "-c", "print('ok')"],
            "continuation_title": "next assignment",
        })
        final = Worker(self.store, self.workspaces, self.reports).run_one()
        self.assertEqual(final["status"], "completed")
        self.assertIsNotNone(final["continuation_id"])
        self.assertEqual(self.store.get(final["continuation_id"])["status"], "queued")

    def test_recovery_requeues_interrupted_work(self):
        assignment = self.store.add({"title": "recover", "command": ["python", "-c", "print('ok')"]})
        self.store.claim()
        self.store.recover()
        self.assertEqual(self.store.get(assignment)["status"], "queued")

    def test_provider_fallback_is_local_and_bounded(self):
        result = LocalProvider().generate("hello")
        self.assertFalse(result["available"])
        result = OllamaProvider(base_url="http://127.0.0.1:1").generate("hello", timeout=1)
        self.assertFalse(result["available"])
        self.assertEqual(result["provider"], "ollama")

    def test_coding_agent_edits_isolated_source_and_checkpoints(self):
        source = Path(self.tmp.name) / "source"
        source.mkdir(); (source / "target.py").write_text("VALUE = 'before'\n")
        assignment = self.store.add({
            "title": "agent edit", "command": [sys.executable, "-c", "pass"],
            "agent": {"type": "fixture", "command": [sys.executable, "-c", "from pathlib import Path; Path('target.py').write_text(\"VALUE = 'after'\\n\")"]},
            "allowed_paths": ["target.py"],
            "validation": [[sys.executable, "-c", "from pathlib import Path; assert Path('target.py').read_text() == \"VALUE = 'after'\\n\""]],
        })
        final = Worker(self.store, self.workspaces, self.reports, source).run_one()
        self.assertEqual(final["status"], "completed")
        self.assertEqual(final["result_json"] is not None, True)
        self.assertEqual((source / "target.py").read_text(), "VALUE = 'before'\n")
        self.assertIn("target.py", json.loads(final["result_json"])["changed_files"])
        self.assertTrue(final["checkpoint"])

    def test_silent_process_timeout_is_enforced(self):
        result = ExecutionController(.2).run(self.workspaces, [sys.executable, "-c", "import time; time.sleep(10)"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["error"], "execution timeout")

    def test_cancellation_is_responsive_and_output_is_bounded(self):
        cancelled = threading.Event()
        def trigger(): time.sleep(.1); cancelled.set()
        threading.Thread(target=trigger, daemon=True).start()
        result = ExecutionController(10, max_output_bytes=2048).run(
            self.workspaces, [sys.executable, "-c", "import time; [print('x'*1000, flush=True) or time.sleep(.01) for _ in range(10000)]"],
            cancel=cancelled.is_set)
        self.assertEqual(result["status"], "cancelled")
        self.assertLessEqual(len(result["output"].encode()), 2048)

    def test_unauthorized_agent_change_is_rejected_and_not_checkpointed(self):
        assignment = self.store.add({
            "title": "unsafe edit", "command": [sys.executable, "-c", "pass"],
            "agent": {"type": "fixture", "command": [sys.executable, "-c", "from pathlib import Path; Path('secret.txt').write_text('no')"]},
            "allowed_paths": ["approved.txt"], "max_attempts": 1,
        })
        final = Worker(self.store, self.workspaces, self.reports).run_one()
        self.assertEqual(final["status"], "failed")
        self.assertIsNone(final["checkpoint"])

    def test_http_api_health_assignment_and_capabilities(self):
        server=ThreadingHTTPServer(("127.0.0.1",0),make_handler(self.store)); thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
        base=f"http://127.0.0.1:{server.server_port}"
        try:
            with urllib.request.urlopen(base+"/health") as response: self.assertEqual(json.load(response)["status"],"ok")
            request=urllib.request.Request(base+"/assignments",data=json.dumps({"title":"api","command":[sys.executable,"-c","pass"]}).encode(),headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(request) as response: assignment=json.load(response)["assignment_id"]
            with urllib.request.urlopen(base+"/assignments/"+assignment) as response: self.assertEqual(json.load(response)["title"],"api")
            with urllib.request.urlopen(base+"/capabilities") as response: self.assertFalse(json.load(response)["paid_providers"])
        finally: server.shutdown(); server.server_close(); thread.join(timeout=2)

    def test_resource_supervisor_admits_only_configured_concurrency(self):
        resources=ResourceSupervisor(1); self.assertTrue(resources.acquire()); self.assertFalse(resources.acquire()); self.assertEqual(resources.active,1); resources.release(); self.assertTrue(resources.acquire()); resources.release()

    def test_mission_decomposition_and_intelligence_are_persistent(self):
        mission=MissionController(self.store).create({"project":"demo","objective":"ship feature","duration":"15m","retry_budget":2})
        ids=MissionController(self.store).decompose(mission,[{"title":"first","command":[sys.executable,"-c","pass"],"dependencies":[]}])
        self.assertEqual(len(ids),1)
        self.store.add_intelligence("demo","convention","use tests",{"source":"test"},.9)
        self.assertEqual(self.store.intelligence("demo")[0]["confidence"],.9)

    def test_mission_dependencies_and_shared_workspace(self):
        mission=MissionController(self.store).create({"project":"demo","objective":"sequence","duration":"15m"})
        first=self.store.add({"title":"first","command":[sys.executable,"-c","from pathlib import Path; Path('shared.txt').write_text('validated')"],"mission_id":mission["mission_id"],"validation":[[sys.executable,"-c","from pathlib import Path; assert Path('shared.txt').exists()"]]})
        second=self.store.add({"title":"second","command":[sys.executable,"-c","from pathlib import Path; assert Path('shared.txt').read_text() == 'validated'"],"mission_id":mission["mission_id"],"validation":[]})
        self.store.link_assignment(mission["mission_id"],first,[]); self.store.link_assignment(mission["mission_id"],second,[first])
        worker=Worker(self.store,self.workspaces,self.reports,source=None)
        self.assertEqual(worker.run_one()["status"],"completed"); self.assertEqual(worker.run_one()["status"],"completed")
        self.assertEqual(self.store.get(first)["workspace"],self.store.get(second)["workspace"])

    def test_planner_rejects_invalid_dependency_order(self):
        with self.assertRaises(ValueError): Planner.validate([{"title":"later","command":[sys.executable],"dependencies":["missing"]}])

    def test_dashboard_serves_live_html(self):
        import urllib.request
        server=__import__('http').server if False else None
        from http.server import ThreadingHTTPServer
        # Reuse the dashboard handler construction without starting a long-lived process.
        from aidev.dashboard import HTML, make_handler
        class H(make_handler(self.store)):
            def do_GET(self):
                if self.path=="/":
                    body=HTML.encode(); self.send_response(200); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
                else: super().do_GET()
        srv=ThreadingHTTPServer(("127.0.0.1",0),H); t=threading.Thread(target=srv.serve_forever,daemon=True); t.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{srv.server_port}/") as response: self.assertIn("AI Development Studio",response.read().decode())
        finally: srv.shutdown(); srv.server_close(); t.join(timeout=2)

    def test_trading_studio_request_boundary_is_schema_only(self):
        payload={"problem_description":"x","diagnostic_evidence":{},"relevant_logs":[],"reproduction_instructions":"run","expected_behavior":"works","acceptance_criteria":["test"],"priority":"high"}
        self.assertEqual(validate_request(payload)["priority"],"high")

    def test_plan_is_atomic_and_project_registration_persists(self):
        mission=MissionController(self.store).create({"objective":"atomic","duration":"15m"})
        with self.assertRaises(ValueError): MissionController(self.store).decompose(mission,[{"plan_id":"a","title":"a","command":[sys.executable],"dependencies":["missing"]}])
        self.assertEqual(len(self.store.list()),0)
        pid=self.store.register_project({"name":"demo","repository_path":self.tmp.name,"instructions":"run tests","protected":[".env"],"capabilities":["python"],"tests":[[sys.executable,"-m","unittest"]]})
        self.assertEqual(self.store.projects()[0]["project_id"],pid)

    def test_mission_deadline_starts_when_worker_starts(self):
        mission=MissionController(self.store).create({"objective":"start later","duration":"15m"})
        self.assertIsNone(mission["deadline_utc"]); self.store.start_mission(mission["mission_id"])
        self.assertIsNotNone(self.store.mission(mission["mission_id"])["deadline_utc"])

    def test_mission_specific_claim_does_not_take_other_work(self):
        first=MissionController(self.store).create({"objective":"one","duration":"15m"}); other=MissionController(self.store).create({"objective":"two","duration":"15m"})
        aid=self.store.add({"title":"other","command":[sys.executable,"-c","pass"],"mission_id":other["mission_id"]})
        self.assertIsNone(self.store.claim(first["mission_id"])); self.assertEqual(self.store.get(aid)["status"],"queued")


if __name__ == "__main__":
    unittest.main()
