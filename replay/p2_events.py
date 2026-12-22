"""Phase 2. Twenty event and grid tasks with paired first-change prompts.

Only base, seed, cumulative changes and (in the clarified arm) one convention
are prompt material. Each final reference resolves the convention and handles
all prefixes. No random sampling or model answers enter fixture construction.
"""
import inspect
import json
from textwrap import dedent


TASKS = []


def _batch(opts, *records):
    return [[*(r if isinstance(r, tuple) else (r,)), dict(opts)] for r in records]


def _boards(opts, *records):
    return _batch(opts, *(r.split('/') for r in records))


def _add(family, name, base, seed, clarification, steps, oracle, *groups):
    assert len(groups) == 5 and len(steps) == 4
    tests, seen = [], set()
    for stage, group in enumerate(groups):
        assert len(group) >= (6 if stage else 12), (name, stage)
        cases = []
        for args in group:
            key = json.dumps(args, sort_keys=True)
            assert key not in seen, (name, args)
            seen.add(key)
            result = oracle(*json.loads(key))
            assert json.loads(json.dumps(result)) == result
            cases.append([args, result])
        tests.append(cases)
    ref = inspect.getsource(oracle).replace('def ' + oracle.__name__ + '(', 'def solve(', 1)
    TASKS.append(dict(id='e2-' + name, family=family, base=base, seed=dedent(seed).strip() + '\n',
                      clarification=clarification, steps=steps, tests=tests, ref=ref))


def _mapping(key):
    return f"opts is a Python dictionary and opts.{key} means its optional '{key}' key."


def _flood(board, opts):
    h, w = len(board), len(board[0])
    seed = next((r, row.index('S')) for r, row in enumerate(board) if 'S' in row)
    reached = {seed}
    queue = [(seed, 0)]
    moves = [(0, 1), (0, -1), (1, 0), (-1, 0)]
    if opts.get('diag'):
        moves += [(i, j) for i in (-1, 1) for j in (-1, 1)]
    for (r, c), depth in queue:
        if depth >= opts.get('radius', h*w):
            continue
        for dr, dc in moves:
            y, x = r+dr, c+dc
            if opts.get('wrap'):
                y, x = y % h, x % w
            if 0 <= y < h and 0 <= x < w and (y, x) not in reached and board[y][x] != '#':
                reached.add((y, x))
                queue.append(((y, x), depth+1))
    if opts.get('rim'):
        return sum(i in (0, h-1) or j in (0, w-1) for i, j in reached)
    return len(reached)


_add('mapping', 'flood',
     'A rectangular list of strings contains walls #, floor . and exactly one floor source S. '
     'Count distinct cells reachable from S by orthogonal steps on floor, including S. '
     'By default edges block movement. opts starts empty.',
     '''
     def solve(board, opts):
         h, w = len(board), len(board[0])
         queue = [(i, row.index("S")) for i, row in enumerate(board) if "S" in row]
         seen = set(queue)
         for y, x in queue:
             for r, c in [(y-1,x), (y+1,x), (y,x-1), (y,x+1)]:
                 if 0 <= r < h and 0 <= c < w and board[r][c] != "#" and (r,c) not in seen:
                     seen.add((r,c))
                     queue.append((r,c))
         return len(seen)
     ''', _mapping('diag'), [
         'If opts.diag is 1, also allow one-step diagonal moves, even across blocked corners.',
         'When the optional wrap key is 1, reduce destination coordinates modulo the board dimensions.',
         'Allow the optional radius key, a nonnegative maximum number of steps from S inclusive.',
         'If the optional rim key is 1, count only reached cells on the outermost rows or columns. '
         'Interior cells still allow movement.',
     ], _flood,
     _boards({}, 'S', '.S', 'S#.', './S/.', 'S./..', 'S#/#.', 'S.#/#..', '.#./.S./.#.',
             '.#S/.#.', '.../#S#/...', '###/#S#/###', 'S..#./.##..'),
     _boards({'diag': 1}, 'S#/#.', '.#/#S', '.#./#S#/.#.', 'S.#/##.', 'S#./#.#/.#.', 'S./..'),
     _boards({'wrap': 1}, 'S#.', 'S/#/.', 'S#./###', 'S##./.#..') +
     _boards({'wrap': 1, 'diag': 1}, 'S##/###/##.', '.#./###/S##'),
     _boards({'radius': 0}, 'S..') + _boards({'radius': 1}, '.../.S./...', 'S..#.') +
     _boards({'radius': 2, 'diag': 1}, 'S###/#.##/##.#/###.') +
     _boards({'radius': 1, 'wrap': 1}, 'S#..', 'S../.../...'),
     _boards({'rim': 1}, '.../.S./...', '###/#S#/###', 'S../.../...', 'S..') +
     _boards({'rim': 1, 'radius': 1, 'diag': 1}, '.../.S./...') +
     _boards({'rim': 1, 'wrap': 1, 'radius': 1}, 'S#./.##/..#'))


def _pulses(bits, opts):
    previous = str(opts.get('initial', 0))
    target = '0' if opts.get('down') else '1'
    hits = []
    for i, bit in enumerate(bits):
        if bit == target and bit != previous:
            n = opts.get('stable', 1)
            if bits[i:i+n] == bit*n:
                hits.append(i)
        previous = bit
    return hits if opts.get('positions') else len(hits)


_add('mapping', 'pulse',
     'Given a string bits of zeroes and ones, count transitions from 0 to 1. The signal just '
     'before the string is 0. There is no implicit signal after the string. opts starts empty.',
     '''
     def solve(bits, opts):
         prev = "0"
         count = 0
         for bit in bits:
             if prev == "0" and bit == "1":
                 count += 1
             prev = bit
         return count
     ''', _mapping('down'), [
         'If opts.down is 1, count transitions from 1 to 0 instead.',
         'Allow optional initial in opts, integer 0 or 1, to set the signal just before the string.',
         'Allow optional stable in opts, a positive integer N. Count a transition only if its '
         'new bit persists for at least N consecutive samples including that position. Never filter the input.',
         'If optional positions in opts is 1, return the ascending list of zero-based transition '
         'indices in bits instead of their count. Use the first sample of the new run.',
     ], _pulses,
     _batch({}, '', '0', '1', '00', '11', '01', '10', '010', '101', '110110', '000111', '10101010'),
     _batch({'down': 1}, '1', '01', '10', '101', '111', '011001', '000'),
     _batch({'initial': 1}, '111', '10', '1010', '010') +
     _batch({'initial': 1, 'down': 1}, '0', '00100', '101'),
     _batch({'stable': 2}, '1', '11', '01101', '1001101') +
     _batch({'stable': 3, 'initial': 1, 'down': 1}, '00011', '00100010'),
     _batch({'positions': 1}, '', '1', '11011') +
     _batch({'positions': 1, 'down': 1}, '10010') +
     _batch({'positions': 1, 'stable': 2, 'initial': 1}, '1101011') +
     _batch({'positions': 1, 'stable': 2, 'initial': 1, 'down': 1}, '0010100'))


