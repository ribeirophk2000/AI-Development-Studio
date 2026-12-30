"""Small stdlib HTTP API for local dashboard and automation clients."""
from __future__ import annotations
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import json
from urllib.parse import urlparse
from .providers import OllamaProvider
from .missions import MissionController
from .integration import validate_request
from .planner import Planner

class StudioAPI:
    def __init__(self, store): self.store=store
    def capabilities(self):
        ollama=OllamaProvider().generate("health",timeout=1)
        return {"paper_only":True,"paid_providers":False,"providers":{"ollama":{"available":bool(ollama.get("available")),"model":OllamaProvider().model},"opencode":{"mode":"cli","live_verified":False}},"execution":{"argv_only":True,"workspace_isolation":True,"os_sandbox_verified":False,"unattended_execution":False,"independent_validation":True}}

def make_handler(store):
    class Handler(BaseHTTPRequestHandler):
        def send_json(self, status, payload):
            body=json.dumps(payload,sort_keys=True).encode(); self.send_response(status); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            path=urlparse(self.path).path
            if path=="/health": return self.send_json(200,{"status":"ok","service":"ai-development-studio"})
            if path=="/capabilities": return self.send_json(200,StudioAPI(store).capabilities())
            if path=="/assignments": return self.send_json(200,{"assignments":store.list()})
            if path=="/missions": return self.send_json(200,{"missions":store.missions()})
            if path=="/projects": return self.send_json(200,{"projects":store.projects()})
            if path.startswith("/missions/"):
                row=store.mission(path.rsplit("/",1)[-1]); return self.send_json(200,row) if row else self.send_json(404,{"error":"not found"})
            if path=="/intelligence":
                from urllib.parse import parse_qs
                query=parse_qs(urlparse(self.path).query); return self.send_json(200,{"findings":store.intelligence(query.get("project",["default"])[0],query.get("category",[None])[0])})
            if path=="/development-requests": return self.send_json(200,{"status":"ready","schema":"development-request-v1"})
            if path.startswith("/assignments/"):
                row=store.get(path.rsplit("/",1)[-1]); return self.send_json(200,row) if row else self.send_json(404,{"error":"not found"})
            return self.send_json(404,{"error":"not found"})
        def do_POST(self):
            path=urlparse(self.path).path
            try: payload=json.loads(self.rfile.read(int(self.headers.get("Content-Length","0"))))
            except (ValueError,TypeError): return self.send_json(400,{"error":"invalid JSON"})
            if path=="/assignments":
                try: return self.send_json(201,{"assignment_id":store.add(payload)})
                except (ValueError,TypeError) as exc: return self.send_json(400,{"error":str(exc)})
            if path=="/missions":
                try: return self.send_json(201,{"mission":MissionController(store).create(payload)})
                except (ValueError,TypeError,KeyError) as exc: return self.send_json(400,{"error":str(exc)})
            if path=="/development-requests":
                try: return self.send_json(202,{"request":validate_request(payload),"status":"validated"})
                except ValueError as exc: return self.send_json(400,{"error":str(exc)})
            if path=="/projects":
                try: return self.send_json(201,{"project_id":store.register_project(payload)})
                except (ValueError,KeyError) as exc: return self.send_json(400,{"error":str(exc)})
            if path.startswith("/missions/") and path.endswith("/plan"):
                mission=store.mission(path.split("/")[2])
                if not mission: return self.send_json(404,{"error":"not found"})
                try:
                    plan=Planner(payload.get("model","studio-agent"),store=store).propose(mission["objective"],payload["repository_path"])
                    if plan.get("assignments"): ids=MissionController(store).decompose(mission,plan["assignments"]); return self.send_json(201,{"assignment_ids":ids,"available":plan["available"]})
                    return self.send_json(503,plan)
                except (ValueError,OSError,KeyError) as exc: return self.send_json(400,{"error":str(exc)})
            if path.startswith("/missions/") and path.endswith("/start"):
                mission=store.mission(path.split("/")[2])
                if not mission: return self.send_json(404,{"error":"not found"})
                store.start_mission(mission["mission_id"]); return self.send_json(202,{"status":"started"})
            if path.startswith("/missions/") and path.endswith("/pause"):
                mission_id=path.split("/")[2]; store.update_mission(mission_id,"paused"); return self.send_json(202,{"status":"paused"})
            if path.startswith("/missions/") and path.endswith("/resume"):
                mission_id=path.split("/")[2]; store.update_mission(mission_id,"running"); return self.send_json(202,{"status":"running"})
            if path.startswith("/missions/") and path.endswith("/decompose"):
                try:
                    mission=store.mission(path.split("/")[2]);
                    if not mission: return self.send_json(404,{"error":"not found"})
                    return self.send_json(201,{"assignment_ids":MissionController(store).decompose(mission,payload.get("assignments",payload))})
                except (ValueError,TypeError,KeyError,json.JSONDecodeError) as exc: return self.send_json(400,{"error":str(exc)})
            if path.startswith("/assignments/") and path.endswith("/cancel"):
                try: store.request(path.split("/")[2],"cancel"); return self.send_json(202,{"status":"cancel_requested"})
                except KeyError: return self.send_json(404,{"error":"not found"})
            return self.send_json(404,{"error":"not found"})
        def log_message(self,*args): pass
    return Handler

def serve(store, host="127.0.0.1", port=8765):
    server=ThreadingHTTPServer((host,port),make_handler(store)); server.serve_forever()
