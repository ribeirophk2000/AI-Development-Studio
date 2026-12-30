from contextlib import closing
import json
from datetime import datetime, timezone
from .executor import ExecutionController
from .providers import provider_for
from .reports import write_report
from .validation import run_validation
from .workspace import WorkspaceManager
from .store import now
from .agent import agent_for
from .safety import inspect_changes, validate_command, validate_workspace

class Worker:
    def __init__(self,store,workspace_root,report_root,source=None):
        self.store=store;self.workspaces=WorkspaceManager(workspace_root);self.report_root=report_root;self.source=source
    def run_one(self):
        assignment=self.store.claim()
        if not assignment:return None
        spec=json.loads(assignment["spec_json"]);workspace=self.workspaces.create(assignment["assignment_id"],self.source);validate_workspace(workspace,self.workspaces.root);self.store.update(assignment["assignment_id"],workspace=str(workspace))
        provider_result=provider_for(spec.get("provider","none")).generate(spec.get("payload",{}).get("prompt",spec["title"])) if not spec.get("agent") else {"provider":"coding-agent","available":True}
        result={"provider":provider_result,"agent":None,"execution":None,"validation":None,"changed_files":[]}
        def heartbeat(): self.store.update(assignment["assignment_id"],heartbeat_utc=now())
        def cancelled():
            row=self.store.get(assignment["assignment_id"]);return bool(row and row["cancel_requested"])
        try:
            if spec.get("mission_id"):
                mission=self.store.mission(spec["mission_id"])
                if mission and datetime.now(timezone.utc) >= datetime.fromisoformat(mission["deadline_utc"]):
                    raise RuntimeError("mission deadline exceeded")
            agent=agent_for(spec)
            if agent:
                agent_result=agent.run(workspace,spec.get("payload",{}).get("prompt",spec["title"]),spec.get("allowed_paths"),cancelled,heartbeat)
                result["agent"]={"status":agent_result.status,"command":agent_result.command,"output":agent_result.output,"error":agent_result.error}
                result["changed_files"]=agent_result.changed_files
                result["execution"]={"status":agent_result.status,"returncode":0 if agent_result.status=="completed" else None,"output":agent_result.output,"error":agent_result.error}
            else:
                validate_command(spec["command"])
                result["execution"]=ExecutionController(spec.get("timeout_seconds",300)).run(workspace,spec["command"],heartbeat,cancelled)
                if result["execution"]["status"]=="completed": result["changed_files"]=inspect_changes(workspace,spec.get("allowed_paths"))
            if result["execution"]["status"]=="cancelled": self.store.finish(assignment["assignment_id"],"cancelled",result)
            elif result["execution"]["status"]!="completed": raise RuntimeError(result["execution"].get("error","command failed"))
            else:
                valid,checks=run_validation(workspace,spec.get("validation",[]),spec.get("timeout_seconds",300));result["validation"]={"passed":valid,"checks":checks}
                if not valid: raise RuntimeError("independent validation failed")
                checkpoint=self.workspaces.checkpoint(workspace,assignment["assignment_id"],"validated assignment checkpoint");self.store.update(assignment["assignment_id"],checkpoint=checkpoint)
                if spec.get("continuation_title"):
                    continuation=self.store.add({"title":spec["continuation_title"],"command":spec["command"],"validation":spec.get("validation",[]),"max_attempts":spec.get("max_attempts",2),"timeout_seconds":spec.get("timeout_seconds",300),"provider":spec.get("provider","none"),"payload":spec.get("payload",{}),"priority":spec.get("priority",0)})
                    self.store.update(assignment["assignment_id"],continuation_id=continuation)
                self.store.finish(assignment["assignment_id"],"completed",result)
                if spec.get("project"): self.store.add_intelligence(spec["project"],"successful_solution",spec["title"],{"assignment_id":assignment["assignment_id"],"checkpoint":checkpoint},.7)
        except Exception as exc:
            row=self.store.get(assignment["assignment_id"])
            if row and row["attempts"]<row["max_attempts"] and not row["cancel_requested"]:
                self.store.update(assignment["assignment_id"],error=str(exc))
                with closing(self.store.connect()) as db, db: db.execute("UPDATE assignments SET status='queued',updated_utc=? WHERE assignment_id=?",(now(),assignment["assignment_id"]))
            else:
                self.store.finish(assignment["assignment_id"],"failed",result,str(exc))
                if spec.get("project"): self.store.add_intelligence(spec["project"],"failure",str(exc),{"assignment_id":assignment["assignment_id"],"output":result.get("execution",{}).get("output","")[-4000:]},.8)
        final=self.store.get(assignment["assignment_id"]);write_report(self.report_root,final,result);return final
    def drain(self,limit=None):
        results=[]
        while limit is None or len(results)<limit:
            row=self.run_one()
            if row is None:return results
            results.append(row)
        return results