def _filter(grid, opts):
    h, w = len(grid), len(grid[0])
    offsets = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)
               if (i*j and opts.get('corners')) or abs(i)+abs(j) == 1 or (not i and not j and opts.get('self'))]
    for _ in range(opts.get('rounds', 1)):
        def at(i, j):
            return grid[i][j] if 0 <= i < h and 0 <= j < w else opts.get('pad', 0)
        grid = [[sum(at(y+i, x+j) for i, j in offsets) for x in range(w)] for y in range(h)]
    return grid


_g = [[1, -3, 2], [0, 4, 1]]
_row = [[1, 2, 3]]
_sq = [[1, 2], [3, 4]]
_col = [[2], [-1]]
_wide = [[1, 1, 1], [1, 0, 1], [1, 1, 1]]

_add('mapping', 'stencil',
     'Replace every cell in a nonempty rectangular integer grid simultaneously by the sum '
     'of its four orthogonal neighbors. Missing neighbors contribute zero. Return the new '
     'list of lists of the same dimensions. opts starts empty.',
     '''
     def solve(grid, opts):
         h, w = len(grid), len(grid[0])
         out = [[0] * w for _ in range(h)]
         for r in range(h):
             for c in range(w):
                 for i, j in ((r-1,c), (r+1,c), (r,c+1), (r,c-1)):
                     if 0 <= i < h and 0 <= j < w:
                         out[r][c] += grid[i][j]
         return out
     ''', _mapping('self'), [
         'When opts.self is 1, also include the original value of the center cell once in each sum.',
         'If the optional corners key is 1, also include all four diagonal neighbors once.',
         'Allow an optional signed integer pad key. Each missing neighbor among the included '
         'directions contributes pad instead of zero.',
         'Allow the optional rounds key, a nonnegative integer number of iterations, default 1. '
         'Each iteration reads the last grid and uses the same settings. Zero returns the input grid.',
     ], _filter,
     _batch({}, [[0]], [[8]], [[-1]], [[1, 2]], [[3], [5]], [[1, 1, 1]], _row, _col, _g, _sq, _wide, [[0, 7], [2, -2]]),
     _batch({'self': 1}, [[-3]], [[1, -1]], _g, _sq, _col, _wide),
     _batch({'corners': 1}, _row, _g, _sq, _wide) + _batch({'corners': 1, 'self': 1}, _wide, _g),
     _batch({'pad': 1}, [[7]], _sq, _wide) + _batch({'pad': -2, 'corners': 1}, _row, _g) +
     _batch({'pad': 2, 'self': 1}, _col),
     _batch({'rounds': 0}, _g) + _batch({'rounds': 2}, _sq, _row, _wide) +
     _batch({'rounds': 2, 'self': 1, 'pad': -1}, _g) +
     _batch({'rounds': 3, 'corners': 1, 'pad': 2, 'self': 1}, _sq))


def _gravity(board, opts):
    horizontal = opts.get('horizontal')
    rows = board if horizontal else [''.join(col) for col in zip(*board)]
    def pack(section):
        line = '.' * section.count('.') + 'o' * section.count('o') + '@' * section.count('@')
        return line[::-1] if opts.get('reverse') else line
    rows = ['#'.join(map(pack, row.split('#'))) for row in rows]
    return rows if horizontal else [''.join(col) for col in zip(*rows)]


_add('mapping', 'gravity',
     'The board is a nonempty rectangular list of nonempty strings. It contains stones o '
     'and spaces represented by dots. Slide every stone straight down as far as possible, '
     'packing each column against the bottom. Return the board as strings. opts starts empty.',
     '''
     def solve(board, opts):
         rows = []
         for col in zip(*board):
             rows.append("." * col.count(".") + "o" * col.count("o"))
         return ["".join(row) for row in zip(*rows)]
     ''', _mapping('reverse'), [
         'If opts.reverse is 1, pack toward the top instead of the bottom.',
         'If the optional horizontal key is 1, pack each row to the right instead. '
         'With both horizontal and reverse set to 1, pack left.',
         'Allow fixed walls #. These stay in place and split each packing line into independent sections.',
         'Allow heavy stones @. Within each section pack all @ nearest the destination edge, '
         'then all o, then empty cells. Heavy stones can pass ordinary ones.',
     ], _gravity,
     _boards({}, '.', 'o', 'o.', 'o/.', './o', 'o./.o', '.o/o.', 'oo/..', './o/.', 'o../..o/...',
             'o.o/oo./...', 'ooo/.../ooo'),
     _boards({'reverse': 1}, './o', './o/.', '././o', 'o./.o', '../oo', '..o/.../o.o'),
     _boards({'horizontal': 1}, 'o..', 'oo./..o', '.o../oo..') +
     _boards({'horizontal': 1, 'reverse': 1}, '..o', '.o./..o', 'o.o/.o.'),
     _boards({}, 'o/#/.', 'o/./#/o/.', 'o#/.o/o#') + _boards({'reverse': 1}, './o/#/o') +
     _boards({'horizontal': 1}, 'o#..', 'o.#o..') + _boards({'horizontal': 1, 'reverse': 1}, '..#..o'),
     _boards({}, '@/o', '@/./o/#/@/.', '@o/o@/..') + _boards({'reverse': 1}, 'o/./@') +
     _boards({'horizontal': 1}, '@o.#@o') + _boards({'horizontal': 1, 'reverse': 1}, '.o@#o@.'))


def _gate(events, opts):
    present = set(opts.get('initial', ''))
    peak = len(present)
    for cmd in events[opts.get('begin', 0):opts.get('end')]:
        if cmd[0] == '+':
            present.add(cmd[1])
        else:
            present.discard(cmd[1])
        peak = max(peak, len(present))
    return peak if opts.get('peak') else ''.join(sorted(present))


def _events(opts, *lines):
    return _batch(opts, *(s.split() for s in lines))


