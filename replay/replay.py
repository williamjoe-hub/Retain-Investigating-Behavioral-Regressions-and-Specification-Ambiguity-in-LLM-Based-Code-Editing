"""Replay stored answers. Never import a model solution or external tests on the host."""
import argparse
import json
from pathlib import Path
from generate import digest,extract,prompt,PARAMS,save
from sandbox import run

GUEST=Path(__file__).with_name("guest.py").read_text(encoding="utf-8")

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def tests_at(task, version):
    tests=[]
    for birth,group in enumerate(task["tests"][:version+1]):
        for i,c in enumerate(group):
            if isinstance(c,dict):
                if version>c["until"]:
                    continue
                item=c.copy()
            else:
                item=dict(label=f"{birth}.{i+1:02}",args=c[0],expected=c[1])
            item.update(birth=birth,ordinal=i)
            tests.append(item)
    return tests

def execute(src, tests):
    raw=run("payload="+repr(json.dumps([src,tests]))+"\n"+GUEST)
    if "\nRETAIN=" not in raw:
        raise RuntimeError("No guest verdict")
    results=json.loads(raw.rsplit("\nRETAIN=",1)[1])
    if set(results["cases"])!={c["label"] for c in tests}:
        raise RuntimeError("Guest returned unexpected labels")
    return results

def preflight(tasks):
    checked=0
    for t in tasks:
        for i,src in enumerate(t.get("refs",[t["seed"]])):
            result=execute(src,tests_at(t,i))
            bad={k:v for k,v in result["cases"].items() if not v["ok"]}
            if bad:
                raise RuntimeError((t["id"],i,result["error"],bad))
            checked+=len(result["cases"])
    print("Verified reference / test pairs:",checked,flush=True)
    return checked

def collect(path,folder,models=None,check_seeds=True):
    tasks=read(path)
    n=preflight(tasks) if check_seeds else None
    out=dict(tasks_sha256=digest(path),reference_checks=n,chains=[])
    dirs=sorted(p.parent for p in folder.glob("*/config.json"))
    if models is not None:
        dirs=[r for r in dirs if r.name in models]
        if {d.name for d in dirs}!=set(models):
            raise ValueError("Missing model")
    if not dirs:
        raise RuntimeError("No runs")
    for root in dirs:
        config=read(root/"config.json")
        from expand import REGISTRY
        if config["model_sha256"]!=REGISTRY[root.name][1]:
            raise ValueError("Wrong checkpoint digest")
        assert config["tasks_sha256"]==out["tasks_sha256"] and config["task_ids"]==[t["id"] for t in tasks]
        assert read(root/"complete.json")["answers"]==sum(len(t["steps"]) for t in tasks)
        for t in tasks:
            src=t["seed"]
            versions=[]
            for j in range(len(t["steps"])+1):
                meta={"stop":"seed","tokens":0}
                if j:
                    record=read(root/t["id"]/f"{j}.json")
                    body=record["request"]
                    expected=dict(messages=[{"role":"user","content":prompt(t,j,src)}],**PARAMS)
                    if body!=expected:
                        raise RuntimeError(f"Broken chain {t['id']} at {j}")
                    resp=record["response"]
                    choice=resp["choices"][0]
                    src=extract(choice["message"]["content"] or "")
                    meta={"stop":choice["finish_reason"],"tokens":resp["usage"]["completion_tokens"]}
                try:
                    v=execute(src,tests_at(t,j))
                except RuntimeError as err:
                    print("INCOMPLETE",root.name,t["id"],j,err,flush=True)
                    v=dict(infra=str(err),cases={},error=None)
                versions.append(dict(code=src,**v,**meta))
            out["chains"].append(dict(task=t["id"],model=root.name,versions=versions))
            print(root.name,t["id"]," ".join(f"{sum(c['ok'] for c in v['cases'].values())}/{len(v['cases'])}" for v in versions),flush=True)
    return out

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("tasks",type=Path)
    ap.add_argument("runs",type=Path,nargs="?")
    ap.add_argument("out",type=Path,nargs="?")
    args=ap.parse_args()
    if args.runs:
        if not args.out:
            ap.error("supply an output path")
        save(args.out,collect(args.tasks,args.runs))
    else:
        preflight(read(args.tasks))
