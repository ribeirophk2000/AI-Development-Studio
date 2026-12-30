"""Safe owner dashboard: inspect evidence, never accept execution requests."""
from http.server import ThreadingHTTPServer
import argparse, json
from .dashboard import HTML
from .api import make_handler
from .store import TaskStore
from urllib.parse import urlparse

def make_safe_handler(store):
    class Handler(make_handler(store)):
        def do_GET(self):
            if self.headers.get("Host") not in {f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"}:
                return self.send_json(403,{"error":"Local host only"})
            path=urlparse(self.path).path
            if path=="/":
                html=HTML.replace("AI Development Studio V2","AI Development Studio V3 - Acceptance")
                html=html.replace("Local supervised development · unattended unrestricted execution disabled","Read-only acceptance dashboard · remote execution and unattended workers disabled")
                html=html.replace("<form id=", "<form style='display:none' id=")
                body=html.encode(); self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body); return
            if path=="/capabilities":
                return self.send_json(200,{"mode":"read-only acceptance","execution_enabled":False,"os_sandbox_verified":False,"paid_providers":False})
            return super().do_GET()
        def do_POST(self):
            return self.send_json(403,{"error":"Execution permissions unverified; acceptance dashboard is read-only"})
    return Handler

def main():
    p=argparse.ArgumentParser(); p.add_argument("--database",default="state/studio.sqlite"); p.add_argument("--port",type=int,default=8766); a=p.parse_args()
    store=TaskStore(a.database); store.initialize()
    with ThreadingHTTPServer(("127.0.0.1",a.port),make_safe_handler(store)) as server: server.serve_forever()
if __name__=="__main__": main()