_add('index', 'gate',
     'Process a list of events for a hall initially empty. Each +a admits visitor a and '
     'each -a removes them, with any single lowercase letter as ID. Ignore duplicate entries '
     'and absent departures. Return all present IDs sorted as one string. opts is initially {}.',
     '''
     def solve(events, opts):
         inside = set()
         for event in events:
             if event.startswith("+"):
                 inside.add(event[1])
             else:
                 inside.discard(event[1])
         return "".join(sorted(inside))
     ''', 'The end index is exclusive, so the event at end is omitted.', [
         'Optional end is a valid zero-based event index marking the end of the processed prefix. '
         'When omitted process the full list.',
         'Optional begin is an inclusive zero-based start index. Skip earlier events. '
         'Intersect this restriction with end when supplied.',
         'Optional initial is a string of lowercase IDs already present before processing the '
         'selected events.',
         'If optional peak is 1, return the largest number of visitors present, including the '
         'initial state, instead of the final string.',
     ], _gate,
     _events({}, '', '+a', '-a', '+b +a', '+a +a', '+a -a', '+z -y', '+a -a +a',
             '+b +c -b', '+a +c +b -c', '-a -a +z', '+y +b -b -b'),
     _events({'end': 0}, '+b', '+a +b') + _events({'end': 1}, '+a -a', '+b +a -b', '-x +y') +
     _events({'end': 2}, '+a +b -a +c'),
     _events({'begin': 1}, '+a +b', '+b +a -a', '+a +c +b') +
     _events({'begin': 1, 'end': 2}, '+a +b -b', '+a -b -a') +
     _events({'begin': 2, 'end': 1}, '+b +a -b'),
     _events({'initial': 'bc'}, '', '-b', '+a -c', '+b') +
     _events({'initial': 'a', 'end': 0}, '-a +c') +
     _events({'initial': 'ab', 'begin': 1, 'end': 2}, '-a -b +a'),
     _events({'peak': 1}, '', '+b +a -b', '-c +y +y', '+a -a +b -b') +
     _events({'peak': 1, 'initial': 'a', 'begin': 1}, '-a +c +d -c') +
     _events({'peak': 1, 'initial': 'bc', 'end': 1}, '-b +d'))


def _circle(names, k, opts):
    ring = list(names)
    i = opts.get('start', 1)-1
    direction = -1 if opts.get('reverse') else 1
    eliminated = []
    while len(ring) > opts.get('keep', 1):
        i = (i + direction*(k-1)) % len(ring)
        eliminated.append(ring.pop(i))
        if direction < 0:
            i -= 1
    return ''.join(eliminated if opts.get('out') else ring)


_add('index', 'circle',
     'A nonempty string of distinct letters lists players clockwise. Count the first as '
     'one, go clockwise around the circle, remove the kth counted player, then restart '
     'counting at one on the next remaining player. Repeat until one survives. k is positive. '
     'Return the surviving letter. opts is initially {}.',
     '''
     def solve(names, k, opts):
         players = list(names)
         i = 0
         while len(players) > 1:
             i = (i + k - 1) % len(players)
             players.pop(i)
         return players[0]
     ''', 'The start position is one-based, with 1 referring to the first letter.', [
         'Optional start specifies a valid position in the original string for the first '
         'player counted. The default is still the first player.',
         'If optional reverse is 1, count counterclockwise and restart on the next '
         'remaining player in that direction. Start still refers to the original string.',
         'Optional keep is a target number of survivors between 1 and the initial count. '
         'Stop as soon as this many remain. Return them as a string in original input order.',
         'If optional out is 1, return the eliminated players in removal order as one string '
         'instead, including when keep stops the game early.',
     ], _circle,
     _batch({}, ('a', 1), ('b', 5), ('ab', 1), ('ab', 2), ('ab', 3), ('abc', 2),
            ('abc', 4), ('abcd', 2), ('abcd', 3), ('acbz', 1), ('ABCDE', 8), ('xyzuvw', 3)),
     _batch({'start': 1}, ('ab', 2), ('abc', 3)) +
     _batch({'start': 2}, ('abc', 1), ('abcd', 2), ('xyzq', 7)) + _batch({'start': 3}, ('abcd', 3)),
     _batch({'reverse': 1}, ('abc', 1), ('abcd', 2), ('acbde', 2), ('zxayb', 3)) +
     _batch({'reverse': 1, 'start': 2}, ('ABCD', 2), ('abcde', 7)),
     _batch({'keep': 2}, ('ab', 1), ('abc', 1), ('abcde', 3), ('bca', 7)) +
     _batch({'keep': 3, 'reverse': 1, 'start': 2}, ('abcde', 1), ('xyzabc', 4)),
     _batch({'out': 1}, ('a', 2), ('ab', 2), ('abcd', 3), ('dbca', 8)) +
     _batch({'out': 1, 'keep': 2, 'reverse': 1, 'start': 2}, ('abcd', 3), ('qwerty', 2)))


def _banner(rows, shift, opts):
    result = []
    for i, text in enumerate(rows):
        if opts.get('lo', 0) <= i <= opts.get('hi', len(rows)-1):
            n = shift + opts.get('slope', 0)*i
            if opts.get('blank'):
                n = max(-len(text), min(n, len(text)))
                text = ' '*n + text[:len(text)-n] if n >= 0 else text[-n:] + ' '*(-n)
            else:
                n %= len(text)
                text = text[-n:] + text[:-n]
        result.append(text[::-1] if opts.get('flip') else text)
    return result


_sign = ['abc', 'def', 'ghi']
_tag = ['abcd', 'efgh']

_add('index', 'banner',
     'A banner is a nonempty list of equal-length nonempty strings. Rotate each row '
     'right by shift characters cyclically. Negative shifts rotate left. Return the list '
     'of resulting strings. opts is initially {}.',
     '''
     def solve(rows, shift, opts):
         out = []
         for row in rows:
             n = shift % len(row)
             out.append(row[-n:] + row[:-n])
         return out
     ''', 'Both lo and hi are inclusive indices, so the hi row also shifts.', [
         'Optional lo and hi are supplied together as valid zero-based row indices with '
         'lo <= hi. Rotate only the range from lo to hi and preserve other rows.',
         'Optional integer slope adds slope times the original zero-based row index to '
         'the shift amount for that row. Unselected rows remain unshifted.',
         'If optional blank is 1, replace rotation with a shift in the same direction. '
         'Discard displaced characters and fill the vacated columns with spaces, preserving width.',
         'If optional flip is 1, reverse every resulting string after processing, including '
         'rows outside the shift range. Preserve row order.',
     ], _banner,
     _batch({}, (['a'], 1), (['xy'], 1), (['xy'], -3), (['abc'], 0), (['abc'], 7),
            (_sign, 1), (_sign, -1), (_sign, 3), (_tag, 2), (_tag, -2), (_tag, 5), (['A B', 'dE '], 1)),
     _batch({'lo': 0, 'hi': 0}, (_sign, 1), (_tag, -1)) +
     _batch({'lo': 0, 'hi': 1}, (_sign, -1), (_tag, 2)) +
     _batch({'lo': 1, 'hi': 2}, (_sign, 1), (_sign, 5)),
     _batch({'slope': 1}, (_sign, 0), (_tag, -2)) + _batch({'slope': -1}, (_sign, 1), (_tag, 6)) +
     _batch({'slope': 2, 'lo': 1, 'hi': 1}, (_tag, 1), (_sign, 0)),
     _batch({'blank': 1}, (_sign, -1), (_tag, 2), (_sign, 5), (_tag, -5)) +
     _batch({'blank': 1, 'lo': 1, 'hi': 2, 'slope': 1}, (_sign, -1), (_sign, -3)),
     _batch({'flip': 1}, (_sign, 1), (_tag, -1), (_tag, 0)) +
     _batch({'flip': 1, 'lo': 1, 'hi': 1}, (_tag, 2)) +
     _batch({'flip': 1, 'blank': 1, 'slope': -1}, (_sign, 1), (_tag, -1)))


