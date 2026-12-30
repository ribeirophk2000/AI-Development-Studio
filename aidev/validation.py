import subprocess, time
def run_validation(workspace,commands,timeout=300):
    results=[]; valid=True
    for argv in commands:
        if not isinstance(argv,list) or not argv: raise ValueError("validation commands must be non-empty argv lists")
        started=time.monotonic()
        try:
            process=subprocess.run(argv,cwd=workspace,capture_output=True,text=True,timeout=timeout,shell=False)
            row={"command":argv,"returncode":process.returncode,"stdout":process.stdout[-20000:],"stderr":process.stderr[-20000:],"duration_seconds":round(time.monotonic()-started,3)}
        except subprocess.TimeoutExpired as exc:
            row={"command":argv,"returncode":None,"stdout":str(exc.stdout or "")[-20000:],"stderr":"validation timeout","duration_seconds":round(time.monotonic()-started,3)}
        results.append(row); valid=valid and row["returncode"]==0
    return valid,results
