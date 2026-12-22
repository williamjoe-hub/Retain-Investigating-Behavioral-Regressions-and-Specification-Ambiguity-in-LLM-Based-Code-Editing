"""Prepare a private SR-Eval slice. This module parses but never runs source text."""

import ast
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import urlopen


WORK = Path(__file__).resolve().parent / "research" / "sr"
COMMIT = "6cf948d69427687bf61042640223d5b318f7bc4c"
URL = f"https://raw.githubusercontent.com/AjaxZhan/SR-Eval/{COMMIT}/dataset/python_function.jsonl"
SHA256 = "942220372faa71a256a22982db92cedb527fed6dc5c2acf3a80a16c80f482b4b"
COUNTS = {"sr-854": [1, 3, 1], "sr-928": [4, 2, 1], "sr-990": [5, 3, 4, 4, 5]}
EXCLUDE = {"os", "socket", "smtplib", "ftplib", "http", "tempfile", "subprocess",
           "shutil", "threading"}


def read_source(path):
    if path.exists():
        data = path.read_bytes()
    else:
        with urlopen(URL, timeout=60) as response:
            data = response.read(3_000_000)
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError(f"Unexpected SR-Eval checksum. Inspect the local cache or source at {path}.")
    if not path.exists():
        path.write_bytes(data)
    return [json.loads(line) for line in data.splitlines() if line.strip()]


def packages(turns):
    """Static screening for this pinned file, not a security boundary."""
    for turn in turns:
        for key in ("solution", "test"):
            for node in ast.walk(ast.parse(turn[key])):
                if isinstance(node, ast.Import):
                    for name in node.names:
                        yield name.name.split(".")[0]
                elif isinstance(node, ast.ImportFrom):
                    yield (node.module or "").split(".")[0]


def until(task_id, version, name, last):
    # A deliberate return-contract change invalidates exact round-one comparisons.
    if task_id in {"sr-928", "sr-990"} and version == 0:
        return 0
    # The next explicit addition invalidates the assertion about the exact key set.
    if (task_id, version, name) == ("sr-990", 2, "test_all_four_encodings_present"):
        return 2
    return last


def adapt(task_id, turns):
    tests = []
    for version, turn in enumerate(turns):
        if turn["turn_num"] != version + 1:
            raise ValueError(f"Non-sequential rounds for {task_id}")
        source = turn["test"]
        classes = [n for n in ast.parse(source).body if isinstance(n, ast.ClassDef)]
        if len(classes) != 1 or classes[0].name != "TestCases":
            raise ValueError(f"Unexpected test suite for {task_id}")
        suite = []
        for method in classes[0].body:
            if isinstance(method, ast.FunctionDef) and method.name.startswith("test"):
                name = method.name
                check = f"{source}\n\nTestCases({name!r}).debug()\n"
                ast.parse(check)
                suite.append({
                    "label": f"r{version + 1}.{name}",
                    "check": check,
                    "until": until(task_id, version, name, len(turns) - 1),
                })
        tests.append(suite)
    if list(map(len, tests)) != COUNTS[task_id]:
        raise ValueError(f"Unexpected case counts for {task_id}")
    return {
        "id": task_id,
        "base": turns[0]["instruction"],
        "seed": turns[0]["solution"],
        "steps": [turn["instruction"] for turn in turns[1:]],
        "refs": [turn["solution"] for turn in turns],
        "tests": tests,
    }


def build(rows):
    tasks = {}
    n_stdlib = 0
    for row in rows:
        turns = row["turn_datas"]
        deps = set(packages(turns))
        if not deps <= sys.stdlib_module_names:
            continue
        n_stdlib += 1
        if deps & EXCLUDE:
            continue
        name = row["metadata"]["task_id"]
        task_id = "sr-" + name.removeprefix("BigCodeBench/")
        if task_id not in COUNTS or task_id in tasks:
            raise ValueError(f"Unexpected task {name}. Review the pinned snapshot.")
        tasks[task_id] = adapt(task_id, turns)
    print(f"{len(rows)} source tasks, {n_stdlib} standard library only, {len(tasks)} reviewed tasks.")
    if set(tasks) != set(COUNTS):
        raise ValueError("Unexpected selection. Use Python 3.11 with the pinned source.")
    return [tasks[name] for name in COUNTS]


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    tasks = build(read_source(WORK / "python_function.jsonl"))
    target = WORK / "tasks.json"
    target.write_text(json.dumps(tasks, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8", newline="\n")
    print(f"{target.name} written in research/sr. Keep the cache and derived source local.")


if __name__ == "__main__":
    main()
