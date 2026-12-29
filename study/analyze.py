"""Recompute the report from paired records. Runs offline without any third-party packages."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import product

from paired import DATA, HERE, MODELS, baseline, contrast, phases_3_to_6, read, require, rows, unique
from selection import CELLS, RETRIES, select

EVIDENCE = HERE.parent / "docs" / "evidence"
HIST_MODELS = {"4b", "phi"}
LAYOUTS = ("plain", "reverse", "rename", "helper", "length", "tokens")


@dataclass(frozen=True)
class Score:
    complete: bool
    loss: bool
    all_old: bool
    masked: bool
    sibling: bool


def grade(roles, result, omit=()):
    require(len(roles) == len(result) and set(roles) <= set("RUS"), "Wrong test count or roles")
    keep, changes, old, sibling = [], [], [], []
    for i, (role, mark) in enumerate(zip(roles, result)):
        require(mark in ("NOX" if role == "U" else "PX"), "Conflicting old and new verdicts")
        if i in omit:
            continue
        old.append(mark in "PO")
        if role == "U":
            changes.append(mark == "N")
        else:
            keep.append(mark == "P")
            if role == "S":
                sibling.append(mark == "P")
    require(keep or changes, "Empty suite")
    return Score(all(keep) and all(changes), not all(keep), bool(changes) and all(old),
                 bool(changes) and all(changes) and not all(keep), not all(sibling))


def layout_results(scores, tokens):
    paired = defaultdict(list)
    arm_effect = {}
    for (task, scope, model), arms in sorted(scores.items()):
        if scope == "history":
            continue
        for variant in (LAYOUTS[:2] if scope == "both" else LAYOUTS):
            a, b = (variant + "-" + k for k in ("shared", "split"))
            aa, bb = arms[a], arms[b]
            if variant == "tokens":
                require(tokens[task, scope, model, a] == tokens[task, scope, model, b], "Unmatched token counts")
            if scope == "both":
                paired["global_pass"].append((task, aa.complete, bb.complete))
            else:
                paired[variant + "_sibling"].append((task, aa.sibling, bb.sibling))
                if variant in LAYOUTS[:2]:
                    for metric in ("sibling", "loss", "masked", "complete"):
                        paired["local_" + metric].append((task, getattr(aa, metric), getattr(bb, metric)))
            if variant in LAYOUTS[:2]:
                arm_effect[task, model, variant, scope] = bb.complete - aa.complete
    results = {k: contrast(v) for k, v in sorted(paired.items())}
    require(results["local_sibling"]["n"] == 720 and results["global_pass"]["n"] == 360, "Layout design")
    # Treat both local targets symmetrically within each model, order and task.
    interaction = contrast((t, arm_effect[t, m, v, "both"], arm_effect[t, m, v, s])
                           for t, m, v, s in arm_effect if s != "both")
    results["local_minus_global_pp"] = {k: interaction[k] for k in ("delta_pp", "ci95_pp", "clusters")}
    return results


def transition(dataset, selector):
    before = [r["scores"][r["picks"]["acceptance"]] for r in dataset]
    after = [r["scores"][r["picks"][selector]] for r in dataset]
    saved = [(r, b) for r, a, b in zip(dataset, before, after) if a.loss and not b.loss]
    result = {k: contrast((r["cluster"], getattr(a, k), getattr(b, k))
                          for r, a, b in zip(dataset, before, after)) for k in ("complete", "loss")}
    result["prevented"] = dict(
        pools=len(saved), complete=sum(s.complete for _, s in saved), all_old=sum(s.all_old for _, s in saved),
        other=sum(not (s.all_old or s.complete) for _, s in saved),
        no_acceptance=sum(not r["accepted"] for r, _ in saved),
        all_old_and_no_acceptance=sum(s.all_old and not r["accepted"] for r, s in saved))
    return result


def counts(dataset, picks="picks"):
    result = {}
    for policy in dataset[0][picks]:
        selected = [r["scores"][r[picks][policy]] for r in dataset]
        result[policy] = dict(complete=sum(s.complete for s in selected), loss=sum(s.loss for s in selected))
    return result


def summarize(dataset):
    strata = {}
    for accepted in (False, True):
        group = [r for r in dataset if r["accepted"] == accepted]
        strata["some_passed" if accepted else "none_passed"] = dict(
            pools=len(group), any_complete=sum(r["any_complete"] for r in group),
            policies={k: v for k, v in counts(group).items() if k in ("acceptance", "keep_all", "guard")})
    guard_vs_count = {metric: contrast((r["cluster"], getattr(r["scores"][r["picks"]["keep_all"]], metric),
                                       getattr(r["scores"][r["picks"]["guard"]], metric)) for r in dataset)
                      for metric in ("complete", "loss")}
    return dict(n=len(dataset), any_complete=sum(r["any_complete"] for r in dataset),
                none_accepted=sum(not r["accepted"] for r in dataset),
                by_visible_acceptance=strata, guard_vs_count=guard_vs_count,
                policies=counts(dataset), factorial=counts(dataset, "cells"),
                guard_vs_acceptance=transition(dataset, "guard"),
                count_vs_acceptance=transition(dataset, "keep_all"))


def compare_export(history):
    # The reader-facing CSV was prepared separately. Check each individual choice and endpoint.
    evidence = rows(EVIDENCE / "history-pools.csv")
    unique(evidence, "revision_id model", 522)
    for entry in evidence:
        key = entry["revision_id"], "history", entry["model"]
        row = history[key]
        require(entry["repository"] == row["cluster"], key)
        require(int(entry["any_candidate_passed_visible_acceptance"]) == row["accepted"], key)
        require(int(entry["any_candidate_passed_all_held_out"]) == row["any_complete"], key)
        for name in ("direct", "acceptance", "keep_all", "guard"):
            selected = row["picks"][name]
            require(entry[name + "_candidate"] == selected, key)
            score = row["scores"][selected]
            for field, attr in (("all_pass", "complete"), ("old_behavior_loss", "loss"),
                                ("all_old_with_changes_due", "all_old")):
                require(int(entry[name + "_held_out_" + field]) == getattr(score, attr), (key, field))


def extra_checks(history):
    extra = rows(DATA / "p7-upstream.csv")
    unique(extra, "task model policy", 568)
    policies = defaultdict(Counter)
    total = changed = 0
    tasks, repos = set(), set()
    for r in extra:
        row = history[r["task"], "history", r["model"]]
        tasks.add(r["task"])
        repos.add(row["cluster"])
        require(row["picks"][r["policy"]] == r["arm"], "Changed selection on supplementary tests")
        original = row["scores"][r["arm"]].complete
        passed = not (int(r["lost_n"]) or int(r["missed_n"]))
        d = policies[r["policy"]]
        d["before"] += original
        d["after"] += original and passed
        if r["model"] == "4b" and r["policy"] == "guard":
            total += int(r["retained_n"]) + int(r["updated_n"])
            changed += int(r["updated_n"])
    return dict(revisions=len(tasks), repositories=len(repos), inputs=total, changed=changed, policies=dict(policies))


def check_example(history, rules, raw):
    example = read(EVIDENCE / "humanfriendly-format-number.json")
    key = (example["revision_id"], "history", "phi")
    p = history[key]
    roles, visible, _ = rules[key[:2]]
    require(all(p["picks"][k] == v for k, v in example["selection"].items()), "Example selection")
    tests = example["inputs"]
    require(len(tests) == len(roles), "Example inputs")
    for i, case in enumerate(tests):
        require((case["role"] == "held_out") == (i not in visible), "Example split")
        require((case["old"] != case["new"]) == (roles[i] == "U"), "Example role")
    outcomes = {}
    for arm in example["verdicts"]:
        result = raw[key][arm["candidate"]]
        outcomes[arm["candidate"]] = []
        for role in ("U", "R"):
            eligible = [i for i, c in enumerate(roles) if c == role and i not in visible]
            outcomes[arm["candidate"]].append([sum(result[i] in "NP" for i in eligible), len(eligible)])
        for i, label in enumerate(t["label"] for t in tests):
            require((result[i] in "NP") == (label in arm["passed_current_expectation"]), "Example new")
            require((result[i] in "OP") == (label in arm["passed_old_expectation"]), "Example old")
    return outcomes


def phase7():
    revisions = rows(DATA / "p7-revisions.csv")
    unique(revisions, "task", 261)
    unique(revisions, "repository after", 261)
    sources = {r["task"]: r for r in revisions}
    coverage = {k: sum(int(r[k]) for r in revisions)
                for k in ("inputs", "upstream", "changed", "held_out", "held_out_changed")}
    coverage.update(revisions=len(revisions), repositories=len({r["repository"] for r in revisions}),
                    functions=len({(r["repository"], r["function"]) for r in revisions}),
                    no_held_out_change=sum(int(r["held_out_changed"]) == 0 for r in revisions))
    tests = rows(DATA / "p7-tests.csv")
    unique(tests, "task scope", 351)
    rules = {}
    for r in tests:
        t, s, cluster = r["task"], r["scope"], r["cluster"]
        roles = r["roles"]
        visible = list(map(int, r["visible"].split()))
        require(2 <= len(visible) == len(set(visible)) <= 11 and min(visible) >= 0
                and max(visible) < len(roles) and roles[visible[0]] == "U", "Visible test partition")
        if s == "history":
            meta = sources[t]
            require(cluster == meta["repository"] and len(roles) == int(meta["inputs"]), t)
            require(roles.count("U") == int(meta["changed"]), t)
            require(len(roles) - len(visible) == int(meta["held_out"]), t)
            require(sum(role == "U" and i not in visible for i, role in enumerate(roles))
                    == int(meta["held_out_changed"]), t)
        else:
            require(s in ("a", "b", "both") and t == cluster and len(roles) == 80 and len(visible) == 11, t)
            require(("S" in roles) == (s != "both"), "Local/global case partition")
        rules[t, s] = roles, visible, cluster
    require({t for t, s in rules if s == "history"} == set(sources), "Revision mismatch")
    constructed = {t for t, s in rules if s != "history"}
    require(len(constructed) == 30 and set(read(DATA / "p7-models.json")) == MODELS, "Design mismatch")
    with (DATA / "p7-visible.jsonl").open(encoding="utf8") as f:
        observations = [json.loads(line) for line in f]
    unique(observations, "task scope model", 1062)
    # Freeze all choices before opening any of the per-code verdicts.
    decisions = {(o["task"], o["scope"], o["model"]): select(o) for o in observations}
    records = rows(DATA / "p7-verdicts.csv")
    unique(records, "task scope model arm", 8550)
    full, held, raw, tokens = defaultdict(dict), defaultdict(dict), defaultdict(dict), {}
    for r in records:
        t, s, m, a = (r[k] for k in ("task", "scope", "model", "arm"))
        key = t, s, m
        require(m in (HIST_MODELS if s == "history" else MODELS), key)
        roles, visible, _ = rules[t, s]
        result = r["result"]
        full[key][a] = grade(roles, result)
        held[key][a] = grade(roles, result, visible)
        raw[key][a] = result
        tokens[t, s, m, a] = int(r["prompt_tokens"])
    require(set(decisions) == set(full), "Pool mismatch")
    pools = {}
    for o in observations:
        key = (o["task"], o["scope"], o["model"])
        picks, cells, trigger = decisions[key]
        roles, visible, cluster = rules[key[:2]]
        candidates = o["candidates"]
        expected_arms = set(candidates) | set(o.get("retries", {}))
        if key[1] != "history":
            variants = LAYOUTS[:2] if key[1] == "both" else LAYOUTS
            expected_arms.update(v + "-" + l for v, l in product(variants, ("shared", "split")))
        require(set(raw[key]) == expected_arms, ("Incomplete pool", key))
        for a, vector in {**candidates, **o.get("retries", {})}.items():
            result = raw[key][a]
            require(len(vector) == len(visible), "Visible lengths")
            require((result[visible[0]] == "N") == bool(vector[0]), "Acceptance verdict")
            require(all((result[i] in "PO") == (v == 0) for i, v in zip(visible[1:], vector[1:])),
                    "Old output verdicts")
        pools[key] = dict(task=key[0], model=key[2], cluster=cluster, scores=held[key], picks=picks,
                          cells=cells, trigger=trigger, accepted=any(v[0] for v in candidates.values()),
                          any_complete=any(held[key][a].complete for a in candidates))
    sims = [r for k, r in pools.items() if k[1] != "history"]
    history = {k: r for k, r in pools.items() if k[1] == "history"}
    require(len(sims) == 540 and len(history) == 522, "Missing design cells")
    compare_export(history)
    results = dict(coverage=coverage, layouts=layout_results(full, tokens),
                   constructed=summarize(sims), historical=summarize(list(history.values())),
                   example=check_example(history, rules, raw), extra=extra_checks(history))
    results["history_by_model"] = {
        m: counts([r for r in history.values() if r["model"] == m]) for m in sorted(HIST_MODELS)}
    results["history_sensitivity"] = transition(
        [r for r in history.values() if r["task"] != "words-35"], "guard")
    results["retries"] = dict(triggered=dict(Counter(r["trigger"] or "none" for r in sims)),
                             used={k: sum(r["picks"][k + "_checked"] == k for r in sims) for k in RETRIES})
    results["code"] = dict(answers=len(records), capped=sum(r["finish"] == "length" for r in records),
                           unscorable=sum(int(r["unscorable"]) for r in records))
    return results


def verify_inputs():
    listed = set()
    for line in (HERE / "SHA256SUMS").read_text(encoding="utf8").splitlines():
        digest, filename = line.split("  ", 1)
        require(filename not in listed, filename)
        listed.add(filename)
        path = HERE / filename
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, f"Unexpected bytes in {filename}")
    for directory in (DATA, HERE / "synthetic"):
        for path in directory.glob("*"):
            if path.is_file():
                require(path.relative_to(HERE).as_posix() in listed, f"Untracked input {path.name}")


def compute():
    ledger = read(DATA / "collection.json")
    volumes = dict(phase4=sum(x["calls"] for x in ledger["4"].values()), phase5=ledger["5"]["n"],
                   phase6=sum(x["requests"] for x in ledger["6"].values()),
                   phase7=sum(x["calls"] for x in ledger["7"].values()))
    p7 = phase7()
    require(p7["code"]["answers"] == sum(x["code"] for x in ledger["7"].values()), "Answer counts")
    return {"requests": volumes, "phases1_2": baseline(), **phases_3_to_6(), "phase7": p7}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Print recomputed records as JSON")
    args = parser.parse_args()
    verify_inputs()
    result = compute()
    require(result == read(HERE / "results.json"), "Results differ from the published tables")
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
        return
    print("Checksums, phase summaries, selectors, eight ablations and paired intervals match.")
    for name in ("constructed", "historical"):
        sample = result["phase7"][name]
        print(f"{name}: {sample['n']} pools | complete / lost at least one retained behavior")
        for method in ("direct", "acceptance", "keep_all", "guard"):
            value = sample["policies"][method]
            print(f"  {method:12} {value['complete']:3} / {value['loss']:3}")
    print("Historical pools with a prevented loss:",
          result["phase7"]["historical"]["guard_vs_acceptance"]["prevented"])


if __name__ == "__main__":
    main()
