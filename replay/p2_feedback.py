"""Phase 2 feedback design and serial, resumable per-model collection."""
from pathlib import Path
from hashlib import sha256
import os
import sys
import subprocess
import random
import json
import argparse

from expand import REGISTRY
from generate import save, digest
from repair import WARNING, eligible
from replay import read

ROOT = Path("runs/phase2")
DATA = Path("data/phase2")
RESULT = Path("results/phase2")
PROTOCOL = Path("research/proposals/PROP-002-retain.md")
ARMS = ("generic", "input_only", "expected", "observed", "kind", "types",
        "input_expected", "input_observed", "concrete", "neutral")
REUSED = ("generic", "input_only", "concrete")
FRESH = tuple(k for k in ARMS if k not in REUSED)
ORDER = ("4b", "8b", "7b", "phi", "9b", "14b")


def padding(length):
    # Short, non-diagnostic filler, trimmed on word boundaries.
    text = ("This is the same editing request. The response should be the updated Python source. "
            "Keep the required format and provide only your implementation. ")
    words = (text * (length // len(text) + 1)).split()
    buf = "\n"
    for word in words:
        if len(buf) + len(word) + 1 > length:
            break
        buf += word + " "
    buf = buf.rstrip(" .,") + "."
    assert len(buf) <= length
    return buf.ljust(length)


def variants(example, outcome, clarification=None):
    args = example["args"]
    obs = outcome["error"] if "error" in outcome else outcome["got"]
    kind = outcome["error"].split(":",1)[0] if "error" in outcome else "incorrect return value"
    i = f"One previous test: solve(*{args!r})."
    e = f"Expected {example['expected']!r}."
    o = f"Observed {obs}."
    full = "\n"+i+" "+e+" "+o
    parts = dict(generic="", input_only="\n"+i, expected="\n"+e, observed="\n"+o,
                 kind="\nFailure category: "+kind+".",
                 types="\nArgument types in order: "+", ".join(type(v).__name__ for v in args)+".",
                 input_expected="\n"+i+" "+e, input_observed="\n"+i+" "+o,
                 concrete=full, neutral=padding(len(full)))
    assert tuple(parts)==ARMS and len(set(parts.values()))==len(ARMS)
    if clarification is not None:
        parts["clarification"]="\n"+clarification
    return {k:WARNING+v for k,v in parts.items()}


def identity(row):
    return row["task"],row["model"],row["turn"]


def cohort(tasks, evidence, fresh):
    """Keep all original pairs. On the new suite choose one per task, blind to repair outcomes."""
    taskmap={t["id"]:t for t in tasks}
    pool=list(eligible(tasks,evidence))
    if fresh:
        def priority(item):
            r=item[0]
            h=sha256(f"2027|{r['task']}|{r['model']}".encode()).hexdigest()
            return (r["turn"],h)
        pool=[min((p for p in pool if p[0]["task"]==tid),key=priority)
              for tid in sorted({p[0]["task"] for p in pool})]
    for row,key,original,current,checks in pool:
        tid=row["task"]
        sample=next(c for c in checks if c["label"]==key)
        obs=current["cases"][key]
        note=taskmap[tid]["clarification"] if fresh else None
        arms={}
        for k,msg in variants(sample,obs,note).items():
            arms[k]=dict(original["generic"],id=f"{tid}-v{row['turn']}-{k.replace('_','-')}",steps=[msg])
        assert arms["concrete"]==original["concrete"] and arms["generic"]==original["generic"]
        yield row,key,arms,current,checks


def grouped(tasks,evidence,fresh=False):
    groups={m:[] for m in ORDER}
    for r,_,arms,_,_ in cohort(tasks,evidence,fresh):
        groups[r["model"]].extend(item for k,item in arms.items() if fresh or k in FRESH)
    for m,items in groups.items():
        random.Random("retain-p2:"+m).shuffle(items)
        assert len({i["id"] for i in items})==len(items)
    return {m:v for m,v in groups.items() if v}


def original():
    assert digest(Path("runs/all-tasks.json"))==read(Path("runs/all.json"))["tasks_sha256"]
    tasks,ev=read(Path("runs/all-tasks.json")),read(Path("runs/all.json"))
    rows=list(cohort(tasks,ev,False))
    assert len(rows)==126
    known=read(Path("results/feedback/triples.json"))
    assert {identity(r):key for r,key,*_ in rows}=={identity(r):r["target_id"] for r in known}
    return tasks,ev


def freeze(path,obj):
    path.parent.mkdir(exist_ok=True,parents=True)
    if not path.exists():
        save(path,obj)
    if read(path)!=obj:
        raise ValueError(f"Input drift in {path}")


def collect_groups(label,groups):
    root=ROOT/label
    root.mkdir(exist_ok=True,parents=True)
    for m,items in groups.items():
        freeze(root/(m+".json"),items)
    print(label, "frozen", sum(sum(len(i["steps"]) for i in v) for v in groups.values()),flush=True)
    for m,items in groups.items():
        suite=root/(m+".json")
        folder=root/m
        if not (folder/"complete.json").exists():
            if folder.exists():
                raise RuntimeError(f"Incomplete run in {folder}. Preserve and resume existing answers.")
            print("Collecting",label,m,flush=True)
            with (root/(m+".log")).open("a",encoding="utf8") as out:
                subprocess.run([sys.executable,"-B","-u","expand.py",str(suite),str(root),m],
                               stdout=out,stderr=subprocess.STDOUT,check=True)
        cfg=read(folder/"config.json")
        assert cfg["model_sha256"]==REGISTRY[m][1] and cfg["tasks_sha256"]==digest(suite)
        n=sum(len(i["steps"]) for i in items)
        assert read(folder/"complete.json")["answers"]==n
        print(label,m,n,"answers stored",flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Do not disable checks")
    tasks,ev=original()
    groups=grouped(tasks,ev)
    assert sum(map(len,groups.values()))==882
    freeze(ROOT/"A-freeze.json",dict(protocol=digest(PROTOCOL),source=digest(Path(__file__)),
           outcomes=digest(Path("runs/all.json")),prior=digest(Path("results/feedback/triples.json")),
           runner=digest(Path("generate.py")),guest=digest(Path("guest.py")),arms=list(ARMS)))
    collect_groups("A",groups)
