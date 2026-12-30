"""Mission validation and deterministic objective decomposition."""
from __future__ import annotations
import json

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
        ids=[]
        for item in proposal:
            if not isinstance(item,dict) or not item.get("title") or not isinstance(item.get("command"),list): raise ValueError("invalid assignment proposal")
            deps=item.get("dependencies",[])
            if any(dep not in ids for dep in deps): raise ValueError("dependency must reference an earlier assignment")
            aid=self.store.add({**item,"mission_id":mission["mission_id"]}); self.store.link_assignment(mission["mission_id"],aid,deps,item.get("acceptance_criteria")); ids.append(aid)
        return ids
