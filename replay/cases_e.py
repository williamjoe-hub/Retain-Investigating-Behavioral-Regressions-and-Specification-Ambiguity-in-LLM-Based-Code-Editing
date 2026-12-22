"""Holdout E: original, deterministic state machines with additive command sets.

The prompts contain the initial implementation and the requested edits only.
Each expected answer comes from a separate local oracle over fixed test inputs.
"""

import json

TASKS = []


def _task(name, base, seed, steps, oracle, rounds):
    assert len(steps) == 4 and len(rounds) == 5
    seen = set()
    tests = []
    for stage, group in enumerate(rounds):
        assert len(group) >= (12 if stage == 0 else 6), name
        cases = []
        for args in group:
            key = json.dumps(args, sort_keys=True)
            assert key not in seen, (name, key)
            seen.add(key)
            cases.append((list(args), oracle(*args)))
        tests.append(cases)
    TASKS.append(dict(id=name, base=base, seed=seed, steps=steps, tests=tests))


def _single(*groups):
    return [[(x,) for x in group] for group in groups]


def _queue(line):
    waiting = []
    called = []
    for cmd in line.split():
        if cmd == "call":
            if waiting:
                called.append(waiting.pop(0))
        elif cmd == "again":
            if called and called[-1] not in waiting:
                waiting.append(called[-1])
        elif cmd == "rotate":
            waiting = waiting[1:] + waiting[:1]
        else:
            key = cmd[1]
            if cmd[0] == "+" and key not in waiting:
                waiting.append(key)
            elif cmd[0] == "-" and key in waiting:
                waiting.remove(key)
            elif cmd[0] == "^" and key in waiting:
                waiting.remove(key)
                waiting.insert(0, key)
    return ["".join(waiting), "".join(called)]


_task(
    "queue-call",
    "solve(line) processes whitespace-separated commands on an empty waiting queue. "
    "+x appends a single lowercase letter x unless already waiting. The command call "
    "removes the front letter and logs it, ignoring an empty queue. Called letters may "
    "join again. Return [waiting letters, call log] as two concatenated strings in order.",
    '''def solve(line):
    queue = ""
    log = ""
    for cmd in line.split():
        if cmd == "call":
            if queue:
                log += queue[0]
                queue = queue[1:]
        elif cmd[1] not in queue:
            queue += cmd[1]
    return [queue, log]
''',
    [
        "Add -x to remove x from the waiting queue without logging it. Ignore absent letters.",
        "Add ^x to move an already waiting x to the front, keeping all other letters in order. "
        "Ignore absent letters.",
        "Add rotate to move the front letter to the back without logging it. Ignore an empty queue.",
        "Add again to append the last logged letter to the queue without changing the log. "
        "Ignore if the log is empty or that letter is already waiting.",
    ], _queue, _single(
        ["", "call", "+a", "+z +z", "+a call", "call +x", "+a +b +a", "+x +y call",
         "+b call +b call", "+z call call", " +a   +b call +a", "+a +b +c call call +d"],
        ["-x", "+a -a", "+a +b -a call", "+x -y call", "+b -b +b", "+x call -x"],
        ["^x", "+a ^a", "+a +b ^b call", "+a +b +c ^c ^b", "+x -x ^x", "+x +y ^x -x call"],
        ["rotate", "+a rotate", "+a +b rotate call", "+a +b +c rotate rotate",
         "+x +y ^y rotate -x", "+b +a -b rotate call"],
        ["again", "+a call again again", "+a +b call again call", "+a call +x +a again",
         "+x call +y call -x again", "+x call again -x again", "+a +b call again ^a rotate call again"],
    ),
)


def _rally(target, events):
    games = [0, 0]
    points = [0, 0]
    value = 1
    for token in events:
        if token == "D":
            value = 2
        elif token == "S":
            points.reverse()
        elif token in "ab":
            who = int(token == "b")
            points[who] = max(0, points[who] - 1)
        elif token in "AB":
            points[int(token == "B")] += value
            value = 1
        if points[0] == points[1]:
            continue
        leader = int(points[1] > points[0])
        if token == "C" or (points[leader] >= target and points[leader] - points[1-leader] >= 2):
            games[leader] += 1
            points = [0, 0]
    return games + points


