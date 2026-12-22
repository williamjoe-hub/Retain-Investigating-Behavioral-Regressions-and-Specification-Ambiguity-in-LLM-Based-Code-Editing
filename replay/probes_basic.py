"""Post-hoc probes for the first 16 holdout tasks, restricted to their initial API.

Draw short cases from mixtures of ordinary values and boundary or tie patterns.
The eight machines use only initial commands, with some deliberate boundary hits,
repeats and reversals. Every draw uses the supplied RNG. The caller rejects prior
suite inputs and repeats, and obtains expected values independently.

This is a designed stress sample, not a population distribution. It cannot probe
regressions confined to later options or commands. Different inputs may have the
same behavior, especially for username-check, lamp, reader and thermostat. Only
the first category is reachable in the initial menu, so vary its size directly.
Examples are intentionally small. Long traces and broad Unicode coverage are out
of scope, though phone and username probes include a few non-ASCII characters.
"""


def _draw(rng, alphabet, n):
    return "".join(rng.choice(alphabet) for _ in range(n))


def sample(task_id, rng):
    """Return a single JSON-compatible argument list. Do not call the tested code."""
    pick, number = rng.choice, rng.randint

    if task_id == "phone-clean":
        digits = "0123456789"
        a = _draw(rng, digits, number(1, 3))
        b = _draw(rng, digits, number(1, 4))
        c = _draw(rng, digits, number(1, 3))
        return [pick([a+b+c, f"0{a}-{b}", f"({a}) {b} {c}", f"+{a} {b}-{c}",
                      f"{a}{b}x{c}", f"{a}X{b}", f"call {a}.{b}", f"{a}２{b}",
                      f"00{a} + {c}", _draw(rng, " -X()abc", number(3, 6))]), {}]

    if task_id == "nearest-index":
        t, d = number(-8, 8), number(1, 4)
        values = pick([[t-d, t+d, t+2*d], [t, t+d, t, t-d], [t-d, t-d, t-3*d],
                       [t+d, t+2*d], [t-d], [number(-12, 12) for _ in range(number(3, 7))]])
        rng.shuffle(values)
        return [values, t, {}]

    if task_id == "timer-label":
        minutes = pick([0, 1, 9, 10, 59, 60, 61, 99, 100, 1439, 1440, number(0, 240)])
        seconds = pick([0, 1, 8, 9, 10, 11, 58, 59, number(0, 59)])
        return [pick([-1, 1]) * (minutes * 60 + seconds), {}]

    if task_id == "substring-hits":
        unit = pick(["x", "a", "ab", "A", "01", "+", "z.", "_", "xy", "b1"])
        adjacent = pick(["a", "!", " ", "_", "2"])
        text, needle = pick([
            (unit * number(3, 5), unit * 2),
            (unit * 2 + unit[0], unit + unit[0]),
            (unit + adjacent + unit, unit),
            (unit.swapcase() + unit + unit.swapcase(), unit),
            (adjacent + unit + adjacent, unit),
            (unit, unit + adjacent),
            ("x" + unit + " y" + unit, unit),
            (_draw(rng, "abcAB.", 8), _draw(rng, "abcAB.", number(1, 2))),
        ])
        return [text, needle, {}]

    if task_id == "range-filter":
        lo = number(-8, 5)
        hi = lo + pick([0, 1, 2, 4, 7])
        values = pick([[lo, hi, lo - 1, hi + 1, lo], [hi, lo, hi], [lo - 2, hi + 3],
                       [0, hi, lo + 1, lo - 1], [number(lo, hi) for _ in range(4)],
                       [number(-10, 12) for _ in range(number(2, 7))]])
        rng.shuffle(values)
        return [values, lo, hi, {}]

    if task_id == "name-initials":
        words = ["Ari", "b", "De", "de", "Mu", "Li", "Ana-Mae", "O'Neil", "J.", "van",
                 "R", "junior", "Chen", "LEE", "3rd", ".Ray"]
        body = pick([" ", " ", "  ", "\t", "\n"]).join(pick(words) for _ in range(number(1, 4)))
        return [pick(["", "", " "]) + body + pick(["", "", " "]), {}]

    if task_id == "score-order":
        n = number(2, 6)
        rows = [[pick(["E", "e", "a", "Ben", "Jo", "Al", "Li"]), number(-3, 3)] for _ in range(n)]
        if rng.randrange(2):
            rows[-1][1] = rows[0][1]
        if rng.randrange(4) == 0:
            rows[1][0] = rows[0][0]
        return [rows, {}]

    if task_id == "username-check":
        n = pick([2, 3, 3, 4, 6, 11, 12, 12, 13])
        text = pick("abcdz") + _draw(rng, "abxyzt0189", n - 1)
        if rng.randrange(3) == 0:
            i = pick([0, n - 1, number(0, n - 1)])
            ch = pick("7Z_") if i == 0 else pick("Z_-é２")
            text = text[:i] + ch + text[i+1:]
        return [text, {}]

    if task_id == "queue-call":
        a, b, c = ["+" + x for x in rng.sample("abcxyz", 3)]
        ops = pick([[a, b, a], [a, b, "call", c], [a, "call", a, b], ["call", a, "call", "call"],
                    [a, b, c, "call", b, a, "call"],
                    [pick([a, b, c, "call", "call"]) for _ in range(number(4, 9))]])
        return [" ".join(ops)]

    if task_id == "rally":
        target = number(2, 5)
        a, b = pick([("A", "B"), ("B", "A")])
        tied = (a + b) * (target - 1)
        return [target, pick([tied + a, tied + a + a, tied + b + a + b + b, a * target + b,
                              a * target + b * target + a, _draw(rng, "AB", number(4, 14))])]

    if task_id == "reader":
        n = number(1, 8)
        ops = pick([["next"] * (n + 1) + ["prev"], ["prev", "prev"] + ["next"] * number(1, 5),
                    ["next"] * number(1, n) + ["prev"] * number(1, n),
                    [pick(["next", "prev"]) for _ in range(number(3, 9))]])
        return [n, " ".join(ops)]

    if task_id == "lamp":
        step = pick(["up", "down"])
        prefix = pick([["power"], ["power", step, "power"], [step, "power"],
                       ["power", step, step, step], ["power", "power"], []])
        return [" ".join(prefix + [pick(["power", "up", "down"]) for _ in range(number(3, 7))])]

    if task_id == "tape":
        n = number(1, 6)
        ops = pick(["R" * n + "T", "LTT" + "R" * number(1, 4), "TRTLT",
                    "R" * (n-1) + "TLT", _draw(rng, "LRT", number(2, 10))])
        return [_draw(rng, "01", n), ops]

    if task_id == "thermostat":
        low, mid, high = pick([-2, 10, 17, 18]), pick([19, 20]), pick([21, 22, 27])
        temperatures = pick([[low, mid, high], [high, mid, low, mid], [low, low, high, high],
                             [mid, low, high, low], [pick([low, mid, high]) for _ in range(number(3, 8))]])
        return [" ".join(map(str, temperatures))]

    if task_id == "menu":
        n = number(1, 8)
        commands = pick(["D" * n + "U", "U" * (n + 1), "DU" * 2 + "D",
                         "U" * number(1, 5) + "D" * number(1, 5), _draw(rng, "UD", number(3, 10))])
        return [[n] + [number(1, 6) for _ in range(number(0, 2))], commands]

    if task_id == "vending":
        cost = number(1, 12)
        amount = pick([0, cost - 1, cost, cost + 1, 2 * cost, 2 * cost + 1])
        coin = "+" + str(amount)
        ops = pick([[coin, "buy", "refund"], [coin, "buy", "buy"], ["refund", coin, "buy"],
                    [coin, "+1", "buy", "buy"], [coin, "refund", coin, "buy"],
                    ["buy", coin, "buy", "+" + str(cost), "refund"]])
        return [cost, " ".join(ops)]

    raise ValueError(f"Unknown basic task {task_id!r}")