def _mail(days, opts):
    counts = [sum(1 for c in run if c not in opts.get('skip', '')) for run in days]
    if 'cap' in opts:
        counts = [min(k, opts['cap']) for k in counts]
    if 'day' in opts:
        n = opts['day']
        counts = counts[:n+1] if opts.get('cumulative') else counts[n:n+1]
    return sum(counts)


_mailbox = ['', 'aa', 'b', 'bcba']
_second = ['b', 'abca', '', 'cc']

_add('index', 'mail',
     'Each day is a string of lowercase letters, one letter per delivered envelope indicating '
     'its destination. days is a nonempty list of such strings in chronological order. '
     'Count all delivered envelopes including repeats. opts is initially {}.',
     '''
     def solve(days, opts):
         total = 0
         for daily in days:
             total += len(daily)
         return total
     ''', 'The day index is zero-based, starting at 0 for the earliest day.', [
         'Optional day is a valid day index. When supplied, count only deliveries on that day.',
         'Optional skip is a string of destination letters whose envelopes do not count, '
         'on any day.',
         'Optional cap is a nonnegative integer maximum per day. Apply it separately after '
         'ignoring skipped destinations.',
         'When optional cumulative is 1 and day is specified, include counts for every '
         'day up to and including that day. Without day, keep the full total.',
     ], _mail,
     _batch({}, [''], ['a'], ['bc'], ['', ''], ['b', 'b'], ['', 'xyz'], ['abc', ''], ['a', 'bb', 'ccc'],
            ['abca', 'xyz'], _mailbox, _second, ['zzzz']),
     _batch({'day': 1}, _mailbox, _second) + _batch({'day': 2}, _mailbox, _second) +
     _batch({'day': 3}, _mailbox, _second),
     _batch({'skip': 'ab'}, _mailbox, _second, ['a'], ['c']) +
     _batch({'skip': 'c', 'day': 3}, _mailbox, _second),
     _batch({'cap': 1}, _mailbox, _second) + _batch({'cap': 0}, _mailbox) +
     _batch({'cap': 2, 'skip': 'b'}, _mailbox) + _batch({'cap': 1, 'day': 1}, _mailbox, _second),
     _batch({'cumulative': 1, 'day': 2}, _mailbox, _second) +
     _batch({'cumulative': 1, 'day': 3, 'skip': 'a'}, _mailbox, _second) +
     _batch({'cumulative': 1, 'day': 3, 'cap': 1, 'skip': 'b'}, _mailbox, _second))


def _turns(values, opts):
    previous = 0
    changes = []
    for i in range(1, len(values)):
        delta = values[i] - values[i-1]
        if delta == 0 or abs(delta) < opts.get('threshold', 1):
            if opts.get('reset'):
                previous = 0
            continue
        if previous * delta < 0 and (not opts.get('up') or delta > 0):
            changes.append(i)
        previous = delta
    return changes if opts.get('locate') else len(changes)


_temp = [0, 2, 2, 0, 3, 1]
_wave = [1, -2, 2, 1, 3, 0]

_add('boundary', 'turns',
     'Given an integer temperature series, take differences between consecutive readings. '
     'Discard zeros and count changes of sign in the remaining sequence of differences. '
     'Return zero for fewer than two nonzero differences. opts is initially {}.',
     '''
     def solve(values, opts):
         last = 0
         count = 0
         for a, b in zip(values, values[1:]):
             if a != b:
                 if (b - a) * last < 0:
                     count += 1
                 last = b - a
         return count
     ''', 'Keep a nonzero difference when its absolute magnitude equals the threshold.', [
         'Optional positive integer threshold sets a lower cutoff on the absolute magnitude '
         'of differences kept. Discard differences too small before counting sign changes.',
         'When optional reset is 1, any discarded difference, including a zero, clears '
         'the last remembered sign. No sign change can span such a difference.',
         'When optional up is 1 count only transitions from falling to rising. '
         'Continue to track both signs.',
         'If optional locate is 1 return the ascending list of zero-based indices of the '
         'readings ending the differences that trigger counted changes, instead of the count.',
     ], _turns,
     _batch({}, [], [1], [1, 2], [2, 2], [1, 2, 3], [1, 2, 1], [0, 0, 1, 1, 0],
            [1, -1, 0], [5, 0, -2], [3, 4, 3, 4], _temp, _wave),
     _batch({'threshold': 2}, [0, 2, 0], [1, 4, 2], [0, 1, -1], _temp, _wave) +
     _batch({'threshold': 3}, [3, 0, 4]),
     _batch({'reset': 1}, _temp, [1, 2, 2, 1], [0, 1, 0]) +
     _batch({'reset': 1, 'threshold': 2}, _wave, [0, 3, 4, 1], [3, 0, 1, 3]),
     _batch({'up': 1}, _temp, _wave, [2, 1, 4], [1, 2, 1]) +
     _batch({'up': 1, 'reset': 1, 'threshold': 2}, _temp, _wave),
     _batch({'locate': 1}, _temp, _wave, [], [0, 2, 0]) +
     _batch({'locate': 1, 'up': 1, 'reset': 1, 'threshold': 2}, _temp, _wave))


def _admit(times, opts):
    accepted = []
    for now in times:
        if opts.get('blackout') and opts['blackout'][0] <= now < opts['blackout'][1]:
            continue
        if len(accepted) >= opts.get('quota', len(times)):
            break
        if not accepted or now - accepted[-1] > opts.get('cooldown', -1):
            accepted.append(now)
    return len(times) - len(accepted) if opts.get('rejected') else accepted


_ticks = [0, 1, 2, 3, 5, 8]
_bursts = [1, 1, 2, 4, 4, 6]

