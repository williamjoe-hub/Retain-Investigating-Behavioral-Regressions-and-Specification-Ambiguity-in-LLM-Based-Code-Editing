"""Data-dependent wording diagnostic on the repair inputs. See DIAGNOSIS.md."""
import argparse
from pathlib import Path
import subprocess
import sys
from analysis import write_json
from clarify import PATTERN
from evidence import pack
from expand import REGISTRY
from generate import digest, extract, prompt, PARAMS, save
from repair import eligible, endpoints, differences, ARMS
from replay import execute, read

BASE = Path("runs/diagnosis")
ARCH = Path("data/diagnosis.zip")
DEST = Path("results/diagnosis")


def cases(tasks, replay):
    for row, key, arms, current, tests in eligible(tasks, replay):
        names = {a for a, _ in PATTERN.findall(arms["generic"]["base"])}
        tagged = {}
        if names:
            assert len(names) == 1
            name = next(iter(names))
            note = (f"\n{name} is a Python dictionary that can be empty. "
                    f"Notation such as {name}.key refers to an optional dictionary key, not an object attribute.")
            for arm, item in arms.items():
                tagged[arm] = dict(item, id=item["id"]+"-dict", steps=[item["steps"][0]+note])
        yield row, key, tagged, current, tests


def grouped(tasks, replay):
    groups = {m: [] for m in sorted(REGISTRY)}
    for row, _, arms, _, _ in cases(tasks,replay):
        groups[row["model"]].extend(arms.values())
    assert sum(map(len,groups.values())) == 54
    return {k:v for k,v in groups.items() if v}


def generate(groups):
    BASE.mkdir(parents=True, exist_ok=True)
    for m, items in groups.items():
        path=BASE/(m+".json")
        if not path.exists():
            save(path, items)
        assert read(path)==items
        if not (BASE/m/"complete.json").exists():
            subprocess.run([sys.executable,"-B","-u","expand.py",str(path),str(BASE),m],check=True)
        assert read(BASE/m/"config.json")["tasks_sha256"]==digest(path)
    if not ARCH.exists():
        pack(BASE, groups, ARCH, groups)


def score(tasks,replay,triples,folder):
    index={(r["model"],r["task"],r["turn"]):r for r in triples}
    assert len(index)==len(triples)
    for m,items in grouped(tasks,replay).items():
        cfg=read(folder/m/"config.json")
        assert cfg["model_sha256"]==REGISTRY[m][1] and cfg["params"]==PARAMS
        assert cfg["task_ids"]==[x["id"] for x in items]
        assert read(folder/m/"complete.json")["answers"]==len(items)
    rows=[]
    for row,key,arms,current,tests in cases(tasks,replay):
        m,tid,j=row["model"],row["task"],row["turn"]
        base=index.pop((m,tid,j))
        assert key==base["target_id"] and row["lost"]==base["lost"]
        failure=current["cases"][key].get("error","wrong result").split(":")[0]
        r=dict(model=m,task=tid,turn=j,target_id=key,exposed=bool(arms),failure=failure)
        for arm in (*ARMS,"input_only"):
            r[arm]=base[arm]["restored"]
        for arm,item in arms.items():
            rec=read(folder/m/item["id"]/"1.json")
            expected=dict(messages=[dict(role="user",content=prompt(item,1,item["seed"]))],**PARAMS)
            assert rec["request"]==expected
            choice=rec["response"]["choices"][0]
            result=execute(extract(choice["message"]["content"] or ""),tests)
            measurement=endpoints(current,row["lost"],key,result)
            r[arm+"_dict"]=measurement["restored"]
            r[arm+"_detail"]=dict(measurement,stop=choice["finish_reason"],
                capped=sum(v.get("error","").startswith("LineBudgetExceeded:") for v in result["cases"].values()))
        rows.append(r)
    assert not index
    return rows


def contrast(rows,high,low):
    mapped=[dict(task=r["task"],generic={"restored":r[low]},concrete={"restored":r[high]}) for r in rows]
    d=differences(mapped,"restored")
    return dict(delta_pp=d["delta_pp"],ci95_pp=d["ci95_pp"],wins=d["concrete_only"],
                losses=d["generic_only"],ties=d["ties"])


def summarize(rows):
    out={}
    for label,rr in [
        ("exposed",[r for r in rows if r["exposed"]]),
        ("unexposed",[r for r in rows if not r["exposed"]]),
        ("attribute_error",[r for r in rows if r["failure"]=="AttributeError"]),
        ("other_failure",[r for r in rows if r["failure"]!="AttributeError"])]:
        arms=["generic","input_only","concrete"]
        comparisons=[("concrete","generic")]
        if label=="exposed":
            arms+=["generic_dict","concrete_dict"]
            comparisons.extend([("generic_dict","generic"),("concrete_dict","concrete"),
                                ("concrete_dict","generic_dict")])
        out[label]=dict(n=len(rr),tasks=len({r["task"] for r in rr}),
                        counts={k:sum(r[k] for r in rr) for k in arms},
                        differences={a+"_minus_"+b:contrast(rr,a,b) for a,b in comparisons})
    return out


def publish(tasks,replay,triples,folder,dest):
    rows=score(tasks,replay,triples,folder)
    dest.mkdir(parents=True,exist_ok=True)
    write_json(dest/"cases.json",rows)
    report=summarize(rows)
    write_json(dest/"summary.json",report)
    print("Wording checks",report["exposed"])


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--generate",action="store_true")
    opts=parser.parse_args()
    tasks=read(Path("runs/all-tasks.json"))
    replay=read(Path("runs/all.json"))
    assert digest(Path("runs/all-tasks.json"))==replay["tasks_sha256"]
    if opts.generate:
        generate(grouped(tasks,replay))
    publish(tasks,replay,read(Path("results/feedback/triples.json")),BASE,DEST)
