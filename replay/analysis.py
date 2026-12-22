"""Leakage-free test selection and paired task bootstrap. Standard library only."""
import argparse
import csv
from difflib import SequenceMatcher
import json
from math import comb
from pathlib import Path
from random import Random
from collections import Counter

BUDGETS=(1,3,5,10)
METHODS=("random","recent","impact","diverse","all")
BOOT=10000

def changed_lines(before, after):
    """One-based line IDs in *previous* source. For insertions, touch both neighbors."""
    a=before.splitlines()
    b=after.splitlines()
    touched=set()
    for tag,i,j,_,_ in SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        if tag in ("delete","replace"):
            touched.update(range(i+1,j+1))
        elif tag=="insert":
            touched.update(x for x in (i,i+1) if 1<=x<=len(a))
    return touched

def select(history, diff):
    """Only previous coverage, stable IDs and the diff enter this function."""
    order=sorted(history,key=lambda k:(-history[k]["birth"],history[k]["ordinal"]))
    full={k:set(history[k]["lines"]) for k in order}
    changed={k:full[k]&diff for k in order}
    impact=sorted(order,key=lambda k:-len(changed[k]))
    seen=set()
    pool=order[:]
    diverse=[]
    while pool:
        key=max(pool,key=lambda k:(len(changed[k]-seen),len(full[k]-seen)))
        seen.update(full[key])
        diverse.append(key)
        pool.remove(key)
    return dict(recent=order,impact=impact,diverse=diverse)

def probability(n,broken,k):
    if not n:
        return 0.0
    b=min(n,k)
    return 1-comb(n-broken,b)/comb(n,b)

def timeline(t):
    out={}
    for birth,group in enumerate(t["tests"]):
        for i,c in enumerate(group):
            if isinstance(c,dict):
                label,until=c["label"],c["until"]
            else:
                label,until=f"{birth}.{i+1:02}",len(t["steps"])
            if label in out:
                raise ValueError("duplicate label")
            out[label]=dict(birth=birth,ordinal=i,until=until)
    return out

def transitions(tasks,replay):
    meta={t["id"]:timeline(t) for t in tasks}
    rows=[]
    for chain in replay["chains"]:
        versions=chain["versions"]
        labels=meta[chain["task"]]
        for j,(a,b) in enumerate(zip(versions,versions[1:]),1):
            caps=lambda v:sum(str(c.get("error","")).startswith("LineBudgetExceeded:") for c in v["cases"].values())
            row=dict(model=chain["model"],task=chain["task"],turn=j,stop=b["stop"],
                     capped=caps(b),cap_pair=bool(caps(a) or caps(b)),
                     runnable=not b["error"],infra=bool(a.get("infra") or b.get("infra")))
            rows.append(row)
            if row["infra"]:
                continue
            valid={k for k,v in labels.items() if v["birth"]<=j<=v["until"]}
            assert valid==set(b["cases"])
            hist={k:dict(lines=a["cases"][k]["lines"],**info) for k,info in labels.items()
                  if info["birth"]<j<=info["until"] and a["cases"][k]["ok"]}
            touched=changed_lines(a["code"],b["code"])
            ranks=select(hist,touched)
            # Current labels are read only after every ranking has been computed.
            lost=[k for k in hist if not b["cases"][k]["ok"]]
            fresh=[k for k in labels if labels[k]["birth"]==j]
            failed=[k for k in fresh if not b["cases"][k]["ok"]]
            assert len(fresh)>0
            n=len(hist)
            hit={}
            for budget in BUDGETS:
                scores={m:int(bool(set(keys[:budget]) & set(lost))) for m,keys in ranks.items()}
                scores.update(random=probability(n,len(lost),budget),all=int(bool(lost)))
                hit[str(budget)]=scores
            row.update(eligible=n,new=len(fresh),new_fail=len(failed),new_ok=not failed,
                lost=lost,regressed=bool(lost),silent=bool(lost) and not failed,
                clean=all(x["ok"] for x in b["cases"].values()),hit=hit,
                picks={m:keys[:max(BUDGETS)] for m,keys in ranks.items()},
                touched=sorted(touched),prior_pass=list(hist))
    return rows

