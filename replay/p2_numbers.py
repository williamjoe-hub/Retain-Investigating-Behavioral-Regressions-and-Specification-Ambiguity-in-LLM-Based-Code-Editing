"""Twenty additive, integer-only task chains for the Phase 2 extension.

Each first edit omits one convention. The separate clarification fixes that
convention without disclosing any case. Every subsequent option is opt-in.
Keep ref and tests outside model prompts. The generators use no sampled data.
"""

from copy import deepcopy
from inspect import getsource
import json


TASKS = []


def _b(options, *inputs):
    """Tuples group positional arguments. A list by itself is one argument."""
    return [deepcopy([*(x if isinstance(x, tuple) else (x,)), options]) for x in inputs]


def _task(name, family, base, clarification, seed, changes, oracle, rounds):
    assert len(rounds) == 5 and len(changes) == 4
    assert len({key for key, _ in changes}) == 4
    source = getsource(oracle).replace("def " + oracle.__name__ + "(", "def solve(", 1)
    tests, seen, allowed = [], set(), set()
    for i, group in enumerate(rounds):
        if i:
            option = changes[i - 1][0]
            allowed.add(option)
        assert len(group) >= (6 if i else 12), (name, i)
        tests.append([])
        for args in group:
            assert set(args[-1]) <= allowed and (not i or option in args[-1])
            identity = json.dumps(args, sort_keys=True, allow_nan=False)
            assert identity not in seen, (name, args)
            seen.add(identity)
            answer = oracle(*deepcopy(args))
            tests[-1].append([args, answer])
    initial = "The argument opts is initially empty." if family == "mapping" else "Initially opts is {}."
    TASKS.append(dict(id="n2-" + name, family=family, base=base + " " + initial +
                      " Omitted options leave prior behavior unchanged.",
                      clarification=clarification, seed=seed,
                      steps=[text for _, text in changes], tests=tests, ref=source))


# Family 1. The first option uses a dotted shorthand whose representation is clarified.


def _changes(xs, opts):
    gap = opts.get("lag", 1)
    out = []
    for i in range(gap, len(xs)):
        d = xs[i] - xs[i-gap]
        if opts.get("absolute"):
            d = abs(d)
        if opts.get("rising") and d <= 0:
            continue
        if "clip" in opts:
            d = min(opts["clip"], max(-opts["clip"], d))
        out.append(d)
    return out


_task(
    "changes", "mapping",
    "Given a list xs of signed integers, return all adjacent differences (later minus earlier) "
    "in input order. Fewer than two values gives an empty list.",
    "The argument opts is a plain Python dictionary with an optional string key 'absolute'.",
    '''def solve(xs, opts):
    return [b - a for a, b in zip(xs, xs[1:])]
''',
    [
        ("absolute", "When opts.absolute is true, replace each difference with its absolute value."),
        ("lag", "Allow a positive integer lag in place of 1. For each i from lag onward subtract "
         "xs[i-lag] from xs[i], still applying any absolute conversion."),
        ("rising", "When rising is true, keep only strictly positive differences after any absolute conversion."),
        ("clip", "Finally, if clip is supplied, clamp each retained result to [-clip, clip]. "
         "The cap is a nonnegative integer. Do not filter again."),
    ], _changes, [
        _b({}, [], [4], [0], [0, 0], [2, 4], [7, -1], [-3, -5], [-1, 0, 2],
           [5, 2, 5], [1, 1, 3, 3], [8, 6, 3, 1], [3, -1, -1, 0]),
        _b({"absolute": True}, [3, 1], [-2, -7], [3, -5, 0], [2, 2, 1], [0, 7], []) +
        _b({"absolute": False}, [6, 2]),
        _b({"lag": 2}, [5, 8, 3], [1, 2], [3, 1, 5, 8], [1, -3, 1]) +
        _b({"lag": 3, "absolute": True}, [7, 0, 1, -1], [5, 3, 2, 6, 1]),
        _b({"rising": True}, [1, 1, 0], [1, 5, 3, 6], [-3, -1]) +
        _b({"rising": True, "absolute": True}, [7, 5, 5, 1]) +
        _b({"rising": True, "lag": 2}, [1, 8, 4, 2], [7, 2, 1]),
        _b({"clip": 2}, [7, 2, 9], [0, 2, 1], []) + _b({"clip": 0}, [2, 4, 1]) +
        _b({"clip": 0, "rising": True}, [4, 4, 9, 0]) +
        _b({"clip": 3, "rising": True, "absolute": True, "lag": 2}, [5, 5, 0, 5, 2]),
    ],
)


def _poly(coeff, x, opts):
    terms = coeff[::-1] if opts.get("descending") else coeff
    if opts.get("derivative"):
        terms = [k * terms[k] for k in range(1, len(terms))]
    arg = x + opts.get("shift", 0)
    total = 0
    for term in reversed(terms):
        total = total * arg + term
    return total % opts["mod"] if "mod" in opts else total


_task(
    "polynomial", "mapping",
    "Evaluate an integer polynomial at signed integer x. List coeff is in ascending power order, "
    "starting with the constant. An empty list represents zero. Return an integer.",
    "Read descending from the optional 'descending' key in the ordinary dictionary opts.",
    '''def solve(coeff, x, opts):
    return sum(a * x**i for i, a in enumerate(coeff))
''',
    [
        ("descending", "If opts.descending is true, interpret the coefficients in descending "
         "power order with the constant last."),
        ("derivative", "If derivative is true, evaluate the first derivative instead. "
         "The derivative of a constant or empty polynomial is zero."),
        ("shift", "Allow signed integer shift. Evaluate the polynomial or its derivative at x + shift."),
        ("mod", "Allow positive integer mod. Return the final result's nonnegative remainder modulo mod."),
    ], _poly, [
        _b({}, ([], 4), ([5], 0), ([0], -1), ([-2], 7), ([0, 1], 3), ([7, 3], 0),
           ([1, -1], 1), ([2, 1], -2), ([1, 0, 1], 2), ([0, -1, 2], -3),
           ([1, 2, 3, 4], -1), ([-5, 0, 0, 0], 3)),
        _b({"descending": True}, ([1, 2], 0), ([0, 1, 3], 2), ([3, 2, -1], -2),
           ([-2, 0], 5), ([], 0), ([1], -1)) + _b({"descending": False}, ([3, 5], 2)),
        _b({"derivative": True}, ([], 0), ([5], 1), ([1, 5], 0), ([4, 0, -2], -3)) +
        _b({"derivative": True, "descending": True}, ([2, 3, 1], 3), ([2, 0, -3, 5], 0)),
        _b({"shift": -2}, ([1, 2], 2), ([3, 0, 1], -1), ([], 0)) +
        _b({"shift": 3, "descending": True}, ([5, 1], 1)) +
        _b({"shift": 1, "derivative": True}, ([2, 1, 2], -3), ([1, 2, 3, -4], 0)),
        _b({"mod": 5}, ([-1], 3), ([5, 3], 9), ([], 3)) + _b({"mod": 1}, ([4, 4], 4)) +
        _b({"mod": 7, "descending": True, "derivative": True, "shift": -1},
           ([5, 2, 3], -2), ([1, -4, 2, 1], 3)),
    ],
)


