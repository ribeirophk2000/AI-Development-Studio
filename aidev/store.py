"""Durable SQLite assignment queue and append-only execution history."""
from __future__ import annotations
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import json, sqlite3, uuid

UTC = timezone.utc
SCHEMA_VERSION = 1

def now():
    return datetime.now(UTC).isoformat()

class TaskStore:
    def __init__(self, path):
        self.path = Path(path)
    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=15)
        db.row_factory = sqlite3.Row
        return db
    def initialize(self):
        with closing(self.connect()) as db, db:
            db.execute("PRAGMA busy_timeout=15000")
            db.execute("BEGIN IMMEDIATE")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, SCHEMA_VERSION):
                raise RuntimeError("Unsupported AI Development Studio database schema")
            db.execute("""CREATE TABLE IF NOT EXISTS assignments(
                assignment_id TEXT PRIMARY KEY, title TEXT NOT NULL, spec_json TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('queued','running','paused','completed','failed','cancelled')),
                attempts INTEGER NOT NULL DEFAULT 0, max_attempts INTEGER NOT NULL,
                priority INTEGER NOT NULL DEFAULT 0, created_utc TEXT NOT NULL,
                updated_utc TEXT NOT NULL, started_utc TEXT, finished_utc TEXT,
                heartbeat_utc TEXT, workspace TEXT, checkpoint TEXT, result_json TEXT,
                error TEXT, continuation_id TEXT, cancel_requested INTEGER NOT NULL DEFAULT 0,
                pause_requested INTEGER NOT NULL DEFAULT 0)""")
            db.execute("""CREATE TABLE IF NOT EXISTS assignment_events(
                event_id INTEGER PRIMARY KEY AUTOINCREMENT, assignment_id TEXT NOT NULL,
                created_utc TEXT NOT NULL, event TEXT NOT NULL, detail_json TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS checkpoints(
                checkpoint_id TEXT PRIMARY KEY, assignment_id TEXT NOT NULL,
                created_utc TEXT NOT NULL, commit_sha TEXT NOT NULL, label TEXT NOT NULL)""")
            db.execute("CREATE INDEX IF NOT EXISTS assignment_queue ON assignments(status,priority DESC,created_utc)")
            db.execute("CREATE INDEX IF NOT EXISTS assignment_events_lookup ON assignment_events(assignment_id,event_id)")
            db.execute("""CREATE TABLE IF NOT EXISTS missions(
                mission_id TEXT PRIMARY KEY, project TEXT NOT NULL, objective TEXT NOT NULL,
                duration_seconds INTEGER NOT NULL, deadline_utc TEXT, started_utc TEXT, status TEXT NOT NULL,
                retry_budget INTEGER NOT NULL, resource_limit INTEGER NOT NULL DEFAULT 1,
                completion_requirements_json TEXT NOT NULL, created_utc TEXT NOT NULL, updated_utc TEXT NOT NULL)""")
            columns={row[1] for row in db.execute("PRAGMA table_info(missions)")}
            if "started_utc" not in columns: db.execute("ALTER TABLE missions ADD COLUMN started_utc TEXT")
            db.execute("""CREATE TABLE IF NOT EXISTS projects(
                project_id TEXT PRIMARY KEY, name TEXT NOT NULL, repository_path TEXT NOT NULL,
                branch TEXT, commit_sha TEXT, instructions TEXT NOT NULL, protected_json TEXT NOT NULL,
                capabilities_json TEXT NOT NULL, tests_json TEXT NOT NULL, created_utc TEXT NOT NULL,
                updated_utc TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS mission_assignments(
                mission_id TEXT NOT NULL, assignment_id TEXT NOT NULL, dependency_json TEXT NOT NULL,
                acceptance_json TEXT NOT NULL, PRIMARY KEY(mission_id,assignment_id))""")
            db.execute("""CREATE TABLE IF NOT EXISTS intelligence(
                intelligence_id TEXT PRIMARY KEY, project TEXT NOT NULL, category TEXT NOT NULL,
                finding TEXT NOT NULL, evidence_json TEXT NOT NULL, confidence REAL NOT NULL,
                created_utc TEXT NOT NULL)""")
            db.execute("CREATE INDEX IF NOT EXISTS intelligence_lookup ON intelligence(project,category,created_utc)")
            db.execute("PRAGMA user_version=1")
    @staticmethod
    def event(db, assignment_id, event, detail):
        db.execute("INSERT INTO assignment_events(assignment_id,created_utc,event,detail_json) VALUES(?,?,?,?)",
                   (assignment_id, now(), event, json.dumps(detail, sort_keys=True)))
    def add(self, spec):
        assignment_id = spec.get("assignment_id") or uuid.uuid4().hex
        max_attempts = int(spec.get("max_attempts", 2))
        if not spec.get("title") or not isinstance(spec.get("command"), list) or not spec["command"]:
            raise ValueError("title and argv command are required")
        if max_attempts < 1 or max_attempts > 5:
            raise ValueError("max_attempts must be between 1 and 5")
        timestamp = now()
        clean = dict(spec); clean["assignment_id"] = assignment_id; clean["max_attempts"] = max_attempts
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO assignments(assignment_id,title,spec_json,status,max_attempts,priority,created_utc,updated_utc) VALUES(?,?,?,'queued',?,?,?,?)",
                       (assignment_id, spec["title"], json.dumps(clean, sort_keys=True), max_attempts,
                        int(spec.get("priority", 0)), timestamp, timestamp))
            self.event(db, assignment_id, "queued", {"title": spec["title"]})
        return assignment_id
    def claim(self, mission_id=None):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute("SELECT * FROM assignments WHERE status='queued' AND cancel_requested=0 AND pause_requested=0 ORDER BY priority DESC,created_utc").fetchall()
            row = next((candidate for candidate in rows if (mission_id is None or json.loads(candidate["spec_json"]).get("mission_id")==mission_id) and self._dependencies_ready(db,candidate["assignment_id"])), None)
            if not row: return None
            stamp = now()
            db.execute("UPDATE assignments SET status='running',attempts=attempts+1,started_utc=COALESCE(started_utc,?),heartbeat_utc=?,updated_utc=? WHERE assignment_id=? AND status='queued'",
                       (stamp, stamp, stamp, row["assignment_id"]))
            self.event(db, row["assignment_id"], "running", {"attempt": row["attempts"] + 1})
            return self.get(row["assignment_id"], db)
    @staticmethod
    def _dependencies_ready(db, assignment_id):
        links=db.execute("SELECT mission_id,dependency_json FROM mission_assignments WHERE assignment_id=?",(assignment_id,)).fetchall()
        for link in links:
            for dependency in json.loads(link["dependency_json"]):
                row=db.execute("SELECT status FROM assignments WHERE assignment_id=?",(dependency,)).fetchone()
                if not row or row["status"] != "completed": return False
        return True
    def get(self, assignment_id, db=None):
        owned = db is None; db = db or self.connect()
        try:
            row = db.execute("SELECT * FROM assignments WHERE assignment_id=?", (assignment_id,)).fetchone()
            return dict(row) if row else None
        finally:
            if owned: db.close()
    def update(self, assignment_id, **fields):
        allowed = {"heartbeat_utc","workspace","checkpoint","result_json","error","continuation_id","pause_requested","cancel_requested"}
        unknown = set(fields) - allowed
        if unknown: raise ValueError(f"unsupported assignment fields: {sorted(unknown)}")
        fields["updated_utc"] = now()
        with closing(self.connect()) as db, db:
            values = [fields[key] for key in fields]; values.append(assignment_id)
            db.execute("UPDATE assignments SET "+",".join(f"{key}=?" for key in fields)+" WHERE assignment_id=?", values)
    def finish(self, assignment_id, status, result=None, error=None):
        if status not in {"completed","failed","cancelled"}: raise ValueError("invalid terminal status")
        with closing(self.connect()) as db, db:
            db.execute("UPDATE assignments SET status=?,finished_utc=?,updated_utc=?,result_json=?,error=? WHERE assignment_id=? AND status='running'",
                       (status, now(), now(), json.dumps(result, sort_keys=True) if result is not None else None, error, assignment_id))
            self.event(db, assignment_id, status, {"error": error} if error else {"result": result or {}})
    def request(self, assignment_id, action):
        if action not in {"cancel","pause","resume"}: raise ValueError("unsupported assignment action")
        with closing(self.connect()) as db, db:
            row = db.execute("SELECT status FROM assignments WHERE assignment_id=?", (assignment_id,)).fetchone()
            if not row: raise KeyError(assignment_id)
            if action == "cancel":
                if row["status"] == "queued": db.execute("UPDATE assignments SET status='cancelled',finished_utc=?,updated_utc=? WHERE assignment_id=?", (now(), now(), assignment_id))
                else: db.execute("UPDATE assignments SET cancel_requested=1,updated_utc=? WHERE assignment_id=?", (now(), assignment_id))
            elif action == "pause": db.execute("UPDATE assignments SET pause_requested=1,updated_utc=? WHERE assignment_id=?", (now(), assignment_id))
            else: db.execute("UPDATE assignments SET pause_requested=0,status='queued',updated_utc=? WHERE assignment_id=? AND status='paused'", (now(), assignment_id))
            self.event(db, assignment_id, action+"_requested", {})
    def recover(self):
        with closing(self.connect()) as db, db:
            rows = db.execute("SELECT * FROM assignments WHERE status='running'").fetchall()
            for row in rows:
                if row["cancel_requested"]: db.execute("UPDATE assignments SET status='cancelled',finished_utc=?,updated_utc=?,error=? WHERE assignment_id=?", (now(), now(), "cancelled during recovery", row["assignment_id"]))
                elif row["attempts"] >= row["max_attempts"]: db.execute("UPDATE assignments SET status='failed',finished_utc=?,updated_utc=?,error=? WHERE assignment_id=?", (now(), now(), "retry limit reached during recovery", row["assignment_id"]))
                else: db.execute("UPDATE assignments SET status='queued',updated_utc=?,error=? WHERE assignment_id=?", (now(), "recovered after interrupted worker", row["assignment_id"]))
                self.event(db, row["assignment_id"], "recovered", {"previous_status":"running"})
    def list(self, limit=100):
        with closing(self.connect()) as db:
            return [dict(row) for row in db.execute("SELECT * FROM assignments ORDER BY created_utc DESC LIMIT ?", (max(1,min(int(limit),1000)),))]
    def events(self, assignment_id):
        with closing(self.connect()) as db:
            return [dict(row) for row in db.execute("SELECT * FROM assignment_events WHERE assignment_id=? ORDER BY event_id", (assignment_id,))]
    def create_mission(self, spec):
        from datetime import timedelta
        mission_id=spec.get("mission_id") or uuid.uuid4().hex; seconds=int(spec.get("duration_seconds", spec.get("duration_minutes",60)*60))
        if seconds <= 0 or seconds > 8*60*60*24: raise ValueError("invalid mission duration")
        stamp=now(); deadline=None
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO missions(mission_id,project,objective,duration_seconds,deadline_utc,started_utc,status,retry_budget,resource_limit,completion_requirements_json,created_utc,updated_utc) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(mission_id,spec.get("project","default"),spec["objective"],seconds,deadline,None,"queued",int(spec.get("retry_budget",3)),int(spec.get("resource_limit",1)),json.dumps(spec.get("completion_requirements",{})),stamp,stamp))
        return mission_id
    def mission(self, mission_id):
        with closing(self.connect()) as db:
            row=db.execute("SELECT * FROM missions WHERE mission_id=?",(mission_id,)).fetchone(); return dict(row) if row else None
    def update_mission(self, mission_id, status=None):
        if status not in {"queued","running","paused","completed","failed","cancelled"}: raise ValueError("invalid mission status")
        with closing(self.connect()) as db, db: db.execute("UPDATE missions SET status=?,updated_utc=? WHERE mission_id=?",(status,now(),mission_id))
    def start_mission(self, mission_id):
        from datetime import timedelta
        stamp=now()
        with closing(self.connect()) as db, db:
            row=db.execute("SELECT duration_seconds,started_utc FROM missions WHERE mission_id=?",(mission_id,)).fetchone()
            if not row: raise KeyError(mission_id)
            if not row["started_utc"]: db.execute("UPDATE missions SET started_utc=?,deadline_utc=?,status='running',updated_utc=? WHERE mission_id=?",(stamp,(datetime.now(UTC)+timedelta(seconds=row["duration_seconds"])).isoformat(),stamp,mission_id))
    def missions(self, limit=100):
        with closing(self.connect()) as db: return [dict(r) for r in db.execute("SELECT * FROM missions ORDER BY created_utc DESC LIMIT ?",(int(limit),))]
    def link_assignment(self, mission_id, assignment_id, dependencies=(), acceptance=None):
        with closing(self.connect()) as db, db: db.execute("INSERT OR REPLACE INTO mission_assignments VALUES(?,?,?,?)",(mission_id,assignment_id,json.dumps(list(dependencies)),json.dumps(acceptance or {})))
    def add_intelligence(self, project, category, finding, evidence, confidence=.5):
        iid=uuid.uuid4().hex
        with closing(self.connect()) as db, db: db.execute("INSERT INTO intelligence VALUES(?,?,?,?,?,?,?)",(iid,project,category,finding,json.dumps(evidence,sort_keys=True),max(0,min(1,float(confidence))),now()))
        return iid
    def intelligence(self, project, category=None, limit=50):
        with closing(self.connect()) as db:
            q="SELECT * FROM intelligence WHERE project=?"; args=[project]
            if category: q+=" AND category=?"; args.append(category)
            q+=" ORDER BY created_utc DESC LIMIT ?"; args.append(int(limit)); return [dict(r) for r in db.execute(q,args)]
    def has_intelligence(self, project, category, finding):
        with closing(self.connect()) as db: return db.execute("SELECT 1 FROM intelligence WHERE project=? AND category=? AND finding=? LIMIT 1",(project,category,finding)).fetchone() is not None
    def register_project(self, spec):
        pid=spec.get("project_id") or uuid.uuid4().hex; stamp=now()
        with closing(self.connect()) as db, db: db.execute("INSERT OR REPLACE INTO projects VALUES(?,?,?,?,?,?,?,?,?,?,?)",(pid,spec["name"],str(Path(spec["repository_path"]).resolve()),spec.get("branch"),spec.get("commit_sha"),spec.get("instructions",''),json.dumps(spec.get("protected",[])),json.dumps(spec.get("capabilities",[])),json.dumps(spec.get("tests",[])),stamp,stamp))
        return pid
    def projects(self):
        with closing(self.connect()) as db: return [dict(row) for row in db.execute("SELECT * FROM projects ORDER BY name")]
    def add_many(self, mission_id, items):
        """Atomically persist a fully validated assignment graph."""
        ids={item["plan_id"]:uuid.uuid4().hex for item in items}; stamp=now()
        with closing(self.connect()) as db, db:
            for item in items:
                spec={k:v for k,v in item.items() if k!="plan_id"}; spec["assignment_id"]=ids[item["plan_id"]]; spec["mission_id"]=mission_id; spec["dependencies"]= [ids[d] for d in item.get("dependencies",[])]
                max_attempts=int(spec.get("max_attempts",2)); db.execute("INSERT INTO assignments(assignment_id,title,spec_json,status,max_attempts,priority,created_utc,updated_utc) VALUES(?,?,?,'queued',?,?,?,?)",(ids[item["plan_id"]],spec["title"],json.dumps(spec,sort_keys=True),max_attempts,int(spec.get("priority",0)),stamp,stamp)); self.event(db,ids[item["plan_id"]],"queued",{"title":spec["title"]}); db.execute("INSERT INTO mission_assignments VALUES(?,?,?,?)",(mission_id,ids[item["plan_id"]],json.dumps(spec["dependencies"]),json.dumps(item.get("acceptance_criteria",{}))))
        return [ids[item["plan_id"]] for item in items]
