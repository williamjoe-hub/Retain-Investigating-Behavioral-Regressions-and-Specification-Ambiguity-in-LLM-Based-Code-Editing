"""A paired follow-up on detected, runnable regressions. No answer resampling."""
import argparse
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from analysis import transitions,write_json
from generate import digest,extract,prompt,PARAMS,save
from replay import execute,read,tests_at
from expand import REGISTRY

ARMS=("generic","concrete")
ENDPOINTS=("restored","target","clean","partial","collateral")
WARNING=("Repair this implementation. At least one previously passing test now fails. "
         "Restore earlier behavior and keep the new functionality. Preserve all current passing behavior.")

def eligible(tasks,evidence):
    index={t["id"]:t for t in tasks}
    chains={(c["model"],c["task"]):c["versions"] for c in evidence["chains"]}
    for row in transitions(tasks,evidence):
        if row["infra"] or not row["runnable"] or row["cap_pair"] or not row["hit"]["3"]["diverse"]:
            continue
        tid,model,j=row["task"],row["model"],row["turn"]
        task=index[tid]
        selected=next(k for k in row["picks"]["diverse"][:3] if k in row["lost"])
        checks=tests_at(task,j)
        example=next(c for c in checks if c["label"]==selected)
        current=chains[model,tid][j]
        obs=current["cases"][selected]
        observed=obs["error"] if "error" in obs else obs["got"]
        note=(f"\nOne previous test: solve(*{example['args']!r}). "
              f"Expected {example['expected']!r}. Observed {observed}.")
        requirements="\n".join([task["base"]]+[f"Change {i+1}: {s}" for i,s in enumerate(task["steps"][:j])])
        items={}
        for arm in ARMS:
            items[arm]={"id":f"{tid}-v{j}-{arm}","base":requirements,"seed":current["code"],
                        "steps":[WARNING+(note if arm=="concrete" else "")]}
        yield row,selected,items,current,checks

def collection(tasks, evidence, model):
    return [item for row,_,arms,_,_ in eligible(tasks,evidence) if row["model"]==model
            for item in arms.values()]

def endpoints(current,lost,selected,outcome):
    passing={k for k,x in current["cases"].items() if x["ok"]}
    after={k for k,x in outcome["cases"].items() if x["ok"]}
    assert outcome["cases"].keys()==current["cases"].keys()
    restored=(passing|set(lost))<=after
    return dict(restored=restored, target=selected in after,
                clean=len(after)==len(current["cases"]),
                partial=selected in after and not restored,
                collateral=bool(passing-after),
                recovered=sorted(set(lost)&after),dropped=sorted(passing-after),
                runnable=outcome["error"] is None)

def score(tasks,evidence,model,folder):
    cfg=read(folder/model/"config.json")
    if cfg.get("model_sha256")!=REGISTRY[model][1]:
        raise ValueError("Unexpected repair checkpoint digest")
    packed=collection(tasks,evidence,model)
    assert cfg["task_ids"]==[c["id"] for c in packed]
    assert read(folder/model/"complete.json")["answers"]==len(packed)
    rows=[]
    for row,key,items,current,checks in eligible(tasks,evidence):
        if row["model"]!=model:
            continue
        pair=dict(model=model,task=row["task"],turn=row["turn"],target_id=key,
                  lost=row["lost"],silent=row["silent"],infra=False)
        for arm,item in items.items():
            raw=read(folder/model/item["id"]/"1.json")
            wanted=dict(messages=[{"role":"user","content":prompt(item,1,item["seed"])}],**PARAMS)
            if raw["request"]!=wanted:
                raise ValueError("Unmatched repair input "+item["id"])
            choice=raw["response"]["choices"][0]
            src=extract(choice["message"]["content"] or "")
            try:
                obs=execute(src,checks)
            except RuntimeError as err:
                pair["infra"]=True
                pair[arm]=dict(error=str(err))
                continue
            pair[arm]=dict(**endpoints(current,row["lost"],key,obs),stop=choice["finish_reason"],
                           lines_exceeded=sum(c.get("error","").startswith("LineBudgetExceeded:") for c in obs["cases"].values()))
        rows.append(pair)
    return rows

def differences(rows,field,reps=10000):
    effects=[int(r["concrete"][field])-int(r["generic"][field]) for r in rows]
    blocks=[]
    for task in sorted({r["task"] for r in rows}):
        arr=[v for r,v in zip(rows,effects) if r["task"]==task]
        blocks.append((sum(arr),len(arr)))
    rng=Random(2027)
    draws=[]
    for _ in range(reps):
        numer=denom=0
        for _ in blocks:
            x,n=rng.choice(blocks)
            numer+=x
            denom+=n
        draws.append(numer*100/denom)
    draws.sort()
    return dict(generic=sum(r["generic"][field] for r in rows),
                concrete=sum(r["concrete"][field] for r in rows),
                concrete_only=effects.count(1),generic_only=effects.count(-1),ties=effects.count(0),
                delta_pp=round(sum(effects)*100/len(rows),3),
                ci95_pp=[round(draws[int((reps-1)*x)],3) for x in (.025,.975)])

def summarize(pairs):
    valid=[r for r in pairs if not r["infra"]]
    out=dict(pairs=len(pairs),valid=len(valid),tasks=len({r["task"] for r in valid}))
    if not valid:
        return out
    for field in ENDPOINTS:
        out[field]=differences(valid,field)
    out["by_model"]={}
    for m in sorted({r["model"] for r in valid}):
        subset=[r for r in valid if r["model"]==m]
        out["by_model"][m]=dict(n=len(subset),**{arm:sum(r[arm]["restored"] for r in subset) for arm in ARMS})
    return out

def generate(tasks,evidence,model,folder):
    items=collection(tasks,evidence,model)
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/(model+"-tasks.json")
    if not items:
        return
    if not path.exists():
        save(path,items)
    if read(path)!=items:
        raise RuntimeError("Repair task drift")
    if not (folder/model/"complete.json").exists():
        with (folder/(model+".log")).open("x") as log:
            subprocess.run([sys.executable,"-B","-u","expand.py",str(path),str(folder),model],
                           check=True,stdout=log,stderr=subprocess.STDOUT)
    if read(folder/model/"config.json")["tasks_sha256"]!=digest(path):
        raise ValueError("Repair task digest mismatch")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("tasks",type=Path)
    p.add_argument("replay",type=Path)
    p.add_argument("folder",type=Path)
    p.add_argument("--collect",action="store_true")
    args=p.parse_args()
    tasks,evidence=read(args.tasks),read(args.replay)
    if digest(args.tasks)!=evidence["tasks_sha256"]:
        raise ValueError("Mismatched repair task and evidence files")
    pairs=[]
    for model in sorted({row["model"] for row,_,_,_,_ in eligible(tasks,evidence)}):
        if args.collect:
            generate(tasks,evidence,model,args.folder)
        rows=score(tasks,evidence,model,args.folder)
        print(model,len(rows),"pairs",flush=True)
        pairs+=rows
    write_json(args.folder/"pairs.json",pairs)
    write_json(args.folder/"summary.json",summarize(pairs))
