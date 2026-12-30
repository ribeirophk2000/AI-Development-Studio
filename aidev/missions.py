"""Mission validation and deterministic objective decomposition."""
from __future__ import annotations
import json
from .safety import validate_command

DURATIONS={"15m":900,"30m":1800,"1h":3600,"4h":14400,"8h":28800}
class MissionController:
    def __init__(self,store): self.store=store
    def create(self,spec):
        if not spec.get("objective"): raise ValueError("objective is required")
        if spec.get("duration") in DURATIONS: spec=dict(spec,duration_seconds=DURATIONS[spec["duration"]])
        mission=self.store.create_mission(spec); return self.store.mission(mission)
    def decompose(self, mission, proposal):
        if isinstance(proposal,str): proposal=json.loads(proposal)
        if not isinstance(proposal,list) or not proposal: raise ValueError("decomposition must be a non-empty list")
        names=[item.get("plan_id",item.get("title")) if isinstance(item,dict) else None for item in proposal]
        if len(set(names)) != len(names) or any(not name for name in names): raise ValueError("plan identifiers must be unique")
        known=set(names)
        for item in proposal:
            if not isinstance(item,dict) or not item.get("title") or not isinstance(item.get("command"),list) or not item["command"]: raise ValueError("invalid assignment proposal")
            validate_command(item["command"])
            if any(dep not in known for dep in item.get("dependencies",[])): raise ValueError("unknown dependency identifier")
            if int(item.get("max_attempts",2))<1 or int(item.get("max_attempts",2))>5: raise ValueError("invalid retry budget")
        # Topological validation prevents cycles before any database write.
        remaining={name:set(item.get("dependencies",[])) for name,item in zip(names,proposal)}; ordered=[]
        while remaining:
            ready=[name for name,deps in remaining.items() if not deps]
            if not ready: raise ValueError("dependency cycle in plan")
            for name in ready:
                item=next(i for i,n in zip(proposal,names) if n==name); ordered.append({**item,"plan_id":name}); remaining.pop(name)
            for deps in remaining.values(): deps.difference_update(ready)
        return self.store.add_many(mission["mission_id"],ordered)
