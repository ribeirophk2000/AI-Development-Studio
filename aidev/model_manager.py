"""Local Ollama model registry and performance bookkeeping."""
from __future__ import annotations
import time, urllib.request, json

class ModelManager:
    def __init__(self, store=None, base_url="http://127.0.0.1:11434", models=None):
        self.store=store; self.base_url=base_url.rstrip("/"); self.models=models or ["studio-agent:latest","studio-agent-9b:latest","qwen3.5:4b","qwen3.5:9b","qwen2.5-coder:3b"]
    def available(self, timeout=1):
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(self.base_url+"/api/tags",timeout=timeout) as response: data=json.load(response)
            names={m.get("name") for m in data.get("models",[]) if isinstance(m,dict)}; return {m:m in names for m in self.models}
        except (OSError,ValueError): return {m:False for m in self.models}
    def discovered(self, timeout=1):
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(self.base_url+"/api/tags",timeout=timeout) as response: data=json.load(response)
            return sorted({m.get("name") for m in data.get("models",[]) if isinstance(m,dict) and m.get("name")})
        except (OSError,ValueError): return []
    def choose(self, requested=None):
        if requested in ("studio-agent","studio-agent-9b") and requested+":latest" in self.models: requested += ":latest"
        if requested and requested not in self.models: raise ValueError("model is not allowlisted")
        return requested or self.models[0]
    def record(self, project, model, duration_seconds, success):
        if self.store: self.store.add_intelligence(project,"model_performance",model,{"duration_seconds":duration_seconds,"success":bool(success)},.7)
