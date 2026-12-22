"""Four original, additive task chains. Only the first revision has starter code."""
import json

TASKS = []


def add(name, base, seed, steps, oracle, groups):
    assert len(steps) == 4 and len(groups) == 5
    seen, tests = set(), []
    for i, group in enumerate(groups):
        tests.append([])
        for args in group:
            key = json.dumps(args, sort_keys=True)
            assert key not in seen, (name, key)
            seen.add(key)
            tests[-1].append([list(args), oracle(*args)])
        assert len(group) >= (6 if i else 12)
    TASKS.append(dict(id=name, base=base, seed=seed, steps=steps, tests=tests))


def initial(*values):
    return [(v, {}) for v in values]


def prices(cart, rules):
    # Track original row indices to break ties and restore input order.
    amounts = [max(0, p) for p in cart]
    eligible = sorted((i for i, p in enumerate(cart) if p > 0 and i not in rules.get("skip", [])),
                      key=lambda i: (-cart[i], i))
    for rank, i in enumerate(eligible, 1):
        if rules.get("free") and rank % rules["free"] == 0:
            amounts[i] = 0
        else:
            amounts[i] -= cart[i] * rules.get("percent", 0) // 100
    balance = rules.get("credit", 0)
    for i in sorted(eligible):
        used = min(balance, amounts[i])
        amounts[i] -= used
        balance -= used
    return amounts


add("price-tags",
    "solve(cart, rules) returns a list of final prices in input order, one per signed integer "
    "price in cents. Treat nonpositive prices as zero. Initially rules is empty.",
    """def solve(cart, rules):
    result = []
    for p in cart:
        if p <= 0:
            result.append(0)
        else:
            result.append(p)
    return result
""", [
    "Allow percent (integer 0..100). Deduct floor(price * percent / 100) from each positive price.",
    "Allow free (positive integer N). Rank positive entries by decreasing original price, "
    "earlier input first on ties. Every Nth entry (ranks N, 2N, ...) becomes free. "
    "Apply percent only to other entries. Keep output in input order.",
    "Allow skip, a list of zero-based indices. These entries retain the base price clamped "
    "to zero and never participate in discounts or ranks. Ignore absent indices.",
    "Allow credit, a nonnegative number of cents. After all discounts spend this credit on "
    "unskipped entries in input order, exhausting each before moving on. Never go below zero."
    ], prices, [
    initial([], [0], [-1], [1], [13], [100, 100], [1, 0, 2], [-3, -2], [11, 7, 3],
            [3, 4, 3, 8], [-1, 2, 0, -9], [99999, 4]),
    [([1, 3, 5], {"percent": 50}), ([99], {"percent": 1}), ([-5, 0, 6], {"percent": 80}),
     ([30], {"percent": 100}), ([5, 10], {"percent": 0}), ([101, 101, 98], {"percent": 33})],
    [([1, 10, 5], {"free": 2}), ([9, 9, 9], {"free": 2}), ([3, 4, 1], {"free": 1}),
     ([7, 6, 5, 4], {"percent": 25, "free": 2}), ([0, -4, 6], {"free": 2}),
     ([5, 1, 8, 5, 7, 2], {"free": 3, "percent": 10})],
    [([4, 8, 3], {"skip": [1], "free": 2}), ([3, 3, 3], {"skip": [0], "percent": 100}),
     ([0, -1, 1], {"skip": [1, 2], "free": 1}), ([12], {"skip": [2], "free": 1}),
     ([8, 8, 8, 8], {"skip": [0, 2], "free": 2, "percent": 25}),
     ([], {"skip": [], "percent": 99})],
    [([5, 7, 3], {"credit": 6}), ([0, -1, 3], {"credit": 9}), ([1, 2], {"credit": 0}),
     ([3, 7, 6], {"credit": 4, "skip": [0]}), ([9, 6, 8], {"credit": 7, "percent": 50}),
     ([5, 2, 5, 9], {"credit": 5, "free": 2, "percent": 20, "skip": [1]})]])


def slots(ops, rules):
    active = {}
    decisions = []
    gap = rules.get("gap", 0)
    for op in ops:
        key = op[0]
        if len(op) == 1:
            decisions.append(key in active)
            active.pop(key, None)
            continue
        a, b = op[1:3]
        rooms = op[3] if len(op) == 4 else ["main"]
        for room in rooms:
            if all(k == key or room != r or b + gap <= lo or hi + gap <= a
                   for k, (lo, hi, r) in active.items()):
                active[key] = a, b, room
                decisions.append(True)
                break
        else:
            decisions.append(False)
    return decisions