_task(
    "rally",
    "solve(target, events) scores a string of single-character events. A or B gives one point "
    "to that player. After each event a player with at least target points and a lead of at "
    "least two wins a game. Then reset both point counts to zero. Start at zero, target is "
    "an integer >= 2. Return [A games, B games, A points, B points].",
    '''def solve(target, events):
    ga = gb = a = b = 0
    for event in events:
        if event == "A":
            a += 1
        elif event == "B":
            b += 1
        if a >= target and a >= b + 2:
            ga += 1
            a = b = 0
        elif b >= target and b >= a + 2:
            gb += 1
            a = b = 0
    return [ga, gb, a, b]
''',
    [
        "Add a and b to subtract one current point from A or B respectively, with a floor of "
        "zero. Check for a game win even after a subtraction.",
        "Add S to swap just the players' current point totals. Keep their game counts.",
        "Add D to make the next A or B event award two points in one step. Repeated D does "
        "not stack. Other events neither cancel nor consume this effect, even across a game reset.",
        "Add C to award the game immediately to the current leader and reset points, regardless "
        "of target or margin. On a tie C does nothing.",
    ], _rally, [
        [(2, ""), (2, "A"), (2, "B"), (2, "AA"), (2, "BBA"), (3, "AAB"),
         (3, "AABA"), (3, "ABABA"), (2, "ABB"), (2, "ABBAAA"), (3, "AAABBB"),
         (4, "AABBABABBB"), (2, "AABBA")],
        [(3, "a"), (3, "Bbb"), (2, "ABAb"), (2, "BABa"), (3, "AAaB"), (3, "BBBba")],
        [(2, "AS"), (3, "BSS"), (2, "AABS"), (3, "AABSa"), (2, "ABSBA"), (2, "BSbA")],
        [(3, "DA"), (2, "DBA"), (4, "DDAB"), (3, "DSbB"), (2, "ABADbB"), (3, "ADAB")],
        [(3, "C"), (4, "AC"), (2, "ABC"), (3, "ABSACB"), (3, "ABaC"),
         (2, "BDCAB"), (4, "DBSCAC")],
    ],
)


def _reader(n, line):
    page = 1
    marks = set()
    for event in line.split():
        if event == "cut":
            if n > 1:
                marks = {x - int(x > page) for x in marks if x != page}
                n -= 1
        elif event == "jump":
            if marks:
                page = min((m for m in marks if m > page), default=min(marks))
        elif event == "mark":
            marks.symmetric_difference_update([page])
        elif event.startswith("to:"):
            page = int(event[3:])
        else:
            page += 1 if event == "next" else -1
        page = min(n, max(1, page))
    return [n, page, sorted(marks)]


_task(
    "reader",
    "solve(n, line) starts on page 1 of a book with n >= 1 pages. Whitespace-separated "
    "commands next and prev move one page and stop at either end. Return [page count, current "
    "page, sorted list of bookmarks]. Initially the book has no bookmarks.",
    '''def solve(n, line):
    page = 1
    for op in line.split():
        if op == "next" and page < n:
            page += 1
        if op == "prev" and page > 1:
            page -= 1
    return [n, page, []]
''',
    [
        "Add to:N to go directly to the signed decimal page number N, clamped to the book bounds.",
        "Add mark to toggle a bookmark on the current page.",
        "Add jump to go to the first bookmarked page strictly after the current one, wrapping "
        "to the smallest bookmark if necessary. No bookmarks means no change.",
        "Add cut to delete the current page and its bookmark, renumbering later pages and marks "
        "down by one. Stay at the same number unless past the new end. Ignore cut on a one-page book.",
    ], _reader, [
        [(1, ""), (5, ""), (1, "next"), (1, "prev"), (2, "next"), (2, "next next"),
         (3, "prev next"), (4, "next prev"), (2, "prev prev"), (4, "next next next"),
         (3, "next next next prev"), (8, " next  next prev ")],
        [(5, "to:-4"), (3, "to:9"), (5, "to:3 prev"), (1, "to:5"), (12, "to:11 next"), (7, "next to:0")],
        [(1, "mark"), (2, "mark mark"), (4, "next mark prev mark"), (3, "to:9 mark"),
         (4, "mark next mark prev mark"), (5, "to:4 mark prev mark next")],
        [(3, "next jump"), (3, "mark next jump"), (3, "mark jump"), (5, "to:4 mark to:2 mark jump"),
         (5, "mark to:4 mark jump jump"), (5, "mark next mark mark next jump")],
        [(1, "mark cut"), (5, "to:5 mark cut"), (6, "to:4 mark to:2 cut jump"),
         (4, "mark next mark next mark prev cut"), (2, "cut cut"), (4, "next mark cut jump prev"),
         (3, "to:3 mark to:1 cut cut jump")],
    ],
)


