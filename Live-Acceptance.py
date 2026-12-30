"""Disposable calculator acceptance mission.

Runs only local deterministic fixture commands. It never touches a production
repository and does not claim live Ollama/OpenCode or Windows execution.
"""
from pathlib import Path
import sys, tempfile
from aidev.store import TaskStore
from aidev.missions import MissionController
from aidev.worker import Worker

def main():
    with tempfile.TemporaryDirectory(prefix="aidev-calculator-") as root:
        root=Path(root); source=root/"source"; source.mkdir(); (source/"calculator.py").write_text("def add(a,b): return a+b\n")
        store=TaskStore(root/"state.sqlite"); store.initialize(); mission=MissionController(store).create({"project":"disposable-calculator","objective":"build calculator","duration":"15m"})
        items=[]
        for plan_id, code, test, deps in [("add","def add(a,b): return a+b\n","assert add(2,3)==5",[]),("subtract","def add(a,b): return a+b\ndef subtract(a,b): return a-b\n","assert subtract(5,2)==3",["add"]),("multiply","def add(a,b): return a+b\ndef subtract(a,b): return a-b\ndef multiply(a,b): return a*b\n","assert multiply(3,4)==12",["subtract"]),("divide","def add(a,b): return a+b\ndef subtract(a,b): return a-b\ndef multiply(a,b): return a*b\ndef divide(a,b): return a/b\n","assert divide(8,2)==4",["multiply"])]:
            command=[sys.executable,"-c",f"from pathlib import Path; Path('calculator.py').write_text({code!r})"]
            items.append({"plan_id":plan_id,"title":plan_id,"command":command,"validation":[[sys.executable,"-c",f"from calculator import *; {test}"]],"dependencies":deps,"allowed_paths":["calculator.py"],"max_attempts":1})
        MissionController(store).decompose(mission,items); results=Worker(store,root/"workspaces",root/"reports",source).run_mission(mission["mission_id"]); print({"mission":store.mission(mission["mission_id"]),"results":[r["status"] for r in results]})
if __name__=="__main__": main()
