"""Prepare an optional, model-masked contract check. Never fill a verdict."""
import argparse
from collections import defaultdict
from pathlib import Path

from analysis import write_json
from replay import read, tests_at

ROOT = Path("research/review")


def questions(tasks, rows):
    by_id={t["id"]:t for t in tasks}
    groups=defaultdict(list)
    for r in rows:
        if r["silent"]:
            groups[r["task"],r["turn"]].append(r)
    form, mapping=[], []
    for (tid,j),records in sorted(groups.items()):
        task=by_id[tid]
        checks={c["label"]: c for c in tests_at(task,j)}
        pending=list(records)
        while pending:
            candidates={k for r in pending for k in r["lost"]}
            choice=min(candidates,key=lambda k:(-sum(k in r["lost"] for r in pending),
                                                len(str(checks[k]["args"])),k))
            check=checks[choice]
            relevant=[r for r in pending if choice in r["lost"]]
            pending=[r for r in pending if choice not in r["lost"]]
            identifier=f"Q{len(form)+1:02}"
            form.append(dict(id=identifier,task=tid,base=task["base"],changes=task["steps"][:j],
                             args=check["args"],expected=check["expected"],verdict="",note=""))
            mapping.append(dict(id=identifier,task=tid,turn=j,check=choice,
                                models=sorted(r["model"] for r in relevant)))
    return form,mapping


def validate(template, filled):
    if len(template)!=len(filled):
        raise ValueError("Review packet length changed")
    out={"pending":0,"valid":0,"ambiguous":0,"invalid":0}
    for want,item in zip(template,filled,strict=True):
        verdict=item.get("verdict")
        if not isinstance(item.get("note"),str) or verdict not in ("","valid","ambiguous","invalid"):
            raise ValueError(f"Invalid response in {want['id']}")
        if dict(item,verdict="",note="")!=want:
            raise ValueError(f"Review input changed at {want['id']}")
        out[verdict or "pending"]+=1
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--create",action="store_true")
    args=p.parse_args()
    tasks=read(Path("data/tasks.json"))+read(Path("data/holdout.json"))
    form,mapping=questions(tasks,read(Path("results/all/transitions.json")))
    path=ROOT/"questions.json"
    if args.create:
        ROOT.mkdir(parents=True,exist_ok=True)
        for filename,obj in [(path,form),(ROOT/"mapping.json",mapping)]:
            if not filename.exists():
                write_json(filename,obj)
    assert read(ROOT/"mapping.json")==mapping
    print(validate(form,read(path)),sum(len(m["models"]) for m in mapping),"edits represented")