add("reservations",
    "solve(ops, rules) handles requests [id, start, end] in order for one initially empty room. "
    "IDs are distinct strings. Times are integers with start < end. Accept iff the half-open "
    "interval [start,end) overlaps no accepted interval. Return a boolean list, one per request. "
    "Initially rules is empty.",
    """def solve(ops, rules):
    accepted, answers = [], []
    for name, start, end in ops:
        for a, b in accepted:
            if start < b and end > a:
                answers.append(False)
                break
        else:
            accepted.append((start, end))
            answers.append(True)
    return answers
""", [
    "Add [id] to cancel any active booking. Return True for a successful cancellation and False "
    "for an unknown or inactive id, still one result per operation.",
    "Allow reusing an id. If active, try to replace its interval while ignoring its own current "
    "booking. Failure preserves the old booking. Inactive ids book normally.",
    "Allow nonnegative integer gap in rules. Require at least gap time units between successive "
    "bookings in either chronological direction. Default 0.",
    "A booking may include a fourth element, an ordered list of room names. Choose the first "
    "available room, rejecting an empty list. Omitted means ['main']. Conflicts and gaps are "
    "room-local. IDs remain global, and successful replacement can move rooms."
    ], slots, [
    initial([], [["a", 0, 1]], [["b", -3, 0]], [["a", 0, 3], ["b", 3, 4]],
            [["a", 2, 4], ["b", 1, 2]], [["a", 1, 3], ["b", 1, 3]],
            [["a", 1, 7], ["b", 3, 5]], [["a", 2, 3], ["b", 1, 6]],
            [["a", 0, 3], ["b", 2, 5]], [["a", 3, 6], ["b", 1, 4]],
            [["a", 0, 2], ["b", 1, 4], ["c", 2, 3]],
            [["a", 0, 2], ["b", 5, 6], ["c", 3, 6]]),
    initial([["x"]], [["x", 1, 3], ["x"]], [["x", 0, 1], ["x"], ["x"]],
            [["a", 0, 2], ["b", 1, 3], ["b"]], [["a", 1, 4], ["a"], ["c", 2, 5]],
            [["a", 1, 4], ["b"], ["c", 2, 4]]),
    initial([["a", 1, 2], ["a", 1, 2]], [["a", 1, 4], ["a", 2, 5], ["b", 1, 2]],
            [["a", 1, 3], ["b", 4, 6], ["a", 2, 5], ["c", 1, 2]],
            [["a", 1, 3], ["a"], ["a", 1, 3]], [["a", 0, 4], ["b", 2, 3], ["b", 4, 5]],
            [["a", 0, 4], ["a", 1, 3], ["a"], ["b", 0, 5]]),
    [([["a", 0, 2], ["b", 2, 3]], {"gap": 1}), ([["a", 0, 2], ["b", 4, 6]], {"gap": 2}),
     ([["a", 5, 7], ["b", 2, 4]], {"gap": 2}), ([["a", 5, 7], ["b", 1, 3]], {"gap": 2}),
     ([["a", 2, 4], ["a", 0, 1], ["b", 2, 3]], {"gap": 2}),
     ([["a", 0, 2], ["a"], ["b", 1, 3]], {"gap": 5})],
    [([["a", 0, 1, []]], {}), ([["a", 0, 3, ["x"]], ["b", 0, 3]], {}),
     ([["a", 0, 3, ["x", "y"]], ["b", 1, 2, ["x"]]], {}),
     ([["a", 0, 3], ["b", 0, 3, ["main", "y"]], ["c", 0, 3, ["y"]]], {}),
     ([["a", 0, 3], ["a", 0, 3, ["x"]], ["b", 1, 2], ["a"]], {}),
     ([["a", 1, 3], ["b", 3, 4, ["main", "x"]], ["c", 3, 4, ["x"]]], {"gap": 1})]])


def score(board, rules):
    h, w = len(board), len(board[0])
    dirs = [(0, 1), (1, 0)]
    if rules.get("diag"):
        dirs += [(1, -1), (1, 1)]
    result = []
    for token in "XO":
        total = 0
        for dr, dc in dirs:
            for row in range(h):
                for col in range(w):
                    r, c = row, col
                    if 0 <= r-dr < h and 0 <= c-dc < w:
                        continue
                    n = 0
                    while 0 <= r < h and 0 <= c < w:
                        if board[r][c] in (token, "*"):
                            n += 1
                            if n >= rules.get("size", 3):
                                total += 1
                                if rules.get("disjoint"):
                                    n = 0
                        else:
                            n = 0
                        r, c = r + dr, c + dc
        result.append(total)
    return result


def boards(options, *texts):
    return [(text.split("/"), options) for text in texts]


