"""Alternative conventions for the first-edit inputs of 16 Phase 2 numeric tasks.

These independent calculations are scoped to the first new test group only.
They illustrate one plausible alternative, not all defensible interpretations.
The four dotted-option tasks concern input representation and are excluded.
"""


NOTES = {
    "n2-ledger": "Interpret a supplied start as a zero-based offset into the transactions.",
    "n2-trip": "Treat b as the exclusive stop of the zero-based slice.",
    "n2-histogram": "Label the lowest bin 1 and number the remaining bins consecutively.",
    "n2-deal": "Number players from zero in their original order when interpreting start.",
    "n2-sessions": "Start a new session when the time gap reaches or exceeds the threshold.",
    "n2-polls": "Turnout must strictly exceed the quorum threshold.",
    "n2-freight": "Apply the surcharge only above the weight threshold.",
    "n2-drawdown": "Report a fall when it reaches or exceeds the trigger.",
    "n2-batch-middle": "Substitute zero for a batch with no remaining measurements.",
    "n2-basket": "Use a nominal unit price of one for each product without a listed price.",
    "n2-carry": "Initialize the carry value to zero before the first actual reading.",
    "n2-smallest-gap": "Use -1 as the missing marker because every valid difference is nonnegative.",
    "n2-factor": "When two layouts tie for the smallest column difference, choose fewer columns.",
    "n2-window-sum": "Choose the earliest window attaining the optimum.",
    "n2-quantize": "On a halfway tie choose the larger grid value, rounding toward positive infinity.",
    "n2-shares": "Resolve equal fractional remainders in favor of later input positions first.",
}


def alt(task, args):
    """Compute a full alternative output without consulting stored expectations."""
    name = task["id"]
    x, *other, options = args
    if name == "n2-ledger":
        kept = x[options["start"]:]
        return [sum(kept[:i+1]) for i in range(len(kept))]
    if name == "n2-trip":
        a, b = options["section"]
        return sum(abs(x[i] - x[i-1]) for i in range(a+1, b))
    if name == "n2-histogram":
        width, = other
        indices = [1 + v // width for v in x]
        return [[n, indices.count(n)] for n in range(1, max(indices, default=0) + 1)]
    if name == "n2-deal":
        players, = other
        return [sum(x[(p - options["start"]) % players::players]) for p in range(players)]
    if name == "n2-sessions":
        if not x:
            return []
        cuts = [0] + [i for i in range(1, len(x)) if x[i]-x[i-1] >= options["gap"]] + [len(x)]
        return [x[b-1] - x[a] for a, b in zip(cuts, cuts[1:])]
    if name == "n2-polls":
        return [y > n and y+n > options["quorum"] for y, n in x]
    if name == "n2-freight":
        return sum(x) + 5 * sum(w > options["heavy"] for w in x)
    if name == "n2-drawdown":
        falls = [max(x[:i+1]) - v for i, v in enumerate(x)]
        return [d for d in falls if d >= options["trigger"]]
    if name == "n2-batch-middle":
        rows = [sorted(v for v in batch if v != options["ignore"]) for batch in x]
        return [row[(len(row)-1)//2] if row else 0 for row in rows]
    if name == "n2-basket":
        prices, = other
        return [[item, x.count(item) * prices.get(item, 1)] for item in dict.fromkeys(x)]
    if name == "n2-carry":
        filled = []
        for value in x:
            filled.append(value if value is not None else filled[-1] if filled else 0)
        return filled
    if name == "n2-smallest-gap":
        ordered = sorted(set(x))
        return min((b - a for a, b in zip(ordered, ordered[1:])), default=-1)
    if name == "n2-factor":
        target, = other
        cols = min((d for d in range(1, x + 1) if x % d == 0), key=lambda d: abs(d - target))
        return [cols, x // cols]
    if name == "n2-window-sum":
        width, = other
        totals = [sum(x[i:i+width]) for i in range(len(x)-width+1)]
        return [max(totals), totals.index(max(totals))]
    if name == "n2-quantize":
        unit, = other
        return [((2*v + unit) // (2*unit)) * unit for v in x]
    if name == "n2-shares":
        units, = other
        total = sum(x)
        shares = [w * units // total for w in x]
        # Compare integer numerators because all fractional parts share a denominator.
        ranked = sorted(((w * units % total, i) for i, w in enumerate(x)), reverse=True)
        for _, i in ranked[:units-sum(shares)]:
            shares[i] += 1
        return shares
    raise ValueError(f"No numeric alternative for {name!r}")
