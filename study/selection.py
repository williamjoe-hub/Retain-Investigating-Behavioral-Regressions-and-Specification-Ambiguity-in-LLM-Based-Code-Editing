"""Replay decisions from visible tests alone. No test roles or held-out results enter here."""
from collections import Counter
from fractions import Fraction
from itertools import product

CONSTRUCTED = ("plain-shared", "minimal", "review", "plain-split")
HISTORY = ("direct", "minimal", "review", "alternative")
RETRIES = ("neutral", "case", "trace")
CELLS = tuple("".join(bits) for bits in product("01", repeat=3))


def distance(a, b):
    a, b = set(a), set(b)
    return Fraction(len(a ^ b), max(1, len(a | b)))


def select(pool):
    arms = HISTORY if pool["scope"] == "history" else CONSTRUCTED
    data = pool["candidates"]
    anchor, *checks = pool["paths"]
    if set(data) != set(arms) or not 1 <= len(checks) <= 10:
        raise ValueError("Invalid pool")
    retries = pool.get("retries", {})
    for obs in [*data.values(), *retries.values()]:
        if len(obs) != len(checks) + 1 or obs[0] not in (0, 1):
            raise ValueError("Invalid observation count or acceptance flag")
        if any(type(v) != int or v < -1 for v in obs):
            raise ValueError("Invalid observed value")
    # Position zero is acceptance. Old tests use 0 for an old match, -1 for
    # no vote and positive IDs for distinct non-old returns at a given input.
    weights = [distance(anchor, path) for path in checks]
    votes = [Counter(data[arm][i + 1] for arm in arms if data[arm][i + 1] > 0)
             for i in range(len(checks))]
    exempt = {i for i, counts in enumerate(votes) if max(counts.values(), default=0) >= 3}

    def failed(obs):
        return {i for i, value in enumerate(obs[1:]) if value != 0}

    def rank(obs, code):
        priority, vote, trace = code
        wrong = failed(obs)
        base = len(wrong - exempt) if vote == "1" else len(wrong)
        cost = base + (sum(weights[i] for i in wrong) if trace == "1" else 0)
        return (int(not obs[0]) if priority == "1" else 0, cost)

    # min returns the first arm on ties. 000 still charges one per failed old check.
    cells = {code: min(arms, key=lambda a: rank(data[a], code)) for code in CELLS}
    picks = {
        "direct": arms[0],
        "acceptance": next((a for a in arms if data[a][0]), arms[0]),
        "keep_all": cells["100"],
        "guard": cells["111"],
    }
    for variant in ("own", "peers"):
        if variant in pool:
            ignore = set(pool[variant])
            if not ignore <= set(range(len(checks))):
                raise ValueError("Invalid judge positions")
            picks[variant] = min(arms, key=lambda a: (not data[a][0], len(failed(data[a]) - ignore)))
    if arms == HISTORY:
        if retries:
            raise ValueError("No historical retries were collected")
        return picks, cells, None
    selected = data[picks["guard"]]
    trigger = None
    if not selected[0]:
        trigger = "acceptance"
    elif any(all(data[a][i + 1] == 0 for a in arms if a != picks["guard"]) for i in failed(selected)):
        trigger = "supported"
    if set(retries) != (set(RETRIES) if trigger else set()):
        raise ValueError("Inconsistent retry trigger")
    for name in RETRIES:
        picks[name + "_raw"] = name if trigger else picks["guard"]
        use = False
        if trigger:
            proposed = retries[name]
            broken = failed(proposed) - failed(selected) - exempt
            use = rank(proposed, "111") < rank(selected, "111") and not broken
        picks[name + "_checked"] = name if use else picks["guard"]
    return picks, cells, trigger