_add('boundary', 'admission',
     'Requests arrive at nondecreasing nonnegative integer times, possibly repeated. '
     'Initially admit every request and return the admitted timestamps in input order, '
     'with duplicates. opts is initially {}.',
     '''
     def solve(times, opts):
         return list(times)
     ''', 'An arrival exactly cooldown units after an admission is still rejected.', [
         'Optional positive integer cooldown imposes a waiting period after each admission. '
         'Reject requests within that interval. The first request has no prior cooldown. '
         'Rejected requests do not restart the wait.',
         'Allow optional blackout [a,b] with a < b. Reject requests with a <= time < b '
         'before applying the cooldown.',
         'Allow optional nonnegative integer quota. Once this many admissions have occurred, '
         'reject all remaining requests.',
         'If optional rejected is 1, return the number of rejected requests instead of '
         'the admitted timestamps. Count a rejected request only once.',
     ], _admit,
     _batch({}, [], [0], [2], [0, 0], [1, 2], [2, 3, 8], [0, 1, 1], [5, 5, 5],
            [3, 4, 7, 7], _ticks, _bursts, [10, 11, 12, 46]),
     _batch({'cooldown': 2}, [0, 2], [2, 3, 4, 5], [1, 3, 6], _ticks, _bursts) +
     _batch({'cooldown': 1}, [3, 4, 5]),
     _batch({'blackout': [1, 4]}, _ticks, _bursts, [1, 4], [1, 2, 3]) +
     _batch({'blackout': [0, 3], 'cooldown': 2}, _ticks, _bursts),
     _batch({'quota': 0}, [0], _ticks) + _batch({'quota': 2}, _bursts, [1, 1, 1]) +
     _batch({'quota': 1, 'cooldown': 1, 'blackout': [1, 3]}, _ticks, _bursts),
     _batch({'rejected': 1}, [], _ticks) + _batch({'rejected': 1, 'quota': 2}, _ticks, _bursts) +
     _batch({'rejected': 1, 'cooldown': 2, 'quota': 1, 'blackout': [2, 5]}, _ticks, _bursts))


def _mines(board, opts):
    mines = [(i, j) for i, row in enumerate(board) for j, ch in enumerate(row) if ch == '*']
    total = 0
    for r, row in enumerate(board):
        for c, ch in enumerate(row):
            if ch != '.':
                continue
            count = 0
            for i, j in mines:
                dy, dx = abs(r-i), abs(c-j)
                distance = max(dy, dx) if opts.get('square') else dy+dx
                if distance <= opts.get('radius', 1):
                    count += 1
            if count >= opts.get('need', 1):
                total += opts.get('weights', {}).get(str(count), 1)
    return total


_mine = '.*./.../*..'
_corners = '*.*/.../*.*'

_add('boundary', 'mines',
     'A rectangular board of strings contains mines * and empty dots. Count empty cells '
     'with at least one orthogonally adjacent mine. A cell contributes only once. '
     'There is no wrapping. opts is initially {}.',
     '''
     def solve(board, opts):
         mines = {(i, j) for i, row in enumerate(board) for j, c in enumerate(row) if c == "*"}
         total = 0
         for r, row in enumerate(board):
             for c, cell in enumerate(row):
                 if cell == "." and any((r+y,c+x) in mines for y,x in ((1,0),(-1,0),(0,1),(0,-1))):
                     total += 1
         return total
     ''', 'A mine lying exactly at the specified radius counts as within range.', [
         'Optional positive integer radius replaces orthogonal adjacency with a distance '
         'cutoff around each cell. Use Manhattan distance and count cells within range of a mine.',
         'If optional square is 1, use max of absolute row and column differences as distance. '
         'Without an explicit radius use 1, inclusive.',
         'Allow optional positive integer need. Count only empty cells with at least need distinct '
         'mines within range, default 1.',
         'Optional weights is a dictionary mapping decimal strings to integer scores. Each qualifying '
         'cell contributes the score for its number of in-range mines, or 1 if unlisted.',
     ], _mines,
     _boards({}, '.', '*', '*.', '..*', '***', '*.*', '*/./.', '*./..', '../..', '*./.*', _mine, _corners),
     _boards({'radius': 2}, '*..', '.*..', '*./..', _mine, _corners) + _boards({'radius': 3}, '*...'),
     _boards({'square': 1}, '*./..', _mine, _corners, '.../.*./...') +
     _boards({'square': 1, 'radius': 2}, '*../.../...', _mine),
     _boards({'need': 2}, '*.*', '*..', _mine) + _boards({'need': 3, 'square': 1}, _corners) +
     _boards({'need': 2, 'radius': 2}, _mine, '*...*'),
     _boards({'weights': {'1': 3, '2': 0}}, '*.', '*.*', _mine) +
     _boards({'weights': {'2': -1}, 'need': 2, 'radius': 2}, _mine, _corners) +
     _boards({'weights': {'4': 9}, 'need': 3, 'square': 1}, _corners))


def _batches(sizes, opts):
    totals = []
    count = 0
    for value in sizes:
        if totals and (count >= opts.get('items', len(sizes)) or
                       ('capacity' in opts and totals[-1]+opts.get('gap', 0)+value >= opts['capacity'])):
            count = 0
        if not count:
            totals.append(value)
        else:
            totals[-1] += opts.get('gap', 0)+value
        count += 1
    return len(totals) if opts.get('number') else totals


_cargo = [1, 4, 2, 2, 3]
_light = [1, 1, 1, 1, 1]

_add('boundary', 'parcels',
     'Pack positive integer parcel sizes in input order. Initially one batch holds all '
     'parcels. Return the list of batch sizes, one total per nonempty batch in packing '
     'order. Empty input returns an empty list. opts is initially {}.',
     '''
     def solve(sizes, opts):
         return [sum(sizes)] if sizes else []
     ''', 'If an addition would make the total exactly equal to capacity, start a new batch.', [
         'Optional capacity sets an integer upper cutoff on each batch total. Each individual '
         'parcel is strictly smaller than capacity. Greedily extend the current batch when '
         'allowed, otherwise start a new batch with that parcel. Never reopen an earlier batch.',
         'Allow optional positive integer items, an inclusive limit on the number of parcels '
         'in each batch. Make a new batch if either constraint would disallow the next parcel.',
         'Optional nonnegative integer gap adds packing material between consecutive parcels '
         'in the same batch. Include it in totals and in capacity checks, never at an end.',
         'If optional number is 1, return the number of batches instead of the list of totals.',
     ], _batches,
     _batch({}, [], [1], [2], [4, 2], [2, 4], [1, 3, 1], [1, 1], [8, 9, 2], _cargo, _light, [1, 7], [3, 1, 2, 4]),
     _batch({'capacity': 5}, [1, 4], [2, 3, 1], [3, 1, 1], _cargo, _light) +
     _batch({'capacity': 3}, [2, 1, 1]),
     _batch({'items': 2}, _cargo, _light, [1, 3, 2]) + _batch({'items': 1}, [3, 4]) +
     _batch({'items': 2, 'capacity': 6}, _cargo, _light),
     _batch({'gap': 2}, _cargo, _light) + _batch({'gap': 1, 'capacity': 5}, [1, 3], _light) +
     _batch({'gap': 1, 'capacity': 7, 'items': 2}, _cargo, _light),
     _batch({'number': 1}, [], [1], _cargo) + _batch({'number': 1, 'capacity': 5}, _cargo) +
     _batch({'number': 1, 'capacity': 6, 'items': 3, 'gap': 1}, _cargo, _light))