def _stairs(n, opts):
    strides = opts.get("strides", [1, 2])
    blocked = set(opts.get("blocked", []))
    ways = [1] + [0] * n
    result = 0
    for jumps in range(n + 1):
        if "exact" not in opts or jumps == opts["exact"]:
            result += ways[n]
        ways = [sum(ways[i-s] for s in strides if s <= i) if i not in blocked else 0
                for i in range(n + 1)]
    return result % opts["mod"] if "mod" in opts else result


_task(
    "stairs", "mapping",
    "Count ordered sequences of jumps of length 1 or 2 that climb from 0 to exactly n. "
    "Each length can be used repeatedly. The integer n is from 0 through 30. "
    "The empty sequence counts once when n is zero.",
    "The notation opts.strides means the optional 'strides' entry of a plain Python dictionary opts.",
    '''def solve(n, opts):
    previous, current = 0, 1
    for _ in range(n):
        previous, current = current, previous + current
    return current
''',
    [
        ("strides", "If opts.strides is supplied, use that list of distinct positive integer jump "
         "lengths instead of 1 and 2. An empty list allows no jumps."),
        ("blocked", "If blocked is given, forbid landing on any listed step, including n if listed. "
         "Jumping over blocked steps is allowed. Listed steps are positive integers at most n."),
        ("exact", "If nonnegative integer exact is provided, count only sequences containing exactly "
         "that many jumps."),
        ("mod", "If positive integer mod is provided, return the nonnegative remainder of the "
         "final count modulo mod."),
    ], _stairs, [
        _b({}, 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 15, 22),
        _b({"strides": []}, 0, 4) + _b({"strides": [2]}, 1, 6) +
        _b({"strides": [3, 1]}, 4, 7) + _b({"strides": [2, 5, 3]}, 10),
        _b({"blocked": [1]}, 1, 2, 5) + _b({"blocked": [2, 3]}, 6) +
        _b({"blocked": [2, 3], "strides": [1, 3]}, 6) +
        _b({"blocked": [1, 4], "strides": [2, 3]}, 7),
        _b({"exact": 0}, 0, 2) + _b({"exact": 3}, 2, 5) +
        _b({"exact": 2, "strides": [1, 3]}, 4) +
        _b({"exact": 3, "strides": [1, 3], "blocked": [3]}, 7),
        _b({"mod": 1}, 0, 5) + _b({"mod": 7}, 9, 16) +
        _b({"mod": 4, "strides": [1, 3], "blocked": [2]}, 10) +
        _b({"mod": 5, "strides": [1, 2, 3], "blocked": [4], "exact": 4}, 8),
    ],
)


def _rain(mm, opts):
    spells = []
    last = None
    for i, amount in enumerate(mm):
        if amount < opts.get("wet", 1):
            continue
        if last is None or i - last - 1 > opts.get("bridge", 0):
            spells.append([0, 0])
        spells[-1][0] += 1
        spells[-1][1] += amount
        last = i
    return [s if opts.get("totals") else s[0] for s in spells if s[0] >= opts.get("minimum", 1)]


_task(
    "wet-spells", "mapping",
    "Given daily nonnegative integer rainfall amounts mm, return lengths of consecutive wet "
    "spells in chronological order. Each day of at least one unit is wet, others separate spells. "
    "Return an empty list if no day is wet.",
    "All options are stored by name in a plain dictionary opts, including the optional key 'wet'.",
    '''def solve(mm, opts):
    result = []
    length = 0
    for day in mm + [0]:
        if day:
            length += 1
        elif length:
            result.append(length)
            length = 0
    return result
''',
    [
        ("wet", "If supplied, opts.wet is a positive integer replacing one as the minimum wet amount."),
        ("bridge", "Allow nonnegative integer bridge. Join wet spells separated by at most bridge "
         "dry days. Join across every qualifying gap, counting only wet days toward length."),
        ("minimum", "After joining, remove spells with fewer than minimum wet days, if the positive "
         "integer option minimum is supplied."),
        ("totals", "If totals is true, return [wet day count, total amount on those wet days] "
         "for each retained spell in place of each length."),
    ], _rain, [
        _b({}, [], [0], [5], [0, 0], [2, 3], [1, 0], [0, 1], [1, 0, 2], [0, 5, 6, 0],
           [1, 2, 0, 4, 0, 3, 4], [8, 0, 0, 7], [2, 0, 1, 1, 1]),
        _b({"wet": 3}, [3], [2], [1, 2, 3, 4], [4, 2, 5], [4, 3, 2, 3], []) +
        _b({"wet": 1}, [0, 2, 0]),
        _b({"bridge": 1}, [1, 0, 2], [0, 1, 0, 3, 0, 4, 0], [1, 0, 0, 2], [0, 0]) +
        _b({"bridge": 2, "wet": 3}, [3, 2, 2, 6], [5, 1, 2, 1, 6]),
        _b({"minimum": 2}, [1, 2, 0, 3], [2], [0], [3, 1, 0, 2, 1, 3]) +
        _b({"minimum": 3, "bridge": 1}, [2, 0, 3], [1, 2, 0, 4]) +
        _b({"minimum": 2, "wet": 2}, [2, 1, 2]),
        _b({"totals": True}, [], [3, 0, 2, 4], [0], [1, 1, 2]) +
        _b({"totals": True, "bridge": 1, "wet": 3}, [4, 2, 3]) +
        _b({"totals": True, "bridge": 1, "wet": 2, "minimum": 2}, [1, 4, 1, 5, 0, 0, 7]),
    ],
)


# Family 2. Two one-based origins, a zero-based origin and an endpoint convention.


def _ledger(deltas, opts):
    balance = opts.get("opening", 0)
    out = []
    for amount in deltas[opts.get("start", 1)-1:]:
        balance += amount
        if "floor" in opts:
            balance = max(balance, opts["floor"])
        out.append(balance)
    if opts.get("lows"):
        return [min(out[:i+1]) for i in range(len(out))]
    return out


