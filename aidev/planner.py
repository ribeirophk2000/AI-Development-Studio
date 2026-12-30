"""Bounded local planning with deterministic validation."""
from __future__ import annotations
import json, subprocess
from .providers import OllamaProvider

REQUIRED={"title","command"}
class Planner:
    def __init__(self, model="studio-agent", provider=None): self.model=model; self.provider=provider or OllamaProvider(model=model)
    def inspect(self, repository):
        result=subprocess.run(["git","ls-files"],cwd=repository,capture_output=True,text=True,check=True)
        return result.stdout.splitlines()[:500]
    def propose(self, objective, repository):
        files=self.inspect(repository)
        prompt=json.dumps({"objective":objective,"files":files,"instruction":"Return JSON array of bounded assignments with title, command, validation, dependencies, acceptance_criteria. Never weaken tests."})
        response=self.provider.generate(prompt,timeout=20)
        if not response.get("available"): return {"available":False,"assignments":[],"error":response.get("error","local model unavailable")}
        try: plan=json.loads(response["content"]); self.validate(plan); return {"available":True,"assignments":plan}
        except (ValueError,TypeError,json.JSONDecodeError) as exc: return {"available":True,"assignments":[],"error":f"invalid model plan: {exc}"}
    @staticmethod
    def validate(plan):
        if not isinstance(plan,list) or not plan: raise ValueError("plan must be a non-empty array")
        seen=[]
        for item in plan:
            if not isinstance(item,dict) or not REQUIRED.issubset(item) or not isinstance(item["command"],list) or not item["command"]: raise ValueError("assignment lacks bounded argv command")
            if any(dep not in seen for dep in item.get("dependencies",[])): raise ValueError("dependencies must point to earlier assignments")
            seen.append(item.get("id",item["title"]))
