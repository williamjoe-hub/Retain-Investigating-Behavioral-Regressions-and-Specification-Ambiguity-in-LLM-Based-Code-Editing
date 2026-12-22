"""Read-only audit of Retain phase 2 exports. Run with python -B p2_audit.py.

The input boundary is the published JSON. No guest, project modules or model
responses are loaded. We trust the per-check pass lists, trace-derived ranking
order, error names and generation metadata. Replay separately to verify those.
For a last turn without a repair row, only aggregate constraints on passes can
be checked. Block B does not export the token counts for edits 2 through 4.
"""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from itertools import product
import json
from math import comb
from pathlib import Path
from random import Random
from statistics import median
import sys


ROOT = Path(__file__).resolve().parent
OUT = "results/phase2/"
MODELS = ("4b", "7b", "8b", "9b", "14b", "phi")
DOMAINS = ("text", "numbers", "events")
FAMILIES = ("mapping", "index", "boundary", "missing", "tie")
FIRST = ("original", "clarified")
CATEGORIES = ("prior_loss", "intended", "alternative", "neither")
REUSED = {"generic", "input_only", "concrete"}
# Field memberships are specified directly, independently of arm order.
PRESENT = {
    "input": {"input_only", "input_expected", "input_observed", "concrete"},
    "expected": {"expected", "input_expected", "observed_expected", "concrete"},
    "observed": {"observed", "observed_expected", "input_observed", "concrete"},
}
CELLS = set.union(*PRESENT.values(), {"generic"})
ARMS = CELLS | {"kind", "types", "neutral"}
CONTRASTS = (
    ("concrete", "input_expected"), ("concrete", "input_observed"),
    ("observed", "kind"), ("observed", "types"), ("concrete", "neutral"),
    ("concrete", "generic"), ("neutral", "generic"), ("observed", "generic"),
)
EXTRA = (("clarification", "generic"), ("concrete", "clarification"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(items):
    result = {}
    for k, v in items:
        require(k not in result, f"Duplicate JSON key {k!r}")
        result[k] = v
    return result


def read(path):
    return json.loads((ROOT / path).read_bytes(), object_pairs_hook=unique,
                      parse_constant=lambda x: require(False, f"Non-finite value {x}"))


def canonical(x):
    return json.dumps(x, sort_keys=True, allow_nan=False)


def check(got, expected, at):
    if type(got) is type(expected):
        if isinstance(expected, dict):
            check(set(got), set(expected), at + ".keys")
            for k, v in expected.items():
                check(got[k], v, f"{at}.{k}")
            return
        if isinstance(expected, list):
            check(len(got), len(expected), at + ".length")
            for i, v in enumerate(expected):
                check(got[i], v, f"{at}[{i}]")
            return
        if got == expected:
            return
    if isinstance(got, set) and isinstance(expected, set):
        raise ValueError(f"{at} missing {str(expected-got)[:160]}, extra {str(got-expected)[:160]}")
    raise ValueError(f"{at} expected {str(expected)[:160]}, found {str(got)[:160]}")


def fields(record, at, **expected):
    for key, val in expected.items():
        require(key in record, f"{at} lacks {key}")
        check(record[key], val, f"{at}.{key}")


def index(rows, columns, at, keys=None):
    out = {}
    for r in rows:
        key = tuple(r[c] for c in columns)
        require(key not in out, f"{at} duplicate {key}")
        if "turn" in columns:
            require(type(r["turn"]) is int, f"{at} invalid turn {key}")
        out[key] = r
    if keys is not None:
        check(set(out), set(keys), at)
    return out


def labels(t, j, only=False):
    return [f"{b}.{i:02}" for b in range(j if only else 0, j+1)
            for i in range(1, len(t["tests"][b])+1)]


def label_set(seq, universe, at):
    require(type(seq) is list and len(seq) == len(set(seq)) and set(seq) <= set(universe),
            f"{at} invalid, repeated or unknown labels")
    return set(seq)


def suite(fresh):
    ts = (read("data/phase2/tasks.json") if fresh else
          read("data/tasks.json") + read("data/holdout.json"))
    idx = {t["id"]: t for t in ts}
    check([len(ts), len(idx)], [60, 60] if fresh else [40, 40], "suite size")
    if fresh:
        check(dict(Counter((t["domain"], t["family"]) for t in ts)),
              dict.fromkeys(product(DOMAINS, FAMILIES), 4), "task balance")
    for tid, t in idx.items():
        check([len(t["steps"]), len(t["tests"])], [4, 5], tid)
        if fresh:
            note = t["clarification"]
            require(note.strip() and note not in t["steps"][0], f"clarification {tid}")
        args_seen = set()
        for j, group in enumerate(t["tests"]):
            require(len(group) >= (6 if j else 12), f"{tid} insufficient tests at {j}")
            for args, answer in group:
                key = canonical(args)
                require(isinstance(args, list) and key not in args_seen, f"{tid} repeated/invalid input")
                args_seen.add(key)
    return idx


@lru_cache(maxsize=24)
def draws(n):
    # Cache only the sampled task indices. Reuse these for equally sized sets.
    rand = Random(2027)
    return [bytes(rand.randrange(n) for _ in range(n)) for _ in range(10000)]


def bootstrap(clusters):
    # Include a block once per draw, with all its rows, including repeated models.
    sums = [sum(clusters[k]) for k in sorted(clusters)]
    sizes = [len(clusters[k]) for k in sorted(clusters)]
    estimates = []
    for ids in draws(len(sizes)):
        n = sum(map(sizes.__getitem__, ids))
        if n:
            estimates.append(100 * sum(map(sums.__getitem__, ids)) / n)
    estimates.sort()
    last = len(estimates)-1
    return [round(estimates[i], 3) for i in (last//40, last*39//40)], len(estimates)


def effect(rows, deltas):
    if not rows:
        return None
    clusters = defaultdict(list)
    for r, d in zip(rows, deltas, strict=True):
        clusters[r["task"]].append(d)
    return dict(n=len(rows), tasks=len(clusters), delta_pp=round(100*sum(deltas)/len(rows), 3),
                ci95_pp=bootstrap(clusters)[0] if len(clusters) > 1 else None)


def compare(rows, left, right, field="restored"):
    if not rows:
        return None
    diff = [r["arms"][left][field] - r["arms"][right][field] for r in rows]
    return dict(**effect(rows, diff), left=left, right=right, field=field,
                higher=diff.count(1), lower=diff.count(-1), ties=diff.count(0))


def factorial(rows):
    successes = [{k for k in CELLS if r["arms"][k]["restored"]} for r in rows]
    return {field: effect(rows, [(len(s & present) - len(s - present))/4 for s in successes])
            for field, present in PRESENT.items()}


def split(rows, field, names, fn):
    return {k: fn([r for r in rows if r[field] == k]) for k in names}


def sizes(rows):
    return dict(n=len(rows), tasks=len({r["task"] for r in rows}))


def check_passes(r, passed, universe, at, *, tokens=False):
    require(type(r["runnable"]) is bool and r["stop"] in ("length", "stop"), at + " invalid status")
    require(type(r["capped"]) is int and 0 <= r["capped"] <= len(universe)-len(passed),
            at + " invalid cap count")
    require(r["runnable"] or not (passed or r["capped"]), at + " unrunnable yet passed/capped")
    if tokens:
        for k in ("tokens", "prompt_tokens"):
            require(type(r[k]) is int and r[k] >= 0, at + " invalid token count")


def check_edit(r, t, after, prior_caps, at):
    j = r["turn"]
    old, new = set(labels(t, j-1)), set(labels(t, j, True))
    prior = label_set(r["prior_pass"], old, at)
    lost = label_set(r["lost"], prior, at)
    if j == 1:
        check(prior, old, at + " seed")
    require(type(r["new_fail"]) is int and 0 <= r["new_fail"] <= len(new), at + " new failures")
    fields(r, at, infra=False, cap_pair=bool(prior_caps or r["capped"]), eligible=len(prior),
           new=len(new), new_ok=r["new_fail"] == 0, regressed=bool(lost),
           silent=bool(lost) and not r["new_fail"])
    if after is not None:
        actual = label_set(after, old | new, at)
        check(lost, prior-actual, at + " lost")
        fields(r, at, new_fail=len(new-actual), clean=(old | new) == actual)
        check_passes(r, actual, old | new, at)
    else:
        # No successor to expose recoveries of earlier failures on turn four.
        minimum = len(prior-lost) + len(new)-r["new_fail"]
        check_passes(r, range(minimum), old | new, at)
        require(type(r["clean"]) is bool, at + " missing clean flag")
        if r["clean"] or prior == old:
            fields(r, at, clean=not (lost or r["new_fail"] or r["capped"]))
    picks = r["picks"]
    check(set(picks), {"recent", "impact", "diverse"}, at + " policies")
    order = sorted(prior, key=lambda k: (-int(k.split(".")[0]), int(k.split(".")[1])))
    check(picks["recent"], order[:10], at + " recent")
    for seq in picks.values():
        check(len(label_set(seq, prior, at)), min(10, len(prior)), at + " picks")
    hits = {}
    for b in (1, 3, 5, 10):
        k = min(b, len(prior))
        score = {p: int(bool(lost.intersection(seq[:b]))) for p, seq in picks.items()}
        score["all"] = int(bool(lost))
        score["random"] = 1 - comb(len(prior-lost), k) / comb(len(prior), k)
        hits[str(b)] = score
    check(r["hit"], hits, at + " hit")


def edits(tasks, fresh):
    source = OUT + "edits/" if fresh else "results/all/"
    rows = read(source + "transitions.json")
    table = index(rows, ("task", "model", "turn"), source, product(tasks, MODELS, range(1, 5)))
    for (tid, m, j), r in table.items():
        after = table[tid, m, j+1]["prior_pass"] if j < 4 else None
        previous = table[tid, m, j-1]["capped"] if j > 1 else 0
        check_edit(r, tasks[tid], after, previous, f"{source}{tid}/{m}/{j}")
    if fresh:
        check(read(source + "summary.json"), edit_summary(rows), source + "summary")
    return table


def select(table, fresh):
    eligible = {}
    for key, r in table.items():
        if r["runnable"] and not r["infra"] and not r["cap_pair"]:
            for k in r["picks"]["diverse"][:3]:
                if k in r["lost"]:
                    eligible[key] = k
                    break
    if not fresh:
        return eligible, len(eligible)
    def priority(key):
        tid, model, j = key
        return j, sha256(f"2027|{tid}|{model}".encode()).digest()
    chosen = {}
    for key in sorted(eligible, key=priority):
        chosen.setdefault(key[0], key)
    return {key: eligible[key] for key in chosen.values()}, len(eligible)


def edit_summary(rows):
    def counts(group):
        return dict(edits=len(group), infrastructure=0, truncated=sum(r["stop"] == "length" for r in group),
                    invalid=sum(not r["runnable"] for r in group), eligible=sum(bool(r["prior_pass"]) for r in group),
                    capped_checks=sum(r["capped"] for r in group), capped_pairs=sum(r["cap_pair"] for r in group),
                    prior=sum(len(r["prior_pass"]) for r in group), lost=sum(len(r["lost"]) for r in group),
                    introduced=sum(r["new"] for r in group), newpass=sum(r["new"]-r["new_fail"] for r in group),
                    **{k: sum(r[k] for r in group) for k in ("regressed", "silent", "new_ok", "clean")})
    budgets = ("1", "3", "5", "10")
    def curve(group):
        result = {}
        for flag in ("regressed", "silent"):
            sub = [r for r in group if r[flag]]
            sums = {b: {k: round(sum(r["hit"][b][k] for r in sub), 6)
                        for k in ("all", "recent", "impact", "random", "diverse")} for b in budgets}
            result[flag] = dict(n=len(sub), budgets=sums)
        return result
    def detection(baseline):
        groups = {r["task"]: [] for r in rows}
        for r in rows:
            if r["lost"]:
                h = r["hit"]["3"]
                groups[r["task"]].append(h["diverse"]-h[baseline])
        n = sum(map(len, groups.values()))
        if not n:
            return None
        ci, reps = bootstrap(groups)
        return dict(method="diverse", baseline=baseline, budget=3, condition="regressed",
                    delta_pp=round(100 * sum(sum(groups[k]) for k in sorted(groups))/n, 3),
                    ci95_pp=ci, replicates=reps, clusters=len(groups),
                    affected_clusters=sum(map(bool, groups.values())))
    uncapped = [r for r in rows if not r["cap_pair"]]
    return dict(total=counts(rows), models=split(rows, "model", MODELS, counts),
                turns={str(j): counts([r for r in rows if r["turn"] == j]) for j in range(1, 5)},
                detection=curve(rows), bias_check=curve([r for r in rows if r["runnable"]]),
                without_caps=counts(uncapped), without_caps_curve=curve(uncapped),
                cost={b: sum(min(len(r["prior_pass"]), int(b)) for r in rows) for b in budgets},
                paired=[detection(k) for k in ("random", "recent", "impact")],
                affected=dict(Counter(r["task"] for r in rows if r["lost"])))


def repair_metrics(rows, arm):
    aa = [r["arms"][arm] for r in rows]
    flags = ("restored", "target", "clean", "collateral", "partial", "runnable", "truncated")
    return dict(n=len(aa), **{k: sum(a[k] for a in aa) for k in flags},
                dropped_checks=sum(len(a["dropped"]) for a in aa),
                recovered_checks=sum(len(a["recovered"]) for a in aa),
                capped_checks=sum(a["capped"] for a in aa),
                prompt_tokens=sum(a["prompt_tokens"] for a in aa),
                median_prompt_tokens=median(a["prompt_tokens"] for a in aa) if aa else None,
                completion_tokens=sum(a["tokens"] for a in aa))


def check_repair(arm, labels_all, before, lost, target, at):
    passed = label_set(arm["passed"], labels_all, at)
    check_passes(arm, passed, labels_all, at, tokens=True)
    dropped, remaining = before-passed, lost-passed
    restored = not (remaining or dropped)
    fields(arm, at, recovered=sorted(lost-remaining), dropped=sorted(dropped),
           restored=restored, target=target in passed, partial=target in passed and not restored,
           collateral=bool(dropped), clean=len(passed) == len(labels_all),
           truncated=arm["stop"] == "length")


def repairs(tasks, table, fresh):
    name = "transfer" if fresh else "feedback"
    chosen, n = select(table, fresh)
    ids = ("task", "model", "turn")
    if not fresh:
        check(n, 126, "A selection count")
        old = index(read("results/feedback/triples.json"), ids, "reused", chosen)
    rows = read(OUT + name + "/cases.json")
    arms = ARMS | ({"clarification"} if fresh else set())
    for key, r in index(rows, ids, name, chosen).items():
        tid, m, j = key
        at = f"{name}/{tid}/{m}/{j}"
        t, edit = tasks[tid], table[key]
        failure = r["failure"]
        require(isinstance(failure, str) and failure.strip(), at + " failure")
        group = {"incorrect return value": "wrong_return", "AttributeError": "attribute"}.get(
            failure, "other_exception")
        fields(r, at, family=t.get("family"), failure_group=group, lost=edit["lost"],
               target_id=chosen[key], all_labels=labels(t, j))
        check(set(r["arms"]), arms, at + " arms")
        check_edit(edit, t, r["previous_passes"], 0, at)
        if j < 4:
            check(set(r["previous_passes"]), set(table[tid, m, j+1]["prior_pass"]), at + " before")
        before, lost = set(r["previous_passes"]), set(r["lost"])
        if not fresh:
            fields(old[key], at, lost=r["lost"], target_id=chosen[key], silent=edit["silent"], infra=False)
        for k, a in r["arms"].items():
            check_repair(a, r["all_labels"], before, lost, chosen[key], at + "/" + k)
            if not fresh and k in REUSED:
                shared = ("restored", "target", "clean", "partial", "collateral",
                          "recovered", "dropped", "runnable", "stop")
                fields(old[key][k], at + "/reuse/" + k, lines_exceeded=a["capped"],
                       **{field: a[field] for field in shared})

    def subset(rr):
        return dict(**sizes(rr), restored={k: sum(r["arms"][k]["restored"] for r in rr) for k in arms})
    def failure_stats(rr):
        info = subset(rr)
        if rr:
            info.update(full_minus_IE=compare(rr, "concrete", "input_expected"),
                        full_minus_generic=compare(rr, "concrete", "generic"))
        return info
    comparisons = CONTRASTS + (EXTRA if fresh else ())
    primary = "concrete_minus_input_expected"
    expected = dict(**sizes(rows), conditions=len(arms), primary=primary,
                    arm={k: repair_metrics(rows, k) for k in arms}, factorial=factorial(rows),
                    paired={f"{a}_minus_{b}": compare(rows, a, b) for a, b in comparisons},
                    error_count=dict(Counter(r["failure"] for r in rows)),
                    by_failure=split(rows, "failure_group", ("wrong_return", "attribute", "other_exception"),
                                     failure_stats),
                    by_model=split(rows, "model", {r["model"] for r in rows}, subset))
    if fresh:
        expected.update(eligible_edits=n, unrepresented_tasks=sorted(set(tasks)-{k[0] for k in chosen}),
                        by_family=split(rows, "family", FAMILIES, subset))
    else:
        # The protocol mentions 16 dictionary errors. A class name alone does
        # not identify the object whose attribute was accessed.
        require(expected["by_failure"]["attribute"]["n"] >= 16, "A lacks the 16 known attribute cases")
    check(read(OUT + name + "/summary.json"), expected, name + " summary")
    print(name, "eligible edits", n, "primary", expected["paired"][primary], flush=True)
    return rows


def conventions(tasks, table):
    rows = read(OUT + "conventions/cases.json")
    paired = index(rows, ("task", "model"), "B", product(tasks, MODELS))
    flags = ("clean", "new_ok", "regressed", "silent")
    for (tid, m), r in paired.items():
        t, at = tasks[tid], f"B/{tid}/{m}"
        old, new = set(labels(t, 0)), set(labels(t, 1, True))
        fields(r, at, family=t["family"], domain=t["domain"], new=len(new))
        check(set(r["arms"]), set(FIRST), at)
        for k, a in r["arms"].items():
            passed = label_set(a["passed"], old | new, at)
            check_passes(a, passed, old | new, at, tokens=True)
            lost = old-passed
            fields(a, at + "/" + k, lost=sorted(lost), new_pass=len(new & passed),
                   clean=(old | new) == passed, new_ok=new <= passed, regressed=bool(lost),
                   silent=bool(lost) and new <= passed)
        a = r["arms"]["original"]
        check(set(a["passed"]), set(table[tid, m, 2]["prior_pass"]), at + " pass continuity")
        fields(table[tid, m, 1], at, **{k: a[k] for k in flags + ("lost", "runnable", "stop", "capped")})

    def summary(rr, detailed=True):
        out = dict(**sizes(rr), added_checks=sum(r["new"] for r in rr))
        for k in FIRST:
            aa = [r["arms"][k] for r in rr]
            out[k] = dict(**{f: sum(a[f] for a in aa) for f in flags},
                          prior_lost=sum(len(a["lost"]) for a in aa), new_pass=sum(a["new_pass"] for a in aa),
                          invalid=sum(not a["runnable"] for a in aa),
                          truncated=sum(a["stop"] == "length" for a in aa),
                          capped_checks=sum(a["capped"] for a in aa))
        out["paired"] = {f: compare(rr, "clarified", "original", f)
                         for f in (flags if detailed else ("clean",))}
        return out
    expected = dict(primary="clean", all=summary(rows), by_family=split(rows, "family", FAMILIES, summary),
                    by_model=split(rows, "model", MODELS, lambda rr: summary(rr, False)),
                    by_domain=split(rows, "domain", DOMAINS, lambda rr: summary(rr, False)),
                    checks=dict(seed=sum(len(labels(t, 0)) for t in tasks.values()),
                                unique=sum(len(labels(t, 4)) for t in tasks.values())))
    check(read(OUT + "conventions/summary.json"), expected, "conventions summary")
    print("conventions primary", expected["all"]["paired"]["clean"], flush=True)
    return paired


def check_alternative(a, first, universe, changed, at):
    before = set(first["passed"])
    after = label_set(a["alternative_passed"], universe, at)
    check(before-changed, after-changed, at + " unchanged tests")
    require(not (before & after & changed), at + " incompatible answers both passed")
    intended, alternative = before == universe, after == universe
    category = ("prior_loss" if first["lost"] else "intended" if intended else
                "alternative" if alternative else "neither")
    fields(a, at, intended=intended, alternative=alternative, either=intended or alternative,
           category=category)


def alternatives(tasks, first):
    alt = read("data/phase2/alternatives.json")
    check(set(alt), {tid for tid, t in tasks.items() if t["family"] != "mapping"}, "alternative tasks")
    changed = {}
    for tid, note in alt.items():
        t = tasks[tid]
        require(note["convention"].strip(), f"missing convention {tid}")
        diffs = [i for i, (v, (_, base)) in enumerate(zip(note["expected"], t["tests"][1], strict=True), 1)
                 if canonical(v) != canonical(base)]
        require(diffs, f"no discriminating tests {tid}")
        check(note["differing"], diffs, f"{tid} distinguishing tests")
        changed[tid] = {f"1.{i:02}" for i in diffs}
    rows = read(OUT + "alternatives/cases.json")
    pairs = index(rows, ("task", "model"), "alternatives", product(alt, MODELS))
    for (tid, m), r in pairs.items():
        at = f"alternatives/{tid}/{m}"
        fields(r, at, family=tasks[tid]["family"])
        check(set(r["arms"]), set(FIRST), at)
        for k, a in r["arms"].items():
            check_alternative(a, first[tid, m]["arms"][k], set(labels(tasks[tid], 1)),
                              changed[tid], at + "/" + k)

    def summary(rr):
        cross = {c: Counter() for c in CATEGORIES}
        for r in rr:
            x, y = (r["arms"][k]["category"] for k in FIRST)
            cross[x][y] += 1
        counts = {"original": {x: sum(cross[x].values()) for x in CATEGORIES},
                  "clarified": {y: sum(row[y] for row in cross.values()) for y in CATEGORIES}}
        for data in counts.values():
            data["either"] = data["intended"] + data["alternative"]
        return dict(**sizes(rr), counts=counts, transitions={k: dict(v) for k, v in cross.items()},
                    paired={k: compare(rr, "clarified", "original", k) for k in ("intended", "either")})
    expected = dict(all=summary(rows), by_family=split(rows, "family", set(FAMILIES)-{"mapping"}, summary))
    check(read(OUT + "alternatives/summary.json"), expected, "alternatives summary")
    print("alternatives", len(alt), "tasks,", sum(map(len, changed.values())),
          "discriminators", expected["all"]["paired"], flush=True)


def ledger(a, b, first, c):
    data = read(OUT + "ledger.json")
    groups = {k: defaultdict(list) for k in ("A", "AX", "B", "C")}
    for r in a:
        for k, obs in r["arms"].items():
            if k not in REUSED:
                groups["AX" if k == "observed_expected" else "A"][r["model"]].append(obs)
    for r in b.values():
        if r["turn"] > 1:
            groups["B"][r["model"]].append(r)
    for r in first.values():
        groups["B"][r["model"]].extend(r["arms"].values())
    for r in c:
        groups["C"][r["model"]].extend(r["arms"].values())
    check(set(data["blocks"]), set(groups), "ledger blocks")
    totals = Counter()
    for k, models in groups.items():
        block = data["blocks"][k]
        check(set(block["by_model"]), set(models), "ledger models " + k)
        counters = Counter()
        for model, obs in models.items():
            at = f"ledger {k}/{model}"
            info = block["by_model"][model]
            fields(info, at, answers=len(obs), truncated=sum(x["stop"] == "length" for x in obs))
            for key, source in (("prompt_tokens", "prompt_tokens"), ("completion_tokens", "tokens")):
                exported = sum(x.get(source, 0) for x in obs)
                require(type(info[key]) is int, at + " invalid token total")
                if k == "B":
                    require(info[key] >= exported, at + " token count below first-edit subtotal")
                else:
                    check(info[key], exported, at + " " + key)
            counters.update(info)
        fields(block, "ledger " + k, **counters)
        totals.update(counters)
    fresh = 882 + 126 + 1800 + 12*len(c)
    check(totals["answers"], fresh, "ledger new answers")
    fields(data, "ledger", phase2_new=fresh, phase1=1428, reused=378,
           cumulative=1428+fresh, distinct_tasks=100, new_prompt_tokens=totals["prompt_tokens"],
           new_completion_tokens=totals["completion_tokens"],
           suite=sha256((ROOT / "data/phase2/tasks.json").read_bytes()).hexdigest())
    print("ledger", fresh, "new answers, 378 reused")


def audit(only_a):
    old = suite(False)
    a = repairs(old, edits(old, False), False)
    if not only_a:
        tasks = suite(True)
        require(not set(tasks).intersection(old), "repeated task ID")
        check(len({t["base"] for t in [*tasks.values(), *old.values()]}), 100, "distinct base tasks")
        b = edits(tasks, True)
        first = conventions(tasks, b)
        alternatives(tasks, first)
        c = repairs(tasks, b, True)
        ledger(a, b, first, c)
    print("PASS phase 2 JSON audit", "A only" if only_a else "A/B/C")


def self_test():
    def reject(fn, *args):
        try:
            fn(*args)
        except ValueError:
            return
        raise ValueError(f"Failed to reject invalid {fn.__name__} input")

    check(effect([], []), None, "empty")
    check(effect([dict(task="x")], [0.25]), dict(n=1, tasks=1, delta_pp=25.0, ci95_pp=None), "single")
    check(effect([dict(task=k) for k in "aab"], [1, 0, -1]),
          dict(n=3, tasks=2, delta_pp=0.0, ci95_pp=[-100.0, 50.0]), "unequal cluster sizes")
    effects = factorial([dict(task="x", arms={k: dict(restored=k == "observed_expected") for k in CELLS})])
    check({k: v["delta_pp"] for k, v in effects.items()},
          {"input": -25.0, "expected": 25.0, "observed": 25.0}, "eight cells")

    row = dict(runnable=True, infra=False, cap_pair=False, lost=["b", "a"], picks={"diverse": ["a", "b"]})
    table = {("x", "q", 3): row, ("x", "r", 2): row, ("x", "s", 2): row,
             ("x", "s", 1): dict(row, cap_pair=True),
             ("y", "t", 1): dict(row, picks={"diverse": ["c", "d", "e", "a"]})}
    chosen, count = select(table, True)
    check(count, 3, "eligible")
    check(chosen, {("x", "s", 2): "a"}, "early turn and model tie")

    outcome = dict(passed=["a", "b"], recovered=["a"], dropped=["d"], collateral=True, capped=0,
                   runnable=True, target=True, partial=True, restored=False, clean=False,
                   stop="stop", truncated=False, tokens=5, prompt_tokens=10)
    args = ({"a", "b", "d"}, {"b", "d"}, {"a"}, "a", "repair")
    check_repair(outcome, *args)
    reject(check_repair, dict(outcome, restored=True), *args)
    reject(check_repair, dict(outcome, passed=["a", "b", "a"]), *args)
    alt = dict(category="neither", intended=False, alternative=False, either=False, alternative_passed=["s", "b"])
    args = (dict(passed=["s", "a"], lost=[]), {"s", "a", "b"}, {"a", "b"}, "alternatives")
    check_alternative(alt, *args)
    reject(check_alternative, dict(alt, either=True), *args)
    reject(check_alternative, dict(alt, alternative_passed=["b"]), *args)
    reject(check_alternative, dict(alt, alternative_passed=["s", "a"]), *args)
    reject(check, 1, True, "strict bool")
    print("PASS synthetic audit checks")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--only-a", action="store_true", help="check only the 126 previous repair cases")
    mode.add_argument("--self-test", action="store_true", help="run in-memory synthetic checks only")
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
        else:
            audit(args.only_a)
    except (ValueError, KeyError, TypeError, IndexError, OSError, AttributeError) as exc:
        print(f"FAIL phase 2 JSON audit: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
