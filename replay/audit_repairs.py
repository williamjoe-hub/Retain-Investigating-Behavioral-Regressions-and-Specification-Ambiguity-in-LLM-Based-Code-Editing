"""Read-only audit of the paired repair follow-up, with no guest or model execution.

Run from the project root: python -B audit_repairs.py
The independent audit module supplies rankings, never the production analysis.
Stored recovered/dropped IDs are the evidence for individual repair outcomes.
Use the separate full replay to validate those verdicts against generated code.
"""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from zipfile import BadZipFile, ZipFile

from audit import check_rows, compare, read, require, unique_keys


ARMS = ("generic", "concrete")
OUTCOMES = ("restored", "target", "clean", "partial", "collateral")
INSTRUCTIONS = (
    "You are editing a Python 3.12 function. Implement the next change while preserving "
    "all existing behavior unless explicitly superseded. Return only the complete updated "
    "Python source, including any helpers. No tests, explanations, or examples. Use only "
    "the Python standard library. No files, network, I/O, or global mutable state."
)
WARNING = (
    "Repair this implementation. At least one previously passing test now fails. "
    "Restore earlier behavior and keep the new functionality. Preserve all current passing behavior."
)


def key(row):
    return row["model"], row["task"], row["turn"]


def candidates(tasks, replay):
    """Derive the cohort and target before looking at any repair result."""
    catalog = {t["id"]: t for t in tasks}
    chains = {(c["model"], c["task"]): c["versions"] for c in replay["chains"]}
    selected = {}
    for edit in check_rows(tasks, replay):
        if edit["infra"] or edit["cap_pair"] or not edit["runnable"]:
            continue
        m, tid, j = key(edit)
        for label in edit["picks"]["diverse"][:3]:
            if label in edit["lost"]:
                selected[m, tid, j] = (edit, label, catalog[tid], chains[m, tid][j])
                break
    return selected


def inputs(selected):
    """Specify both conditions using only the history through the edit and one failing example."""
    entries = defaultdict(list)
    for (model, tid, turn), (_, target, task, version) in selected.items():
        birth, position = map(int, target.split("."))
        args, expected = task["tests"][birth][position - 1]
        case = version["cases"][target]
        observation = case.get("error", case.get("got"))
        require(not case["ok"] and observation is not None, f"{tid}: absent target observation")
        extra = f"One previous test: solve(*{args!r}). Expected {expected!r}. Observed {observation}."
        steps = [f"Change {i}: {text}" for i, text in enumerate(task["steps"][:turn], 1)]
        spec = "\n".join([task["base"], *steps])
        for arm in ARMS:
            warning = WARNING if arm == "generic" else "\n".join((WARNING, extra))
            entries[model].append(dict(id=f"{tid}-v{turn}-{arm}", base=spec,
                                       seed=version["code"], steps=[warning]))
    return entries