def _drums(notes, opts):
    width = 1
    output = ''
    for record in notes:
        if len(record) == 2:
            width = record[1]
        sound = record[0]
        if sound in opts.get('mute', ''):
            sound = '.'
        output += sound * width
    return output[:opts.get('limit')]


def _songs(opts, *scores):
    return _batch(opts, *([[s[0]] if len(s) == 1 else [s[0], int(s[1:])] for s in t.split()] for t in scores))


_add('missing', 'drums',
     'Render a list of [sound, duration] notes into one string. Each sound is one lowercase '
     'letter. Repeat it for its positive integer duration and concatenate in note order. '
     'opts is initially {}.',
     '''
     def solve(notes, opts):
         song = ""
         for sound, duration in notes:
             song += sound * duration
         return song
     ''', 'A missing duration reuses the most recent explicit duration, or one beat if none exists.', [
         'A one-item note [sound] may omit its duration. Use the default duration for such notes.',
         'Allow the dot as a rest. It follows the same duration rules as a sound and renders '
         'one dot per beat. An explicit rest duration is treated like any explicit duration.',
         'Optional mute is a string of lowercase letters. Replace each occurrence of a muted '
         'sound with a rest of the same duration, preserving timing.',
         'Optional nonnegative integer limit returns only the first limit beats of the rendered '
         'string including rests. Never add padding.',
     ], _drums,
     _songs({}, '', 'a1', 'b2', 'c3', 'x4', 'z1 y1', 'a2 a1', 'a1 b2 c1', 't2 s2', 'c1 a2 b3', 'a1 a1', 'b4 a1'),
     _songs({}, 'a', 'a2 b', 'a3 b c', 'x2 y1 z', 'a b3 c', 'b4 b a2 b'),
     _songs({}, '.2', 'a .2 b', 'a3 .', '. a2 .', 'a3 .1 b', 'a . b .3 .'),
     _songs({'mute': 'a'}, 'a1', 'a3 b', 'a .3 a', 'b2 a .') +
     _songs({'mute': 'bc'}, 'c .2 b', 'a3 b c2 a'),
     _songs({'limit': 2}, 'a3', '. b3', 'a1 b3 c') + _songs({'limit': 0}, 'a2 b') +
     _songs({'limit': 4, 'mute': 'a'}, 'a3 b .', '.2 a2 c3'))


def _meter(readings, opts):
    last = opts.get('initial', 0)
    increments = []
    for value in readings:
        if value is None:
            continue
        change = value-last
        if change < 0:
            change = change+opts['mod'] if 'mod' in opts else value
        increments.append(change)
        last = value
    return increments if opts.get('detail') else sum(increments)


_resets = [2, None, 1, 4]
_blank = [None, 3, 0, None, 2]

_add('missing', 'meter',
     'A counter starts at zero. Each nonnegative integer reading contributes its increase '
     'over the preceding reading. If it decreased, assume a reset to zero and contribute '
     'the current reading instead. Return the total of these increments. opts is initially {}.',
     '''
     def solve(readings, opts):
         last = total = 0
         for current in readings:
             total += current - last if current >= last else current
             last = current
         return total
     ''', 'Skip each None entirely, leaving the preceding counter value unchanged.', [
         'Allow None in place of an integer reading to denote a missing sample. Handle '
         'missing samples while computing the total.',
         'Optional initial is a nonnegative integer starting counter value replacing zero '
         'before any samples. A decrease still follows the reset rule.',
         'Optional positive integer mod makes each decrease indicate one rollover modulo mod '
         'instead of a reset. All readings and the initial value are then strictly below mod.',
         'If optional detail is 1 return the list of individual increments in order instead '
         'of the total, with one element per nonmissing sample.',
     ], _meter,
     _batch({}, [], [0], [4], [4, 4], [0, 1, 2], [1, 3, 8], [3, 2], [5, 0, 2], [1, 0, 0, 1],
            [4, 2, 3, 1], [1, 2, 2], [10, 8, 6]),
     _batch({}, [None], [1, None, 3], [2, None, 2], [4, None, None, 7], _blank, _resets),
     _batch({'initial': 2}, [3], [2, 1], [1, 2, 4], _resets, _blank, [None, 5]),
     _batch({'mod': 5}, [4, 1], [3, 0, 4, 2], _blank, _resets) +
     _batch({'mod': 6, 'initial': 5}, [0, 2], [None, 1, 1, 0]),
     _batch({'detail': 1}, [], [3, 4, 2], [None], _resets) +
     _batch({'detail': 1, 'mod': 6, 'initial': 5}, _resets, _blank))


def _relay(legs, opts):
    current = opts.get('first', 'a')
    history = [current]
    for entry in legs:
        recipient = entry.get('to', current)
        if recipient in opts.get('inactive', ''):
            recipient = current
        if recipient != current or not opts.get('changes'):
            history.append(recipient)
        current = recipient
    return ''.join(history)


def _legs(opts, *records):
    return _batch(opts, *([{} if c == '-' else {'to': c} for c in s] for s in records))


_add('missing', 'relay',
     'A team baton starts with runner a. Each element of legs is a dictionary with a '
     'to key containing the next holder, a single lowercase letter. Return a string of '
     'holders including the starting runner and one character per leg, keeping repeats. '
     'opts is initially {}.',
     '''
     def solve(legs, opts):
         record = "a"
         for entry in legs:
             record += entry["to"]
         return record
     ''', 'A leg without a destination leaves the baton with its current holder for that leg.', [
         'The to key may now be absent. Use a default holder for that leg. Still record one '
         'holder per leg.',
         'Optional first is a single lowercase starting runner replacing a.',
         'Optional inactive is a string of runners unable to receive the baton. Any pass '
         'to one of them leaves the current holder unchanged. The initial holder is never inactive.',
         'When optional changes is 1, include the starting holder but suppress consecutive '
         'duplicates in the final record.',
     ], _relay,
     _legs({}, '', 'a', 'b', 'z', 'aa', 'ba', 'bc', 'abc', 'bbb', 'abab', 'baab', 'xyz'),
     _legs({}, '-', '-b', 'b-', 'b--', 'ab-c', '-x-y-'),
     _legs({'first': 'x'}, '', '-', 'y-', '-xy', 'aa', 'x--a'),
     _legs({'inactive': 'b'}, 'b', 'cb-', 'b-ba', 'cbcc') +
     _legs({'inactive': 'ac', 'first': 'x'}, 'ac-', 'b-ac'),
     _legs({'changes': 1}, 'aa', 'b--', 'a-bb-c', '-z---z') +
     _legs({'changes': 1, 'inactive': 'b', 'first': 'x'}, '-bbxx-', 'a-abca'))


