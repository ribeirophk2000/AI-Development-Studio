import importlib.util, json, tempfile, threading, unittest, urllib.request, urllib.error
from pathlib import Path
from http.server import ThreadingHTTPServer
from aidev.store import TaskStore
from aidev.supervised_dashboard import make_safe_handler

class IntegrationManagerTests(unittest.TestCase):
    def test_safe_dashboard_rejects_mutation(self):
        with tempfile.TemporaryDirectory() as root:
            store=TaskStore(Path(root)/"state.sqlite"); store.initialize()
            with ThreadingHTTPServer(("127.0.0.1",0),make_safe_handler(store)) as server:
                thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
                try:
                    base=f"http://127.0.0.1:{server.server_port}"
                    with urllib.request.urlopen(base+"/") as response: self.assertIn("Read-only acceptance",response.read().decode())
                    with urllib.request.urlopen(base+"/capabilities") as response: self.assertFalse(json.load(response)["execution_enabled"])
                    request=urllib.request.Request(base+"/assignments",data=b'{"command":["python","-c","pass"]}',headers={"Content-Type":"application/json"})
                    with self.assertRaises(urllib.error.HTTPError) as ctx: urllib.request.urlopen(request)
                    self.assertEqual(ctx.exception.code,403); ctx.exception.close()
                    self.assertEqual(store.list(),[])
                finally: server.shutdown(); thread.join(timeout=3)
    def test_effective_config_is_fail_closed(self):
        path=Path(__file__).resolve().parents[1]/"Live-Acceptance.py"
        spec=importlib.util.spec_from_file_location("live_acceptance",path)
        mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        mod.verify_config(mod.CONFIG)
        for extra in ({"enabled_providers":["ollama","openai"]},{"permission":{"*":"allow"}},{"mcp":{"external":{}}},{"agent":{"build":{"permission":{"*":"allow"}}}}):
            with self.assertRaises(PermissionError): mod.verify_config({**mod.CONFIG,**extra})
