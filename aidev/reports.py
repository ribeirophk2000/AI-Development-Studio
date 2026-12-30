from datetime import datetime,timezone
from pathlib import Path
import json
def write_report(directory,assignment,result):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    report={"report_version":"1","generated_utc":datetime.now(timezone.utc).isoformat(),"assignment_id":assignment["assignment_id"],"title":assignment["title"],"status":assignment["status"],"attempts":assignment["attempts"],"workspace":assignment["workspace"],"checkpoint":assignment["checkpoint"],"result":result,"error":assignment["error"]}
    encoded=json.dumps(report,indent=2,sort_keys=True)
    path=directory/f"{assignment['assignment_id']}.json";path.write_text(encoded,encoding="utf-8")
    attempts=directory/"attempts";attempts.mkdir(exist_ok=True)
    (attempts/f"{assignment['assignment_id']}-{assignment['attempts']}.json").write_text(encoded,encoding="utf-8")
    return path
