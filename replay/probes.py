"""Additional initial-domain checks. No probe influences prompts or selection."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse
import json
import random
from zipfile import ZipFile
from analysis import write_json
from generate import extract
from input_only import ARMS
from replay import read, execute, tests_at
from sandbox import run

SIZE = 48
DATA = Path("data/probes.json")
REFERENCE = """
import json
src,inputs = json.loads(payload)
out = []
for args in inputs:
    ns = {}
    exec(src,ns)
    out.append(ns['solve'](*args))
print(json.dumps(out, allow_nan=False))
"""


def canonical(args):
    return json.dumps(args, sort_keys=True, allow_nan=False)


def arguments(task, sampler):
    tid = task["id"]
    rng = random.Random("retain-2027-base-" + tid)
    seen = {canonical(c["args"]) for j in range(len(task["steps"])+1) for c in tests_at(task,j)}
    result = []
    for _ in range(10000):
        args = sampler(tid, rng)
        assert isinstance(args, list) and args == json.loads(canonical(args))
        frozen = canonical(args)
        if frozen not in seen:
            result.append(json.loads(frozen))
            seen.add(frozen)
            if len(result) == SIZE:
                return result
    raise RuntimeError(f"Only {len(result)} additional input lists for {tid}")


def build(tasks):
    import probes_dev
    import probes_basic
    import probes_grid
    groups = {}
    for i,t in enumerate(tasks):
        mod = probes_dev if i < 16 else probes_basic if i < 32 else probes_grid
        args = arguments(t, mod.sample)
        payload = json.dumps([t["seed"], args])
        expected = json.loads(run("payload="+repr(payload)+"\n"+REFERENCE))
        checks = [dict(label=f"p{j:02}", args=x, expected=y)
                  for j,(x,y) in enumerate(zip(args, expected, strict=True), 1)]
        seed = execute(t["seed"], checks)
        if not all(x["ok"] for x in seed["cases"].values()):
            raise ValueError("Invalid seed checks for " + t["id"])
        groups[t["id"]] = checks
    assert len(groups) == 40
    return groups


def score(item):
    key, src, checks = item
    result = execute(src, checks)
    failed = {k: {a: v[a] for a in ("got", "error") if a in v}
              for k,v in result["cases"].items() if not v["ok"]}
    return key, dict(failed=sorted(failed), error=result["error"],
                     first=next(iter(failed.values()), None),
                     capped=sum(v.get("error","").startswith("LineBudgetExceeded:") for v in failed.values()))


def jobs(replay, triples, groups):
    for chain in replay["chains"]:
        m,tid = chain["model"],chain["task"]
        for j,v in enumerate(chain["versions"][1:],1):
            yield (m, tid, j, "edit"), v["code"], groups[tid]
    with ZipFile("data/repairs.zip") as paired, ZipFile("data/input-only.zip") as extra:
        for r in triples:
            m,tid,j = r["model"],r["task"],r["turn"]
            for arm in ARMS:
                suffix = "input" if arm == "input_only" else arm
                z = extra if arm == "input_only" else paired
                rec = json.loads(z.read(f"{m}/{tid}-v{j}-{suffix}/1.json"))
                answer = rec["response"]["choices"][0]["message"]["content"] or ""
                yield (m, tid, j, arm), extract(answer), groups[tid]


def edits(rows, verdicts):
    result = []
    for row in rows:
        m,tid,j = row["model"],row["task"],row["turn"]
        prior = verdicts[m,tid,j-1,"edit"] if j > 1 else dict(failed=[], capped=0)
        current = verdicts[m,tid,j,"edit"]
        lost = sorted(set(current["failed"]) - set(prior["failed"]))
        result.append(dict(model=m, task=tid, turn=j, eligible=SIZE-len(prior["failed"]),
                           lost=lost, regressed=bool(lost), cap_pair=bool(prior["capped"] or current["capped"]),
                           original_clean=row["clean"], original_new_ok=row["new_ok"],
                           original_regressed=row["regressed"], **current))
    return result


def fixes(triples, verdicts):
    results = []
    for r in triples:
        m,t,j = r["model"],r["task"],r["turn"]
        before = set(verdicts[m,t,j-1,"edit"]["failed"]) if j > 1 else set()
        current = set(verdicts[m,t,j,"edit"]["failed"])
        out = dict(model=m, task=t, turn=j, common_failures=sorted(before & current))
        for arm in ARMS:
            outcome = verdicts[m,t,j,arm]
            missing = set(outcome["failed"]) - (before & current)
            retained = r[arm]["restored"] and not missing
            out[arm] = dict(strict_original=r[arm]["restored"],strict_augmented=retained,
                            missing=sorted(missing), **outcome)
        results.append(out)
    return results


def stats(items, repairs):
    def counts(rows):
        return dict(edits=len(rows), eligible=sum(r["eligible"] > 0 for r in rows),
                    prior=sum(r["eligible"] for r in rows), lost=sum(len(r["lost"]) for r in rows),
                    regressed=sum(r["regressed"] for r in rows),
                    affected_tasks=len({r["task"] for r in rows if r["regressed"]}),
                    any_probe_failure=sum(bool(r["failed"]) for r in rows),
                    capped=sum(r["capped"] for r in rows), invalid=sum(r["error"] is not None for r in rows))
    summary = dict(per_task=SIZE, tasks=len({r["task"] for r in items}), all=counts(items),
                   clean=counts([r for r in items if r["original_clean"]]),
                   previously_undetected=counts([r for r in items if not r["original_regressed"]]),
                   new_green=counts([r for r in items if r["original_new_ok"]]),
                   new_green_undetected=counts([r for r in items if r["original_new_ok"] and not r["original_regressed"]]),
                   repairs=len(repairs))
    for arm in ARMS:
        rr=[r[arm] for r in repairs]
        summary[arm]=dict(strict_original=sum(r["strict_original"] for r in rr),
                          strict_augmented=sum(r["strict_augmented"] for r in rr),
                          capped=sum(r["capped"] for r in rr), invalid=sum(r["error"] is not None for r in rr))
    return summary


def publish(tasks,replay,rows,triples,dest,pool,create=False):
    groups = build(tasks)
    if create and not DATA.exists():
        write_json(DATA,groups)
    if groups != read(DATA):
        raise ValueError("Additional checks changed")
    print("Seed probes verified:", len(groups)*SIZE, flush=True)
    verdicts = dict(pool.map(score,jobs(replay,triples,groups),chunksize=6))
    assert len(verdicts) == len(rows) + len(triples)*len(ARMS)
    items, repairs = edits(rows,verdicts), fixes(triples,verdicts)
    total = stats(items,repairs)
    dest.mkdir(exist_ok=True,parents=True)
    write_json(dest/"edits.json",items)
    write_json(dest/"repairs.json",repairs)
    write_json(dest/"summary.json",total)
    print(total)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs",type=int,default=4)
    parser.add_argument("--create",action="store_true")
    args=parser.parse_args()
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        publish(read(Path("runs/all-tasks.json")), read(Path("runs/all.json")),
                read(Path("results/all/transitions.json")), read(Path("results/feedback/triples.json")),
                Path("results/probes"),pool,args.create)
