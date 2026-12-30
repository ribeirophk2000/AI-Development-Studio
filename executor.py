import subprocess,time
class ExecutionController:
    def __init__(self,timeout=300): self.timeout=max(1,min(int(timeout),86400))
    def run(self,workspace,argv,heartbeat=None,cancel=None):
        if not isinstance(argv,list) or not argv or any(not isinstance(value,str) for value in argv): raise ValueError("command must be a non-empty string argv list")
        started=time.monotonic(); process=subprocess.Popen(argv,cwd=workspace,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,shell=False); output=[]
        try:
            while process.poll() is None:
                if cancel and cancel():
                    process.terminate()
                    try: process.wait(timeout=5)
                    except subprocess.TimeoutExpired: process.kill()
                    return {"status":"cancelled","returncode":None,"output":"".join(output)[-50000:],"duration_seconds":round(time.monotonic()-started,3)}
                if time.monotonic()-started>self.timeout:
                    process.kill();process.wait()
                    return {"status":"failed","returncode":None,"output":"".join(output)[-50000:],"error":"execution timeout","duration_seconds":round(time.monotonic()-started,3)}
                if heartbeat: heartbeat()
                line=process.stdout.readline()
                if line: output.append(line)
                else: time.sleep(.02)
            output.extend(process.stdout.readlines())
            return {"status":"completed" if process.returncode==0 else "failed","returncode":process.returncode,"output":"".join(output)[-50000:],"duration_seconds":round(time.monotonic()-started,3)}
        finally:
            if process.stdout:
                process.stdout.close()
