"""Explicitly approved local coding acceptance. No generated code runs before AST validation."""
import argparse, ast, json, os, shutil, sys, tempfile
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
from aidev.store import TaskStore
from aidev.worker import Worker
from aidev.executor import ExecutionController

MODEL="studio-agent"
PERMISSIONS={"*":"deny","read":"allow","glob":"allow","grep":"allow","edit":{"*":"deny","calculator.py":"allow"}}
CONFIG={"enabled_providers":["ollama"],"model":"ollama/"+MODEL,"small_model":"ollama/"+MODEL,
        "provider":{"ollama":{"npm":"@ai-sdk/openai-compatible","name":"Local Ollama","options":{"baseURL":"http://127.0.0.1:11434/v1"},"models":{MODEL:{"name":"Studio Agent 4B","tool_call":True,"limit":{"context":32768,"output":4096}}}}},
        "permission":PERMISSIONS,"plugin":[],"mcp":{}}
ORIGINAL="def add(a, b):\n    return 0\n"
# Exact restricted syntax: reject imports, calls, side effects, annotations and arbitrary code.
SAFE_CHECK="""import ast
from pathlib import Path
tree=ast.parse(Path('calculator.py').read_text(encoding='utf-8'))
expected=ast.parse('def add(a, b):\\n    return a + b\\n')
assert ast.dump(tree,include_attributes=False)==ast.dump(expected,include_attributes=False), 'Unexpected generated syntax'
from calculator import add
assert add(2,3)==5 and add(-2,2)==0 and add(0,0)==0
print('Independent validation passed')
"""

def local_request(path,payload=None):
    opener=build_opener(ProxyHandler({}))
    data=None if payload is None else json.dumps(payload).encode()
    with opener.open(Request("http://127.0.0.1:11434"+path,data,{"Content-Type":"application/json"}),timeout=120 if data else 5) as response:
        return json.loads(response.read(2_000_000))

def verify_config(config):
    if config.get("enabled_providers")!=["ollama"] or config.get("model")!="ollama/"+MODEL or config.get("small_model")!="ollama/"+MODEL:
        raise PermissionError("Effective model/provider configuration is not verified")
    if config.get("permission")!=PERMISSIONS or any(config.get(key) for key in ("plugin","mcp","agent","instructions","command","skills")):
        raise PermissionError("Effective restricted permission configuration is not verified")
    providers=config.get("provider",{})
    if set(providers)!={"ollama"} or providers["ollama"].get("options",{}).get("baseURL")!="http://127.0.0.1:11434/v1":
        raise PermissionError("Effective provider endpoint is not strictly local")

def main(root,approved):
    if not approved: raise PermissionError("Explicit disposable-only operator approval required; OS sandbox unverified")
    root=Path(root).resolve(); root.mkdir(parents=True,exist_ok=False)
    source=root/"source"; source.mkdir()
    (source/"calculator.py").write_text(ORIGINAL,encoding="utf-8")
    executable=shutil.which("opencode.exe") or shutil.which("opencode.cmd") or shutil.which("opencode")
    if not executable: raise RuntimeError("OpenCode executable not found")
    models=local_request("/api/tags")
    if not any(x.get("name") in (MODEL,MODEL+":latest") for x in models.get("models",[])):
        raise RuntimeError("Required local Ollama model is not installed")
    probe=local_request("/api/generate",{"model":MODEL,"prompt":"Return OK.","stream":False,"think":False,"options":{"num_predict":16,"num_ctx":4096}})
    if not probe.get("response"): raise RuntimeError("Local Ollama inference produced no response")
    config_path=source/"opencode.json"
    config_path.write_text(json.dumps(CONFIG,indent=2),encoding="utf-8")
    # Avoid inherited remote providers, proxies, plugins and global instructions.
    for key in list(os.environ):
        upper=key.upper()
        if upper.startswith(("OPENCODE_","OPENAI_","ANTHROPIC_","GOOGLE_","GEMINI_","AZURE_","AWS_","OPENROUTER_")) or upper.endswith(("_API_KEY","_TOKEN","_PROXY")):
            os.environ.pop(key,None)
    for key in ("XDG_CONFIG_HOME","XDG_DATA_HOME","XDG_CACHE_HOME","XDG_STATE_HOME","HOME","USERPROFILE","APPDATA","LOCALAPPDATA","OPENCODE_CONFIG_DIR"):
        dest=root/key.lower(); dest.mkdir(); os.environ[key]=str(dest)
    os.environ.update(OPENCODE_CONFIG=str(config_path),OPENCODE_CONFIG_CONTENT=json.dumps(CONFIG),
                      OPENCODE_DISABLE_AUTOUPDATE="true",
                      OPENCODE_DISABLE_LSP_DOWNLOAD="true",OPENCODE_DISABLE_REMOTE_MODELS="true",NO_PROXY="127.0.0.1,localhost")
    controller=ExecutionController(60,max_output_bytes=200_000)
    check=controller.run(source,[executable,"--pure","debug","config"])
    (root/"effective-config.log").write_text(check.get("output",""),encoding="utf-8")
    if check["status"]!="completed": raise PermissionError("Cannot verify effective OpenCode configuration")
    try: verify_config(json.loads(check["output"]))
    except (ValueError,KeyError,TypeError) as exc: raise PermissionError("Cannot parse or verify effective OpenCode configuration") from exc
    store=TaskStore(root/"state"/"studio.sqlite"); store.initialize()
    aid=store.add({"title":"Live local AI calculator repair","command":[sys.executable,"-c","pass"],
        "agent":{"type":"opencode","model":"ollama/"+MODEL,"executable":executable,"timeout_seconds":600},
        "operator_approved":True,"payload":{"prompt":"Read calculator.py and edit only calculator.py. Replace the add function body with return a + b. Do not use shell commands or modify other files."},
        "allowed_paths":["calculator.py"],"validation":[[sys.executable,"-B","-c",SAFE_CHECK]],"max_attempts":1,"timeout_seconds":600})
    print("Local live acceptance:",root,flush=True)
    final=Worker(store,root/"workspaces",root/"reports",source).run_one()
    print(json.dumps(final,indent=2,default=str))
    if final["status"]!="completed" or not final["checkpoint"] or (source/"calculator.py").read_text()!=ORIGINAL:
        raise RuntimeError("Live coding acceptance failed; inspect preserved report")
    evidence=json.loads(final["result_json"])
    if evidence["changed_files"]!=["calculator.py"] or not evidence["validation"]["passed"]:
        raise RuntimeError("Actual edit and independent validation not verified")
    print("LIVE CODING ACCEPTANCE PASSED")
if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--root",type=Path); p.add_argument("--confirm-disposable-only",action="store_true"); a=p.parse_args()
    main(a.root or Path(tempfile.mkdtemp(prefix="aidev-live-"))/"acceptance",a.confirm_disposable_only)
