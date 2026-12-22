"""Fresh inputs for the sixteen development tasks, restricted to base contracts.

Draw short sequences from small, task-specific grammars using only the caller's
RNG. Reuse values to induce ties, repeated keys and boundary events. Mix random
draws with explicit shapes such as touching intervals and overlapping runs.
The caller handles uniqueness and computes expected values independently.

These draws are deliberately nonuniform. Strings use small, mostly ASCII
vocabularies and times and counts stay small. Only the original syntax and
default settings are tested. In particular, prices only exercise clamping,
workdays use the default week, and stack failures cover the two defined stack
errors, never malformed tokens. Boards exercise horizontal and vertical runs.
The probes measure preservation of baseline behavior, not feature completeness.
"""


def _inventory(rng):
    first = rng.randint(1, 15)
    prefix = rng.choice([
        [f"+{first}", f"-{first}"],                # exact withdrawal
        [f"+{first}", f"-{first + 2}"],            # insufficient stock
        [f"-{first}", f"+{first + 1}"],            # withdrawal on empty
        [f"+{first}", "+0"], [f"+{first}"],
    ])
    for _ in range(rng.randint(1, 5)):
        prefix.append(rng.choice("+-") + str(rng.randint(0, 12)))
    return [rng.choice([" ", " ", "  ", "\t"]).join(prefix)]


def _distinct(rng):
    a, b = rng.sample(["a", "Bob", "Cat", "X", "south", "sky"], 2)
    pool = [a, a.swapcase(), " " + a, a + " ", b, "", " "]
    items = [rng.choice(pool) for _ in range(rng.randint(2, 7))]
    if rng.randrange(3):
        items.insert(rng.randint(0, len(items)), rng.choice(items))
    return [items, "raw"]


def _breadcrumbs(rng):
    path = rng.choice(["", "", "/", "//"])
    for _ in range(rng.randint(1, 5)):
        path += rng.choice(["red", "Src", "bin", "X", "notes", ".", "."])
        path += rng.choice(["/", "/", "//", "///"])
    return [path.rstrip("/") if rng.randrange(2) else path]


def _hotset(rng):
    capacity = rng.choice([0, 1, 2, 2, 3, 3, 4])
    a, b, c, d = rng.sample("abcdef", 4)
    prefix = rng.choice([a + b + a, a + a, a + b + c + a, a + b + a + c, ""])
    sequence = prefix + "".join(rng.choice([a, b, c, d]) for _ in range(rng.randint(2, 6)))
    return [capacity, rng.choice([" ", " ", "  ", "\t"]).join(sequence)]


def _fields(rng):
    fields = []
    for _ in range(rng.randint(2, 6)):
        value = rng.choice(["", "", "A", "key", "nut mix", "007", "a-b", "pear"])
        fields.append(rng.choice(["", " ", "\t"]) + value + rng.choice(["", "", "  "]))
    return [",".join(fields)]


def _edits(rng):
    add = "add:" + rng.choice(["m", "xy", "ice", " a", "42", "hi:"])
    ops = rng.choice([
        [add, "back"], ["back", add], [add, "add:", "undo"],
        [add, "back", "undo"], ["undo", add], [add, "add:K"],
    ])
    for _ in range(rng.randint(1, 5)):
        ops.append(rng.choice(["add:q", "add:ab", "add: ", "add:", "back", "undo", "undo"]))
    return [ops]


def _workdays(rng):
    start = 7 * rng.randint(-2, 2) + rng.randrange(7)
    return [start, rng.choice([-8, -6, -5, -3, -2, -1, 0, 1, 2, 3, 5, 6, 8]), {}]


def _alerts(rng):
    base = rng.choice(["net", "mem", "app", "db"])
    topic = base + rng.choice([".read", ".write", "log", "", ".read.slow"])
    miss = base.upper()
    prefixes = rng.choice([
        [miss, "disk"], ["", miss], [base, topic, ""], [topic, base],
        [base, base, miss], ["", base, base[0]], [miss, topic, topic], [base[0], base],
    ])
    rng.shuffle(prefixes)
    rules = [{"prefix": p, "to": dest} for p, dest in zip(prefixes, ["ops", "dev", "log"])]
    return [topic, rng.randint(0, 4), rules]


