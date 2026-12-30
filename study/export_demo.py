"""Build the small offline demonstration dataset from public, verified records."""
import argparse
import json
from pathlib import Path

from paired import DATA, HERE, read, require, rows
from analyze import EVIDENCE, compute, verify_inputs
from replay_synthetic import records

OUT = HERE.parent / "docs" / "study-data.js"
ARMS = ("direct", "minimal", "review", "alternative")
RULES = ("direct", "acceptance", "keep_all", "guard")


def breakdown(pools):
    def indicator(r, policy, name):
        return int(r[f"{policy}_held_out_{name}"])

    parts = {}
    for model in ("all", "4b", "phi"):
        for accepted in ("all", "1", "0"):
            group = [r for r in pools if (model == "all" or r["model"] == model)
                     and (accepted == "all" or r["any_candidate_passed_visible_acceptance"] == accepted)]
            stats = {}
            for policy in RULES:
                scores = [indicator(r, policy, "all_pass") for r in group]
                losses = [indicator(r, policy, "old_behavior_loss") for r in group]
                previous = [indicator(r, "acceptance", "all_pass") for r in group]
                saved = [r for r, loss in zip(group, losses)
                         if not loss and indicator(r, "acceptance", "old_behavior_loss")]
                passed = sum(indicator(r, policy, "all_pass") for r in saved)
                old = sum(indicator(r, policy, "all_old_with_changes_due") for r in saved)
                stats[policy] = dict(complete=sum(scores), loss=sum(losses),
                    prevented=len(saved), recovered=passed, preserved=old, other=len(saved)-passed-old,
                    gains=sum(s > p for s, p in zip(scores, previous)),
                    breaks=sum(s < p for s, p in zip(scores, previous)))
                if policy in ("keep_all", "guard"):
                    require(stats[policy]["other"] >= 0, "Overlapping outcome groups")
                    require(stats[policy]["loss"] + len(saved) == stats["acceptance"]["loss"],
                            "The selected rule introduced a regression")
            parts[model + "/" + accepted] = dict(n=len(group), policies=stats,
                possible=sum(int(r["any_candidate_passed_all_held_out"]) for r in group))
            if accepted == "0":
                require(parts[model + "/0"]["possible"] == 0, "Complete candidate in no-acceptance group")
    return parts


def formatter():
    case = read(EVIDENCE / "humanfriendly-format-number.json")
    by_arm = {v["candidate"]: v for v in case["verdicts"]}
    items = []
    for test in case["inputs"]:
        if test["role"] != "held_out":
            continue
        marks = []
        for arm in ARMS:
            raw = by_arm[arm]
            current = test["label"] in raw["passed_current_expectation"]
            old = test["label"] in raw["passed_old_expectation"]
            marks.append("pass" if current else "old" if old else "miss")
        items.append(dict(args=test["args"], old=test["old"], expected=test["new"], marks=marks))
    require(len(items) == 30, "Formatter split")
    return sorted(items, key=lambda t: t["old"] == t["expected"])


def layout_example():
    programs = {arm.removeprefix("plain-"): code for task, scope, model, arm, _, code in records("sources")
                if (task, scope, model) == ("t01", "b", "9b") and arm in ("plain-shared", "plain-split")}
    test = next(x for x in dict(records("inputs"))["t01"] if x["label"] == "a003")
    info = {r["arm"].removeprefix("plain-"): sum(c in "PN" for c in r["result"])
            for r in rows(DATA / "p7-verdicts.csv") if (r["task"], r["scope"], r["model"]) == ("t01", "b", "9b")
            and r["arm"] in ("plain-shared", "plain-split")}
    require(info == {"shared": 64, "split": 80}, "Layout example changed")
    return dict(args=test["args"], expected=test["old"], programs=programs, passed=info)


def build():
    verify_inputs()
    result = compute()
    require(result == read(HERE / "results.json"), "Recompute study results first")
    sections = breakdown(rows(EVIDENCE / "history-pools.csv"))
    guard = sections["all/all"]["policies"]["guard"]
    require((guard["prevented"], guard["recovered"], guard["preserved"], guard["other"]) == (50, 8, 40, 2),
            "Historical transitions changed")
    examples = formatter()
    for idx, arm in enumerate(ARMS):
        scores = [[sum(item["marks"][idx] == "pass" for item in group), len(group)]
                  for group in (examples[:12], examples[12:])]
        require(scores == result["phase7"]["example"][arm], f"Formatter outcomes differ for {arm}")
    for rule, totals in sections["all/all"]["policies"].items():
        for metric in ("complete", "loss"):
            require(totals[metric] == result["phase7"]["historical"]["policies"][rule][metric],
                    f"Historical {rule} {metric} total differs")
    data = dict(results=result, subsets=sections, formatter=examples, layout=layout_example())
    return ("// Generated by study/export_demo.py from the public Retain data.\nwindow.RETAIN_STUDY = "
            + json.dumps(data, ensure_ascii=True, separators=(",", ":"), sort_keys=True) + ";\n").encode("utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the distributed data differ")
    options = parser.parse_args()
    content = build()
    if options.check:
        require(OUT.read_bytes() == content, "Demo data are out of date")
    else:
        OUT.write_bytes(content)
    print(f"Verified {len(content):,} bytes of dashboard data.")
