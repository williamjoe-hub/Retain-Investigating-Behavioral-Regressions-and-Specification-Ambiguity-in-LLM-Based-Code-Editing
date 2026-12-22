"""Exploratory checks, computed from the public transition table."""
import json
from pathlib import Path
from analysis import counts,curve,bootstrap,write_json
import re

def load(p):
    return json.loads(Path(p).read_bytes())

def sensitivity(rows,tasks):
    dotted={t["id"] for t in tasks if any(re.search(r"\b(?:rules|style)\.[a-z_]+",s) for s in t["steps"])}
    groups={
        "all":rows,
        "no_dotted_tasks":[r for r in rows if r["task"] not in dotted],
        "single_loss":[r for r in rows if len(r.get("lost",()))==1],
        "multiple_loss":[r for r in rows if len(r.get("lost",()))>1],
        "partial_loss":[r for r in rows if 0<len(r.get("lost",()))<r["eligible"]],
        "complete_loss":[r for r in rows if 0<len(r.get("lost",()))==r["eligible"]],
        "strict":[r for r in rows if r["runnable"] and not r["cap_pair"] and r["stop"]=="stop"],
        "new_green":[r for r in rows if r["new_ok"] and r["eligible"]>0],
    }
    assert not any(r["infra"] for r in rows)
    out={"dotted":sorted(dotted)}
    for key,rr in groups.items():
        out[key]=dict(total=counts(rr),at3=curve(rr)["regressed"]["budgets"]["3"])
        if key in ("all","no_dotted_tasks","strict","partial_loss"):
            out[key]["vs_random"]=bootstrap(rr,"diverse","random")
    return out

if __name__=="__main__":
    tasks=load("data/tasks.json")+load("data/holdout.json")
    rows=load("results/all/transitions.json")
    results=sensitivity(rows,tasks)
    write_json(Path("results/sensitivity.json"),results)
    for key,values in list(results.items())[1:]:
        print(key,values["total"]["regressed"],"regressions",values["at3"])