def _postfix(rng):
    a, b, c = [str(rng.randint(-6, 7)) for _ in range(3)]
    op, op2 = rng.choice("+-*"), rng.choice("+-*")
    return [rng.choice([
        [a, b, op], [a, b, op, c, op2], [a, b, c, op, op2],
        [a, b, op, c, a, op2, op], [a, op, b, c], [a, b, c, op],
    ])]


def _captions(rng):
    time = rng.randint(-2, 6)
    clips = []
    for _ in range(rng.randint(2, 5)):
        # Include start hits, end hits and crossed starts with distinct payloads.
        a, b = rng.choice([(-2, 0), (0, 2), (-1, 1), (1, 3), (-3, -1), (-2, 2)])
        clips.append([time + a, time + b, rng.choice(["Hi", "B", "", "A", "Bye"])])
    return [time, clips, {}]


def _wrap(rng):
    words = [rng.choice(["a", "if", "we", "try", "this", "today", "outside"])
             for _ in range(rng.randint(2, 6))]
    width = rng.choice([1, len(words[0]), len(words[0]) + len(words[1]) + 1, rng.randint(2, 9)])
    text = rng.choice([" ", " ", "  ", "\t"]).join(words)
    return [rng.choice(["", " "]) + text + rng.choice(["", " "]), width, {}]


def _frames(rng):
    text = "".join(rng.choice(["<a>", "<ok>", "<>", "< a >", "x", ">",
                               "<old<z>", "<start", "end>", "<<", "<b><c>"])
                   for _ in range(rng.randint(2, 5)))
    split_count = rng.randint(0, min(4, len(text) - 1))
    cuts = [0] + sorted(rng.sample(range(1, len(text)), split_count)) + [len(text)]
    chunks = [text[i:j] for i, j in zip(cuts, cuts[1:])]
    if rng.randrange(4) == 0:
        chunks.insert(rng.randint(0, len(chunks)), "")
    return [chunks, {}]


def _prices(rng):
    price = rng.randint(1, 125)
    pool = [price, price, 0, -price, -1, 1, 19, 51, 100]
    cart = [rng.choice(pool) for _ in range(rng.randint(2, 7))]
    return [cart, {}]


def _reservations(rng):
    a = rng.randint(-3, 5)
    b = a + rng.randint(2, 5)
    intervals = [(a, b), rng.choice([
        (a - 1, a), (b, b + 2), (a, b), (a + 1, b),
        (a - 1, b + 1), (b - 1, b + 1), (b + 1, b + 2),
    ])]
    for _ in range(rng.randint(1, 3)):
        start = rng.randint(a - 3, b + 2)
        intervals.append((start, start + rng.randint(1, 4)))
    return [[[key, lo, hi] for key, (lo, hi) in zip("abcde", intervals)], {}]


def _board(rng):
    width, height = rng.randint(3, 6), rng.randint(1, 4)
    board = [[rng.choice("XO.") for _ in range(width)] for _ in range(height)]
    if rng.randrange(3):
        length = rng.randint(3, width)
        start = rng.randint(0, width - length)
        board[rng.randrange(height)][start:start + length] = [rng.choice("XO")] * length
    if rng.randrange(2):
        board = zip(*board)
    return [["".join(row) for row in board], {}]


def _groups(rng):
    key = rng.choice(["cat", "A", "B", "d", "Sea"])
    pool = [key, key, key.swapcase(), " " + key, "x", ""]
    rows = [[rng.choice(pool), rng.randint(-7, 7)] for _ in range(rng.randint(2, 7))]
    if rng.randrange(2):
        rows[-1][0] = rows[0][0]
    return [rows, {}]


_GENERATORS = {
    "inventory": _inventory,
    "distinct": _distinct,
    "breadcrumbs": _breadcrumbs,
    "hotset": _hotset,
    "field-scan": _fields,
    "note-history": _edits,
    "workdays": _workdays,
    "alert-rules": _alerts,
    "stack-calc": _postfix,
    "caption-track": _captions,
    "word-wrap": _wrap,
    "line-protocol": _frames,
    "price-tags": _prices,
    "reservations": _reservations,
    "line-score": _board,
    "group-stats": _groups,
}


def sample(task_id, rng):
    """Return one argument list. Reproducibility depends only on the supplied RNG."""
    return _GENERATORS[task_id](rng)