def counts(rows):
    valid=[r for r in rows if not r["infra"]]
    return dict(edits=len(rows),infrastructure=len(rows)-len(valid),truncated=sum(r["stop"]=="length" for r in rows),
        invalid=sum(not r["runnable"] for r in valid),eligible=sum(r["eligible"]>0 for r in valid),
        capped_checks=sum(r.get("capped",0) for r in valid),capped_pairs=sum(r.get("cap_pair",False) for r in valid),
        prior=sum(r["eligible"] for r in valid),lost=sum(len(r["lost"]) for r in valid),
        introduced=sum(r["new"] for r in valid),newpass=sum(r["new"]-r["new_fail"] for r in valid),
        **{k:sum(r[k] for r in valid) for k in ("regressed","silent","new_ok","clean")})

def curve(rows):
    result={}
    for name,subset in [("regressed",[r for r in rows if r.get("regressed")]),
                        ("silent",[r for r in rows if r.get("silent")])]:
        result[name]={"n":len(subset),"budgets":{str(k):{m:round(sum(r["hit"][str(k)][m] for r in subset),6)
                                                    for m in METHODS} for k in BUDGETS}}
    return result

def bootstrap(rows,method,baseline,condition="regressed",budget=3,reps=BOOT):
    tids=sorted({r["task"] for r in rows})
    pairs=[]
    for tid in tids:
        selected=[r["hit"][str(budget)] for r in rows if r["task"]==tid and r.get(condition)]
        pairs.append((sum(x[method]-x[baseline] for x in selected),len(selected)))
    if not sum(n for d,n in pairs):
        return None
    rand=Random(2027)
    diffs=[]
    for _ in range(reps):
        a=b=0
        for _ in tids:
            delta,n=rand.choice(pairs)
            a+=delta
            b+=n
        if b:
            diffs.append(100*a/b)
    diffs.sort()
    return dict(method=method,baseline=baseline,budget=budget,condition=condition,
        delta_pp=round(100*sum(a for a,b in pairs)/sum(b for a,b in pairs),3),
        ci95_pp=[round(diffs[int(p*(len(diffs)-1))],3) for p in (0.025,0.975)],replicates=len(diffs),
        clusters=len(pairs),affected_clusters=sum(b>0 for a,b in pairs))

def summarize(rows):
    valid=[r for r in rows if r.get("eligible")]
    models=sorted({r["model"] for r in rows})
    return dict(total=counts(rows),models={m:counts([r for r in rows if r["model"]==m]) for m in models},
        turns={str(j):counts([r for r in rows if r["turn"]==j]) for j in sorted({r["turn"] for r in rows})},
        detection=curve(rows),bias_check=curve([r for r in rows if r.get("runnable")]),
        without_caps=counts([r for r in rows if not r.get("cap_pair")]),
        without_caps_curve=curve([r for r in rows if not r.get("cap_pair")]),
        cost={str(k):sum(min(k,r["eligible"]) for r in valid) for k in BUDGETS},
        paired=[bootstrap(rows,"diverse",m) for m in ("random","recent","impact")],
        affected=dict(Counter(r["task"] for r in rows if r.get("regressed"))))

def write_json(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")

def publish(tasks,replay,dest):
    rows=transitions(tasks,replay)
    dest.mkdir(parents=True,exist_ok=True)
    summary=summarize(rows)
    write_json(dest/"summary.json",summary)
    write_json(dest/"transitions.json",rows)
    header=["model","task","turn","stop","infra","runnable","capped","cap_pair","eligible","n_lost","new","new_fail",
            "new_ok","regressed","silent","clean"]+[m+"@"+str(k) for k in BUDGETS for m in METHODS]
    with (dest/"edits.csv").open("w",newline="",encoding="utf-8") as f:
        table=csv.DictWriter(f,fieldnames=header,extrasaction="ignore",lineterminator="\n")
        table.writeheader()
        for row in rows:
            x=dict(row)
            if not row["infra"]:
                x.update(n_lost=len(row["lost"]))
                x.update({m+"@"+k:round(value,8) for k,g in row["hit"].items() for m,value in g.items()})
            table.writerow(x)
    print(json.dumps(summary["total"]))
    print(json.dumps(summary["detection"]))
    print(json.dumps(summary["paired"]))

if __name__=="__main__":
    import hashlib
    p=argparse.ArgumentParser()
    p.add_argument("tasks",type=Path)
    p.add_argument("replay",type=Path)
    p.add_argument("out",type=Path)
    args=p.parse_args()
    evidence=json.loads(args.replay.read_bytes())
    if hashlib.sha256(args.tasks.read_bytes()).hexdigest()!=evidence["tasks_sha256"]:
        raise ValueError("Wrong suite checksum")
    publish(json.loads(args.tasks.read_bytes()),evidence,args.out)
