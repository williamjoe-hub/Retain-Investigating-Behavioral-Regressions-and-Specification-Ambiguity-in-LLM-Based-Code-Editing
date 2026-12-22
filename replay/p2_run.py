"""Retain phase 2. Collection and offline verification use separate code paths for I/O."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import tempfile
from zipfile import ZipFile

import analysis
import audit
import evidence
from generate import digest
import p2_feedback as f
import p2_design as design
import p2_score as score
import p2_alternative as alternative
import study
from replay import read


def snapshot(groups,label):
    root=f.ROOT/label
    out=f.DATA/(label+".zip")
    if not groups:
        raise RuntimeError("No qualifying repairs")
    f.DATA.mkdir(exist_ok=True,parents=True)
    if not out.exists():
        evidence.pack(root,groups,out,groups)
    with ZipFile(out) as z:
        names=list(evidence.expected_files(groups,groups))
        if sorted(names)!=sorted(z.namelist()):
            raise ValueError("Inventory mismatch "+label)
        for name in names:
            raw=json.loads(z.read(name))
            if raw["original_file_sha256"]!=digest(root/name):
                raise ValueError("Raw file changed "+name)
    print("Captured",label,len(names),"files.",flush=True)


def extract(groups,label,work):
    path=work/label
    study.unpack(f.DATA/(label+".zip"),groups,groups,path)
    return path


def answer_ledger():
    total={}
    for label in ("A","AX","B","C"):
        path=f.DATA/(label+".zip")
        counts={}
        with ZipFile(path) as z:
            for filename in z.namelist():
                if len(filename.split("/"))!=3:
                    continue
                m=filename.split("/")[0]
                entry=counts.setdefault(m,dict(answers=0,prompt_tokens=0,completion_tokens=0,truncated=0))
                res=json.loads(z.read(filename))["response"]
                entry["answers"]+=1
                for k in ("prompt_tokens","completion_tokens"):
                    entry[k]+=res["usage"][k]
                entry["truncated"]+=int(res["choices"][0]["finish_reason"]=="length")
        total[label]={k:sum(v[k] for v in counts.values()) for k in next(iter(counts.values()))}
        total[label]["by_model"]={m:counts[m] for m in sorted(counts)}
        total[label]["archive_sha256"]=digest(path)
    assert [total[k]["answers"] for k in ("A","AX","B")]==[882,126,1800]
    assert total["C"]["answers"]%12==0 and total["C"]["answers"]<=720
    n=sum(v["answers"] for v in total.values())
    return dict(blocks=total,phase2_new=n,phase1=1428,reused=378,
                cumulative=1428+n,distinct_tasks=100,
                new_completion_tokens=sum(v["completion_tokens"] for v in total.values()),
                new_prompt_tokens=sum(v["prompt_tokens"] for v in total.values()),
                protocol=digest(f.PROTOCOL),addendum=digest(design.ADDENDUM),
                suite=digest(design.SUITE))


def score_a(tasks,ev,work,dest,pool,local):
    groups={"A":f.grouped(tasks,ev),"AX":design.extra_groups(tasks,ev)}
    if local:
        for label,items in groups.items():
            snapshot(items,label)
    paths={k:extract(v,k,work) for k,v in groups.items()}
    paths["paired"]=Path("runs/repairs") if local else work/"repair"
    paths["input_only"]=Path("runs/input-only") if local else work/"input-only"
    return score.publish_repairs(tasks,ev,False,paths,pool,dest/"feedback")


def new_suite():
    ts=read(design.SUITE)
    if ts!=design.extension():
        raise ValueError("The new tasks no longer match the frozen suite")
    return ts


def check_frozen():
    rec=read(f.ROOT/"B-freeze.json")
    assert rec["suite"]==digest(design.SUITE) and rec["protocol"]==digest(f.PROTOCOL)
    assert rec["amendment"]==digest(design.ADDENDUM)
    for stem,sha in rec["code"].items():
        if digest(Path(stem+".py"))!=sha:
            raise ValueError("Frozen source drift "+stem)


def score_b(ts,work,dest,pool,local):
    groups=design.edit_groups(ts)
    if local:
        snapshot(groups,"B")
    path=extract(groups,"B",work)
    ev,first=score.score_edits(ts,path,pool)
    if local:
        f.freeze(f.ROOT/"b-evidence.json",ev)
        f.freeze(f.ROOT/"b-first.json",first)
    score.publish_edits(ts,ev,first,dest)
    alternative.publish(ts,first,path,pool,dest/"alternatives")
    audit.verify_tables(audit.check_rows(ts,ev),dest/"edits")
    print("Independent four-round audit passed",flush=True)
    return ev


def init_transfer_guest():
    # This string runs inside each new WASI interpreter, outside the candidate namespace.
    # An unimported random in a candidate must still raise NameError.
    import replay
    replay.GUEST=("import random as _retain_rng\n_retain_rng.seed(2027)\ndel _retain_rng\n"
                  + replay.GUEST)


def score_c(ts,ev,work,dest,jobs,local):
    groups=design.extra_groups(ts,ev,True)
    if local:
        snapshot(groups,"C")
    path=extract(groups,"C",work)
    with ProcessPoolExecutor(max_workers=jobs,initializer=init_transfer_guest) as pool:
        table=score.publish_repairs(ts,ev,True,{"C":path},pool,dest/"transfer")
    ledger=answer_ledger()
    assert ledger["blocks"]["C"]["answers"]==12*len(table)
    analysis.write_json(dest/"ledger.json",ledger)
    print("Data ledger",ledger["phase2_new"],"fresh answers",flush=True)


def collect_new(work,pool):
    check_frozen()
    ts=new_suite()
    alternative.freeze(ts)
    f.collect_groups("B",design.edit_groups(ts))
    ev=score_b(ts,work,f.RESULT,pool,True)
    groups=design.extra_groups(ts,ev,True)
    f.freeze(f.ROOT/"C-freeze.json",dict(source=digest(f.ROOT/"b-evidence.json"),
             cases=[dict(task=r["task"],model=r["model"],turn=r["turn"],selected=k)
                    for r,k,*_ in design.repair_cohort(ts,ev,True)]))
    f.collect_groups("C",groups)
    return ts,ev


def saved_transfer():
    check_frozen()
    ts=new_suite()
    source=f.ROOT/"b-evidence.json"
    ev=read(source)
    assert read(f.ROOT/"C-freeze.json")==dict(source=digest(source),
        cases=[dict(task=r["task"],model=r["model"],turn=r["turn"],selected=k)
               for r,k,*_ in design.repair_cohort(ts,ev,True)])
    return ts,ev


def verify_freezes(work,ts,ev,preflight):
    # Reconstruct all five local block records from the archive and fresh guest verdicts.
    frozen=read(f.DATA/"freezes.json")
    proto=digest(f.PROTOCOL)
    amendment=digest(design.ADDENDUM)
    suite=digest(design.SUITE)
    assert set(frozen)=={"A","AX","B","alternatives","C"}
    assert frozen["A"]==dict(protocol=proto,source=digest(Path("p2_feedback.py")),
        outcomes=digest(work/"all.json"),prior=digest(work/"phase1/feedback/triples.json"),
        runner=digest(Path("generate.py")),guest=digest(Path("guest.py")),arms=list(f.ARMS))
    assert frozen["AX"]==dict(protocol=proto,amendment=amendment,source=digest(Path("p2_design.py")))
    sources=("p2_text","p2_numbers","p2_events","p2_design","p2_feedback","p2_stats","p2_score",
             "generate","expand","analysis","repair","guest","replay","sandbox")
    assert frozen["B"]==dict(suite=suite,protocol=proto,amendment=amendment,checks=preflight,
        code={k:digest(Path(k+".py")) for k in sources})
    assert frozen["alternatives"]==dict(suite=suite,plan=digest(alternative.PLAN),
        outcomes=digest(alternative.PATH),baseline=digest(alternative.BASELINE),
        sources={k:digest(Path("p2_"+k+".py")) for k in ("alt_text","alt_numbers","alt_events","alternative")})
    analysis.write_json(work/"b-evidence.json",ev)
    assert frozen["C"]==dict(source=digest(work/"b-evidence.json"),
        cases=[dict(task=r["task"],model=r["model"],turn=r["turn"],selected=k)
               for r,k,*_ in design.repair_cohort(ts,ev,True)])
    print("Reconstructed all five pre-collection records.",flush=True)


def verify(work,jobs):
    if not __debug__:
        raise RuntimeError("Run without -O")
    # Independently reconstruct the 40-task inputs and the three old feedback arms.
    study.verify(work,work/"phase1",jobs,False)
    ts=new_suite()
    preflight=design.preflight(ts)
    dest=work/"phase2"
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        score_a(read(work/"all-tasks.json"),read(work/"all.json"),work,dest,pool,False)
        ev=score_b(ts,work,dest,pool,False)
        verify_freezes(work,ts,ev,preflight)
    score_c(ts,ev,work,dest,jobs,False)
    files=sorted(p.relative_to(dest) for p in dest.rglob("*") if p.is_file())
    assert len(files)==12
    bad=[str(p) for p in files if digest(dest/p)!=digest(f.RESULT/p)]
    if bad:
        raise ValueError("Reproduction failure "+str(bad))
    print("All",len(files),"phase 2 outputs reproduced byte for byte.",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["score-a","collect-new","rescore-transfer","verify"])
    parser.add_argument("--jobs",type=int,default=4)
    args=parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run without -O")
    with tempfile.TemporaryDirectory() as td:
        work=Path(td)
        if args.action=="verify":
            verify(work,args.jobs)
        elif args.action=="rescore-transfer":
            score_c(*saved_transfer(),work,f.RESULT,args.jobs,True)
        else:
            with ProcessPoolExecutor(max_workers=args.jobs) as pool:
                if args.action=="score-a":
                    score_a(*f.original(),work,f.RESULT,pool,True)
                elif args.action=="collect-new":
                    ts,ev=collect_new(work,pool)
            if args.action=="collect-new":
                score_c(ts,ev,work,f.RESULT,args.jobs,True)