def _lamp(line):
    on, level, locked, timer = False, 3, False, 0
    for cmd in line.split():
        if cmd == "reset":
            on, level, locked, timer = False, 3, False, 0
        elif cmd == "lock":
            locked = not locked
        elif cmd == "tick":
            if timer:
                timer -= 1
                if timer == 0:
                    on = False
        elif locked:
            continue
        elif cmd == "power":
            on = not on
            timer = 0
        elif cmd.startswith("set:"):
            on, level = True, int(cmd[4:])
        elif on:
            if cmd.startswith("sleep:"):
                timer = int(cmd[6:])
            else:
                level = max(1, min(5, level + (1 if cmd == "up" else -1)))
    return [on, level]


_task(
    "lamp",
    "solve(line) simulates a lamp, initially off with stored level 3. Commands are whitespace "
    "separated. power toggles the lamp without changing the stored level. Only while on, "
    "up and down adjust it by one, clamped to 1..5. Return [is_on boolean, stored level].",
    '''def solve(line):
    level = 3
    on = False
    for command in line.split():
        if command == "power":
            on = not on
        elif on and command == "up" and level < 5:
            level += 1
        elif on and command == "down" and level > 1:
            level -= 1
    return [on, level]
''',
    [
        "Add set:N for an integer N from 1 to 5. Set the stored level and turn on.",
        "Add lock to toggle a control lock, initially unlocked. While locked ignore power, "
        "up, down and set commands. Locking by itself leaves light and level unchanged.",
        "Add sleep:N to set or replace a timer for N positive ticks only when on and unlocked. "
        "The command tick counts down even when locked and turns off at zero. Manual power-off "
        "cancels a timer. Other commands do not advance it or reset it.",
        "Add reset to restore the complete initial state including lock and timer, even when locked.",
    ], _lamp, _single(
        ["", "up", "down", "power", "power power", "power up", "power down",
         "power up up up", "power down down down", "power up power down", "up down power up down",
         "power down power power", "power power power up"],
        ["set:1", "set:5 up", "power down set:4", "set:2 power", "set:3 set:1 down", "set:4 power set:2"],
        ["lock power", "power lock down", "lock set:4", "set:2 lock power lock up",
         "power lock lock power", "lock lock set:5 lock down"],
        ["sleep:1 power tick", "set:2 sleep:1 tick", "power sleep:2 tick", "power sleep:1 lock tick",
         "set:4 sleep:1 power power tick", "power sleep:1 sleep:2 tick", "power sleep:1 set:5 tick",
         "power lock sleep:1 tick"],
        ["set:5 reset", "power lock reset power", "power sleep:1 reset power tick",
         "set:1 lock reset set:2", "reset reset up", "set:4 sleep:1 lock reset tick power down"],
    ),
)


def _tape(bits, commands):
    cells = list(bits)
    pos = 0
    wrap = False
    clip = None
    for op in commands:
        if op in "LR":
            new = pos + (1 if op == "R" else -1)
            if wrap or 0 <= new < len(cells):
                pos = new % len(cells)
        elif op == "T":
            cells[pos] = "1" if cells[pos] == "0" else "0"
        elif op == "W":
            wrap = not wrap
        elif op == "C":
            clip = cells[pos]
        elif op == "P" and clip is not None:
            cells[pos] = clip
        elif op == "I":
            cells.insert(pos, "0")
        elif op == "D" and len(cells) > 1:
            cells.pop(pos)
            pos = min(pos, len(cells) - 1)
    return ["".join(cells), pos]


