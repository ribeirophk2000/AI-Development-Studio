"""Deterministic, cross-platform subprocess supervision."""
from __future__ import annotations
from collections import deque
import os, subprocess, threading, time

class ExecutionController:
    def __init__(self, timeout=300, max_output_bytes=50_000, poll_interval=.05):
        self.timeout=max(.01,min(float(timeout),86400)); self.max_output_bytes=max(1024,int(max_output_bytes)); self.poll_interval=max(.01,float(poll_interval))

    @staticmethod
    def _terminate(process):
        if process.poll() is not None: return
        try:
            if os.name == "nt":
                subprocess.run(["taskkill","/F","/T","/PID",str(process.pid)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5,check=False)
            else: os.killpg(process.pid,15)
        except (OSError,subprocess.SubprocessError):
            try: process.terminate()
            except OSError: pass
        try: process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            try:
                if os.name != "nt": os.killpg(process.pid,9)
                else: process.kill()
            except OSError: pass
            try: process.wait(timeout=2)
            except subprocess.TimeoutExpired: pass

    def run(self,workspace,argv,heartbeat=None,cancel=None):
        if not isinstance(argv,list) or not argv or any(not isinstance(v,str) or not v for v in argv): raise ValueError("command must be a non-empty string argv list")
        started=time.monotonic(); kwargs=dict(cwd=workspace,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,shell=False,bufsize=1)
        if os.name == "nt": kwargs["creationflags"]=getattr(subprocess,"CREATE_NEW_PROCESS_GROUP",0)
        else: kwargs["start_new_session"]=True
        process=subprocess.Popen(argv,**kwargs); chunks=deque(); size=[0]; lock=threading.Lock()
        def drain():
            try:
                for line in process.stdout:
                    with lock:
                        chunks.append(line); size[0]+=len(line.encode("utf-8","replace"))
                        while size[0]>self.max_output_bytes and chunks:
                            old=chunks.popleft(); size[0]-=len(old.encode("utf-8","replace"))
            finally:
                try: process.stdout.close()
                except (AttributeError,OSError): pass
        reader=threading.Thread(target=drain,name=f"aidev-output-{process.pid}",daemon=True); reader.start(); status=None; error=None
        try:
            while process.poll() is None:
                elapsed=time.monotonic()-started
                if cancel and cancel(): self._terminate(process); status="cancelled"; break
                if elapsed>=self.timeout: self._terminate(process); status="failed"; error="execution timeout"; break
                if heartbeat: heartbeat()
                time.sleep(self.poll_interval)
            if status is None:
                process.wait(timeout=2); status="completed" if process.returncode==0 else "failed"
        finally:
            if process.poll() is None: self._terminate(process)
            reader.join(timeout=2)
            if reader.is_alive(): status=status or "failed"; error=error or "output reader did not exit"
        with lock: output="".join(chunks)
        result={"status":status,"returncode":process.returncode,"output":output,"duration_seconds":round(time.monotonic()-started,3)}
        if error: result["error"]=error
        return result
