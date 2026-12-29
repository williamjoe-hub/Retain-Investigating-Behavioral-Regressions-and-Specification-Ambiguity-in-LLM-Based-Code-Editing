"""Optional Phase 7 executable replay. Never import or run model code on the host."""
import argparse
import csv
import gzip
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "replay"))


def records(name):
    with gzip.open(HERE / "synthetic" / (name + ".jsonl.gz"), "rt", encoding="utf8") as stream:
        for line in stream:
            yield json.loads(line)


@cache
def inputs():
    return dict(records("inputs"))


@cache
def tests(task, scope):
    current, previous = [], []
    for case in inputs()[task]:
        old = case["old"]
        expected = case["new"] if scope in ("both", case["branch"]) else old
        label, args = case["label"], case["args"]
        current.append(dict(label=label, args=args, expected=expected))
        if json.dumps(expected, sort_keys=True) != json.dumps(old, sort_keys=True):
            previous.append(dict(label="old." + label, args=args, expected=old))
    return current + previous


def bounded(source, suite):
    from replay import execute  # Pinned WASI guest, with per-check and per-instance limits.

    try:
        return execute(source, suite)["cases"]
    except RuntimeError as exc:
        if "all fuel consumed by WebAssembly" not in str(exc):
            raise
    if len(suite) == 1:
        return {suite[0]["label"]: {"ok": False}}
    mid = len(suite) // 2
    return {**bounded(source, suite[:mid]), **bounded(source, suite[mid:])}


def check(row):
    task, scope, model, arm, _, source = row
    verdict = bounded(source, tests(task, scope))
    results = []
    for case in inputs()[task]:
        label = case["label"]
        current = verdict[label]["ok"]
        old = verdict.get("old." + label, verdict[label])["ok"]
        results.append(("P" if old else "N") if current else ("O" if old else "X"))
    return (task, scope, model, arm), "".join(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=2, choices=range(1, 9))
    parser.add_argument("--task", help="Only replay one constructed task, for example t01")
    parser.add_argument("--model", help="Only replay one model, for example 9b")
    args = parser.parse_args()
    os.environ.setdefault("RAYON_NUM_THREADS", "1")
    from setup_wasi import verified_module
    verified_module()
    with (HERE / "data/p7-verdicts.csv").open(encoding="utf8", newline="") as stream:
        expected = {}
        for r in csv.DictReader(stream):
            if r["scope"] == "history":
                continue
            key = tuple(r[field] for field in ("task", "scope", "model", "arm"))
            if key in expected:
                raise ValueError(f"Duplicate row {key}")
            expected[key] = r["result"]
    selected = {k for k in expected if (not args.task or k[0] == args.task)
                and (not args.model or k[2] == args.model)}
    if not selected:
        parser.error("No such task and model")
    rows = [r for r in records("sources") if tuple(r[:4]) in selected]
    if len(expected) != 6462 or len(rows) != len(selected) or {tuple(r[:4]) for r in rows} != selected:
        raise ValueError("Missing or duplicate programs")
    count = 0
    with ProcessPoolExecutor(max_workers=args.jobs) as executor:
        for i, (key, actual) in enumerate(executor.map(check, rows, chunksize=4), 1):
            if actual != expected[key]:
                raise ValueError(f"WASI verdict mismatch for {key}")
            count += len(actual)
            if i % 500 == 0:
                print(f"{i}/{len(rows)} programs checked", flush=True)
    print(f"WASI replay matched {len(rows)} programs and {count:,} input verdicts.")


if __name__ == "__main__":
    main()
