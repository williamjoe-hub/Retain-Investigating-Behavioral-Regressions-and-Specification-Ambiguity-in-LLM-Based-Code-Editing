"""Paired contrasts and phase-level counts, using only the Python standard library."""
import csv
import json
from collections import defaultdict
from functools import cache
from operator import itemgetter
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
LEGACY = HERE.parent / "replay" / "results"
MODELS = {"4b", "8b", "7b", "phi", "9b", "14b"}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def rows(name):
    with Path(name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read(name):
    return json.loads(Path(name).read_bytes())


@cache
def draws(n):
    rng = Random(2027)
    require(n > 1, "At least two clusters required")
    return tuple(itemgetter(*(rng.randrange(n) for _ in range(n))) for _ in range(10000))


def contrast(triples):
    """List of (cluster, baseline, comparison). Rates are weighted by observations."""
    groups = defaultdict(list)
    before = after = gains = losses = 0
    for cluster, a, b in triples:
        before += a
        after += b
        gains += b > a
        losses += a > b
        groups[cluster].append(b - a)
    n = sum(map(len, groups.values()))
    num = tuple(sum(groups[g]) for g in sorted(groups))
    den = tuple(len(groups[g]) for g in sorted(groups))
    if len(set(den)) == 1:
        ratios = sorted(100 * sum(pick(num)) / n for pick in draws(len(groups)))
    else:
        ratios = sorted(100 * sum(pick(num)) / sum(pick(den)) for pick in draws(len(groups)))
    return dict(n=n, clusters=len(groups), before=before, after=after, increases=gains,
                decreases=losses, delta_pp=round(100 * (after - before) / n, 3),
                ci95_pp=[round(ratios[i], 3) for i in (249, 9749)])


def unique(data, names, n):
    require(len(data) == len({tuple(r[k] for k in names.split()) for r in data}) == n,
            (names, "missing or duplicate rows", n))


def baseline():
    chains = []
    for filename in ("all/edits.csv", "phase2/edits/edits.csv"):
        data = rows(LEGACY / filename)
        eligible = [r for r in data if r["new_ok"] == "True"]
        chains.append(dict(tasks=len({r["task"] for r in data}), edits=len(data),
                           passed_new=len(eligible), silent=sum(r["silent"] == "True" for r in eligible)))
    repairs = []
    for folder in ("feedback", "transfer"):
        data = read(LEGACY / "phase2" / folder / "summary.json")
        repairs.append(dict(cases=data["n"], tasks=data["tasks"],
                            input_expected=data["arm"]["input_expected"]["restored"],
                            plus_observed=data["arm"]["concrete"]["restored"]))
    return dict(chains=chains, repairs=repairs, responses=read(LEGACY/"phase2/ledger.json")["cumulative"])


def phases_3_to_6():
    rescored = rows(DATA / "p3-rescore.csv")
    dual = rows(DATA / "p4-dual.csv")
    query = rows(DATA / "p4-questions.csv")
    switch = rows(DATA / "p5-switch.csv")
    layouts = rows(DATA / "p6-layout.csv")
    retries = rows(DATA / "p6-retry.csv")
    for dataset, key, count in [(rescored, "task model", 288), (dual, "task model", 288),
                                (query, "task model", 72), (switch, "task model start", 144),
                                (layouts, "task model scope layout direction", 648),
                                (retries, "task model scope layout", 432)]:
        unique(dataset, key, count)
        require({r["model"] for r in dataset} == MODELS, key)
    either = {"alternative", "intended"}
    p3 = {}
    calibration = rows(DATA / "p3-calibration.csv")
    unique(calibration, "url", 3)
    p3["issue_calibration"] = dict(
        passes=sum(int(r[a + "_complete"]) for r in calibration for a in "ABC"),
        extra_inputs=sum(int(r["post_hoc_inputs"]) for r in calibration),
        mismatches={a: sum(int(r[a + "_post_hoc_mismatches"]) for r in calibration) for a in "ABC"})
    for name, allowed in (("intended", {"intended"}), ("either", either)):
        p3[name] = contrast((r["task"], r["original"] in allowed, r["clarified"] in allowed)
                            for r in rescored)
    p3["gap"] = contrast((r["task"], r["clarified"] == "alternative", r["original"] == "alternative")
                         for r in rescored)
    p3["exclude_seed_pass"] = contrast(
        (r["task"], r["original"] in either, r["clarified"] in either)
        for r in rescored if r["seed_intended"] == r["seed_alternative"] == "0")

    def both(r, suffix):
        return r["intended_prompt" + suffix] == "intended" and r["alternative_prompt" + suffix] == "alternative"

    p4 = dict(dual=sum(both(r, "") for r in dual), extended=sum(both(r, "_extended") for r in dual),
              extra_inputs=sum({r["task"]: int(r["extra_inputs"]) for r in dual}.values()),
              question_attempts=len(query), hits=sum(r["status"] == "hit" for r in query))
    reminders = rows(DATA / "p4-reminders.csv")
    unique(reminders, "task model direction", 144)
    p4["reminders"] = {k: sum(int(r[k]) for r in reminders)
                       for k in reminders[0] if k.startswith(("general_", "specific_"))}
    for name, rule in (("direct", "a"), ("reflection", "r"), ("ask", "ask"), ("explicit", "explicit")):
        n = 0
        for r in query:
            for target, key in (("intended", "b"), ("alternative", "c")):
                answer = rule
                if rule == "ask":
                    answer = key if r["status"] == "hit" else "r"
                if rule == "explicit":
                    answer = key
                n += r[answer] == target
        p4[name] = n

    p5 = {endpoint: contrast((r["task"], int(r["keep_" + endpoint]), int(r["switch_" + endpoint]))
                             for r in switch) for endpoint in ("complete", "shared_loss", "masked_loss")}
    p5["stale_flags"] = sum(int(r["switch_naive_loss"]) for r in switch)
    p5["stale_flags_when_correct"] = sum(int(r["switch_naive_on_complete"]) for r in switch)
    p5["protected_checks"] = sum(int(r["protected_n"]) for r in switch)
    pairs = defaultdict(dict)
    for r in layouts:
        pairs[r["task"], r["model"], r["scope"], r["direction"]][r["layout"]] = r
    p6 = {}
    for direction in ("original", "mirror"):
        p6[direction] = contrast((t, int(pair["shared"]["fixed_sibling_loss"]),
                                  int(pair["split"]["fixed_sibling_loss"]))
                                 for (t, _, scope, d), pair in pairs.items() if d == direction and scope == "local")
    p6["retry"] = contrast((r["task"], int(r["direct_complete"]), int(r["peers_complete"]))
                           for r in retries)
    p6["triggered"] = sum(int(r["triggered"]) for r in retries)
    p6["stale"] = sum(r["stale"] == "1" for r in retries)
    gates = rows(DATA / "p6-filter.csv")
    unique(gates, "task scope model layout", 432)
    p6["filters"] = {rule: {k: sum(int(r[k]) * int(r[rule]) for r in gates) for k in ("complete", "loss")}
                     for rule in ("direct", "keep_all", "own", "peers", "oracle")}
    transfer = rows(DATA / "p6-transfer.csv")
    unique(transfer, "task model arm", 108)
    p6["transfer"] = {a: {k: sum(int(r[k]) for r in transfer if r["arm"] == a)
                          for k in ("official_complete", "combined_complete", "combined_retained_loss")}
                      for a in ("direct", "review", "old")}
    return {"phase3": p3, "phase4": p4, "phase5": p5, "phase6": p6}
