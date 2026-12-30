"""Four dependent, independently validated assignments; no AI provider."""
from pathlib import Path
import argparse, json, sys, tempfile
from aidev.store import TaskStore
from aidev.missions import MissionController
from aidev.worker import Worker

def main(root):
    root=Path(root); root.mkdir(parents=True,exist_ok=False)
    source=root/"source"; source.mkdir()
    original="def add(a,b): return 0\n"
    (source/"calculator.py").write_text(original)
    store=TaskStore(root/"state.sqlite"); store.initialize()
    mission=MissionController(store).create({"project":"disposable-calculator","objective":"build calculator","duration":"15m"})
    items=[]; code=""; checks=[]
    operations=[("add","+","assert add(2,3)==5"),("subtract","-","assert subtract(5,2)==3"),("multiply","*","assert multiply(3,4)==12"),("divide","/","assert divide(8,2)==4")]
    for i,(name,op,test) in enumerate(operations):
        code+=f"def {name}(a,b): return a{op}b\n"
        checks.append(test)
        items.append({"plan_id":name,"title":name,"command":[sys.executable,"-B","-c",f"from pathlib import Path; Path('calculator.py').write_text({code!r})"],"validation":[[sys.executable,"-B","-c","from calculator import *; "+"; ".join(checks)]],"dependencies":[operations[i-1][0]] if i else [],"allowed_paths":["calculator.py"],"max_attempts":1})
    ids=MissionController(store).decompose(mission,items)
    results=Worker(store,root/"workspaces",root/"reports",source).run_mission(mission["mission_id"])
    final=store.mission(mission["mission_id"])
    rows=[store.get(i) for i in ids]
    if len(results)!=4 or final["status"]!="completed" or any(r["status"]!="completed" or not r["checkpoint"] or not json.loads(r["result_json"])["validation"]["passed"] for r in rows):
        raise RuntimeError(f"Calculator mission did not complete: {rows}")
    if len({r["workspace"] for r in rows})!=1 or (source/"calculator.py").read_text()!=original:
        raise RuntimeError("Workspace isolation or shared checkpoint failed")
    print(json.dumps({"mission":final,"assignments":[{"title":r["title"],"status":r["status"],"checkpoint":r["checkpoint"]} for r in rows]},indent=2))
if __name__=="__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("--root",type=Path)
    args=parser.parse_args()
    if args.root: main(args.root)
    else:
        with tempfile.TemporaryDirectory(prefix="aidev-fixture-") as temp: main(Path(temp)/"mission")
