"""Join complete experimental blocks and reproduce the full offline study."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from pathlib import Path
import tempfile
from zipfile import ZipFile
from types import SimpleNamespace
import analysis as a
import audit
import audit_repairs
import clarify
import diagnosis
import input_only
import summaries
import build_cases
import build_holdout
from evidence import expected_files,pack
from expand import EXTRA,REGISTRY
from generate import MODELS,PARAMS,digest
import repair
from replay import read,collect,preflight

PRIMARY=Path("data/tasks.json")
HELD=Path("data/holdout.json")
ALL=Path("runs/all-tasks.json")
BLOCKS=[
    ("main",PRIMARY,"first-answers",MODELS),
    ("extend",PRIMARY,"extension",EXTRA),
    ("holdout",HELD,"holdout",REGISTRY),
]

def combined(ts,parts,path,keys):
    chains=[]
    for part in parts:
        chains.extend(part["chains"])
    chains.sort(key=lambda c:(c["model"],c["task"]))
    jobs={(c["model"],c["task"]) for c in chains}
    if jobs!={(m,t["id"]) for t in ts for m in keys} or len(chains)!=len(jobs):
        raise ValueError("Missing or duplicate trajectory")
    return {"tasks_sha256":digest(path),"chains":chains}

def merge(parts,work,dest):
    p,h=read(PRIMARY),read(HELD)
    first,extra,additional=parts
    # Combine only disjoint model or task blocks.
    for group,path in [(first,PRIMARY),(extra,PRIMARY),(additional,HELD)]:
        if group["tasks_sha256"]!=digest(path):
            raise ValueError("Mismatched task set")
    a.write_json(work/"all-tasks.json",p+h)
    evidence=combined(p+h,parts,work/"all-tasks.json",REGISTRY)
    a.write_json(work/"all.json",evidence)
    suites=[("main",p,first),("development",p,combined(p,[first,extra],PRIMARY,REGISTRY)),
            ("holdout",h,additional),("all",p+h,evidence)]
    for label,tasks,ev in suites:
        print("Scoring",label,flush=True)
        a.publish(tasks,ev,dest/label)
    return p+h,evidence

def local_parts():
    t=read(HELD)
    chunks=[read(Path(f"runs/holdout/{m}.json")) for m in REGISTRY]
    assert all(c["tasks_sha256"]==digest(HELD) for c in chunks)
    return [read(Path("runs/main-v2.json")),read(Path("runs/extend.json")),combined(t,chunks,HELD,REGISTRY)]

def unpack(archive,tasks,keys,folder):
    files=list(expected_files(tasks,keys))
    with ZipFile(archive) as z:
        assert sorted(files)==sorted(z.namelist())
        for k in keys:
            cfg=json.loads(z.read(k+"/config.json"))
            source=tasks[k] if isinstance(tasks,dict) else tasks
            # Main-suite digests are checked against the actual files by replay.collect.
            if isinstance(tasks,dict):
                serialized=(json.dumps(source,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
                assert cfg["tasks_sha256"]==hashlib.sha256(serialized).hexdigest()
            assert cfg["model_sha256"]==REGISTRY[k][1] and cfg["params"]==PARAMS
            assert cfg["task_ids"]==[t["id"] for t in source]
            assert json.loads(z.read(k+"/complete.json"))["answers"]==sum(len(t["steps"]) for t in source)
        for name in files:
            path=folder/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(z.read(name))

def repair_inputs(tasks,evidence):
    return {m:items for m in sorted(REGISTRY) if (items:=repair.collection(tasks,evidence,m))}

def save_repairs(pairs,dest):
    dest.mkdir(exist_ok=True,parents=True)
    a.write_json(dest/"pairs.json",pairs)
    a.write_json(dest/"summary.json",repair.summarize(pairs))

def replay_block(path,folder,key):
    return collect(path,folder,[key],False)

def verify(work,dest,jobs,skip_repairs,skip_probes=False):
    if not __debug__:
        raise RuntimeError("Run without -O to enable all integrity checks")
    if build_cases.build()!=PRIMARY.read_bytes() or build_holdout.build()!=HELD.read_bytes():
        raise ValueError("Frozen task data does not match the generators")
    preflight(read(PRIMARY)+read(HELD))
    entries=[]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for label,path,stem,keys in BLOCKS:
            unpack(Path("data",stem+".zip"),read(path),keys,work/label)
            entries.append([pool.submit(replay_block,path,work/label,k) for k in keys])
        parts=[combined(read(path),[f.result() for f in futs],path,keys)
               for futs,(_,path,stem,keys) in zip(entries,BLOCKS)]
        # The original pilot was saved in suite order within each model.
        # Preserve its byte order. The expanded tables sort task IDs separately.
        pilot_order={t["id"]:i for i,t in enumerate(read(PRIMARY))}
        parts[0]["chains"].sort(key=lambda c:(c["model"],pilot_order[c["task"]]))
        tasks,replayed=merge(parts,work,dest)
        # Independent implementation also checks each stratum and every CSV row.
        p,h=read(PRIMARY),read(HELD)
        strata=[("main",p,parts[0]),("development",p,combined(p,parts[:2],PRIMARY,REGISTRY)),
                ("holdout",h,parts[2]),("all",tasks,replayed)]
        for name,items,ev in strata:
            audit.verify_tables(audit.check_rows(items,ev),dest/name)
            print("Independent score audit passed:",name,flush=True)
        transitions=read(dest/"all/transitions.json")
        a.write_json(dest/"sensitivity.json",summaries.sensitivity(transitions,tasks))
        groups=clarify.prompts(tasks,replayed)
        unpack(clarify.ARCH,groups,groups,work/"clarified")
        a.write_json(dest/"clarified.json",clarify.compare(tasks,replayed,groups,work/"clarified"))
        if not skip_repairs:
            inputs=repair_inputs(tasks,replayed)
            unpack(Path("data/repairs.zip"),inputs,inputs,work/"repair")
            results=[pool.submit(repair.score,tasks,replayed,k,work/"repair") for k in inputs]
            save_repairs([r for f in results for r in f.result()],dest/"repair")
            audit_repairs.run(SimpleNamespace(tasks=work/"all-tasks.json",replay=work/"all.json",
                                    results=dest/"repair",answers=Path("data/repairs.zip"),
                                    controls=Path("data/holdout.zip"),originals=None))
            arm=input_only.grouped(tasks,replayed)
            unpack(input_only.ARCH,arm,arm,work/"input-only")
            triples=input_only.compare(tasks,replayed,read(dest/"repair/pairs.json"),work/"input-only")
            input_only.publish(triples,dest/"feedback")
            wording=diagnosis.grouped(tasks,replayed)
            unpack(diagnosis.ARCH,wording,wording,work/"diagnosis")
            diagnosis.publish(tasks,replayed,triples,work/"diagnosis",dest/"diagnosis")
            if not skip_probes:
                import probes
                probes.publish(tasks,replayed,transitions,triples,dest/"probes",pool)
    files=sorted(p.relative_to(dest) for p in dest.rglob("*") if p.is_file())
    bad=[str(local) for local in files if digest(dest/local)!=digest(Path("results")/local)]
    if bad:
        raise ValueError(f"Offline verification mismatch in {bad}")
    print("All",len(files),"recomputed result files agree byte for byte.")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["join","package","package-repairs","verify","report-repairs"])
    p.add_argument("--jobs",type=int,default=4)
    p.add_argument("--skip-repairs",action="store_true")
    p.add_argument("--skip-probes",action="store_true")
    opts=p.parse_args()
    if opts.action=="join":
        merge(local_parts(),Path("runs"),Path("results"))
    elif opts.action=="package":
        for label,suite,stem,keys in BLOCKS:
            archive=Path("data",stem+".zip")
            if not archive.exists():
                pack(Path("runs")/label,suite,archive,keys)
    elif opts.action=="package-repairs":
        inputs=repair_inputs(read(ALL),read(Path("runs/all.json")))
        pack(Path("runs/repairs"),inputs,Path("data/repairs.zip"),inputs)
    elif opts.action=="report-repairs":
        save_repairs(read(Path("runs/repairs/pairs.json")),Path("results/repair"))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            verify(Path(tmp),Path(tmp)/"results",opts.jobs,opts.skip_repairs,opts.skip_probes)

if __name__=="__main__":
    main()
