import json, tempfile, threading, time, unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from aidev.interactive_dashboard import Studio, make_handler

class InteractiveTests(unittest.TestCase):
    def test_fixture_and_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); studio=Studio(root/"state")
            repo=root/"project"; repo.mkdir(); (repo/".git").mkdir()
            with ThreadingHTTPServer(("127.0.0.1",0),make_handler(studio)) as server:
                thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
                base=f"http://127.0.0.1:{server.server_port}"
                def req(path,body=None,auth=True):
                    headers={"Content-Type":"application/json","Origin":base}
                    if auth: headers["X-Studio-Token"]=studio.token
                    with urlopen(Request(base+path,data=None if body is None else json.dumps(body).encode(),headers=headers)) as response: return json.load(response)
                try:
                    for path,body,auth in [("/studio/projects",{},False),("/assignments",{"command":["python","-c","pass"]},True),("/studio/fixture",{"command":["python","-c","pass"]},True)]:
                        with self.assertRaises(HTTPError) as error: req(path,body,auth)
                        self.assertIn(error.exception.code,[400,403]); error.exception.close()
                    pid=req("/studio/projects",{"name":"Project","repository_path":str(repo)})["project_id"]
                    mission=req("/studio/drafts",{"project_id":pid,"objective":"Build project","duration_seconds":900,"retry_budget":2,"model":"studio-agent:latest"})["mission"]
                    self.assertEqual(mission["status"],"queued")
                    self.assertEqual(studio.store.list(),[])
                    run=req("/studio/fixture",{})["run_id"]
                    deadline=time.monotonic()+90
                    while time.monotonic()<deadline:
                        row=next(x for x in req("/studio/state")["runs"] if x["id"]==run)
                        if row["status"]!="running": break
                        time.sleep(.2)
                    self.assertEqual(row["status"],"completed",row)
                    self.assertEqual(len(row["evidence"]["assignments"]),4)
                    self.assertEqual(list(repo.iterdir()),[repo/".git"])
                finally: server.shutdown(); thread.join(timeout=3)
