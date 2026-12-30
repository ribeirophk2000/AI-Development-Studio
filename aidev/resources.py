"""Conservative local resource admission controls."""
from __future__ import annotations
import os, threading

class ResourceSupervisor:
    def __init__(self, max_concurrent=1):
        if int(max_concurrent)<1: raise ValueError("max_concurrent must be positive")
        self.limit=int(max_concurrent); self._active=0; self._lock=threading.Lock()
    def acquire(self):
        with self._lock:
            if self._active>=self.limit: return False
            self._active+=1; return True
    def release(self):
        with self._lock:
            if self._active<=0: raise RuntimeError("resource release without acquire")
            self._active-=1
    @property
    def active(self):
        with self._lock: return self._active
    def snapshot(self): return {"active":self.active,"limit":self.limit,"cpu_count":os.cpu_count() or 1}