def _fares(route, fares, opts):
    charges = []
    for x, y in zip(route, route[1:]):
        if x == y and opts.get('stay'):
            continue
        if x+y in fares:
            charge = fares[x+y]
        elif opts.get('reverse') and y+x in fares:
            charge = fares[y+x]
        else:
            charge = opts.get('flat', 0)
        charges.append(charge)
    return sum(charges)


_fare = {'ab': 3, 'bc': 2, 'ba': 1, 'aa': 4}

_add('missing', 'fares',
     'A route is a string of single-letter station IDs. Pay for every consecutive pair of '
     'letters, even repeated stations. fares maps ordered pairs like "ab" to nonnegative '
     'integer charges. Initially every traveled pair has a listed charge. Return total fare. '
     'opts is initially {}.',
     '''
     def solve(route, fares, opts):
         total = 0
         for i in range(1, len(route)):
             total += fares[route[i-1:i+1]]
         return total
     ''', 'The default charge for an unlisted ordered pair is zero.', [
         'Allow missing fare entries. Charge a default nonnegative amount for each unlisted '
         'leg and keep processing subsequent legs.',
         'Optional flat is a nonnegative integer replacing the default charge. Explicitly '
         'listed zero charges stay zero.',
         'If optional reverse is 1, try the reverse pair when the direct entry is missing. '
         'Use the default only if neither is listed. Always prefer an explicit direct charge.',
         'If optional stay is 1, skip repeated-station legs entirely, including when explicitly '
         'priced. The route order remains unchanged.',
     ], _fares,
     _batch({}, ('', {}), ('a', {}), ('ab', _fare), ('ba', _fare), ('aab', _fare), ('aba', _fare),
            ('abc', _fare), ('abab', _fare), ('aa', _fare), ('aa', {'aa': 0}), ('aaa', _fare), ('baabc', _fare)),
     _batch({}, ('xy', {}), ('abc', {}), ('acb', _fare), ('cb', _fare), ('bcab', _fare), ('aba', {'ab': 0})),
     _batch({'flat': 5}, ('ab', {}), ('axb', _fare), ('bcab', _fare), ('bca', _fare),
            ('ab', {'ab': 0}), ('bb', _fare)),
     _batch({'reverse': 1}, ('cb', _fare), ('cba', _fare), ('ba', _fare), ('xyx', {'xy': 5})) +
     _batch({'reverse': 1, 'flat': 7}, ('abcba', _fare), ('cbcax', _fare)),
     _batch({'stay': 1}, ('aa', _fare), ('aaba', _fare), ('aaaa', _fare)) +
     _batch({'stay': 1, 'flat': 4}, ('bb', {}), ('aabbc', _fare)) +
     _batch({'stay': 1, 'reverse': 1, 'flat': 5}, ('ccbbaax', _fare)))


def _duels(rounds, opts):
    winners = ''
    for a, b in rounds:
        a += opts.get('bonus', 0)
        wins = a < b if opts.get('low') else a > b
        letter = 'A' if wins else 'B'
        if not opts.get('runs') or not winners.endswith(letter):
            winners += letter
    return winners


def _duel_cases(opts, *rounds):
    return _batch(opts, *([list(map(int, pair)) for pair in line.split()] for line in rounds))


_add('tie', 'duels',
     'Each round is a pair [roll of A, roll of B] of integers between 1 and 6. Initially '
     'the rolls in a round are different. The higher roll wins each round independently. '
     'Return a string of winner letters A or B in round order. opts is initially {}.',
     '''
     def solve(rounds, opts):
         return "".join("A" if a > b else "B" for a, b in rounds)
     ''', 'When the two scores are equal, B wins the round.', [
         'Allow equal rolls in a round. Resolve every tie to a single winner and keep one '
         'letter per round.',
         'If optional low is 1, the lower roll wins each unequal round instead. The tie '
         'rule is unchanged.',
         'Optional signed integer bonus adds to the score of A in every round before '
         'comparing. Do not clamp the adjusted value. Use the same rule for resulting ties.',
         'If optional runs is 1, output a single winner letter for each maximal consecutive '
         'run of equal winners. Otherwise preserve repeats.',
     ], _duels,
     _duel_cases({}, '', '12', '21', '16', '56', '31 14', '46 35', '64 61', '12 34 65',
                 '61 16 61', '54 15 23', '34 43 52 26'),
     _duel_cases({}, '11', '66', '22 11', '12 33', '42 55 65', '44 12 21 66'),
     _duel_cases({'low': 1}, '12', '21', '65 56', '22', '11 13 43', '42 33 46'),
     _duel_cases({'bonus': 1}, '12', '55', '66', '12 23 22') +
     _duel_cases({'bonus': -2, 'low': 1}, '31 22 32', '53 61 43'),
     _duel_cases({'runs': 1}, '11 22', '64 21 12 33', '12 12 21', '11 21 12') +
     _duel_cases({'runs': 1, 'low': 1, 'bonus': 1}, '12 22 13', '13 24 31 11'))


def _desks(loads, jobs, opts):
    loads = loads[:]
    assigned = []
    for i, duration in enumerate(jobs):
        if i:
            loads = [max(0, value - opts.get('delay', 0)) for value in loads]
        enabled = [j for j in range(len(loads)) if j not in opts.get('offline', [])]
        winner = min(enabled, key=lambda j: (loads[j], j))
        assigned.append(winner)
        loads[winner] += duration
    return loads if opts.get('final') else assigned