_task(
    "tape",
    "solve(bits, commands) operates on a nonempty string of zeroes and ones. Start at "
    "index 0. For each character of commands, L or R moves one cell left or right, staying "
    "put at a boundary, and T flips the current bit. Return [final bit string, zero-based index].",
    '''def solve(bits, commands):
    i = 0
    for op in commands:
        if op == "L":
            i = max(0, i - 1)
        elif op == "R":
            i = min(len(bits) - 1, i + 1)
        elif op == "T":
            bit = "0" if bits[i] == "1" else "1"
            bits = bits[:i] + bit + bits[i+1:]
    return [bits, i]
''',
    [
        "Add W to toggle wrapping, initially disabled. While enabled, moving past either "
        "end takes the cursor to the opposite end.",
        "Add a one-bit clipboard. C copies the current bit. P overwrites the current bit "
        "with the last copy, retaining it for reuse. P before any copy does nothing.",
        "Add I to insert a new 0 immediately before the current cell and focus the inserted cell. "
        "Do not change the clipboard or wrap mode.",
        "Add D to delete the current cell unless it is the sole cell. Focus the following cell "
        "if present and otherwise the new last cell, even in wrap mode. Preserve the clipboard.",
    ], _tape, [
        [("0", ""), ("1", "T"), ("0", "LTR"), ("11", "L"), ("01", "R"),
         ("010", "TT"), ("010", "RT"), ("10", "RRRT"), ("11", "RTL"),
         ("0101", "RTLTRT"), ("100", "RRRTLLL"), ("0110", "RRLT")],
        [("101", "WL"), ("00", "WRRT"), ("1", "WLR"), ("100", "WWLT"),
         ("110", "WLWT"), ("0101", "RRRWRLT")],
        [("1", "P"), ("10", "CRP"), ("01", "CRP"), ("101", "CTP"),
         ("100", "CRPRP"), ("010", "RCRCLP"), ("100", "CWLP")],
        [("1", "I"), ("101", "RIT"), ("0", "IIT"), ("10", "CIRP"),
         ("11", "WLIRR"), ("01", "RCIPR")],
        [("1", "D"), ("011", "RD"), ("010", "RRD"), ("100", "WLDR"),
         ("10", "CDP"), ("011", "RDITD"), ("10", "DDRDT")],
    ],
)


def _thermostat(line):
    running = paused = averaging = False
    switches = 0
    last = None
    lo, hi = 18, 21
    for op in line.split():
        if op.startswith("band:"):
            _, a, b = op.split(":")
            lo, hi = int(a), int(b)
        elif op in ("pause", "go"):
            paused = op == "pause"
        elif op == "force":
            running = not running
            switches += 1
        elif op == "avg":
            averaging = not averaging
        elif not paused:
            value = int(op)
            # Double the measurement for exact half-integer comparisons.
            twice = value + (last if averaging and last is not None else value)
            last = value
            if (running and twice >= 2 * hi) or (not running and twice <= 2 * lo):
                running = not running
                switches += 1
    return [running, switches]


