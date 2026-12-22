"""Secondary diagnostics only. Use exported verdicts, never select an answer or change a label."""
import argparse
import json
from pathlib import Path
from p2_stats import paired


def read(path):
    return json.loads(Path(path).read_bytes())


def cases(block):
    return read("results/phase2/"+block+"/cases.json")


def contrast(label, rows, left="concrete", right="input_expected", field="restored"):
    if not rows:
        return dict(label=label, n=0)
    record=paired(rows,left,right,field)
    for name in (left,right):
        record[name]=sum(x["arms"][name][field] for x in rows)
    return dict(label=label,**record)


def original():
    rows=cases("feedback")
    drop={r["task"] for r in rows if r["failure_group"]=="attribute"}
    print("Attribute error tasks in A", sorted(drop))
    assert len(rows)==126 and len(drop)==4
    rest=[r for r in rows if r["task"] not in drop]
    return [
        contrast("A excluding only the attribute failures",[r for r in rows if r["failure_group"]!="attribute"]),
        contrast("A excluding every edit from those tasks",rest),
        contrast("A entire active suite",rows,field="clean"),
        contrast("A entire active suite excluding those tasks",rest,field="clean"),
    ]


def fresh():
    seed=read("data/phase2/seed-first.json")
    inert={s["task"] for s in seed if s["intended_clean"] or s["alternative_clean"]}
    assert len(seed)==60 and len(inert)==9
    alt=cases("alternatives")
    clean=[r for r in alt if r["task"] not in inert]
    assert len(alt)==288 and len(clean)==234
    t=cases("transfer")
    no_map=[r for r in t if r["family"]!="mapping"]
    return [
        contrast("B no mapping",[r for r in cases("conventions") if r["family"]!="mapping"],
                 "clarified","original","clean"),
        contrast("B seed matches neither, intended",clean,"clarified","original","intended"),
        contrast("B seed matches neither, either",clean,"clarified","original","either"),
        contrast("C no mapping",no_map),
        contrast("C entire active suite",t,field="clean"),
        contrast("C entire active suite no mapping",no_map,field="clean"),
    ]


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--only-a",action="store_true")
    args=cli.parse_args()
    for result in original()+([] if args.only_a else fresh()):
        print(json.dumps(result))
