import json
import tempfile
import unittest
from pathlib import Path

from aidev.providers import LocalProvider, OllamaProvider
from aidev.store import TaskStore
from aidev.worker import Worker


class DevelopmentStudioV1Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.db = root / "state" / "studio.sqlite"
        self.workspaces = root / "workspaces"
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


if __name__ == "__main__":
    unittest.main()