_task(
    "thermostat",
    "solve(line) reads whitespace-separated signed integer temperatures. An initially off "
    "heater turns on at or below 18, off at or above 21, and holds its state in between. "
    "Return [final on/off boolean, total number of actual state changes].",
    '''def solve(line):
    on = False
    changes = 0
    for reading in line.split():
        x = int(reading)
        previous = on
        if x <= 18:
            on = True
        elif x >= 21:
            on = False
        if on != previous:
            changes += 1
    return [on, changes]
''',
    [
        "Add band:L:H to replace the lower and upper thresholds for subsequent readings. "
        "L and H are signed integers with L < H. The command itself never switches the heater.",
        "Add pause to ignore temperature readings until go. Start unpaused. These commands "
        "leave the heater unchanged. Band changes still take effect while paused.",
        "Add force to toggle the heater and count a change, even when paused. Keep the pause state.",
        "Add avg to toggle averaging, initially off. While enabled compare the exact mean of the "
        "current and previous nonignored raw readings to the thresholds. If no previous reading "
        "exists use the current one. Remember readings even with averaging off. Commands never "
        "clear the previous reading.",
    ], _thermostat, _single(
        ["", "18", "19", "21", "-5", "17 17", "18 20", "18 21", "22 20 19",
         "17 20 21 18", "0 -3 28 22 20", "18 21 18 21", "  18  19  20 "],
        ["band:0:2 1", "band:-5:0 -5 0", "17 band:1:5", "band:25:30 24",
         "band:0:9 0 8 9", "band:1:3 band:4:7 3 7"],
        ["pause 10", "17 pause 22", "pause pause 17 go 18", "go 18 go 21",
         "pause band:0:3 go 2", "18 pause 30 go 20"],
        ["force", "18 force 17", "pause force 30", "force force", "force band:0:2 2",
         "pause force go 21"],
        ["avg 18", "19 avg 18", "17 avg 25", "18 avg 23", "30 avg 10 10", "20 avg avg 18",
         "18 pause 40 avg go 19", "band:-5:0 -6 avg 5 force", "0 avg band:2:6 12"],
    ),
)


def _menu(counts, actions):
    group = 0
    cursors = [0] * len(counts)
    selected = set()
    for op in actions:
        current = (group, cursors[group])
        if op in "UD":
            delta = 1 if op == "D" else -1
            cursors[group] = (cursors[group] + delta) % counts[group]
        elif op in "LR":
            group = (group + (1 if op == "R" else -1)) % len(counts)
        elif op == "*":
            selected.symmetric_difference_update([current])
        elif op == "?" and selected:
            group, index = min(selected, key=lambda pair: (pair <= current, pair))
            cursors[group] = index
        elif op == "#":
            selected = {pair for pair in selected if pair[0] != group}
    return [group, cursors[group], [list(pair) for pair in sorted(selected)]]


_task(
    "menu",
    "solve(counts, actions) navigates a menu. counts is a nonempty list of positive item counts "
    "per category. All indices start at zero. Start at category 0, item 0. Each D or U character "
    "moves the active item down (+1) or up (-1) with wraparound. Return [category index, item "
    "index, list of starred pairs], initially with no stars.",
    '''def solve(counts, actions):
    item = 0
    for op in actions:
        if op == "D":
            item = (item + 1) % counts[0]
        elif op == "U":
            item = (item - 1) % counts[0]
    return [0, item, []]
''',
    [
        "Add R and L to change categories by +1 and -1 with wraparound. Each category remembers "
        "its own item index, initially zero.",
        "Add * to toggle a star at the active [category, item]. Return the pairs sorted by "
        "category then item, both ascending.",
        "Add ? to jump to the first starred pair strictly after the current pair in sorted order, "
        "wrapping to the first. This sets the destination category's remembered item. "
        "Ignore if nothing is starred.",
        "Add # to remove all stars in the current category only. Leave cursor positions unchanged.",
    ], _menu, [
        [([1], ""), ([2], "U"), ([1], "D"), ([1, 5], "UU"), ([2], "DD"),
         ([3], "DU"), ([3, 1], "UU"), ([5], "UDD"), ([4], "DDD"),
         ([2, 7], "DUD"), ([5, 2], "UUD"), ([3], "DDDD")],
        [([2, 3], "R"), ([2, 3], "LU"), ([3, 2], "DRDL"), ([3], "DR"),
         ([1, 2, 3], "LLD"), ([4, 2], "URDRD")],
        [([1], "*"), ([2], "**"), ([3], "U*D*"), ([2, 2], "R*L*"),
         ([2, 1], "*DR*L*"), ([3, 2], "U*R*L*")],
        [([2], "D?"), ([2], "*D?"), ([3], "*D*?"), ([3], "*U*D?"),
         ([2, 2], "D*R*?R"), ([3, 4], "*RU*D?L?"), ([1], "*?")],
        [([3], "#"), ([3], "*D*#"), ([3, 2], "*R*#"), ([2, 3], "D*R*L#?"),
         ([1, 2, 3], "*R*R*L#L#?"), ([2], "*D*#*?")],
    ],
)


