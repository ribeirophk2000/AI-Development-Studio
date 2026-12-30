"""Owner-only local dashboard. Real project missions are drafts until sandboxing is verified."""
import argparse
import json
import secrets
import subprocess
import sys
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from .store import TaskStore
from .missions import MissionController
from .model_manager import ModelManager

HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="studio-token" content="TOKEN"><title>AI Development Studio V3.1</title><style>
*{box-sizing:border-box}body{margin:0;background:#0b1120;color:#e8eef8;font:15px system-ui}header{background:#111c2e;padding:24px 32px;border-bottom:1px solid #283a54}h1{font-size:24px;margin:0 0 8px}nav{display:flex;gap:8px;flex-wrap:wrap;padding:12px 32px;background:#142035}button{background:#284266;color:white;border:1px solid #4b6385;border-radius:6px;padding:10px 14px;cursor:pointer}button.active,button.primary{background:#2563eb;border-color:#3b82f6}button:disabled{opacity:.5;cursor:not-allowed}main{max-width:1200px;margin:auto;padding:24px}.panel{background:#141f32;border:1px solid #293b55;border-radius:10px;padding:22px;margin:0 0 20px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:16px}.stat{font-size:32px;font-weight:700;margin:8px 0;color:#a5c7ff}.muted{color:#a4b3c9}.notice{background:#382b16;color:#ffdfa0;border:1px solid #72552c;padding:14px;border-radius:8px;margin-bottom:20px}label{display:block;margin:12px 0 5px}input,select,textarea{background:#0c1525;border:1px solid #445774;color:#fff;padding:10px;border-radius:5px;width:100%}textarea{min-height:100px}form{max-width:760px}form button{margin-top:16px}pre{white-space:pre-wrap;overflow:auto;max-height:500px;color:#c1d0e6;font-size:13px}section[hidden]{display:none}h2{margin-top:0}article{border-bottom:1px solid #32425b;padding:12px 0}article:last-child{border:0}#message{min-height:24px;color:#9ed8b8}a{color:#a5c7ff}
</style></head><body><header><h1>AI Development Studio V3.1</h1><div class="muted">Local development workspace</div></header>
<nav><button class="active" data-tab="overview">Overview</button><button data-tab="projects">Projects</button><button data-tab="mission">Mission Control</button><button data-tab="development">Development</button><button data-tab="reports">Reports</button><button data-tab="settings">Settings</button></nav>
<main><div class="notice">Real-project execution is locked: Windows OS isolation is not verified. Register projects, save mission drafts, and run the built-in disposable acceptance mission without exposing your source repositories.</div><div id="message" role="status"></div>
<section id="overview"><div class="grid"><div class="panel">Registered projects<div class="stat" id="pc">0</div></div><div class="panel">Mission drafts<div class="stat" id="mc">0</div></div><div class="panel">Completed fixture runs<div class="stat" id="fc">0</div></div></div><div class="panel"><h2>Development status</h2><p id="status">Connecting...</p></div></section>
<section id="projects" hidden><div class="panel"><h2>Register local Git repository</h2><form id="project-form"><label for="name">Project name</label><input id="name" required maxlength="120"><label for="path">Local repository path</label><input id="path" required><button class="primary">Register project</button></form><div id="project-list"></div></div></section>
<section id="mission" hidden><div class="panel"><h2>Mission Control</h2><form id="mission-form"><label for="project">Project</label><select id="project" required></select><label for="objective">Development objective</label><textarea id="objective" required maxlength="16000"></textarea><div class="grid"><div><label for="duration">Duration</label><select id="duration"><option value="900">15 minutes</option><option value="3600">1 hour</option><option value="14400">4 hours</option><option value="28800">8 hours</option><option value="custom">Custom seconds</option></select><input type="number" id="custom" min="1" max="691200" hidden></div><div><label for="model">Local model</label><select id="model"></select></div><div><label for="retries">Retry budget</label><input id="retries" type="number" min="1" max="5" value="2" required></div></div><button class="primary">Save mission draft</button> <button type="button" disabled>Start real project mission</button></form><div id="mission-list"></div></div><div class="panel"><h2>Disposable calculator acceptance</h2><p>Run four dependent assignments, independent validation and Git checkpoints in a newly created test workspace. This is a deterministic fixture, not live AI coding.</p><button id="run-fixture" class="primary">Run calculator mission</button></div></section>
<section id="development" hidden><div class="panel"><h2>Fixture execution</h2><div id="runs"></div></div></section>
<section id="reports" hidden><div class="panel"><h2>Acceptance reports</h2><div id="reports-list"></div></div></section>
<section id="settings" hidden><div class="panel"><h2>Local models</h2><button id="discover">Refresh model availability</button><pre id="models"></pre><h2>Execution permissions</h2><p>OS sandbox: not verified. No general coding worker is started. Paid providers disabled.</p></div></section>
</main><script>
const $=x=>document.getElementById(x), token=document.querySelector('meta[name=studio-token]').content;
async function req(path,body){const opts=body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-Studio-Token':token},body:JSON.stringify(body)};let r=await fetch(path,opts),d=await r.json();if(!r.ok)throw Error(d.error||r.status);return d}
function msg(t){$('message').textContent=t}
function tab(id){document.querySelectorAll('main section').forEach(s=>s.hidden=s.id!==id);document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.tab===id))}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>tab(b.dataset.tab));
function list(id,rows,render){$(id).replaceChildren(...rows.map(row=>{const a=document.createElement('article');a.textContent=render(row);return a}))}
function options(id,rows){const s=$(id),value=s.value;s.replaceChildren(...rows.map(([v,n])=>new Option(n,v)));if(rows.some(x=>x[0]===value))s.value=value}
let initialized=false;
async function refresh(){try{const d=await req('/studio/state');$('pc').textContent=d.projects.length;$('mc').textContent=d.missions.length;$('fc').textContent=d.runs.filter(x=>x.status==='completed').length;$('status').textContent=d.runs.some(x=>x.status==='running')?'Calculator acceptance is running.':'Ready for draft creation and disposable acceptance.';options('project',d.projects.map(p=>[p.project_id,p.name]));if(!initialized){options('model',d.configured_models.map(x=>[x,x]));initialized=true}list('project-list',d.projects,p=>p.name+' — '+p.repository_path);list('mission-list',d.missions,m=>m.objective+' · '+m.status+' · '+m.duration_seconds+' seconds');$('run-fixture').disabled=d.runs.some(x=>x.status==='running');list('runs',d.runs,r=>r.id+' · '+r.status+(r.error?' · '+r.error:''));$('reports-list').replaceChildren(...d.runs.filter(r=>r.status!=='running').map(r=>{const pre=document.createElement('pre');pre.textContent=JSON.stringify(r,null,2);return pre}));}catch(e){msg(e.message)}}
async function action(fn){try{await fn();await refresh()}catch(e){msg(e.message)}}
$('project-form').onsubmit=e=>{e.preventDefault();action(async()=>{await req('/studio/projects',{name:$('name').value,repository_path:$('path').value});msg('Project registered. Source files were not copied or executed.');e.target.reset()})};
$('duration').onchange=()=>{$('custom').hidden=$('duration').value!=='custom'};
$('mission-form').onsubmit=e=>{e.preventDefault();action(async()=>{await req('/studio/drafts',{project_id:$('project').value,objective:$('objective').value,duration_seconds:Number($('duration').value==='custom'?$('custom').value:$('duration').value),model:$('model').value,retry_budget:Number($('retries').value)});msg('Mission draft saved. Execution remains locked.')})};
$('run-fixture').onclick=()=>action(async()=>{await req('/studio/fixture',{});tab('development');msg('Disposable calculator mission started.')});
$('discover').onclick=()=>action(async()=>{$('models').textContent=JSON.stringify(await req('/studio/models'),null,2)});
refresh();setInterval(refresh,2500);
</script></body></html>"""

class Studio:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.store = TaskStore(self.root / "studio.sqlite")
        self.store.initialize()
        self.token = secrets.token_urlsafe(32)
        self.lock = threading.Lock()
        self.runs = {}
        for file in self.root.glob("fixtures/*/result.json"):
            try:
                row = json.loads(file.read_text(encoding="utf-8"))
                if row["status"] == "running": row["status"] = "interrupted"
                self.runs[row["id"]] = row
            except (ValueError, OSError, KeyError): pass

    def write(self, row):
        dest = self.root / "fixtures" / row["id"] / "result.json"
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(".tmp")
        tmp.write_text(json.dumps(row, indent=2), encoding="utf-8")
        tmp.replace(dest)
        self.runs[row["id"]] = row

    def start_fixture(self):
        with self.lock:
            if any(r["status"] == "running" for r in self.runs.values()):
                raise ValueError("A fixture is already running")
            run_id = uuid.uuid4().hex
            self.write({"id":run_id,"status":"running","mode":"deterministic fixture"})
        def worker():
            root = self.root / "fixtures" / run_id
            row = {"id":run_id,"status":"failed","mode":"deterministic fixture"}
            try:
                script = Path(__file__).resolve().parents[1] / "Fixture-Acceptance.py"
                result = subprocess.run([sys.executable,str(script),"--root",str(root/"mission")],
                                        cwd=script.parent,capture_output=True,text=True,timeout=180)
                (root/"execution.log").write_text(result.stdout+"\n"+result.stderr,encoding="utf-8")
                if result.returncode: raise RuntimeError("Fixture failed; inspect execution.log")
                evidence = json.loads(result.stdout)
                if evidence["mission"]["status"] != "completed" or len(evidence["assignments"]) != 4 or any(x["status"] != "completed" or not x["checkpoint"] for x in evidence["assignments"]):
                    raise RuntimeError("Incomplete fixture evidence")
                row.update(status="completed", evidence=evidence)
            except Exception as exc: row["error"] = str(exc)
            finally:
                with self.lock: self.write(row)
        threading.Thread(target=worker,daemon=True).start()
        return run_id

def make_handler(studio):
    class Handler(BaseHTTPRequestHandler):
        def valid_host(self):
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
        def send(self,status,data,kind="application/json"):
            body = data.encode() if isinstance(data,str) else json.dumps(data).encode()
            self.send_response(status); self.send_header("Content-Type",kind+"; charset=utf-8")
            self.send_header("Content-Length",str(len(body))); self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff"); self.send_header("X-Frame-Options","DENY")
            self.send_header("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            if not self.valid_host(): return self.send(403,{"error":"Local host only"})
            path=urlsplit(self.path).path
            if path=="/": return self.send(200,HTML.replace("TOKEN",studio.token),"text/html")
            if path=="/studio/state":
                with studio.lock: rows=list(studio.runs.values())
                return self.send(200,{"projects":studio.store.projects(),"missions":studio.store.missions(),"runs":rows,"configured_models":ModelManager().models,"execution_enabled":False})
            if path=="/studio/models": return self.send(200,{"installed":ModelManager().discovered(),"paid_providers":False})
            if path=="/health": return self.send(200,{"service":"ai-development-studio-v31","execution_enabled":False})
            return self.send(404,{"error":"Not found"})
        def do_POST(self):
            if not self.valid_host() or self.headers.get("Origin") != f"http://127.0.0.1:{self.server.server_port}" or not secrets.compare_digest(self.headers.get("X-Studio-Token",""),studio.token):
                return self.send(403,{"error":"Local authenticated browser required"})
            path=urlsplit(self.path).path
            if path not in {"/studio/projects","/studio/drafts","/studio/fixture"}:
                return self.send(403,{"error":"General execution is disabled until sandbox verification"})
            try:
                size=int(self.headers.get("Content-Length","0"))
                if not 0<size<=65536: raise ValueError("Invalid request size")
                body=json.loads(self.rfile.read(size))
                if not isinstance(body,dict): raise ValueError("Object required")
                if path=="/studio/fixture":
                    if body: raise ValueError("Fixture does not accept custom commands")
                    return self.send(202,{"run_id":studio.start_fixture()})
                if path=="/studio/projects":
                    name=str(body["name"]).strip(); repository=Path(body["repository_path"]).resolve()
                    if not name or len(name)>120 or not repository.is_dir() or not (repository/".git").exists(): raise ValueError("Existing Git repository and name required")
                    project_id=studio.store.register_project({"name":name,"repository_path":str(repository)})
                    return self.send(201,{"project_id":project_id})
                project=next((p for p in studio.store.projects() if p["project_id"]==body["project_id"]),None)
                objective=str(body["objective"]).strip(); duration=int(body["duration_seconds"]); retries=int(body["retry_budget"])
                model=ModelManager().choose(body["model"])
                if not project or not objective or len(objective)>16000 or not 1<=duration<=691200 or not 1<=retries<=5: raise ValueError("Invalid draft")
                mission=MissionController(studio.store).create({"project":project["name"],"objective":objective,"duration_seconds":duration,"retry_budget":retries,"completion_requirements":{"model":model,"project_id":project["project_id"],"draft_only":True}})
                return self.send(201,{"mission":mission,"execution_enabled":False})
            except (ValueError,KeyError,TypeError,OSError) as exc:
                return self.send(400,{"error":str(exc)})
        def log_message(self,*args): pass
    return Handler

def main():
    p=argparse.ArgumentParser(); p.add_argument("--state-root",default="state/v31"); p.add_argument("--port",type=int,default=8766)
    a=p.parse_args()
    with ThreadingHTTPServer(("127.0.0.1",a.port),make_handler(Studio(a.state_root))) as server:
        print(f"Dashboard: http://127.0.0.1:{a.port}",flush=True)
        server.serve_forever()
if __name__=="__main__": main()