def check_archive(selected, pairs, answers, controls, originals):
    """Check ZIP membership, checkpoint identity, decoding parameters and complete requests."""
    entries = inputs(selected)
    names = {f"{m}/{stem}.json" for m in entries for stem in ("config", "complete", "smoke")}
    names.update(f"{m}/{item['id']}/1.json" for m, items in entries.items() for item in items)
    with ZipFile(answers) as z, ZipFile(controls) as control:
        compare(sorted(z.namelist()), sorted(names), "repair archive inventory")
        require(z.testzip() is None, "Repair ZIP has a bad CRC")

        def load(name):
            obj = json.loads(z.read(name), object_pairs_hook=unique_keys)
            if originals:
                raw = (originals / name).read_bytes()
                compare(obj["original_file_sha256"], sha256(raw).hexdigest(), name + " raw checksum")
                source = json.loads(raw, object_pairs_hook=unique_keys)
                if "response" in source:
                    source["response"]["model"] = Path(source["response"]["model"].replace("\\", "/")).name
                elif name.endswith("/config.json"):
                    source["args"][1] = source["model"]
                compare(obj, dict(source, original_file_sha256=sha256(raw).hexdigest()), name)
            return obj

        for model, items in entries.items():
            config_name = f"{model}/config.json"
            cfg = load(config_name)
            baseline = json.loads(control.read(config_name), object_pairs_hook=unique_keys)
            for field in ("model", "model_sha256", "params", "executable_sha256", "runner_sha256"):
                compare(cfg[field], baseline[field], f"{model} baseline {field}")
            compare(cfg["task_ids"], [item["id"] for item in items], f"{model} arm list")
            payload = (json.dumps(items, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            compare(cfg["tasks_sha256"], sha256(payload).hexdigest(), model + " repair tasks")
            compare(load(f"{model}/complete.json")["answers"], len(items), model + " response count")
            load(f"{model}/smoke.json")
            for item in items:
                name = f"{model}/{item['id']}/1.json"
                raw = load(name)
                text = "\n".join([INSTRUCTIONS, "", "Existing requirements:", "0. " + item["base"],
                                  "", "Current source:", item["seed"], "",
                                  "Next change (1):", item["steps"][0], ""])
                request = dict(cfg["params"], messages=[dict(role="user", content=text)])
                require(request == raw["request"], f"{name}: wrong prompt or decoding parameters")
                response = raw["response"]
                compare(response["model"], cfg["model"], name + " model")
                require(len(response["choices"]) == 1, f"{name}: expected a single answer")
                tid_turn, arm = item["id"].rsplit("-", 1)
                tid, turn = tid_turn.rsplit("-v", 1)
                record = pairs[model, tid, int(turn)][arm]
                if "error" not in record:
                    compare(record["stop"], response["choices"][0]["finish_reason"], name + " stop")
    return len(names)


def inspect_arm(arm, version, lost, target, tag):
    cases = version["cases"]
    prior_green = {k for k, result in cases.items() if result["ok"]}
    recovered, dropped = set(arm["recovered"]), set(arm["dropped"])
    compare(arm["recovered"], sorted(recovered), tag + " recovered IDs")
    compare(arm["dropped"], sorted(dropped), tag + " dropped IDs")
    require(recovered <= lost, tag + " recovered a check outside the regression")
    require(dropped <= prior_green, tag + " dropped a check that was not passing")
    require(type(arm["runnable"]) is bool and type(arm["clean"]) is bool, tag + " invalid flags")
    caps = arm["lines_exceeded"]
    require(type(caps) is int and 0 <= caps <= len(cases) - len(prior_green - dropped) - len(recovered),
            tag + " impossible cap count")
    if not arm["runnable"]:
        require(not recovered and dropped == prior_green and caps == 0, tag + " invalid code passed tests")
    success = recovered == lost and not dropped
    target_ok = target in recovered
    # Other failures were never included in recovered or dropped. Their outcome
    # is identifiable only through an independent execution of the proposed code.
    unknown = success and not caps and len(prior_green | lost) < len(cases)
    if not unknown:
        compare(arm["clean"], bool(success and not caps), tag + " clean")
    flags = dict(restored=success, target=target_ok, partial=target_ok and not success,
                 collateral=bool(dropped), clean=arm["clean"])
    for field, value in flags.items():
        compare(arm[field], value, tag + " " + field)
    return dict(**flags, hidden=len(recovered - {target}), losses=len(dropped), unknown=int(unknown))


def outcomes(selected, pairs):
    valid = []
    for ident, (edit, target, _, version) in selected.items():
        pair = pairs[ident]
        tag = "/".join(map(str, ident))
        compare(pair["lost"], edit["lost"], tag + " lost")
        compare(pair["silent"], edit["silent"], tag + " silent")
        compare(pair["target_id"], target, tag + " selected test")
        compare(pair["infra"], any("error" in pair[a] for a in ARMS), tag + " infrastructure")
        lost = set(edit["lost"])
        record = dict(model=ident[0], task=ident[1], hidden=len(lost) - 1)
        for arm in ARMS:
            if "error" not in pair[arm]:
                record[arm] = inspect_arm(pair[arm], version, lost, target, tag + "/" + arm)
        if not pair["infra"]:
            valid.append(record)
    return valid


def comparison(valid, count):
    """Block bootstrap with a shared resample for all five endpoints."""
    tasks = sorted({x["task"] for x in valid})
    report = dict(pairs=count, valid=len(valid), tasks=len(tasks))
    if not valid:
        return report
    by_task = {tid: [x for x in valid if x["task"] == tid] for tid in tasks}
    sizes = [len(block) for block in by_task.values()]
    draws, effects = {}, {}
    for field in OUTCOMES:
        results = Counter((r["generic"][field], r["concrete"][field]) for r in valid)
        both = results[True, True]
        g, c = results[True, False], results[False, True]
        report[field] = dict(generic=g+both, concrete=c+both, generic_only=g, concrete_only=c,
                             ties=len(valid)-c-g, delta_pp=round(100*(c-g)/len(valid), 3))
        effects[field] = [sum(x["concrete"][field] - x["generic"][field] for x in block)
                          for block in by_task.values()]
        draws[field] = []
    rng = Random(2027)
    for _ in range(10_000):
        sample = [rng.randrange(len(tasks)) for _ in tasks]
        n = sum(sizes[i] for i in sample)
        for field, offsets in effects.items():
            draws[field].append(100 * sum(offsets[i] for i in sample) / n)
    for field, values in draws.items():
        values.sort()
        # Lower order statistics at floor(9999 * 0.025) and floor(9999 * 0.975).
        report[field]["ci95_pp"] = [round(values[i], 3) for i in (249, 9749)]
    report["by_model"] = {}
    for model in sorted({r["model"] for r in valid}):
        subset = [r for r in valid if r["model"] == model]
        totals = {a: sum(r[a]["restored"] for r in subset) for a in ARMS}
        report["by_model"][model] = dict(n=len(subset), **totals)
    return report


def run(args):
    replay = read(args.replay)
    compare(replay["tasks_sha256"], sha256(args.tasks.read_bytes()).hexdigest(), "suite checksum")
    selected = candidates(read(args.tasks), replay)
    records = read(args.results / "pairs.json")
    pairs = {key(r): r for r in records}
    require(len(pairs) == len(records), "Duplicate repair pair")
    compare(sorted(pairs), sorted(selected), "repair cohort")
    files = check_archive(selected, pairs, args.answers, args.controls, args.originals)
    valid = outcomes(selected, pairs)
    report = comparison(valid, len(pairs))
    compare(read(args.results / "summary.json"), report, "pair summary")
    print(f"PASS: {files} archive entries, {len(pairs)*2} requests, {len(valid)}/{len(pairs)} valid "
          f"pairs, {report['tasks']} tasks.")
    if valid:
        main = report["restored"]
        print(f"Strict (generic -> concrete): {main['generic']} -> {main['concrete']}, "
              f"{main['delta_pp']:+.3f} pp, task bootstrap 95% CI {main['ci95_pp']}.")
        hidden = sum(x["hidden"] for x in valid)
        multi = sum(x["hidden"] > 0 for x in valid)
        for arm in ARMS:
            sums = Counter()
            for row in valid:
                sums.update(row[arm])
            any_other = sum(r[arm]["hidden"] > 0 for r in valid)
            all_other = sum(0 < r["hidden"] == r[arm]["hidden"] for r in valid)
            strict_multi = sum(r[arm]["restored"] for r in valid if r["hidden"])
            print(f"{arm}: other lost checks recovered {sums['hidden']}/{hidden}, "
                  f"multi-loss pairs (any other, all others, strict) "
                  f"({any_other}, {all_other}, {strict_multi})/{multi}, "
                  f"new losses {sums['losses']} checks in {sums['collateral']} pairs. "
                  f"Clean status needs full replay in {sums['unknown']} arms.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", type=Path, nargs="?", default=Path("runs/all-tasks.json"))
    parser.add_argument("replay", type=Path, nargs="?", default=Path("runs/all.json"))
    parser.add_argument("results", type=Path, nargs="?", default=Path("results/repair"))
    parser.add_argument("--answers", type=Path, default=Path("data/repairs.zip"))
    parser.add_argument("--controls", type=Path, default=Path("data/holdout.zip"))
    parser.add_argument("--originals", type=Path, help="Also check local raw files, e.g. runs/repairs")
    try:
        run(parser.parse_args())
    except (OSError, BadZipFile, ValueError, KeyError, TypeError, IndexError) as exc:
        parser.exit(1, f"AUDIT FAILED: {exc}\n")
