"""Paired by version, resampled by task. Never treat repeated models as separate tasks."""
from collections import Counter, defaultdict
from random import Random
from statistics import median
from p2_design import ARMS,FAMILIES

REPS=10_000
SEED=2027
# Bits 1, 2 and 4 indicate the input, expected value and observed behavior.
CUBE=("generic","input_only","expected","input_expected",
      "observed","input_observed","observed_expected","concrete")


def interval(rows,deltas,reps=REPS):
    if not rows:
        return None
    blocks=defaultdict(list)
    for row,d in zip(rows,deltas,strict=True):
        blocks[row["task"]].append(d)
    groups=[(sum(blocks[k]),len(blocks[k])) for k in sorted(blocks)]
    out=dict(n=len(rows),tasks=len(groups),delta_pp=round(100*sum(deltas)/len(rows),3),ci95_pp=None)
    if len(groups)>1:
        rng=Random(SEED)
        draws=[]
        for _ in range(reps):
            a=b=0
            for _ in groups:
                val,count=rng.choice(groups)
                a+=val
                b+=count
            draws.append(100*a/b)
        draws.sort()
        out["ci95_pp"]=[round(draws[int((reps-1)*q)],3) for q in (.025,.975)]
    return out


def paired(rows,high,low,field):
    if not rows:
        return None
    ds=[int(r["arms"][high][field])-int(r["arms"][low][field]) for r in rows]
    return dict(**interval(rows,ds),higher=ds.count(1),lower=ds.count(-1),ties=ds.count(0),
                left=high,right=low,field=field)


def factorial(rows):
    out={}
    for bit,name in ((1,"input"),(2,"expected"),(4,"observed")):
        diffs=[]
        for r in rows:
            rr=r["arms"]
            vals=[int(rr[k]["restored"]) for k in CUBE]
            diffs.append(sum(vals[j+bit]-vals[j] for j in range(8) if (j&bit)==0)/4)
        out[name]=interval(rows,diffs)
    return out


def arm_metrics(rows,k):
    x=[r["arms"][k] for r in rows]
    fields=("restored","target","clean","collateral","partial","runnable","truncated")
    return dict(n=len(x), **{field:sum(r[field] for r in x) for field in fields},
                dropped_checks=sum(len(r["dropped"]) for r in x),
                recovered_checks=sum(len(r["recovered"]) for r in x),
                capped_checks=sum(r["capped"] for r in x),
                prompt_tokens=sum(r["prompt_tokens"] for r in x),
                median_prompt_tokens=median(r["prompt_tokens"] for r in x) if x else None,
                completion_tokens=sum(r["tokens"] for r in x))


def repair_summary(rows,fresh):
    arms=ARMS+(("clarification",) if fresh else ())
    comparisons=[("concrete","input_expected"),("concrete","input_observed"),
                 ("observed","kind"),("observed","types"),("concrete","neutral"),
                 ("concrete","generic"),("neutral","generic"),("observed","generic")]
    if fresh:
        comparisons+=[("clarification","generic"),("concrete","clarification")]
    def subset(rr,detail=False):
        body=dict(n=len(rr),tasks=len({r["task"] for r in rr}),
                  restored={k:sum(r["arms"][k]["restored"] for r in rr) for k in arms})
        if detail and rr:
            body["full_minus_IE"]=paired(rr,"concrete","input_expected","restored")
            body["full_minus_generic"]=paired(rr,"concrete","generic","restored")
        return body
    result=dict(n=len(rows),tasks=len({r["task"] for r in rows}),conditions=len(arms),
                primary="concrete_minus_input_expected",arm={k:arm_metrics(rows,k) for k in arms},
                paired={left+"_minus_"+right:paired(rows,left,right,"restored")
                        for left,right in comparisons},factorial=factorial(rows),
                error_count=dict(sorted(Counter(r["failure"] for r in rows).items())),
                by_failure={label:subset([r for r in rows if r["failure_group"]==label],True)
                            for label in ("attribute","other_exception","wrong_return")},
                by_model={m:subset([r for r in rows if r["model"]==m]) for m in sorted({r["model"] for r in rows})})
    if fresh:
        result["by_family"]={k:subset([r for r in rows if r["family"]==k]) for k in FAMILIES}
    return result


def clarification_summary(rows):
    def subset(rr,full=True):
        fields=("clean","new_ok","regressed","silent")
        counts={}
        for k in ("original","clarified"):
            values=[r["arms"][k] for r in rr]
            counts[k]=dict(**{f:sum(v[f] for v in values) for f in fields},
                prior_lost=sum(len(v["lost"]) for v in values),
                new_pass=sum(v["new_pass"] for v in values),
                invalid=sum(not v["runnable"] for v in values),
                truncated=sum(v["stop"]=="length" for v in values),
                capped_checks=sum(v["capped"] for v in values))
        return dict(n=len(rr),tasks=len({r["task"] for r in rr}),
                    original=counts["original"],clarified=counts["clarified"],
                    added_checks=sum(r["new"] for r in rr),
                    paired={f:paired(rr,"clarified","original",f) for f in (fields if full else ("clean",))})
    return dict(primary="clean",all=subset(rows),by_family={
        k:subset([r for r in rows if r["family"]==k]) for k in FAMILIES},
        by_domain={k:subset([r for r in rows if r["domain"]==k],False)
                   for k in sorted({r["domain"] for r in rows})},
        by_model={k:subset([r for r in rows if r["model"]==k],False)
                  for k in sorted({r["model"] for r in rows})})
