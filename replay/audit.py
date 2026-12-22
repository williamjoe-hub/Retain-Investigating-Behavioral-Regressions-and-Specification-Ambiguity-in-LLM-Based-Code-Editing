"""Cross-check the three published tables against stored per-test verdicts.

Usage: python audit.py TASKS.json REPLAY.json RESULT_DIR

Read-only. No project imports, inference, or execution of stored code. This checks
the analysis conditional on the replay, not the correctness of the test oracle.
"""
import argparse
import csv
from collections import Counter
from difflib import SequenceMatcher
from fractions import Fraction
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
from random import Random


BUDGETS = (1, 3, 5, 10)
RULES = ("recent", "impact", "diverse")
METHODS = ("random", *RULES, "all")
FIELDS = ("model task turn stop infra runnable capped cap_pair eligible n_lost new "
          "new_fail new_ok regressed silent clean").split()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_keys(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Repeated JSON object key")
    return obj


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


def compare(actual, expected, path):
    """Strict comparison, allowing only floating point noise in probabilities."""
    if type(actual) is type(expected):
        if isinstance(expected, dict):
            diff = actual.keys() ^ expected.keys()
            require(not diff, f"{path}: mismatched fields {diff}")
            for key, value in expected.items():
                compare(actual[key], value, f"{path}.{key}")
            return
        if isinstance(expected, list):
            require(len(actual) == len(expected),
                    f"{path}: expected {len(expected)} elements, got {len(actual)}")
            for index, (a, b) in enumerate(zip(actual, expected)):
                compare(a, b, f"{path}[{index}]")
            return
        if actual == expected or (isinstance(expected, float) and
                                  isclose(actual, expected, rel_tol=0, abs_tol=1e-12)):
            return
    raise ValueError(f"{path}: expected {expected!r}, got {actual!r}")


def active_suites(task):
    """Expand the suite first, independently of which cases the replay contains."""
    rounds = task["tests"]
    require(len(rounds) == len(task["steps"]) + 1, f"{task['id']}: wrong round count")
    active = [dict() for _ in rounds]
    seen = set()
    for birth, checks in enumerate(rounds):
        require(checks, f"{task['id']} v{birth}: no new tests")
        for position, case in enumerate(checks, 1):
            label, end = f"{birth}.{position:02d}", len(rounds) - 1
            if isinstance(case, dict):
                label, end = case["label"], case["until"]
            require(label not in seen and birth <= end < len(rounds),
                    f"{task['id']}: duplicate label or invalid lifetime for {label}")
            seen.add(label)
            for suite in active[birth:end+1]:
                suite[label] = (birth, position)
    return active


def old_lines(old, new):
    """Reconstruct old-source gaps from aligned blocks, including pure insertions."""
    source = old.splitlines()
    matcher = SequenceMatcher(a=source, b=new.splitlines(), autojunk=False)
    changes = set()
    previous = current = 0
    for a, b, length in matcher.get_matching_blocks():
        if a > previous:
            changes.update(range(previous + 1, a + 1))
        elif b > current:
            if a:
                changes.add(a)
            if a < len(source):
                changes.add(a + 1)
        previous, current = a + length, b + length
    return changes


def shortlist(available, prior, ordering, changed):
    """Use only the preceding traces, version metadata and source diff."""
    k = min(max(BUDGETS), len(available))
    paths = {x: set(prior[x]["lines"]) for x in available}

    def tie(x):
        birth, position = ordering[x]
        return -birth, position

    recent = sorted(available, key=tie)[:k]
    impact = sorted(available, key=lambda x: (-len(paths[x] & changed), tie(x)))[:k]
    diverse, covered = [], set()
    while len(diverse) < k:
        def priority(x):
            additional = paths[x] - covered
            return -len(additional & changed), -len(additional), tie(x)
        pick = min(available.difference(diverse), key=priority)
        covered |= paths[pick]
        diverse.append(pick)
    return dict(recent=recent, impact=impact, diverse=diverse)


def exact_hit(pool, losses, budget):
    """Complement of drawing only survivors, without replacement, in rational arithmetic."""
    miss = Fraction(1)
    for remaining in range(pool, max(pool - budget, 0), -1):
        if remaining <= losses:
            return Fraction(1)
        miss *= Fraction(remaining - losses, remaining)
    return 1 - miss


def check_rows(tasks, replay):
    catalog = {t["id"]: t for t in tasks}
    require(tasks and len(catalog) == len(tasks), "Missing or duplicate task IDs")
    suites = {k: active_suites(t) for k, t in catalog.items()}
    chains = replay["chains"]
    keys = {(c["model"], c["task"]) for c in chains}
    models = {m for m, _ in keys}
    require(models and len(keys) == len(chains), "Missing or duplicate replay chains")
    require(keys == {(m, t) for m in models for t in catalog}, "Incomplete model × task matrix")
    rows = []
    for chain in chains:
        model, name = chain["model"], chain["task"]
        versions = chain["versions"]
        require(len(versions) == len(suites[name]), f"{model}/{name}: wrong number of versions")
        require(versions[0]["code"] == catalog[name]["seed"], f"{model}/{name}: seed mismatch")
        for turn, version in enumerate(versions):
            tag = f"{model}/{name}/v{turn}"
            suite = suites[name][turn]
            cases = version["cases"]
            if not version.get("infra"):
                require(cases.keys() == suite.keys(), f"{tag}: incomplete or unexpected verdicts")
                for label, case in cases.items():
                    require(type(case["ok"]) is bool, f"{tag}/{label}: missing boolean verdict")
                    require(not case["ok"] or not version["error"], f"{tag}/{label}: pass on invalid code")
                    require(turn or case["ok"], f"{tag}/{label}: initial test failure")
            if turn == 0:
                continue
            previous = versions[turn-1]
            prior = previous["cases"]
            def capped(records):
                return sum(str(c.get("error")).startswith("LineBudgetExceeded:") for c in records.values())
            row = dict(model=model, task=name, turn=turn, stop=version["stop"],
                       infra=bool(previous.get("infra") or version.get("infra")),
                       runnable=not version["error"], capped=capped(cases),
                       cap_pair=bool(capped(cases) + capped(prior)))
            rows.append(row)
            if row["infra"]:
                continue
            passed = {label for label, c in prior.items() if c["ok"]}
            available = passed.intersection(suite)
            changed = old_lines(previous["code"], version["code"])
            choices = shortlist(available, prior, suite, changed)
            fresh = suite.keys() - prior.keys()
            failures = {label for label, c in cases.items() if not c["ok"]}
            lost = failures & available
            passed_new = failures.isdisjoint(fresh)
            hits = {}
            for budget in BUDGETS:
                scores = {m: int(not lost.isdisjoint(picks[:budget])) for m, picks in choices.items()}
                scores["random"] = float(exact_hit(len(available), len(lost), budget))
                scores["all"] = int(bool(lost))
                hits[str(budget)] = scores
            row.update(eligible=len(available), prior_pass=sorted(available, key=suite.get),
                       new=len(fresh), new_fail=len(failures & fresh), new_ok=passed_new,
                       clean=not failures, lost=sorted(lost, key=suite.get), regressed=bool(lost),
                       silent=bool(lost) and passed_new, touched=sorted(changed), picks=choices, hit=hits)
    return rows


def totals(rows):
    sums = Counter()
    for row in rows:
        sums.update(edits=1, infrastructure=int(row["infra"]), truncated=int(row["stop"] == "length"))
        if not row["infra"]:
            sums.update(invalid=int(not row["runnable"]), eligible=int(row["eligible"] > 0),
                        capped_checks=row["capped"], capped_pairs=int(row["cap_pair"]),
                        prior=row["eligible"], lost=len(row["lost"]), introduced=row["new"],
                        newpass=row["new"] - row["new_fail"])
            sums.update({k: int(row[k]) for k in ("regressed", "silent", "new_ok", "clean")})
    fields = ("edits infrastructure truncated invalid eligible capped_checks capped_pairs "
              "prior lost introduced newpass regressed silent new_ok clean")
    return {k: sums[k] for k in fields.split()}


def curves(rows):
    result = {}
    for flag in ("regressed", "silent"):
        events = [r for r in rows if r.get(flag)]
        values = {}
        for k in map(str, BUDGETS):
            values[k] = {m: round(sum(r["hit"][k][m] for r in events), 6) for m in METHODS}
        result[flag] = dict(n=len(events), budgets=values)
    return result


def paired(rows):
    """Resample whole tasks jointly for the three budget-3 comparisons."""
    alternatives = ["random", "recent", "impact"]
    clusters = {t: [] for t in sorted({r["task"] for r in rows})}
    for row in rows:
        if row.get("regressed"):
            clusters[row["task"]].append(row["hit"]["3"])
    sizes = [len(group) for group in clusters.values()]
    if not any(sizes):
        return [None] * len(alternatives)
    differences = [[sum(x["diverse"] - x[m] for x in group) for group in clusters.values()]
                   for m in alternatives]
    draws = [[] for _ in alternatives]
    rng = Random(2027)
    n = len(sizes)
    for _ in range(10_000):
        selected = [rng.randrange(n) for _ in range(n)]
        denom = sum(sizes[i] for i in selected)
        if denom:
            for deltas, samples in zip(differences, draws):
                samples.append(100 * sum(deltas[i] for i in selected) / denom)
    output = []
    for baseline, values, samples in zip(alternatives, differences, draws):
        samples.sort()
        bounds = [round(samples[int((len(samples)-1) * q)], 3) for q in (.025, .975)]
        output.append(dict(method="diverse", baseline=baseline, budget=3, condition="regressed",
                           delta_pp=round(100 * sum(values) / sum(sizes), 3), ci95_pp=bounds,
                           replicates=len(samples), clusters=n, affected_clusters=n - sizes.count(0)))
    return output


def summary(rows):
    def grouped(field):
        return {str(v): totals([r for r in rows if r[field] == v])
                for v in sorted({r[field] for r in rows})}
    uncapped = [r for r in rows if not r["cap_pair"]]
    cost = {str(k): sum(min(k, r.get("eligible", 0)) for r in rows) for k in BUDGETS}
    return dict(total=totals(rows), models=grouped("model"), turns=grouped("turn"),
                detection=curves(rows), bias_check=curves([r for r in rows if r["runnable"]]),
                without_caps=totals(uncapped), without_caps_curve=curves(uncapped),
                cost=cost, paired=paired(rows),
                affected=dict(Counter(r["task"] for r in rows if r.get("regressed"))))


def verify_tables(rows, out):
    published = read(out / "transitions.json")
    require(len(published) == len(rows), "transitions.json: wrong number of edits")
    for i, (expected, found) in enumerate(zip(rows, published)):
        tag = f"transitions[{i}] {expected['model']}/{expected['task']}/v{expected['turn']}"
        if not expected["infra"]:
            for method in RULES:
                picks = found["picks"][method]
                require(set(picks).issubset(expected["prior_pass"]), f"{tag}: ineligible {method} pick")
                require(len(picks) == len(set(picks)) == min(max(BUDGETS), expected["eligible"]),
                        f"{tag}: repeated or wrong number of {method} picks")
        compare(found, expected, tag)

    with (out / "edits.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        scores = [f"{m}@{k}" for k in BUDGETS for m in METHODS]
        compare(reader.fieldnames, FIELDS + scores, "edits.csv header")
        records = list(reader)
    require(len(records) == len(rows), "edits.csv: wrong number of edits")
    for line, (record, row) in enumerate(zip(records, rows), 2):
        fields = {key: str(row.get(key, "")) for key in FIELDS + scores}
        if not row["infra"]:
            fields["n_lost"] = str(len(row["lost"]))
            for k, values in row["hit"].items():
                for method, score in values.items():
                    fields[f"{method}@{k}"] = str(round(score, 8))
        compare(record, fields, f"edits.csv line {line}")

    report = summary(rows)
    compare(read(out / "summary.json"), report, "summary.json")
    return report


def audit(tasks, replay, out):
    evidence = read(replay)
    require(evidence["tasks_sha256"] == sha256(tasks.read_bytes()).hexdigest(), "Suite checksum mismatch")
    return verify_tables(check_rows(read(tasks), evidence), out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", type=Path)
    parser.add_argument("replay", type=Path)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    try:
        report = audit(args.tasks, args.replay, args.results)
    except (OSError, ValueError, KeyError, TypeError, IndexError, csv.Error) as exc:
        parser.exit(1, f"AUDIT FAILED: {exc}\n")
    print("PASS: transitions.json, edits.csv and summary.json match replay.")
    for model, counts in [("all", report["total"]), *report["models"].items()]:
        print(f"{model}: {counts['edits']} edits, {counts['eligible']} with history, "
              f"{counts['regressed']} regressed, {counts['silent']} silent, "
              f"{counts['lost']}/{counts['prior']} prior passes lost")


if __name__ == "__main__":
    main()
