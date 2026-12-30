"""Functional local dashboard backed by the real Studio API."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from .api import make_handler

HTML='''<!doctype html><html><head><meta charset="utf-8"><title>AI Development Studio</title></head><body>
<h1>AI Development Studio V2</h1><form id="mission"><input id="project" placeholder="Project" required><input id="objective" placeholder="Development objective" required><select id="duration"><option>15m</option><option>30m</option><option>1h</option><option>4h</option><option>8h</option></select><button>Create mission</button></form><pre id="output">Loading…</pre>
<script>async function refresh(){let [m,a,i]=await Promise.all([fetch('/missions'),fetch('/assignments'),fetch('/intelligence?project=default')]);document.querySelector('#output').textContent=JSON.stringify({missions:await m.json(),assignments:await a.json(),intelligence:await i.json()},null,2)}document.querySelector('#mission').onsubmit=async e=>{e.preventDefault();await fetch('/missions',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({project:project.value,objective:objective.value,duration:duration.value})});refresh()};refresh();setInterval(refresh,2000)</script></body></html>'''

def serve_dashboard(store,host="127.0.0.1",port=8766):
    API=make_handler(store)
    class Handler(API):
        def do_GET(self):
            if self.path=="/":
                body=HTML.encode(); self.send_response(200); self.send_header("Content-Type","text/html"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body); return
            return super().do_GET()
    ThreadingHTTPServer((host,port),Handler).serve_forever()
