"""Bounded integrations for local OpenCode and Ollama HTTP endpoints."""
import json, urllib.error, urllib.request

class ProviderError(RuntimeError): pass
class LocalProvider:
    name = "none"
    def generate(self,prompt,timeout=20): return {"provider":self.name,"available":False,"content":"","error":"provider disabled"}
class OllamaProvider(LocalProvider):
    name = "ollama"
    def __init__(self,base_url="http://127.0.0.1:11434",model="qwen3.5:9b"): self.base_url=base_url.rstrip("/");self.model=model
    def generate(self,prompt,timeout=20):
        payload=json.dumps({"model":self.model,"prompt":str(prompt)[:12000],"stream":False,"options":{"temperature":0,"seed":0}}).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(self.base_url+"/api/generate",payload,{"Content-Type":"application/json"}),timeout=max(1,min(int(timeout),60))) as response: data=json.loads(response.read(2_000_000))
            if not isinstance(data.get("response"),str): raise ProviderError("Ollama response lacked a string response")
            return {"provider":self.name,"available":True,"content":data["response"]}
        except (OSError,ValueError,urllib.error.URLError) as exc: return {"provider":self.name,"available":False,"content":"","error":str(exc)}
class OpenCodeProvider(LocalProvider):
    name = "opencode"
    def __init__(self,base_url="http://127.0.0.1:4096",path="/v1/generate"): self.base_url=base_url.rstrip("/");self.path=path
    def generate(self,prompt,timeout=20):
        payload=json.dumps({"prompt":str(prompt)[:12000],"temperature":0,"deterministic":True}).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(self.base_url+self.path,payload,{"Content-Type":"application/json"}),timeout=max(1,min(int(timeout),60))) as response: data=json.loads(response.read(2_000_000))
            content=data.get("content",data.get("response",""))
            if not isinstance(content,str): raise ProviderError("OpenCode response lacked text content")
            return {"provider":self.name,"available":True,"content":content}
        except (OSError,ValueError,urllib.error.URLError) as exc: return {"provider":self.name,"available":False,"content":"","error":str(exc)}
def provider_for(name):
    return {"ollama":OllamaProvider,"opencode":OpenCodeProvider}.get(name,LocalProvider)()