_task(
    "ledger", "index",
    "Starting at a balance of zero, apply the signed integer list deltas in order. "
    "Return the list of balances after each transaction, excluding the opening balance.",
    "The first transaction is numbered 1, so a start of k discards exactly k minus one transactions.",
    '''def solve(deltas, opts):
    value = 0
    result = []
    for change in deltas:
        value += change
        result.append(value)
    return result
''',
    [
        ("start", "If positive integer start is supplied, begin with the transaction at that "
         "position, discarding all earlier transactions entirely. Beyond the end gives an empty list."),
        ("opening", "Allow signed integer opening as the initial balance before the retained transactions."),
        ("floor", "If signed integer floor is supplied, after each transaction raise any smaller "
         "balance to this floor before reporting it and processing the next transaction."),
        ("lows", "When lows is true replace each reported balance with the minimum reported "
         "balance through that point. This affects only the output, never the running balance."),
    ], _ledger, [
        _b({}, [], [1], [0], [-7], [2, 3], [4, -4], [-8, 2], [3, 0, -2], [-5, -3, -1],
           [8, -10, 4], [0, 1, 0, -1], [3, 4, -9, 1]),
        _b({"start": 1}, [9], [3, 4, -1]) + _b({"start": 2}, [2, 7], [1, -3, 0], [3]) +
        _b({"start": 3}, [2, 2, -1], [1, 1, 1, 3]) + _b({"start": 8}, []),
        _b({"opening": 3}, [2], [], [-4, 0, 3]) + _b({"opening": -1}, [-2, 2]) +
        _b({"opening": 7, "start": 2}, [9, -1], [5, 3, -4], [1]),
        _b({"floor": 0}, [-2, 3], [-3, -1, 1], [3, -3, 2]) +
        _b({"floor": 5, "opening": -1}, [1, 3], [7]) +
        _b({"floor": -2, "start": 2, "opening": -3}, [7, -1, 3]),
        _b({"lows": True}, [], [3, 2], [-1, 0, 9], [4, -3, 8, -6]) +
        _b({"lows": True, "opening": 5, "floor": 1}, [-8, 4]) +
        _b({"lows": True, "opening": 5, "floor": 1, "start": 2}, [7, -3, 4, -5]),
    ],
)


def _trip(stops, opts):
    path = stops[:]
    if "section" in opts:
        a, b = opts["section"]
        path = path[a:b+1]
    if "depot" in opts:
        path.insert(0, opts["depot"])
    if opts.get("loop") and path:
        path.append(path[0])
    lengths = [abs(y-x) for x, y in zip(path, path[1:])]
    return max(lengths, default=0) if opts.get("longest") else sum(lengths)


_task(
    "trip", "index",
    "A vehicle visits the signed integer positions in stops from left to right in the list. "
    "Return its total travel distance along a straight line, zero for fewer than two stops.",
    "The section includes both endpoints, including the stop at index b.",
    '''def solve(stops, opts):
    return sum(abs(stops[i] - stops[i-1]) for i in range(1, len(stops)))
''',
    [
        ("section", "Allow section [a,b] using valid zero-based list indices with a <= b. "
         "Start at stop a and restrict the trip to the portion ending at boundary b."),
        ("depot", "If depot is supplied, prepend this signed integer position to the retained "
         "stops, even when the retained list is empty."),
        ("loop", "If loop is true add a return leg from the last position to the first, "
         "including a prepended depot in the route. Do nothing to an empty route."),
        ("longest", "When longest is true return the greatest single leg distance along the "
         "resulting route instead of the total. Return zero if there are no legs."),
    ], _trip, [
        _b({}, [], [0], [-1], [1, 1], [1, 3], [3, 1], [-4, 3], [-2, -5, 1], [1, 3, 1],
           [1, 1, 1], [5, 0, -4, 2], [8, 6, 6, 3]),
        _b({"section": [0, 1]}, [0, 7], [-3, 2, 10]) + _b({"section": [1, 2]}, [9, 3, 1], [2, -3, 8, 9]) +
        _b({"section": [1, 1]}, [4, 2, 7]) + _b({"section": [0, 3]}, [0, 0, 2, 1]),
        _b({"depot": -2}, [], [1], [1, 0], [-2, -1, -2]) +
        _b({"depot": 4, "section": [1, 2]}, [3, -1, 2], [2, 4, 3, 8]),
        _b({"loop": True}, [], [4], [2, 5], [3, -5, 0]) +
        _b({"loop": True, "depot": 0}, [2, 3]) +
        _b({"loop": True, "depot": -3, "section": [1, 1]}, [9, 4, 3]),
        _b({"longest": True}, [], [3, 2, 6, 3], [2, 1, 1]) +
        _b({"longest": True, "loop": True}, [0, 3, 8]) +
        _b({"longest": True, "depot": 9}, [-1, 2]) +
        _b({"longest": True, "depot": -2, "section": [1, 2], "loop": True}, [4, 2, 7, 1]),
    ],
)


