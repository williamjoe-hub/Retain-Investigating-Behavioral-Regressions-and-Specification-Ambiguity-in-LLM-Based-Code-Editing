"""Package private first answers for public offline replay. No third-party prompts."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import tempfile
import zipfile
from generate import MODELS, digest
from expand import REGISTRY

SUITE=Path("data/tasks.json")
ARCHIVE=Path("data/first-answers.zip")
DEST=Path("results/main")

def load(p):
    return json.loads(p.read_bytes())

def check_paths(value):
    # Inspect JSON strings, never numeric timing fields or random identifiers.
    if isinstance(value,dict):
        for key,item in value.items():
            check_paths(key)
            check_paths(item)
    elif isinstance(value,list):
        for item in value:
            check_paths(item)
    elif isinstance(value,str):
        s=value.replace("\\","/").lower()
        if "mathdb" in s or re.search(r"[a-z]:/|/(?:users|home)/",s):
            raise RuntimeError("Check for private paths")

def expected_files(tasks,keys=MODELS):
    for key in keys:
        for name in ("config.json","complete.json","smoke.json"):
            yield f"{key}/{name}"
        for t in (tasks[key] if isinstance(tasks,dict) else tasks):
            for j in range(1,len(t["steps"])+1):
                yield f"{key}/{t['id']}/{j}.json"

def pack(folder,suite=SUITE,archive=ARCHIVE,keys=MODELS):
    tasks=load(suite) if isinstance(suite,Path) else suite
    entries=[]
    for name in sorted(expected_files(tasks,keys)):
        path=folder/name
        obj=load(path)
        model=name.split("/")[0]
        filename,sha=REGISTRY[model]
        if "response" in obj:
            resp=obj["response"]
            assert resp["model"].replace("\\","/").split("/")[-1]==filename
            resp["model"]=filename
        elif name.endswith("config.json"):
            assert obj["model_sha256"]==sha
            if isinstance(suite,Path):
                assert obj["tasks_sha256"]==digest(suite)
            obj["args"][1]=filename
        obj["original_file_sha256"]=digest(path)
        data=json.dumps(obj,ensure_ascii=False,indent=1).encode("utf-8")
        check_paths(obj)
        entries.append((name,data))
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for name,data in entries:
            z.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)
    print(archive,digest(archive))

def rerun(out):
    from replay import collect
    from analysis import publish,write_json
    from build_cases import build
    if build()!=SUITE.read_bytes():
        raise RuntimeError("Suite drift")
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(ARCHIVE) as z:
        root=Path(tmp)
        if set(z.namelist())!=set(expected_files(load(SUITE))):
            raise RuntimeError("Unexpected answer archive")
        for name in expected_files(load(SUITE)):
            dest=root/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(z.read(name))
        replay=collect(SUITE,root)
    if out:
        out.mkdir(exist_ok=True,parents=True)
        write_json(out/"replay.json",replay)
        publish(load(SUITE),replay,out)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            publish(load(SUITE),replay,Path(tmp))
            for name in ("transitions.json","summary.json","edits.csv"):
                if digest(Path(tmp)/name)!=digest(DEST/name):
                    raise RuntimeError("Replay mismatch in "+name)
            print("Reproduced the published transitions, summary and edits byte for byte.")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--pack",type=Path)
    group.add_argument("--replay-to",type=Path)
    args=parser.parse_args()
    if args.pack:
        pack(args.pack)
    else:
        rerun(args.replay_to)