def _vending(cost, line):
    credit = sold = returned = promo = 0
    stock = None
    auto = False
    for cmd in line.split():
        if cmd.startswith("+"):
            credit += int(cmd[1:])
        elif cmd.startswith("promo:"):
            promo = int(cmd[6:])
        elif cmd.startswith("limit:"):
            stock = int(cmd[6:])
        elif cmd == "auto":
            auto = not auto
        elif cmd == "refund":
            returned += credit
            credit = 0
        else:
            n = 2 if cmd == "pair" else 1
            due = cost * n - min(promo, cost)
            if credit < due or (stock is not None and stock < n):
                continue
            sold += n
            credit -= due
            promo = 0
            if stock is not None:
                stock -= n
            if auto:
                returned += credit
                credit = 0
    return [sold, credit, returned]


_task(
    "vending",
    "solve(cost, line) runs a vending machine with a positive integer unit cost. Commands are "
    "whitespace separated. +N adds N nonnegative cents to zero-initialized credit. "
    "buy sells one unit and deducts its cost if fully funded, otherwise does nothing. "
    "refund returns all remaining credit and zeroes it. Return [units sold, credit left, total "
    "cents refunded].",
    '''def solve(cost, line):
    sold = credit = returned = 0
    for op in line.split():
        if op.startswith("+"):
            credit += int(op[1:])
        elif op == "buy" and credit >= cost:
            credit -= cost
            sold += 1
        elif op == "refund":
            returned += credit
            credit = 0
    return [sold, credit, returned]
''',
    [
        "Add promo:N to set or replace a nonnegative discount in cents on the next successful "
        "sale, capped at one unit's cost. It survives refunds and failed attempts.",
        "Add limit:N to set remaining stock to exactly N nonnegative units. Stock starts unlimited. "
        "Successful sales reduce stock. Out-of-stock attempts have no effect.",
        "Add pair to buy two units atomically. Apply any promotion once to one of them. If either "
        "credit or stock is insufficient, leave everything unchanged.",
        "Add auto to toggle automatic change, initially off. When active, after each successful "
        "sale immediately refund the remaining credit as with refund. Never do this on failure.",
    ], _vending, [
        [(1, ""), (2, "+5"), (3, "buy"), (3, "refund"), (1, "+0 buy"),
         (2, "+2 buy"), (3, "+2 buy"), (4, "+1 +3 buy"), (2, "+5 buy buy buy"),
         (3, "+5 buy refund"), (2, "+1 refund +4 refund"), (5, "+9 refund buy +8 buy")],
        [(5, "+3 promo:2 buy"), (5, "promo:8 buy buy"), (2, "promo:0 +1 buy"),
         (4, "promo:3 promo:1 +1 buy"), (3, "promo:2 buy +1 buy"), (3, "promo:2 +5 refund +1 buy")],
        [(3, "limit:0 +5 buy"), (2, "limit:1 +8 buy buy"), (1, "limit:0 limit:2 +3 buy buy"),
         (5, "limit:0 promo:5 buy limit:1 buy"), (4, "limit:1 buy +4 buy"),
         (3, "+7 buy limit:0 buy refund")],
        [(3, "+6 pair"), (3, "+5 pair buy"), (3, "promo:7 +2 pair buy"),
         (4, "limit:1 +8 pair buy"), (5, "promo:3 +7 pair buy"),
         (3, "limit:2 +9 pair buy"), (4, "+5 promo:2 pair +1 pair")],
        [(2, "auto +5 buy buy"), (4, "auto +3 buy"), (4, "+5 auto auto buy"),
         (2, "auto limit:0 +5 buy"), (2, "auto +8 promo:1 pair"),
         (5, "+4 auto promo:9 buy refund"), (3, "auto +4 pair +3 pair")],
    ],
)