def _hist(xs, width, opts):
    bins = [0] * (1 + max(xs) // width) if xs else []
    for x in xs:
        bins[x // width] += 1
    total, result = 0, []
    for i, count in enumerate(bins):
        total += count
        if count == 0 and opts.get("sparse"):
            continue
        value = total if opts.get("running") else count
        result.append([i, value] if opts.get("labels") else value)
    return result[::-1] if opts.get("reverse") else result


_task(
    "histogram", "index",
    "For nonnegative integer samples xs and positive integer width, return counts per bin. "
    "Bins span width consecutive integers starting at zero, in increasing order. Include "
    "empty bins through the bin containing the maximum. Empty input gives [].",
    "Number the bins starting at zero for the bin that contains the value zero.",
    '''def solve(xs, width, opts):
    counts = []
    for value in xs:
        k = value // width
        while len(counts) <= k:
            counts.append(0)
        counts[k] += 1
    return counts
''',
    [
        ("labels", "When labels is true, return each bin as [bin number, count]. "
         "Use consecutive integer bin numbers in increasing order."),
        ("sparse", "When sparse is true omit bins with zero raw count, keeping original bin "
         "numbers for any labels."),
        ("running", "When running is true replace each output count with the cumulative number "
         "of samples through that bin. Apply sparse omissions based on raw counts."),
        ("reverse", "If reverse is true reverse the final list after computing all labels and counts."),
    ], _hist, [
        _b({}, ([], 3), ([0], 1), ([3], 2), ([1, 2], 2), ([4, 0], 1), ([1, 1, 1], 2),
           ([1, 2, 3, 4], 3), ([2, 4, 6], 2), ([0, 0, 8], 4), ([6, 0, 1, 3], 3),
           ([3, 4], 9), ([12, 2, 5], 4)),
        _b({"labels": True}, ([0], 4), ([2, 3], 1), ([0, 4], 2), ([1, 2, 5], 3),
           ([6, 6, 9], 3), ([], 1), ([5, 0, 5], 5)),
        _b({"sparse": True}, ([5], 2), ([0, 4, 4], 2), ([], 3), ([0, 1, 2], 1)) +
        _b({"sparse": True, "labels": True}, ([2, 8], 2), ([4, 4], 2)),
        _b({"running": True}, ([0, 1], 1), ([1, 6, 7], 2), ([], 2)) +
        _b({"running": True, "labels": True}, ([1, 3, 3, 7], 2)) +
        _b({"running": True, "sparse": True}, ([1, 4], 2), ([7, 7, 0], 3)),
        _b({"reverse": True}, ([], 1), ([0, 1, 1], 1), ([7], 3)) +
        _b({"reverse": True, "labels": True}, ([1, 3], 2)) +
        _b({"reverse": True, "running": True, "sparse": True, "labels": True},
           ([1, 2, 8, 8], 2), ([0, 5], 4)),
    ],
)


def _deal(cards, players, opts):
    sums = [0] * players
    counts = [0] * players
    direction = -1 if opts.get("backward") else 1
    first = opts.get("start", 1) - 1
    for i, amount in enumerate(cards):
        recipient = (first + direction * (i // opts.get("block", 1))) % players
        sums[recipient] += amount
        counts[recipient] += 1
    if opts.get("counts"):
        return [[s, c] for s, c in zip(sums, counts)]
    return sums


_task(
    "deal", "index",
    "The positive integer players gives the number of recipients. Deal the signed integer "
    "values in cards in order. Start with the first player, rotating forward one player per card with wraparound. "
    "Return sums in original player order, including zero for anyone dealt no cards.",
    "Player numbers start at 1 for the first player in output order.",
    '''def solve(cards, players, opts):
    points = [0] * players
    for i, card in enumerate(cards):
        points[i % players] += card
    return points
''',
    [
        ("start", "Allow start to give the valid player number of the first recipient. "
         "Keep the original player order in the output."),
        ("backward", "When backward is true rotate to the previous player instead, wrapping "
         "from the first to the last. Do not change the first recipient."),
        ("block", "Allow a positive block size. Deal that many consecutive cards to each "
         "recipient before rotating. Deal an incomplete final block to one player."),
        ("counts", "When counts is true replace each sum with [sum, number of cards dealt]. "
         "Zero-value cards still count."),
    ], _deal, [
        _b({}, ([], 1), ([], 4), ([7], 1), ([3], 3), ([1, 2], 2), ([1, 2, 3], 2),
           ([0, 0], 2), ([-1, 5, -2], 1), ([1, 0, -1], 4), ([2, 3, 4, 5], 3),
           ([-3, 2, 0, -4], 2), ([1, 1, 1, 1, 1], 2)),
        _b({"start": 1}, ([3, 6], 3), ([4], 2)) + _b({"start": 2}, ([3], 3), ([2, 5], 3),
           ([1, 3, 5, 7], 3)) + _b({"start": 3}, ([-1, 2, 1], 4), ([], 4)),
        _b({"backward": True}, ([1, 2, 3], 3), ([1, -1, 4, 3], 4), ([4, 5], 1)) +
        _b({"backward": True, "start": 2}, ([3, 1], 3), ([1, 3, 2, 9], 4), ([], 2)),
        _b({"block": 2}, ([1, 2, 3], 2), ([1, -1, 2, 2, 7], 2), ([], 1)) +
        _b({"block": 3, "start": 3}, ([8, 1], 3)) +
        _b({"block": 2, "backward": True, "start": 1}, ([3, 1, 5], 3), ([1, 2, 3, 4, 5], 3)),
        _b({"counts": True}, ([], 2), ([2, -2], 1), ([0, 2], 3)) +
        _b({"counts": True, "block": 2}, ([1, 0, -2], 2)) +
        _b({"counts": True, "start": 2, "block": 2, "backward": True},
           ([1, 1, 1, 3, -2], 3), ([0, 4, -4], 3)),
    ],
)


# Family 3. Only equality at the named threshold is left open.


def _sessions(times, opts):
    blocks = []
    for t in times:
        if not blocks or ("gap" in opts and t - blocks[-1][-1] > opts["gap"]):
            blocks.append([])
        blocks[-1].append(t)
    spans = [b[-1] - b[0] + opts.get("tail", 0) for b in blocks if len(b) >= opts.get("min_events", 1)]
    return sum(spans) if opts.get("total") else spans


_task(
    "sessions", "boundary",
    "Given a nondecreasing list of integer timestamps times, treat all events as one session. "
    "Return a list of durations (last minus first timestamp), or [] for no events.",
    "A gap exactly equal to the threshold keeps both events in the same session.",
    '''def solve(times, opts):
    return [times[-1] - times[0]] if times else []
''',
    [
        ("gap", "Allow nonnegative integer gap as a split threshold on consecutive timestamps. "
         "Small gaps stay together and large gaps start new sessions. List durations chronologically."),
        ("min_events", "Discard sessions with fewer than min_events events, a positive integer. "
         "Equal timestamps count as separate events."),
        ("tail", "Add nonnegative integer tail to every retained duration, including singletons. "
         "No change to session membership."),
        ("total", "When total is true return the sum of the resulting durations as one integer, "
         "zero if none remain."),
    ], _sessions, [
        _b({}, [], [0], [5], [-2], [1, 1], [0, 2], [-5, 5], [-9, -4, -2], [1, 2, 3],
           [0, 0, 3, 4], [2, 5, 5], [1, 1, 1]),
        _b({"gap": 2}, [0, 2], [0, 2, 4, 7], [-3, -1, 0], [0, 3, 4], []) +
        _b({"gap": 0}, [3, 3, 4], [1, 2]),
        _b({"min_events": 2}, [0], [1, 1], []) +
        _b({"min_events": 2, "gap": 1}, [1, 2, 6], [1, 4, 5, 9, 9], [1, 4, 7]),
        _b({"tail": 4}, [1], [], [1, 9]) + _b({"tail": 2, "gap": 1}, [1, 3], [1, 2, 5]) +
        _b({"tail": 3, "gap": 0, "min_events": 2}, [1, 1, 2]),
        _b({"total": True}, [], [7], [-1, 3]) + _b({"total": True, "gap": 2}, [1, 3, 7, 8]) +
        _b({"total": True, "gap": 1, "tail": 2, "min_events": 2}, [0, 1, 4, 8, 8], [1, 4]),
    ],
)


def _polls(ballots, opts):
    decisions = []
    for yes, no in ballots:
        if yes + no < opts.get("quorum", 0):
            decisions.append(False)
            continue
        accepted = yes > no or (yes == no and opts.get("ties", False))
        decisions.append(accepted and yes >= opts.get("support", 0))
    return sum(decisions) if opts.get("count") else decisions


_task(
    "polls", "boundary",
    "For each [yes, no] pair in ballots, two nonnegative integer counts, return whether "
    "yes strictly exceeds no. Return a list of booleans in input order.",
    "Turnout exactly equal to quorum satisfies the turnout requirement.",
    '''def solve(ballots, opts):
    return [y > n for y, n in ballots]
''',
    [
        ("quorum", "If positive integer quorum is supplied, require sufficient turnout (yes + no) "
         "against this threshold in addition to the usual vote rule. Insufficient turnout gives False."),
        ("ties", "When ties is true also accept equal yes and no counts, including zero-zero, "
         "subject to all other requirements."),
        ("support", "Also reject any poll with fewer than support yes votes, a nonnegative integer."),
        ("count", "If count is true return the integer number of accepted polls in place of the list."),
    ], _polls, [
        _b({}, [], [[0, 0]], [[1, 0]], [[0, 1]], [[2, 2]], [[5, 4]], [[2, 9]],
           [[3, 1], [1, 3]], [[1, 1], [1, 0]], [[0, 1], [0, 0]], [[1, 0], [1, 0]], [[1, 2], [2, 2], [8, 1]]),
        _b({"quorum": 3}, [[2, 1]], [[3, 0]], [[2, 0]], [[4, 1]], [[1, 2], [2, 1], [5, 5]]) +
        _b({"quorum": 1}, [[1, 0], [0, 0]], []),
        _b({"ties": True}, [[0, 0]], [[1, 1]], [[0, 3], [3, 2]]) +
        _b({"ties": True, "quorum": 4}, [[2, 2]], [[1, 1]], [[3, 3], [1, 0]]),
        _b({"support": 3}, [[2, 0]], [[3, 2]], [[7, 8]]) +
        _b({"support": 2, "ties": True}, [[1, 1], [2, 2]]) +
        _b({"support": 3, "quorum": 5}, [[3, 1]], [[3, 2], [4, 3]]),
        _b({"count": True}, [], [[0, 0]], [[2, 0], [1, 0], [3, 4]]) +
        _b({"count": True, "ties": True}, [[0, 0], [3, 3]]) +
        _b({"count": True, "quorum": 4, "ties": True, "support": 3},
           [[1, 1], [3, 3], [4, 0]], [[2, 2]]),
    ],
)


def _freight(weights, opts):
    prices = []
    for w in weights:
        cost = w * opts.get("rate", 1)
        if "heavy" in opts and w >= opts["heavy"]:
            cost += 5
        if "ceiling" in opts:
            cost = min(cost, opts["ceiling"])
        prices.append(cost)
    return prices if opts.get("itemize") else sum(prices)


_task(
    "freight", "boundary",
    "For a list of positive integer parcel weights, calculate the total freight charge at "
    "one cent per weight unit. Return integer cents, zero for no parcels.",
    "A parcel weighing exactly heavy units also incurs the surcharge.",
    '''def solve(weights, opts):
    return sum(weights)
''',
    [
        ("heavy", "Allow positive integer heavy as a weight threshold separating light and heavy "
         "parcels. Add five cents once per heavy parcel."),
        ("rate", "Allow positive integer rate to replace one cent per weight unit. The surcharge "
         "is fixed in cents and uses the original weight."),
        ("ceiling", "When supplied cap each individual charge after any surcharge at ceiling, "
         "a nonnegative integer number of cents."),
        ("itemize", "If itemize is true return the list of final parcel charges in input order "
         "instead of the sum."),
    ], _freight, [
        _b({}, [], [1], [4], [10], [1, 2], [2, 2], [5, 1, 2], [8, 8, 1], [10, 3], [3, 2, 1],
           [99, 1], [1, 1, 2, 3]),
        _b({"heavy": 5}, [4], [5], [6], [5, 5], [1, 5, 8], []) + _b({"heavy": 1}, [1, 2]),
        _b({"rate": 3}, [1], [3, 2], []) + _b({"rate": 2, "heavy": 4}, [3], [4], [2, 4, 8]),
        _b({"ceiling": 3}, [2], [7], [2, 3, 4]) + _b({"ceiling": 0, "heavy": 1}, [1, 2]) +
        _b({"ceiling": 10, "heavy": 3, "rate": 2}, [2, 3], [6, 1, 2]),
        _b({"itemize": True}, [], [1, 3, 2], [4]) + _b({"itemize": True, "rate": 2}, [4, 1]) +
        _b({"itemize": True, "rate": 3, "heavy": 2, "ceiling": 12}, [1, 2, 3], [4, 4, 1]),
    ],
)


def _drawdowns(levels, opts):
    result = []
    for i, current in enumerate(levels):
        start = max(0, i + 1 - opts.get("window", len(levels)))
        top = max(levels[start:i+1])
        if "baseline" in opts:
            top = max(top, opts["baseline"])
        fall = top - current
        if "trigger" not in opts or fall > opts["trigger"]:
            result.append(fall)
    return len(result) if opts.get("count") else result


_task(
    "drawdown", "boundary",
    "For a list levels of signed integer water levels, report at each reading the highest level "
    "seen so far (including that reading) minus the reading. Return the list in chronological order.",
    "A fall equal to trigger does not qualify, since the fall must strictly exceed trigger.",
    '''def solve(levels, opts):
    return [max(levels[:i+1]) - h for i, h in enumerate(levels)]
''',
    [
        ("trigger", "If nonnegative integer trigger is supplied, report only large falls using "
         "that threshold. Continue updating the high using every reading."),
        ("window", "Allow positive integer window. Compute each high from at most the latest "
         "window readings including the current one."),
        ("baseline", "If signed integer baseline is given, treat it as an additional candidate "
         "high at every reading. It never consumes a place in the window."),
        ("count", "When count is true return how many falls would be reported instead of the list. "
         "With no trigger count every reading."),
    ], _drawdowns, [
        _b({}, [], [1], [-4], [1, 2], [3, 1], [3, 3], [-2, -5, -3], [4, 3, 2],
           [0, 1, 5, 1], [3, 0, 2, 1], [1, 2, 1, 2], [-4, -5, 3, -2]),
        _b({"trigger": 2}, [5, 3], [5, 2], [5, 4, 3, 2], [1, 9, 7, 6], []) +
        _b({"trigger": 0}, [2, 2, 1], [4, 5]),
        _b({"window": 1}, [3, 1, 5]) + _b({"window": 2}, [9, 3, 2], [-1, -4, 0], []) +
        _b({"window": 2, "trigger": 1}, [9, 3, 1], [9, 3, 2]),
        _b({"baseline": 5}, [2], [7, 1], []) + _b({"baseline": -1}, [-4, -2]) +
        _b({"baseline": 5, "window": 2, "trigger": 2}, [1, 9, 5, 2], [3, 4, 1]),
        _b({"count": True}, [], [1, 2], [3, 1, 2]) + _b({"count": True, "trigger": 1}, [3, 2, 1]) +
        _b({"count": True, "trigger": 1, "baseline": 4, "window": 2}, [6, 4, 2], [3, 3, 3]),
    ],
)


# Family 4. Each first edit creates a previously impossible missing-result case.


def _median(batches, opts):
    result = []
    for batch in batches:
        values = sorted(v for v in batch if v != opts.get("ignore"))
        if opts.get("unique"):
            values = sorted(set(values))
        if len(values) < opts.get("required", 1):
            result.append(None)
        else:
            i = len(values) // 2 if opts.get("upper") else (len(values)-1) // 2
            result.append(values[i])
    return result


_task(
    "batch-middle", "missing",
    "For each nonempty batch of signed integers in batches, report its middle value after sorting "
    "ascending. For even sizes take the lower middle. Return one result per batch in batch order.",
    "When no values remain in a batch, put Python None in its output position.",
    '''def solve(batches, opts):
    return [sorted(row)[(len(row)-1)//2] for row in batches]
''',
    [
        ("ignore", "Allow integer ignore. Remove every occurrence of that value in each batch "
         "before computing its middle. Retain one output position even for a fully removed batch."),
        ("unique", "When unique is true, count each distinct retained value only once per batch."),
        ("required", "If fewer than required values remain in a batch after filtering and any "
         "deduplication, mark its result as missing in the same way as for an empty batch. "
         "The required count is a positive integer."),
        ("upper", "When upper is true, use the upper middle rather than lower middle for even "
         "numbers of remaining values. Keep the missing-result rule."),
    ], _median, [
        _b({}, [], [[0]], [[2]], [[-2]], [[3, 1]], [[2, 1, 6]], [[1, 2, 3, 4]], [[4, 4, 0]],
           [[-5, 0, -2]], [[2, 3], [4]], [[3], [1], [2]], [[-2, 3, 4, 0], [5, 5]]),
        _b({"ignore": 0}, [[0]], [[0, 0], [1, 2]], [[3, 0, 1]], [[1], [0], [2]], []) +
        _b({"ignore": -1}, [[-1, -1], [0]], [[1, -1, 5, 3]]),
        _b({"unique": True}, [[2, 2, 1]], [[5, 2, 3, 3]], [[4, 4]], []) +
        _b({"unique": True, "ignore": 3}, [[3], [3, 2, 2, 1]], [[2, 3, 3, 0, 5]]),
        _b({"required": 2}, [[1], [1, 2]], [[1, 1]], []) +
        _b({"required": 2, "unique": True}, [[1, 1], [1, 2, 1]]) +
        _b({"required": 2, "unique": True, "ignore": 0}, [[1, 0, 1]], [[0], [4, 4, 2]]),
        _b({"upper": True}, [[1, 2]], [[5, 0, 1]], [[2, 4, 6, 8]], []) +
        _b({"upper": True, "required": 2, "unique": True, "ignore": -1},
           [[-1], [2, 0, 0]], [[3], [4, 2, 1, 7]]),
    ],
)


def _market(basket, prices, opts):
    by_name = {}
    for key in basket:
        if key in prices or not opts.get("skip_unknown"):
            by_name[key] = by_name.get(key, 0) + 1
    lines = []
    for key, qty in by_name.items():
        rate = prices.get(key, 0)
        if "max_units" in opts:
            qty = min(qty, opts["max_units"])
        lines.append([key, rate * qty])
    if opts.get("sort"):
        lines.sort()
    return lines


_task(
    "basket", "missing",
    "A basket is a list of case-sensitive ASCII product names. Dictionary prices maps each name "
    "to a nonnegative integer unit price. Initially every basket item has a price. Return "
    "[name, line total] rows in order of first occurrence, one per distinct basket name. "
    "Every occurrence contributes one unit.",
    "Use a unit price of zero when a product name is absent from prices.",
    '''def solve(basket, prices, opts):
    return [[name, prices[name] * basket.count(name)] for name in dict.fromkeys(basket)]
''',
    [
        ("unknown", "When unknown is true allow products absent from prices. Keep these names "
         "in the output using a default integer unit price."),
        ("skip_unknown", "When skip_unknown is true omit unpriced products entirely, even if "
         "unknown is absent. This overrides any default. Keep explicitly zero-priced products."),
        ("max_units", "Allow a nonnegative integer max_units. Charge for at most that many "
         "occurrences per product without deleting any row."),
        ("sort", "When sort is true return rows sorted by ascending case-sensitive product name."),
    ], _market, [
        _b({}, ([], {}), ([], {"A": 3}), (["A"], {"A": 0}), (["Z"], {"Z": 2}),
           (["a", "a"], {"a": 3}), (["b", "a"], {"a": 3, "b": 4}), (["a"], {"a": 1, "b": 2}),
           (["a", "A"], {"a": 3, "A": 7}), (["xy", "xy"], {"xy": 2}), (["x", "x", "x"], {"x": 0}),
           (["y", "z", "y"], {"z": 3, "y": 5}), (["b", "a", "c"], {"a": 3, "b": 1, "c": 4})),
        _b({"unknown": True}, (["a"], {}), (["a", "b", "a"], {"b": 3}), (["A", "a"], {"a": 4}),
           (["b", "y"], {}), (["y", "y"], {}), ([], {"a": 1}), (["a"], {"a": 8})),
        _b({"skip_unknown": True}, (["z"], {}), (["a", "b"], {"b": 0}), (["a"], {"a": 2})) +
        _b({"skip_unknown": True, "unknown": True}, (["x", "y", "z"], {"x": 0, "z": 2}),
           (["a", "a"], {}), (["b", "a", "b"], {"b": 5})),
        _b({"max_units": 1}, (["q", "q"], {"q": 4}), (["a", "b"], {"a": 1, "b": 3})) +
        _b({"max_units": 0}, (["m"], {"m": 3})) +
        _b({"max_units": 2, "unknown": True}, (["a", "b", "a", "a"], {"a": 3}), (["x"], {})) +
        _b({"max_units": 0, "skip_unknown": True}, (["b", "a"], {"a": 1})),
        _b({"sort": True}, ([], {}), (["b", "A"], {"b": 1, "A": 2}), (["a", "a"], {"a": 3})) +
        _b({"sort": True, "unknown": True}, (["z", "aa", "a"], {"z": 8})) +
        _b({"sort": True, "unknown": True, "skip_unknown": True, "max_units": 1},
           (["Z", "x", "A", "Z"], {"Z": 4, "A": 1}), (["x"], {})),
    ],
)


def _carry(series, opts):
    previous = None
    distance = 0
    output = []
    for x in series:
        if x is None:
            distance += 1
            if opts.get("carry") and previous is not None and distance <= opts.get("limit", len(series)):
                x = previous
            else:
                x = opts.get("fill")
        else:
            previous, distance = x, 0
        if x is not None or not opts.get("compact"):
            output.append(x)
    return output


_task(
    "carry", "missing",
    "A sensor series is a list of signed integer readings and None gaps. Return the list in "
    "chronological order, preserving all gaps and zero readings.",
    "A gap with no preceding actual reading stays None.",
    '''def solve(series, opts):
    return list(series)
''',
    [
        ("carry", "When carry is true fill each gap with the most recent earlier actual reading "
         "while preserving the length of the series."),
        ("limit", "If supplied, limit is the maximum number of consecutive gaps filled from one "
         "reading, a nonnegative integer. Only applies when carry is enabled."),
        ("fill", "Replace any gaps still unfilled after earlier rules with the supplied signed "
         "integer fill. This replacement is never an actual reading."),
        ("compact", "When compact is true remove all remaining None entries after all filling."),
    ], _carry, [
        _b({}, [], [0], [None], [3, None], [None, 3], [None, None], [1, 2, 3], [-1, 0],
           [2, None, 0], [1, None, None], [None, 0, None], [1, 2, None, 3]),
        _b({"carry": True}, [None], [None, None, 2], [None, -1, None], [3, None, None],
           [0, None, 1, None], [], [None, 2, None, 3, None]),
        _b({"limit": 0, "carry": True}, [2, None]) +
        _b({"limit": 1, "carry": True}, [1, None, None], [None, 2, None], [0, None, None, 1, None]) +
        _b({"limit": 2, "carry": True}, [-1, None, None, None]) + _b({"limit": 2}, [1, None]),
        _b({"fill": -1}, [], [None], [1, None, None]) + _b({"carry": True, "fill": 0}, [None, 3, None]) +
        _b({"carry": True, "limit": 1, "fill": 4}, [0, None, None], [None, 6, None, None, None]),
        _b({"compact": True}, [], [None, None], [0, None, 2]) +
        _b({"compact": True, "carry": True, "limit": 1}, [0, None, None], [None, -4, None, None]) +
        _b({"compact": True, "carry": True, "limit": 0, "fill": 0}, [None, 1, None]),
    ],
)


def _gap(values, opts):
    data = [abs(x) for x in values] if opts.get("magnitude") else values
    distances = [abs(x-y) for i, x in enumerate(data) for y in data[i+1:]
                 if (x != y or not opts.get("different")) and abs(x-y) >= opts.get("minimum", 0)]
    if not distances:
        return None
    best = min(distances)
    return [best, distances.count(best)] if opts.get("frequency") else best


_task(
    "smallest-gap", "missing",
    "Given a list values of at least two signed integers, return the smallest absolute difference "
    "between entries at any two distinct positions. Equal values can give zero.",
    "Return Python None when no pair qualifies.",
    '''def solve(values, opts):
    ordered = sorted(values)
    return min(y-x for x, y in zip(ordered, ordered[1:]))
''',
    [
        ("different", "When different is true require the two values to be unequal. "
         "Use a missing-result marker if no pair qualifies."),
        ("minimum", "If minimum is supplied, reject any pair whose difference is strictly smaller "
         "than this nonnegative integer. Use the same missing-result convention."),
        ("magnitude", "When magnitude is true replace every value with its absolute value "
         "before all comparisons, including the different check."),
        ("frequency", "When frequency is true and a pair qualifies, return [smallest difference, "
         "number of unordered position pairs attaining it]. Keep a missing result unchanged."),
    ], _gap, [
        _b({}, [1, 1], [1, 3], [-2, 4], [0, 0], [4, 0], [-8, -2, -1], [9, 1, 8],
           [1, 2, 3], [-2, 2, -2], [5, 7, 9, 11], [-3, 4, 2, 8], [0, 1, 0, 2]),
        _b({"different": True}, [3, 3], [0, 0, 0], [-2, -2], [3, 1, 3], [0, 1], [4, 4, 7, 9]),
        _b({"minimum": 3}, [1, 2], [1, 2, 4], [-3, 0, 1], [0, 2, 4]) +
        _b({"minimum": 0, "different": True}, [0, 0], [2, 2, 5]),
        _b({"magnitude": True}, [-1, 1], [-3, 7, -8], [-2, 3]) +
        _b({"magnitude": True, "different": True}, [-2, 2], [-2, 2, 5]) +
        _b({"magnitude": True, "minimum": 2}, [-3, 4, 5]),
        _b({"frequency": True}, [1, 1, 1], [1, 2, 3], [-1, 0], [1, 2, 2, 1]) +
        _b({"frequency": True, "different": True, "magnitude": True, "minimum": 1},
           [-1, 1], [-1, 1, -2, 2]),
    ],
)


# Family 5. The baseline has no need to distinguish tied candidates.


def _factor(n, target, opts):
    candidates = []
    for cols in range(1, n + 1):
        rows, rem = divmod(n, cols)
        if rem or (opts.get("interior") and min(cols, rows) == 1):
            continue
        if opts.get("wide") and cols < rows:
            continue
        candidates.append((abs(cols - target), cols, rows))
    result, count = None, 0
    if candidates:
        distance = min(d for d, _, _ in candidates)
        best = [(c, r) for d, c, r in candidates if d == distance]
        count = len(best)
        result = list(max(best)) if opts.get("layout") else distance
    return [result, count] if opts.get("count") else result


_task(
    "factor", "tie",
    "Arrange exactly n cells in a rectangle with positive integer numbers of columns and rows, "
    "allowing both orientations. Return the smallest absolute difference between its column count "
    "and positive integer target over all layouts. The integer n is from 1 through 100.",
    "When two best layouts tie, choose the one with more columns.",
    '''def solve(n, target, opts):
    return min(abs(d - target) for d in range(1, n + 1) if n % d == 0)
''',
    [
        ("layout", "When layout is true return [columns, rows] for one rectangle attaining "
         "that smallest difference instead of the difference."),
        ("interior", "When interior is true require both dimensions to be at least 2. "
         "If no layout is eligible, return None in either output mode."),
        ("wide", "When wide is true consider only layouts with at least as many columns as rows. "
         "If no layout qualifies, the result is None."),
        ("count", "When count is true return [usual result, number of eligible layouts tied for "
         "the smallest difference before breaking ties]. Count each distinct ordered pair once. "
         "If no layout qualifies return [None, 0]."),
    ], _factor, [
        _b({}, (1, 1), (1, 2), (2, 3), (4, 3), (5, 4), (7, 4), (8, 3),
           (9, 3), (12, 5), (15, 4), (24, 8), (36, 12)),
        _b({"layout": True}, (1, 1), (8, 3), (15, 4), (9, 2), (16, 6), (24, 7), (10, 12)),
        _b({"interior": True}, (1, 3), (7, 1), (8, 1), (9, 7)) +
        _b({"interior": True, "layout": True}, (15, 4), (5, 3), (16, 1)),
        _b({"wide": True}, (8, 2), (12, 3), (9, 2)) +
        _b({"wide": True, "layout": True}, (7, 3), (16, 6)) +
        _b({"wide": True, "layout": True, "interior": True}, (12, 1), (5, 3)),
        _b({"count": True}, (1, 1), (7, 4), (12, 5)) +
        _b({"count": True, "interior": True}, (11, 5)) +
        _b({"count": True, "layout": True}, (8, 3)) +
        _b({"count": True, "layout": True, "wide": True, "interior": True},
           (48, 10), (25, 1), (5, 5)),
    ],
)


def _window(values, width, opts):
    data = [abs(x) for x in values] if opts.get("absolute") else values
    if opts.get("wrap"):
        data = data + data[:width-1]
    totals = [sum(data[i:i+width]) for i in range(len(data)-width+1)]
    best = min(totals) if opts.get("minimum") else max(totals)
    if opts.get("locate"):
        return [best, len(totals)-1-totals[::-1].index(best)]
    return best


_task(
    "window-sum", "tie",
    "Given a nonempty list values of signed integers and width from 1 through its length, "
    "return the greatest sum of any contiguous window of exactly width elements.",
    "For equal optimal sums report the largest starting index.",
    '''def solve(values, width, opts):
    return max(sum(values[i:i+width]) for i in range(len(values)-width+1))
''',
    [
        ("locate", "When locate is true return [best sum, zero-based starting index of a "
         "window with that sum]."),
        ("minimum", "If minimum is true optimize for the smallest sum, keeping any existing "
         "tie rule and output format."),
        ("wrap", "When wrap is true allow each original position as a window start, "
         "continuing at the beginning after the last element. Still take exactly width elements."),
        ("absolute", "When absolute is true replace every element by its absolute value before "
         "forming any window sums."),
    ], _window, [
        _b({}, ([0], 1), ([-1], 1), ([3], 1), ([1, 2], 1), ([1, 2], 2), ([2, 1, 2], 2),
           ([-5, -1, -2], 2), ([1, 1, 1], 2), ([5, -9, 4], 2), ([3, 0, 1], 3),
           ([0, 0, 0], 1), ([2, 4, -3, 6, 1], 3)),
        _b({"locate": True}, ([2, 2], 1), ([1, 2, 1], 2), ([0, 0, 0, 0], 2),
           ([9, -1, 9], 1), ([-4, -1, -2], 2), ([2, -5, 1], 3), ([1, 3, -5, 1, 3], 2)),
        _b({"minimum": True}, ([1, 4], 1), ([2, -1, 0], 2), ([1], 1)) +
        _b({"minimum": True, "locate": True}, ([-2, 3, -2], 1), ([4, 1, 4], 2), ([3, -5, 8], 2)),
        _b({"wrap": True}, ([9, -3, 9], 2), ([2, 4, -1], 1), ([1], 1)) +
        _b({"wrap": True, "locate": True}, ([1, 4, 3], 3), ([8, 0, 7], 2)) +
        _b({"wrap": True, "locate": True, "minimum": True}, ([-5, 3, -4], 2)),
        _b({"absolute": True}, ([-5, 1], 1), ([3, -4, 2], 2), ([-4], 1)) +
        _b({"absolute": True, "locate": True}, ([-4, 1, 4], 1)) +
        _b({"absolute": True, "locate": True, "wrap": True, "minimum": True},
           ([1, -7, -2], 2), ([-1, 2, 1, 2], 2)),
    ],
)


def _quantize(values, unit, opts):
    offset = opts.get("offset", 0)
    result = []
    for x in values:
        q, rem = divmod(x - offset, unit)
        if opts.get("nearest") and rem * 2 > unit:
            q += 1
        grid = q * unit + offset
        result.append(x - grid if opts.get("residual") else grid)
    return sum(result) if opts.get("total") else result


_task(
    "quantize", "tie",
    "For each signed integer in values, round down to the largest integer multiple of positive "
    "integer unit that is no greater than the input. Return the list in input order.",
    "On an exact halfway tie use the numerically smaller grid value, even for negative inputs.",
    '''def solve(values, unit, opts):
    return [(x // unit) * unit for x in values]
''',
    [
        ("nearest", "When nearest is true, round to the multiple of unit at the smallest "
         "absolute distance from the input instead of always rounding down."),
        ("offset", "If signed integer offset is supplied, use grid values offset + k * unit for "
         "all integers k. Apply the same rounding and tie rules to this grid."),
        ("residual", "If residual is true output each original value minus its rounded value "
         "in place of the rounded value."),
        ("total", "When total is true return the sum of the resulting list instead of the list. "
         "An empty list sums to zero."),
    ], _quantize, [
        _b({}, ([], 1), ([0], 2), ([1], 1), ([-1], 2), ([-4], 3), ([6], 3), ([1, 2], 4),
           ([2, -2], 2), ([-3, -2, -1], 2), ([0, 5, 10], 5), ([3, 7, 9], 4), ([8, -1, 2], 3)),
        _b({"nearest": True}, ([1], 2), ([-1], 2), ([6, -6], 4), ([5, 15, 25], 10),
           ([1, 2, 3], 3), ([-9, -8, -6, -2], 5), ([], 2)),
        _b({"offset": 1}, ([0, 1, 2], 4), ([-4, 6], 3), ([], 1)) +
        _b({"offset": -1, "nearest": True}, ([1, -3], 4), ([1, 0, 2], 3), ([0], 2)),
        _b({"residual": True}, ([3, 5, -1], 2), ([], 1), ([4, 5], 4)) +
        _b({"residual": True, "nearest": True}, ([5, 6, -2], 10)) +
        _b({"residual": True, "nearest": True, "offset": 2}, ([-1, 4, 5], 4), ([3], 2)),
        _b({"total": True}, ([], 4), ([-1, 3, 5], 2), ([1], 2)) +
        _b({"total": True, "nearest": True}, ([1, -1, 3], 2)) +
        _b({"total": True, "nearest": True, "offset": 1, "residual": True},
           ([3, 4, -3], 4), ([-5, 0, 1], 3)),
    ],
)


def _shares(weights, units, opts):
    n = len(weights)
    base = opts.get("base", 0)
    available = units - base * n
    adjusted = [min(w, opts.get("cap", w)) for w in weights]
    total = sum(adjusted)
    parts = [divmod(available * w, total) for w in adjusted]
    shares = [base + q for q, r in parts]
    if opts.get("complete"):
        order = sorted(range(n), key=lambda i: (-parts[i][1], i))
        for i in order[:units-sum(shares)]:
            shares[i] += 1
    return [shares, units-sum(shares)] if opts.get("report") else shares


_task(
    "shares", "tie",
    "Divide a nonnegative integer units among a nonempty list of positive integer weights. "
    "Return each floor(units * weight / sum of weights) in input order. Leave remainders undistributed.",
    "Break equal fractional remainders by awarding units to earlier input positions first.",
    '''def solve(weights, units, opts):
    return [units * w // sum(weights) for w in weights]
''',
    [
        ("complete", "When complete is true distribute all leftover units after flooring, "
         "one per recipient in decreasing order of the exact fractional remainders. "
         "Still return shares in input order."),
        ("base", "Allow a nonnegative integer base guaranteed to each recipient. Set these "
         "units aside first, then divide the remaining units by the usual rules and add back "
         "each guarantee. There are always enough units for all guarantees."),
        ("cap", "If positive integer cap is supplied, replace each weight greater than cap "
         "with cap before all proportional calculations. The guarantee remains unchanged."),
        ("report", "If report is true return [shares list, number of undistributed units] "
         "after all earlier rules."),
    ], _shares, [
        _b({}, ([1], 0), ([3], 5), ([1, 1], 1), ([1, 1], 2), ([3, 1], 5), ([1, 2, 3], 6),
           ([4, 2], 0), ([3, 1, 1], 3), ([2, 3, 1], 4), ([3, 4, 5], 11),
           ([1, 1, 1, 1], 2), ([100, 1, 2], 7)),
        _b({"complete": True}, ([1, 1], 1), ([1, 1, 1], 2), ([3, 1], 2), ([1, 3], 2),
           ([1, 5, 1], 4), ([1, 2], 0), ([3, 1, 2], 6), ([1, 2, 3], 5)),
        _b({"base": 1}, ([1, 1], 2), ([9, 1], 3), ([2, 3, 4], 6)) +
        _b({"base": 2, "complete": True}, ([3, 1], 6), ([1, 1, 1], 8), ([1, 7], 4)),
        _b({"cap": 2}, ([9, 1], 4), ([2, 4, 1], 5), ([1], 3)) +
        _b({"cap": 3, "complete": True}, ([4, 3], 5), ([1, 4, 8], 3)) +
        _b({"cap": 2, "base": 1, "complete": True}, ([1, 8, 2], 5)),
        _b({"report": True}, ([1, 1], 1), ([3], 7), ([2, 1, 3], 0)) +
        _b({"report": True, "base": 1, "cap": 1}, ([3, 1], 5)) +
        _b({"report": True, "base": 1, "cap": 2, "complete": True}, ([3, 1], 5), ([1, 4, 2], 4)),
    ],
)