add("line-score",
    "solve(board, rules) scores a nonempty rectangular list of nonempty strings of X, O and . "
    "(blank). Return [X score, O score]. Award one per horizontal or vertical length-3 window "
    "filled with that player's token. Overlapping windows count. Initially rules is empty.",
    """def solve(board, rules):
    lines = board + [''.join(col) for col in zip(*board)]
    counts = [0, 0]
    for line in lines:
        for i in range(len(line) - 2):
            triple = line[i:i+3]
            if triple == 'XXX':
                counts[0] += 1
            elif triple == 'OOO':
                counts[1] += 1
    return counts
""", [
    "Allow rules.size (integer >= 2) to replace 3 for every window. Oversize windows score zero.",
    "If rules contains diag set to true, also score diagonals descending left and descending right. "
    "Each window counts once per direction. No wrapping.",
    "Allow * as a wildcard for either player. A window of only wildcards scores for both players.",
    "If disjoint is true in rules, only count non-overlapping windows separately for each player "
    "on each line. Greedily take the earliest match scanning right or down (down on diagonals) "
    "and resume after its last cell. Different lines and directions still score independently."
    ], score, [
    boards({}, ".", "X", "XXX", "OOO", "XXXX", "OO.O", "X/X/X", "O/O/O/O",
           "XOX/OXO/XOX", "XXX/XXX/XXX", "OOOXXX", "XX./.XX", "XOO/XOO/XOO"),
    boards({"size": 2}, "XX", "O/O/O", "XX/OO", "X.OX", "XOX/XOO") +
    boards({"size": 4}, "XXXXXX", "XXX/OOO"),
    boards({"diag": True}, "X../.X./..X", "..O/.O./O..", "XXX/XXX/XXX", "OOO./.OOO/..OO") +
    boards({"diag": True, "size": 2}, "XO/OX", "XXX/.O."),
    boards({}, "***", "X*X", "O**X", "*/*/O") +
    boards({"diag": True, "size": 2}, "*/X", "X*/**", "*O/X*"),
    boards({"disjoint": True}, "XXXX", "OOOOOO", "X****O", "X/X/X/X") +
    boards({"disjoint": True, "diag": True, "size": 2}, "**X/**X/XXO", ".OO/XO./OXX", "****")])


def aggregate(rows, rules):
    groups = {}
    for key, value in rows:
        if rules.get("fold"):
            key = key.casefold()
        if value is None and rules.get("missing") == "drop":
            continue
        groups.setdefault(key, []).append(value or 0)
    out = []
    for key, values in groups.items():
        kept = values[-rules["tail"]:] if rules.get("tail") else values
        total = sum(kept)
        out.append([key, len(kept), total, min(kept), max(kept)])
    if "top" in rules:
        out.sort(key=lambda item: -item[2])
        out = out[:rules["top"]]
    return out


def groups(options, *examples):
    # Use alternating key, value tuples to keep the fixture list compact.
    return [([[e[i], e[i+1]] for i in range(0, len(e), 2)], options) for e in examples]


add("group-stats",
    "solve(rows, rules) groups [string key, signed integer value] rows by exact key in order "
    "of first appearance. Return a list of lists [key, count, sum, min, max]. Initially rules is empty.",
    """def solve(rows, rules):
    data = {}
    for k, v in rows:
        if k not in data:
            data[k] = [k, 1, v, v, v]
        else:
            row = data[k]
            row[1] += 1
            row[2] += v
            row[3] = min(row[3], v)
            row[4] = max(row[4], v)
    return list(data.values())
""", [
    "Allow None values. Count them as zero unless rules['missing'] is 'drop'. "
    "In drop mode ignore those rows entirely, including for key order.",
    "When rules['fold'] is true, apply Unicode casefold to each key before grouping. "
    "Return casefolded keys. Keep all whitespace.",
    "Allow tail (positive integer) in rules. Compute all statistics on only the last tail "
    "retained rows of each group. The original first retained appearance still determines order.",
    "Allow top (nonnegative integer) in rules. Sort the resulting groups by descending sum "
    "with ties in previous order, and keep at most top groups. Omitted means preserve all in original order."
    ], aggregate, [
    groups({}, (), ("", 1), ("z", 0), ("c", -2), ("b", 5, "a", 3), ("A", 1, "a", 3),
           ("b", -1, "b", 0), ("t", 2, "t", 2), ("a", 9, "a", -2, "a", 4),
           ("x", 1, "y", 2, "x", 3), ("a", 1, " a", -1), ("X", -4, "Z", 0, "X", -2)),
    groups({}, ("a", None), ("b", -5, "b", None), ("x", None, "x", 3)) +
    groups({"missing": "drop"}, ("a", None), ("a", None, "b", 3, "a", 0), ("x", 1, "x", None)),
    groups({"fold": True}, ("ß", 1, "SS", 3), ("X", 1), ("A", 1, " a", 3),
           ("Σ", -1, "ς", -2), ("A", None, "a", -1)) +
    groups({"fold": True, "missing": "drop"}, ("Z", None, "Y", 5, "z", -1)),
    groups({"tail": 1}, ("a", 1, "a", 2), ("x", 2, "y", 1, "x", 0), ("a", 3, "a", None)) +
    groups({"tail": 2}, ("a", 8, "a", -4, "a", 0), ("a", 2)) +
    groups({"tail": 1, "fold": True, "missing": "drop"}, ("x", 1, "X", 5, "x", None)),
    groups({"top": 0}, ("a", 7)) +
    groups({"top": 1}, ("b", -2, "a", -2), ("x", -3, "y", 0), ("A", None, "B", -4)) +
    groups({"top": 3}, ("a", 1, "c", 3, "b", 1), ()) +
    groups({"top": 2, "fold": True, "tail": 1, "missing": "drop"},
           ("A", 9, "b", 3, "a", 2, "C", None, "c", 3))])
