"""Sensitivity to coherent alternative conventions on the same two first-edit replies."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json

from analysis import write_json
import p2_feedback as f
import p2_design as design
import p2_score as score
import p2_stats as stats
from generate import digest
from replay import tests_at,execute,read

PATH=f.DATA/"alternatives.json"
BASELINE=f.DATA/"seed-first.json"
PLAN=Path("research/proposals/PROP-002-conventions.md")


def as_json(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False)


def build(tasks):
    import p2_alt_text
    import p2_alt_events
    import p2_alt_numbers
    sources={"text":p2_alt_text,"events":p2_alt_events,"numbers":p2_alt_numbers}
    out={}
    for t in tasks:
        if t["family"]=="mapping":
            continue
        tid=t["id"]
        mod=sources[t["domain"]]
        vals=[mod.alt(deepcopy(t),deepcopy(args)) for args,_ in t["tests"][1]]
        assert json.loads(as_json(vals))==vals
        diff=[i+1 for i,(alt,(_,base)) in enumerate(zip(vals,t["tests"][1],strict=True))
              if as_json(alt)!=as_json(base)]
        assert diff and mod.NOTES[tid].strip(),(tid,"missing discriminator")
        out[tid]=dict(convention=mod.NOTES[tid],expected=vals,differing=diff)
    assert len(out)==48
    for name,mod in sources.items():
        assert {t["id"] for t in tasks if t["domain"]==name and t["family"]!="mapping"}==set(mod.NOTES)
    return out


def seed_comparison(tasks,alt):
    # Descriptive control only. Some new inputs were outside the original domain.
    # Avoid crediting an unchanged tie convention to an editing response.
    out=[]
    for task in tasks:
        tid=task["id"]
        checks=tests_at(task,1)
        new=[x for x in checks if x["birth"]==1]
        def test():
            result=execute(task["seed"],checks)
            assert all(result["cases"][c["label"]]["ok"] for c in checks if not c["birth"])
            return sum(result["cases"][c["label"]]["ok"] for c in new)
        intended=test()
        other=None
        if tid in alt:
            for c,y in zip(new,alt[tid]["expected"],strict=True):
                c["expected"]=y
            other=test()
        assert not (intended==other==len(new))
        out.append(dict(task=tid,family=task["family"],new=len(new),
                        intended_passed=intended,alternative_passed=other,
                        intended_clean=intended==len(new),
                        alternative_clean=None if other is None else other==len(new)))
    return out


def freeze(tasks):
    data=build(tasks)
    f.freeze(PATH,data)
    f.freeze(BASELINE,seed_comparison(tasks,data))
    f.freeze(f.ROOT/"alternatives-freeze.json",dict(plan=digest(PLAN),outcomes=digest(PATH),baseline=digest(BASELINE),
             suite=digest(design.SUITE),sources={key:digest(Path("p2_"+key+".py"))
                for key in ["alt_text","alt_numbers","alt_events","alternative"]}))
    print("Alternative conventions frozen",len(data),"tasks,",
          sum(len(r["differing"]) for r in data.values()),"differing inputs",flush=True)


def consistency(item):
    task,alt,summary,folder=item
    checks=tests_at(task,1)
    changed=[x for x in checks if x["birth"]==1]
    for check,new in zip(changed,alt["expected"],strict=True):
        check["expected"]=new
    arms={}
    for label in ("original","clarified"):
        m=summary["model"]
        row=summary["arms"][label]
        source=task
        if label=="clarified":
            source=dict(task,id=task["id"]+"-clarified",steps=[task["steps"][0]+"\n"+task["clarification"]])
        code,meta=score.record(folder,m,source,1,task["seed"])
        verdict=execute(code,checks)
        cases=verdict["cases"]
        lost=[c["label"] for c in checks if c["birth"]==0 and not cases[c["label"]]["ok"]]
        assert lost==row["lost"] and row["stop"]==meta["stop"]
        intended=row["clean"]
        alt_ok=all(c["ok"] for c in cases.values())
        assert not (intended and alt_ok)
        category=("prior_loss" if lost else "intended" if intended else
                  "alternative" if alt_ok else "neither")
        arms[label]=dict(category=category,intended=intended,alternative=alt_ok,either=intended or alt_ok,
                         alternative_passed=sorted(k for k,c in cases.items() if c["ok"]))
    return dict(task=task["id"],family=task["family"],model=summary["model"],arms=arms)


def report(rows):
    def subset(rr):
        out=dict(n=len(rr),tasks=len({r["task"] for r in rr}),counts={})
        for arm in ("original","clarified"):
            counts=Counter(r["arms"][arm]["category"] for r in rr)
            out["counts"][arm]={k:counts[k] for k in ("prior_loss","intended","alternative","neither")}
            out["counts"][arm]["either"]=counts["intended"]+counts["alternative"]
        out["paired"]={k:stats.paired(rr,"clarified","original",k) for k in ("intended","either")}
        out["transitions"]={k:dict(sorted(Counter(r["arms"]["clarified"]["category"] for r in rr
                                        if r["arms"]["original"]["category"]==k).items()))
                            for k in ("prior_loss","intended","alternative","neither")}
        return out
    return dict(all=subset(rows),by_family={k:subset([r for r in rows if r["family"]==k])
                                           for k in design.FAMILIES if k!="mapping"})


def publish(tasks,first,folder,pool,dest):
    alt=read(PATH)
    assert build(tasks)==alt
    assert read(BASELINE)==seed_comparison(tasks,alt)
    idx={t["id"]:t for t in tasks}
    jobs=[(idx[r["task"]],alt[r["task"]],r,folder) for r in first if r["task"] in alt]
    rows=list(pool.map(consistency,jobs,chunksize=3))
    assert len(rows)==288
    summary=report(rows)
    dest.mkdir(exist_ok=True,parents=True)
    write_json(dest/"cases.json",rows)
    write_json(dest/"summary.json",summary)
    print("Alternative consistency",summary["all"]["counts"],flush=True)


if __name__=="__main__":
    freeze(read(design.SUITE))
