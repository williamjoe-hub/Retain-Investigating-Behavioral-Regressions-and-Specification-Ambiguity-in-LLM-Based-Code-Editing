"""Frozen phase 2 extension, including the missing E+O factorial cell."""
import json
import re
import random
import inspect
from collections import Counter
from pathlib import Path

import p2_feedback as f
from replay import execute, tests_at, read
from generate import digest
from repair import WARNING

EXTRA="observed_expected"
ARMS=f.ARMS+(EXTRA,)
FAMILIES=("mapping","index","boundary","missing","tie")
SUITE=f.DATA/"tasks.json"
ADDENDUM=Path("research/proposals/PROP-002-retain-addendum.md")


def repair_cohort(tasks,evidence,fresh):
    for row,key,arms,version,checks in f.cohort(tasks,evidence,fresh):
        e=arms["expected"]["steps"][0][len(WARNING):]
        o=arms["observed"]["steps"][0][len(WARNING):]
        addition=dict(arms["generic"],id=f"{row['task']}-v{row['turn']}-observed-expected",
                      steps=[WARNING+e+" "+o.lstrip("\n")])
        arms[EXTRA]=addition
        assert len(arms)==(12 if fresh else 11)
        yield row,key,arms,version,checks


def extra_groups(tasks,evidence,fresh=False):
    groups={m:[] for m in f.ORDER}
    for row,_,arms,_,_ in repair_cohort(tasks,evidence,fresh):
        groups[row["model"]].extend(arms.values() if fresh else [arms[EXTRA]])
    for model,items in groups.items():
        random.Random("retain-p2-extra:"+model).shuffle(items)
        assert len({item["id"] for item in items})==len(items)
    return {m:items for m,items in groups.items() if items}


def extension():
    from p2_text import TASKS as text
    from p2_numbers import TASKS as numbers
    from p2_events import TASKS as events
    result=[]
    prior=read(Path("data/tasks.json"))+read(Path("data/holdout.json"))
    ids={t["id"] for t in prior}
    assert len(ids)==40
    for domain,prefix,tasks in (("text","t2-",text),("numbers","n2-",numbers),("events","e2-",events)):
        assert Counter(t["family"] for t in tasks)=={k:4 for k in FAMILIES},domain
        for raw in tasks:
            t=json.loads(json.dumps(raw,ensure_ascii=False,allow_nan=False))
            t["domain"]=domain
            tid=t["id"]
            assert re.fullmatch(prefix+r"[a-z0-9-]+",tid) and tid not in ids,tid
            ids.add(tid)
            assert len(t["steps"])==4 and len(t["tests"])==5
            assert t["clarification"].strip() and t["clarification"] not in t["steps"][0]
            assert all(s.strip() for s in t["steps"])
            assert "def solve(" in t["seed"] and "def solve(" in t["ref"]
            seen=set()
            for j,group in enumerate(t["tests"]):
                assert len(group)>=(6 if j else 12), (tid,j)
                for args,answer in group:
                    assert isinstance(args,list)
                    sig=json.dumps(args,sort_keys=True)
                    assert sig not in seen, (tid,j,sig)
                    seen.add(sig)
            result.append(t)
    assert len(ids)==100 and len(result)==60
    assert len({x["base"] for x in result+prior})==100
    return result


def preflight(tasks):
    counts=Counter()
    for task in tasks:
        for stage,field in ((0,"seed"),(4,"ref")):
            checks=tests_at(task,stage)
            result=execute(task[field],checks)
            bad={k:v for k,v in result["cases"].items() if not v["ok"]}
            if bad:
                raise ValueError((task["id"],field,bad))
            counts[field]+=len(checks)
    print("Phase 2 guest preflight",dict(counts),flush=True)
    return dict(counts)


def edit_groups(tasks):
    # Never pass the reference program, tests, family or options beyond the current turn to the model.
    items=[]
    for t in tasks:
        raw={key:t[key] for key in ("id","seed","base","steps")}
        items.append(raw)
        items.append(dict(raw,id=t["id"]+"-clarified",steps=[t["steps"][0]+"\n"+t["clarification"]]))
    assert len(set(x["id"] for x in items))==len(items)==120
    groups={}
    for m in f.ORDER:
        block=items[:]
        random.Random("retain-p2-edit:"+m).shuffle(block)
        groups[m]=block
    return groups


def freeze_tasks():
    ts=extension()
    checks=preflight(ts)
    f.freeze(SUITE,ts)
    sources=("p2_text","p2_numbers","p2_events","p2_design","p2_feedback","p2_stats","p2_score",
             "generate","expand","analysis","repair","guest","replay","sandbox")
    f.freeze(f.ROOT/"B-freeze.json",dict(suite=digest(SUITE),protocol=digest(f.PROTOCOL),
        amendment=digest(ADDENDUM),checks=checks,code={s:digest(Path(s+".py")) for s in sources}))
    return ts


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["freeze"]:
        freeze_tasks()
    elif sys.argv[1:]==["AX"]:
        a=extra_groups(*f.original())
        assert sum(map(len,a.values()))==126
        f.freeze(f.ROOT/"AX-freeze.json",dict(protocol=digest(f.PROTOCOL),amendment=digest(ADDENDUM),
                    source=digest(Path(__file__))))
        f.collect_groups("AX",a)
    else:
        raise SystemExit("Use AX or freeze")
