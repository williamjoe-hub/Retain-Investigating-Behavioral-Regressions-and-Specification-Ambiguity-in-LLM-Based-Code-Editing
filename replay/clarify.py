"""Post-hoc sensitivity to ambiguous option notation, on frozen pre-edit code."""
import argparse
from pathlib import Path
import os
import re
from analysis import write_json
from expand import REGISTRY
import generate as g
from replay import read,execute,tests_at
from evidence import pack,expected_files
from zipfile import ZipFile
import tempfile

PATTERN=re.compile(r"\b(rules|style)\.([a-z_]+)")
ARCH=Path("data/clarified.zip")
BASE=Path("runs/clarified")
RESULTS=Path("results/clarified.json")

def prompts(tasks,replay):
    index={(c["task"],c["model"]):c["versions"] for c in replay["chains"]}
    groups={}
    for m in sorted(REGISTRY):
        rows=[]
        for t in tasks:
            for j,message in enumerate(t["steps"],1):
                match=PATTERN.search(message)
                if not match:
                    continue
                name,key=match.groups()
                previous=index[t["id"],m][j-1]["code"]
                original=g.prompt(t,j,previous)
                addition=(f"{name} is a Python dictionary that can be empty. "
                          f"The notation {name}.{key} refers to the optional dictionary key '{key}'.\n")
                rows.append(dict(id=t["id"],turn=j,seed=previous,steps=[message],full=original+addition))
                break
        assert len(rows)==6
        groups[m]=rows
    return groups

def generate(groups):
    BASE.mkdir(parents=True,exist_ok=True)
    original=g.prompt
    try:
        g.prompt=lambda row,j,src:row["full"]
        g.MODELS.update(REGISTRY)
        for m,items in groups.items():
            f=BASE/(m+".json")
            if not f.exists():
                g.save(f,items)
            assert read(f)==items
            g.CTX=3584 if m=="14b" else 6144
            g.SLOTS=3 if m=="14b" else 4
            if not (BASE/m/"complete.json").exists():
                g.collect(items,f,(BASE/m).resolve(),m,Path(os.environ.get("RETAIN_RUNTIME","D:/mathdb")).resolve())
    finally:
        g.prompt=original
    if not ARCH.exists():
        pack(BASE,groups,ARCH,groups)

def compare(tasks,replay,groups,folder):
    index={(c["task"],c["model"]):c["versions"] for c in replay["chains"]}
    byid={t["id"]:t for t in tasks}
    rows=[]
    for m,items in groups.items():
        cfg=read(folder/m/"config.json")
        assert cfg["model_sha256"]==REGISTRY[m][1] and cfg["params"]==g.PARAMS
        assert cfg["task_ids"]==[i["id"] for i in items]
        assert read(folder/m/"complete.json")["answers"]==len(items)
        for item in items:
            name,j=item["id"],item["turn"]
            before,current=index[name,m][j-1:j+1]
            record=read(folder/m/name/"1.json")
            assert record["request"]==dict(messages=[dict(role="user",content=item["full"])],**g.PARAMS)
            choice=record["response"]["choices"][0]
            checks=tests_at(byid[name],j)
            after=execute(g.extract(choice["message"]["content"] or ""),checks)
            active={c["label"] for c in checks}
            for version,labels in ((before,{c["label"] for c in tests_at(byid[name],j-1)}),
                                   (current,active),(after,active)):
                if version.get("infra") or set(version["cases"])!=labels:
                    raise ValueError(f"Missing verdict in {m} {name} turn {j}")
            prior={k for k,v in before["cases"].items() if v["ok"] and k in active}
            new={c["label"] for c in checks if c["birth"]==j}
            def outcomes(v):
                fails={k for k,val in v["cases"].items() if not val["ok"]}
                return dict(old_lost=len(prior&fails),new_pass=len(new-fails),new_ok=not bool(new&fails),
                            regressed=bool(prior&fails),clean=not fails)
            rows.append(dict(task=name,model=m,turn=j,eligible=len(prior),added=len(new),
                             original=outcomes(current),clarified=outcomes(after)))
    totals={arm:{k:sum(row[arm][k] for row in rows) for k in rows[0][arm]} for arm in ("original","clarified")}
    return dict(n=len(rows),eligible=sum(r['eligible']>0 for r in rows),totals=totals,rows=rows)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--generate",action="store_true")
    p.add_argument("--tasks",type=Path,default=Path("runs/all-tasks.json"))
    p.add_argument("--replay",type=Path,default=Path("runs/all.json"))
    args=p.parse_args()
    tasks=read(args.tasks)
    evidence=read(args.replay)
    assert g.digest(args.tasks)==evidence["tasks_sha256"]
    groups=prompts(tasks,evidence)
    if args.generate:
        generate(groups)
    with tempfile.TemporaryDirectory() as tmp,ZipFile(ARCH) as z:
        files=list(expected_files(groups,groups))
        assert sorted(z.namelist())==sorted(files)
        for name in files:
            path=Path(tmp)/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(z.read(name))
        results=compare(tasks,evidence,groups,Path(tmp))
    if args.generate:
        write_json(RESULTS,results)
    assert read(RESULTS)==results
    print("36 matched prompt checks",results["totals"])
if __name__=="__main__":
    main()
