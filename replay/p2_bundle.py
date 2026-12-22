"""Create and verify the cumulative Retain 2 reproduction archive (no local logs or human data)."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from tempfile import TemporaryDirectory
import argparse
import subprocess
import json
import sys

import bundle
from evidence import check_paths
from setup_wasi import verified_module

BASE=Path("dist/retain-replay.zip")
OUT=Path("dist/retain-phase2-replay.zip")
EXTRA_FILES="""p2_text.py p2_numbers.py p2_events.py p2_alt_text.py p2_alt_numbers.py
p2_alt_events.py p2_alternative.py p2_feedback.py p2_design.py p2_score.py p2_stats.py
p2_run.py p2_bundle.py p2_audit.py p2_sensitivity.py test_p2.py test_p2_suite.py PHASE2.md
research/proposals/PROP-002-retain.md research/proposals/PROP-002-retain-addendum.md
research/proposals/PROP-002-conventions.md
research/experiments/EXP-002-retain/report.md
research/experiments/EXP-002-retain/log_row.md"""
DATA="A.zip AX.zip B.zip C.zip tasks.json alternatives.json seed-first.json freezes.json transfer-correction.json"
OUTPUT="ledger.json edits/summary.json edits/transitions.json edits/edits.csv"


def files():
    return sorted([*EXTRA_FILES.split(), *("data/phase2/"+name for name in DATA.split()),
                   *("results/phase2/"+name for name in OUTPUT.split()),
                   *("results/phase2/"+key+"/"+name+".json"
                     for key in ("feedback","transfer","conventions","alternatives")
                     for name in ("cases","summary"))])


def originals():
    names={p.as_posix() for p in bundle.paths()}
    if BASE.is_file():
        assert bundle.fingerprint(BASE.read_bytes())==BASE.with_suffix(".sha256").read_text().split()[0]
        with ZipFile(BASE) as previous:
            hashes=json.loads(previous.read("SHA256.json"))
            assert set(hashes)==names
            for name,checksum in hashes.items():
                if bundle.fingerprint(Path(name).read_bytes())!=checksum:
                    raise ValueError("Phase 1 file changed "+name)
    return names


def verify_correction(folder):
    # Reinstate the initially observed labels to check that the whole pre-fix file
    # can be reconstructed without changing any endpoint, prompt or other case.
    directory=folder/"results/phase2/transfer"
    proof=json.loads((folder/"data/phase2/transfer-correction.json").read_bytes())
    data=(directory/"cases.json").read_bytes()
    assert proof["seed"]==2027 and bundle.fingerprint(data)==proof["seeded_sha256"]
    assert bundle.fingerprint((directory/"summary.json").read_bytes())==proof["original_summary_sha256"]
    rows=json.loads(data)
    assert len(proof["changed"])==3
    for item in proof["changed"]:
        row,=[r for r in rows if all(r[k]==item[k] for k in ("task","model","turn"))]
        arm=row["arms"][item["arm"]]
        assert arm["passed"]!=item["originally_passed"]
        arm["passed"]=item["originally_passed"]
    original=(json.dumps(rows,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
    assert bundle.fingerprint(original)==proof["original_sha256"]


def manifest(folder):
    wanted={p.as_posix() for p in bundle.paths()}|set(files())
    hashes=json.loads((folder/"SHA256.json").read_bytes())
    if set(hashes)!=wanted:
        raise ValueError("Unexpected contents")
    for name,sha in hashes.items():
        if bundle.fingerprint((folder/name).read_bytes())!=sha:
            raise ValueError("Digest mismatch "+name)
    verify_correction(folder)
    print("Validated",len(hashes),"archive digests and the transfer correction.",flush=True)


def build():
    if not BASE.exists():
        # A clean unpacked copy contains the original assets as manifest entries.
        manifest(Path("."))
    else:
        # Bundle only pre-collection fingerprints and case identifiers from the log directory.
        records={label:json.loads(Path("runs/phase2",label+"-freeze.json").read_bytes())
                 for label in ("A","AX","B","alternatives","C")}
        frozen=Path("data/phase2/freezes.json")
        if not frozen.exists():
            with frozen.open("x",encoding="utf-8",newline="\n") as fp:
                fp.write(json.dumps(records,ensure_ascii=False,indent=2)+"\n")
        assert json.loads(frozen.read_bytes())==records
    entries=sorted(originals()|set(files()))
    assert len(entries)==len(bundle.paths())+len(files())
    hashes={}
    for name in entries:
        path=Path(name)
        if not path.resolve().is_relative_to(Path.cwd().resolve()) or path.is_symlink():
            raise ValueError("Unexpected path "+name)
        if name in files() and name.endswith(".zip"):
            with ZipFile(path) as z:
                assert len(set(z.namelist()))==len(z.namelist())
                for f in z.namelist():
                    check_paths(json.loads(z.read(f)))
        elif name in files() and name.endswith(".json"):
            check_paths(json.loads(path.read_bytes()))
        hashes[name]=bundle.fingerprint(path.read_bytes())
    OUT.parent.mkdir(exist_ok=True)
    with ZipFile(OUT,"w") as z:
        for name in entries:
            data=Path(name).read_bytes()
            assert hashes[name]==bundle.fingerprint(data)
            z.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo("SHA256.json"),(json.dumps(hashes,indent=2)+"\n").encode(),compress_type=ZIP_DEFLATED)
    sha=bundle.fingerprint(OUT.read_bytes())
    OUT.with_suffix(".sha256").write_text(sha+"  "+OUT.name+"\n",encoding="ascii",newline="\n")
    print(OUT,sha,len(entries),"files plus manifest",flush=True)


def check(jobs):
    assert bundle.fingerprint(OUT.read_bytes())==OUT.with_suffix(".sha256").read_text().split()[0]
    with TemporaryDirectory() as td:
        folder=Path(td)
        with ZipFile(OUT) as z:
            names=sorted(originals()|set(files())|{"SHA256.json"})
            assert sorted(z.namelist())==names
            for name in names:
                dest=folder/name
                dest.parent.mkdir(exist_ok=True,parents=True)
                dest.write_bytes(z.read(name))
        manifest(folder)
        (folder/".runtime").mkdir()
        (folder/".runtime/python.wasm").write_bytes(verified_module())
        for args in (["-m","unittest","discover","-q"],["p2_audit.py"],["p2_sensitivity.py"],
                     ["p2_run.py","verify","--jobs",str(jobs)]):
            subprocess.run([sys.executable,"-B","-u",*args],cwd=folder,check=True)
        manifest(folder)
        print("Clean phase 2 verification passed.",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--manifest",action="store_true")
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--jobs",type=int,default=4)
    opts=parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run without -O")
    if opts.manifest:
        manifest(Path.cwd())
    else:
        build()
        if opts.check:
            check(opts.jobs)
