import argparse,json
from .store import TaskStore
from .worker import Worker
def main(argv=None):
    parser=argparse.ArgumentParser();parser.add_argument("--database",default="state/studio.sqlite");parser.add_argument("--workspace-root",default="workspaces");parser.add_argument("--report-root",default="reports");sub=parser.add_subparsers(dest="action",required=True)
    sub.add_parser("init");add=sub.add_parser("enqueue");add.add_argument("--title",required=True);add.add_argument("--command",nargs="+",required=True);add.add_argument("--validate",action="append",nargs="+",default=[]);add.add_argument("--provider",default="none",choices=["none","ollama","opencode"]);add.add_argument("--max-attempts",type=int,default=2);add.add_argument("--timeout-seconds",type=int,default=300);add.add_argument("--continuation-title")
    worker=sub.add_parser("worker");worker.add_argument("--limit",type=int);sub.add_parser("recover");listing=sub.add_parser("list");listing.add_argument("--limit",type=int,default=100);args=parser.parse_args(argv);store=TaskStore(args.database);store.initialize()
    if args.action=="init":return 0
    if args.action=="enqueue":
        print(store.add({"title":args.title,"command":args.command,"validation":args.validate,"provider":args.provider,"max_attempts":args.max_attempts,"timeout_seconds":args.timeout_seconds,"continuation_title":args.continuation_title}));return 0
    if args.action=="recover":store.recover();return 0
    if args.action=="list":print(json.dumps(store.list(args.limit),indent=2));return 0
    print(json.dumps(Worker(store,args.workspace_root,args.report_root).drain(args.limit),indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
