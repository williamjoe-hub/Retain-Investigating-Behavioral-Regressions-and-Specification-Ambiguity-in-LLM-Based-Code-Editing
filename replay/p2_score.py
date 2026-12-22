"""Only the pinned WASI guest executes candidate replies. Reconstruct every request."""
from pathlib import Path
from collections import Counter
import json
from hashlib import sha256

import analysis
import p2_feedback as f
import p2_design as design
import p2_stats as stats
import repair
from expand import REGISTRY
from generate import PARAMS,extract,prompt,digest
from replay import read,execute,tests_at

def record(folder,model,item,j,src):
    path=folder/model/item["id"]/f"{j}.json"
    rec=read(path)
    want=dict(messages=[dict(role="user",content=prompt(item,j,src))],**PARAMS)
    if rec["request"]!=want:
        raise ValueError(f"Request mismatch {path}")
    resp=rec["response"]
    if resp["model"].replace("\\","/").split("/")[-1]!=REGISTRY[model][0]:
        raise ValueError(f"Model mismatch {path}")
    choice,=resp["choices"]
    reason=choice["finish_reason"]
    assert reason in ("stop","length"), (path,reason)
    meta=dict(stop=reason,tokens=resp["usage"]["completion_tokens"],
              prompt_tokens=resp["usage"]["prompt_tokens"])
    return extract(choice["message"]["content"] or ""),meta


def caps(v):
    return sum(x.get("error","").startswith("LineBudgetExceeded:") for x in v["cases"].values())


def score_repair(job):
    path,m,item,checks,current,lost,key=job
    src,meta=record(path,m,item,1,item["seed"])
    try:
        observation=execute(src,checks)
    except RuntimeError as err:
        raise RuntimeError((path,m,item["id"],str(err))) from err
    outcomes=repair.endpoints(current,lost,key,observation)
    return dict(**meta,**outcomes,truncated=meta["stop"]=="length",capped=caps(observation),
                passed=[k for k,v in observation["cases"].items() if v["ok"]])


def repair_table(tasks,ev,fresh,paths,pool):
    table=[]
    jobs=[]
    order=[]
    family={t["id"]:t.get("family") for t in tasks}
    for row,key,variants,current,checks in design.repair_cohort(tasks,ev,fresh):
        tid,m,j=f.identity(row)
        err=current["cases"][key].get("error")
        failure=err.split(":",1)[0] if err else "incorrect return value"
        label=("wrong_return" if err is None else "attribute" if failure=="AttributeError" else "other_exception")
        result=dict(model=m,task=tid,turn=j,family=family[tid],target_id=key,
                    lost=row["lost"],failure=failure,failure_group=label,
                    all_labels=list(current["cases"]),
                    previous_passes=[k for k,v in current["cases"].items() if v["ok"]],arms={})
        table.append(result)
        for arm in design.ARMS+(("clarification",) if fresh else ()):
            item=variants[arm]
            if fresh:
                path=paths["C"]
            elif arm=="input_only":
                path=paths["input_only"]
                item=dict(item,id=f"{tid}-v{j}-input")
            elif arm in ("generic","concrete"):
                path=paths["paired"]
            elif arm==design.EXTRA:
                path=paths["AX"]
            else:
                path=paths["A"]
            jobs.append((path,m,item,checks,current,row["lost"],key))
            order.append((result,arm))
    for (result,arm),obs in zip(order,pool.map(score_repair,jobs,chunksize=4),strict=True):
        result["arms"][arm]=obs
    if not fresh:
        old={f.identity(r):r for r in read(Path("results/feedback/triples.json"))}
        assert len(old)==len(table)==126
        for r in table:
            ref=old[f.identity(r)]
            assert r["lost"]==ref["lost"] and r["target_id"]==ref["target_id"]
            for k in f.REUSED:
                for field in ("restored","target","clean","collateral","partial","recovered","dropped","runnable","stop"):
                    assert ref[k][field]==r["arms"][k][field], (f.identity(r),k,field)
    else:
        assert len({r["task"] for r in table})==len(table)
    return table


def publish_repairs(tasks,ev,fresh,paths,pool,dest):
    table=repair_table(tasks,ev,fresh,paths,pool)
    dest.mkdir(exist_ok=True,parents=True)
    info=stats.repair_summary(table,fresh)
    if fresh:
        all_eligible=list(repair.eligible(tasks,ev))
        info["eligible_edits"]=len(all_eligible)
        info["unrepresented_tasks"]=sorted({t["id"] for t in tasks}-{r["task"] for r in table})
    analysis.write_json(dest/"cases.json",table)
    analysis.write_json(dest/"summary.json",info)
    print("Repair table",dest.name,len(table),{k:r["restored"] for k,r in info["arm"].items()},flush=True)
    return table


def v1_outcome(t,v):
    new={c["label"] for c in tests_at(t,1) if c["birth"]==1}
    passed={k for k,case in v["cases"].items() if case["ok"]}
    lost=[c["label"] for c in tests_at(t,0) if c["label"] not in passed]
    return dict(clean=len(passed)==len(v["cases"]),new_ok=new<=passed,regressed=bool(lost),
                silent=bool(lost) and new<=passed, lost=lost, new_pass=len(new&passed),
                passed=sorted(passed),runnable=v["error"] is None,
                capped=caps(v),stop=v["stop"],tokens=v["tokens"],prompt_tokens=v["prompt_tokens"])


def score_chain(job):
    model,t,folder=job
    before=t["seed"]
    v0=execute(before,tests_at(t,0))
    assert all(c["ok"] for c in v0["cases"].values())
    versions=[dict(code=before,stop="seed",tokens=0,**v0)]
    for j in range(1,5):
        src,meta=record(folder,model,t,j,before)
        try:
            verdict=execute(src,tests_at(t,j))
        except RuntimeError as exc:
            raise RuntimeError((model,t["id"],j,str(exc))) from exc
        versions.append(dict(code=src,**meta,**verdict))
        before=src
    alt=dict(t,id=t["id"]+"-clarified",steps=[t["steps"][0]+"\n"+t["clarification"]])
    src,meta=record(folder,model,alt,1,t["seed"])
    v=dict(**meta,**execute(src,tests_at(t,1)))
    first=dict(task=t["id"],model=model,domain=t["domain"],family=t["family"],new=len(t["tests"][1]),
               arms=dict(original=v1_outcome(t,versions[1]),clarified=v1_outcome(t,v)))
    return dict(task=t["id"],model=model,versions=versions),first


def score_edits(tasks,folder,pool):
    jobs=[(m,t,folder) for m in sorted(REGISTRY) for t in sorted(tasks,key=lambda x:x["id"])]
    pairs=list(pool.map(score_chain,jobs,chunksize=2))
    chains,first=zip(*pairs,strict=True)
    assert len(chains)==len(first)==len(tasks)*len(REGISTRY)
    return dict(tasks_sha256=digest(design.SUITE),chains=list(chains)),list(first)


def publish_edits(tasks,ev,first,dest):
    analysis.publish(tasks,ev,dest/"edits")
    print("First-edit arms",len(first),flush=True)
    out=dest/"conventions"
    out.mkdir(exist_ok=True,parents=True)
    info=stats.clarification_summary(first)
    info["checks"]=dict(seed=sum(len(t["tests"][0]) for t in tasks),
                        unique=sum(len(g) for t in tasks for g in t["tests"]))
    analysis.write_json(out/"summary.json",info)
    analysis.write_json(out/"cases.json",first)
    print("Fresh comparison",info["all"]["paired"]["clean"],flush=True)
