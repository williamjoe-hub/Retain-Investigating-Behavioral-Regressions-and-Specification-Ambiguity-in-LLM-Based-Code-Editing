"""Build an allow-listed research archive, then verify it outside the working tree."""
import argparse
import hashlib
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from evidence import check_paths
from setup_wasi import verified_module

OUTPUT=Path("dist/retain-replay.zip")
SCRIPTS="""analysis audit audit_repairs build_cases build_holdout bundle cases_a cases_b cases_c
cases_d cases_e cases_f clarify diagnosis evidence expand generate guest input_only probes
probes_basic probes_dev probes_grid queue_holdout repair replay review sandbox setup_wasi
sr_cases study summaries test_analysis test_clarify test_followups test_repair test_sandbox test_bundle"""
DOCS=""".gitattributes .gitignore requirements.txt README.md PROTOCOL.md EXPANSION.md REPAIR.md
SANDBOX.md data-policy.md PROBES.md INPUT_ONLY.md DIAGNOSIS.md research/sr/README.md
research/review/README.md research/experiments/EXP-001-retain/report.md
research/experiments/EXP-001-retain/log_row.md"""
DATA="""tasks.json holdout.json probes.json first-answers.zip extension.zip holdout.zip
repairs.zip input-only.zip clarified.zip diagnosis.zip"""
OUTPUTS={
    **{s:"edits.csv summary.json transitions.json" for s in ("main","development","holdout","all")},
    "repair":"pairs.json summary.json","feedback":"triples.json summary.json",
    "diagnosis":"cases.json summary.json","probes":"edits.json repairs.json summary.json",
    "initial":"fuel-only.json","sr":"summary.json","":"sensitivity.json clarified.json"
}


def paths():
    files=[Path(s+".py") for s in SCRIPTS.split()]
    files+=[Path(s) for s in DOCS.split()]
    files+=[Path("data",s) for s in DATA.split()]
    files+=[Path("results",d,n) for d,names in OUTPUTS.items() for n in names.split()]
    assert len(files)==len(set(files))
    return sorted(files,key=Path.as_posix)


def fingerprint(data):
    return hashlib.sha256(data).hexdigest()


def bundle():
    sources={}
    for path in paths():
        if path.is_symlink() or not path.resolve().is_relative_to(Path.cwd().resolve()):
            raise ValueError(f"Unexpected path {path}")
        if path.suffix==".zip":
            with ZipFile(path) as z:
                if len(set(z.namelist()))!=len(z.namelist()):
                    raise ValueError("Duplicate records")
                for f in z.namelist():
                    check_paths(json.loads(z.read(f)))
        elif path.suffix==".json":
            contents=json.loads(path.read_bytes())
            if path==Path("data/tasks.json"):
                # The synthetic breadcrumbs oracle maps tilde to /home. Allow
                # exactly the three inspected answers on their original inputs.
                fixed={"../~/r":"/home/r","a/~/~/b":"/home/b","/a/~/./x":"/home/x"}
                for task in contents:
                    if task["id"]=="breadcrumbs":
                        for group in task["tests"]:
                            for case in group:
                                if case[0][0] in fixed and fixed[case[0][0]]==case[1]:
                                    case[1]="synthetic-home"
            check_paths(contents)
        sources[path.as_posix()]=path.read_bytes()
    checks={k:fingerprint(v) for k,v in sources.items()}
    sources["SHA256.json"]=(json.dumps(checks,indent=2,sort_keys=True)+"\n").encode()
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(OUTPUT,"w") as out:
        for name,data in sources.items():
            out.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED)
    digest=fingerprint(OUTPUT.read_bytes())
    OUTPUT.with_suffix(".sha256").write_text(digest+"  "+OUTPUT.name+"\n",encoding="ascii",newline="\n")
    print(len(checks),"files plus manifest",OUTPUT,digest,flush=True)


def integrity(folder):
    expected={p.as_posix() for p in paths()}
    hashes=json.loads((folder/"SHA256.json").read_bytes())
    if set(hashes)!=expected:
        raise ValueError("Unexpected manifest entries")
    for name,sha in hashes.items():
        if fingerprint((folder/name).read_bytes())!=sha:
            raise ValueError(f"Digest mismatch: {name}")
    print(len(expected),"manifest digests agree",flush=True)


def check(jobs):
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        with ZipFile(OUTPUT) as z:
            names=[p.as_posix() for p in paths()]+["SHA256.json"]
            if sorted(names)!=sorted(z.namelist()):
                raise ValueError("Unexpected files in reproduction archive")
            for name in names:
                dest=folder/name
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(z.read(name))
        integrity(folder)
        (folder/".runtime").mkdir()
        (folder/".runtime/python.wasm").write_bytes(verified_module())
        for args in [["-m","unittest","discover","-q"],["review.py","--create"],
                     ["study.py","verify","--jobs",str(jobs)]]:
            subprocess.run([sys.executable,"-B","-u",*args],cwd=folder,check=True)
        integrity(folder)
        print("Clean archive verification passed.",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--check",action="store_true",help="Run a full replay after packaging")
    p.add_argument("--manifest",action="store_true",help="Verify an unpacked archive in place")
    p.add_argument("--jobs",type=int,default=4)
    args=p.parse_args()
    if not __debug__:
        raise RuntimeError("Do not use -O")
    if args.manifest:
        integrity(Path.cwd())
    else:
        bundle()
        if args.check:
            check(args.jobs)