_add('tie', 'desks',
     'Desks have nonnegative integer loads in a nonempty list. Assign each positive integer '
     'job duration to the desk with smallest current load, adding that duration to its load. '
     'There is no elapsed time between assignments. Initially the minimum is unique at each '
     'assignment. Return the list of assigned zero-based desk indices. opts is initially {}.',
     '''
     def solve(loads, jobs, opts):
         busy = loads[:]
         result = []
         for duration in jobs:
             index = busy.index(min(busy))
             busy[index] += duration
             result.append(index)
         return result
     ''', 'Among desks tied for the smallest load, assign the job to the lowest original index.', [
         'Allow equal minimum loads. Resolve ties to one desk and continue assigning jobs.',
         'Optional delay is a nonnegative integer elapsed time between assignments. Subtract it '
         'from every load, clamping to zero, just before each job except the first.',
         'Optional offline lists unavailable original desk indices. Never assign to those desks. '
         'They still experience the same elapsed time. At least one desk remains available.',
         'If optional final is 1, return all final loads in original desk order instead of '
         'the assignment indices. Apply no delay after the last job.',
     ], _desks,
     _batch({}, ([0], []), ([0], [1]), ([3], [1, 1]), ([0, 2], [1]), ([3, 1], [2]), ([0, 3], [1, 1]),
            ([2, 0], [3, 1]), ([4, 1, 3], [4, 2]), ([5, 3, 1], [3, 4, 1]), ([1, 4, 7], [8, 4, 1]),
            ([0, 7], [1, 1, 1]), ([5, 2], [8, 1, 2])),
     _batch({}, ([0, 0], [1]), ([3, 1, 1], [1]), ([1, 1, 1], [1, 1, 1]), ([0, 2], [2, 4]),
            ([0, 1], [1, 1, 3]), ([2, 3, 2], [1, 3, 1])),
     _batch({'delay': 2}, ([0, 0], [1, 2]), ([3, 1], [4, 1]), ([0, 2], [3, 1, 1]),
            ([2, 0, 0], [1, 1, 1]), ([1, 0], [2, 1])) +
     _batch({'delay': 8}, ([2, 1, 0], [3, 1, 4])),
     _batch({'offline': [0]}, ([0, 0], [1, 1]), ([1, 1, 1], [2, 2]), ([1, 2], [3])) +
     _batch({'offline': [1], 'delay': 1}, ([3, 0, 2], [2, 1]), ([2, 1], [1, 2]), ([0, 0, 0], [1, 1])),
     _batch({'final': 1}, ([0, 3], []), ([1, 1], [3, 1]), ([2, 4], [2, 2, 1])) +
     _batch({'final': 1, 'offline': [0], 'delay': 2}, ([4, 2], [1, 2]), ([0, 0, 0], [2, 2, 1]), ([3, 2], [1])))


def _merge(a, b, opts):
    events = [(t, 'A') for t in a] + [(t+opts.get('shift', 0), 'B') for t in b]
    events.sort(key=lambda e: (e[0], e[1] == 'A'))
    selected = [tag for t, tag in events if t not in opts.get('skip', [])]
    return ''.join(selected[:opts.get('limit')])


_add('tie', 'merge',
     'Two streams A and B each list strictly increasing integer timestamps. Initially no '
     'timestamp occurs in both streams. Merge the events in chronological order and return '
     'the single string of source letters A and B, one per event. opts is initially {}.',
     '''
     def solve(a, b, opts):
         pairs = [(value, "A") for value in a] + [(value, "B") for value in b]
         return "".join(label for time, label in sorted(pairs))
     ''', 'At a shared timestamp, emit the B event before the A event.', [
         'Allow the streams to share timestamps. Keep both simultaneous events in a fixed '
         'source order at every tie.',
         'Optional signed integer shift adds to every B timestamp before the merge. '
         'Apply the same tie rule to the adjusted times.',
         'Optional skip is a list of integer timestamps. Omit all events at those times '
         'after shifting, including both events of a tie.',
         'Optional limit is a nonnegative integer. Keep only the first limit letters of '
         'the result after skipping. This may cut through a tie.',
     ], _merge,
     _batch({}, ([], []), ([1], []), ([], [-1]), ([0], [1]), ([3], [2]), ([2, 4], [1, 3]),
            ([-2, 0], [-1]), ([1, 2], [4, 5]), ([1, 5], [2, 4]), ([0, 3], [-1, 1, 4]),
            ([], [1, 2, 3]), ([7, 8], [])),
     _batch({}, ([0], [0]), ([4], [3, 4]), ([-2, 1], [-2, 1]), ([1, 3], [3]), ([1, 4], [1, 2]),
            ([0, 1, 2], [-1, 1, 2])),
     _batch({'shift': 1}, ([1], [0]), ([1], [1]), ([0, 2], [0, 1]), ([1, 3], [0, 2])) +
     _batch({'shift': -2}, ([0, 2], [1, 2]), ([-2], [0])),
     _batch({'skip': [1]}, ([1], [1]), ([0, 1], [1, 3]), ([1, 5], [0])) +
     _batch({'skip': [0, 2], 'shift': 1}, ([0, 2], [-1, 1]), ([1], [0, 1]), ([-2, 2], [-2, -1])),
     _batch({'limit': 1}, ([1], [1]), ([3], [0]), ([0, 1], [2])) + _batch({'limit': 0}, ([1], [0])) +
     _batch({'limit': 2, 'shift': 1, 'skip': [1]}, ([0, 2], [0, 1]), ([0, 1, 3], [0, 2])))


def _drop(triangle, opts):
    col = 0
    total = triangle[0][0]
    path = [0]
    for row in triangle[1:]:
        left = row[col]
        right = row[col+1]+opts.get('bias', 0)
        if right >= left if opts.get('high') else right <= left:
            col += 1
        path.append(col)
        total += row[col]
    return total if opts.get('sum') else path


def _triangles(opts, *examples):
    return _batch(opts, *([[int(c) for c in row] for row in example.split('/')] for example in examples))


_add('tie', 'descent',
     'An integer triangle has rows of lengths 1, 2, 3 and so on. Start at the sole top '
     'cell. From column c, choose the smaller of the next row cells in columns c and c+1, '
     'greedily until the bottom. Initially adjacent entries in each row differ. Return '
     'the zero-based column per visited row including the top. opts is initially {}.',
     '''
     def solve(triangle, opts):
         path = [0]
         for row in triangle[1:]:
             c = path[-1]
             path.append(c if row[c] < row[c+1] else c+1)
         return path
     ''', 'When the two candidates compare equal, descend to the right child in column c+1.', [
         'Allow equal adjacent entries. In a tie take one of the two children consistently.',
         'When optional high is 1, choose the larger candidate each time instead. Keep the tie rule.',
         'Optional signed integer bias is added to the right candidate value for each comparison '
         'only, preserving the tie rule after adjustment.',
         'If optional sum is 1, return the sum of the actual visited values including the top, '
         'instead of the path. Bias never contributes to the sum.',
     ], _drop,
     _triangles({}, '0', '7', '1/12', '4/21', '2/21/123', '1/31/321', '8/13/021', '0/91/210',
                '1/34/321/7878', '1/87/654/3210', '3/52/565', '9/17/202'),
     _triangles({}, '1/11', '0/00/000', '1/21/300', '9/12/334', '3/33/456', '9/12/121/5532'),
     _triangles({'high': 1}, '1/11', '2/12', '0/21/435', '7/82/551', '1/33/456', '4/21/123/4321'),
     _triangles({'bias': 1}, '0/11', '0/21', '8/32/445') +
     _triangles({'bias': -2, 'high': 1}, '0/13', '0/11', '5/33/246'),
     _triangles({'sum': 1}, '5', '1/21/321', '1/11/330') +
     _triangles({'sum': 1, 'high': 1, 'bias': 1}, '3/21', '5/22/876', '0/13/124/9876'))
