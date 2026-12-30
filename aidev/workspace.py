from pathlib import Path
import shutil, subprocess

class WorkspaceManager:
    def __init__(self, root):
        self.root = Path(root); self.root.mkdir(parents=True, exist_ok=True)
    def create(self, assignment_id, source=None):
        path = self.root / assignment_id
        if path.exists():
            return path
        path.mkdir(parents=True)
        if source:
            source = Path(source).resolve()
            for item in source.iterdir():
                if item.name == ".git": continue
                target = path / item.name
                shutil.copytree(item,target) if item.is_dir() else shutil.copy2(item,target)
        self.git(path,"init"); self.git(path,"config","user.email","aidev@localhost"); self.git(path,"config","user.name","AI Development Studio")
        self.git(path,"add","-A"); self.git(path,"commit","--allow-empty","-m","AI Development Studio workspace baseline")
        return path
    @staticmethod
    def git(path,*args):
        return subprocess.run(["git",*args],cwd=path,capture_output=True,text=True,check=True)
    def checkpoint(self,path,assignment_id,label):
        self.git(path,"add","-A"); self.git(path,"commit","--allow-empty","-m",label)
        return self.git(path,"rev-parse","HEAD").stdout.strip()
    def rollback(self,path,checkpoint):
        if not checkpoint: return
        self.git(path,"reset","--hard",checkpoint)
        self.git(path,"clean","-fd")
