"""Eight held-out maintenance tasks with additive changes and integer arithmetic.

Only base, seed and the requested prefix of steps are visible during generation.
All grid coordinates are zero-based. Each fixture includes a complete argument list.
"""
import json


TASKS = []


def _task(name, base, seed, steps, oracle, rounds):
    assert len(steps) == 4 and len(rounds) == 5
    seen, tests = set(), []
    for stage, fixtures in enumerate(rounds):
        assert len(fixtures) >= (6 if stage else 12)
        group = []
        for fixture in fixtures:
            args = list(fixture)
            key = json.dumps(args, sort_keys=True)
            assert key not in seen, (name, stage, key)
            seen.add(key)
            group.append((args, oracle(*args)))
        tests.append(group)
    TASKS.append(dict(id=name, base=base, seed=seed, steps=steps, tests=tests))


def _window(points, box, style):
    def inside(px, py, region, border):
        left, right = sorted(region[::2])
        bottom, top = sorted(region[1::2])
        return min(px-left, right-px, py-bottom, top-py) >= border

    dx, dy = style.get('move', [0, 0])
    selected = []
    for idx, (x, y) in enumerate(points):
        x, y = x + dx, y + dy
        if not inside(x, y, box, style.get('inset', 0)):
            continue
        if 'exclude' in style and inside(x, y, style['exclude'], 0):
            continue
        distance = 0
        if 'near' in style:
            u, v = style['near']
            distance = (x-u)**2 + (y-v)**2
        selected.append((distance, idx))
    return [i for d, i in sorted(selected)]


def _region(box, *points, **style):
    return [list(pair) for pair in points], list(box), style


_square = (0, 0, 4, 4)
_points = [(0, 0), (1, 1), (2, 2), (3, 2), (4, 3), (5, 3)]

_task(
    'point-window',
    'Each point is an integer pair [x,y]. box is [x0,y0,x1,y1] describing opposite '
    'corners of an axis-aligned rectangle in either order on each axis. Return the '
    'zero-based indices of points inside or on its boundary in input order. Zero width '
    'and zero height are valid. style is initially {}.',
    '''def solve(points, box, style):
    x0, y0, x1, y1 = box
    left, right = sorted([x0, x1])
    bottom, top = sorted([y0, y1])
    result = []
    for i, (x, y) in enumerate(points):
        if left <= x <= right and bottom <= y <= top:
            result.append(i)
    return result
''',
    [
        'Allow style key inset, a nonnegative integer. Move all four sides inward by '
        'that amount after normalizing corners. If sides cross, the result is empty.',
        'Allow move in style, a translation [dx,dy] added to every point before testing. '
        'Return original indices. The box stays fixed.',
        'Allow exclude in style, another rectangle in the same format. Omit any translated '
        'point on or inside it. Inset affects the main box only.',
        'Allow near in style, a fixed [x,y] target. Return selected indices in order of '
        'increasing squared Euclidean distance from the translated points to the target, '
        'breaking ties by input order.',
    ], _window, [
        [_region(_square), _region(_square, *_points), _region(_square, (-1, 0), (1, -1)),
         _region(_square, (4, 4), (4, 4), (-1, 6)), _region(_square, (0, 4), (4, 0)),
         _region((3, 2, 0, 0), *_points), _region((0, 2, 3, 0), *_points),
         _region((3, 0, 0, 2), (1, 2), (2, 1)), _region((-3, -2, -1, -1), (-1, -1), (0, -1)),
         _region((1, 1, 1, 1), (1, 1), (1, 0)), _region((2, 0, 2, 3), *_points),
         _region((0, 2, 3, 2), *_points)],
        [_region(_square, *_points, inset=n) for n in (0, 1, 2, 3)] +
        [_region((4, 0, 0, 2), *_points, inset=1), _region((2, 0, 2, 3), *_points, inset=1)],
        [_region(_square, *_points, move=d) for d in ([1, 0], [0, 3], [-2, -1])] +
        [_region(_square, *_points, move=[-2, 0], inset=1),
         _region((0, 0, 0, 0), (4, -7), (0, 0), move=[-4, 7]),
         _region((1, 1, -1, -1), (3, 3), (0, 0), move=[-3, -3], inset=1)],
        [_region(_square, *_points, exclude=b) for b in ([2, 2, 2, 2], [4, 4, 0, 0], [7, 7, 6, 6])] +
        [_region(_square, *_points, exclude=[1, 1, 1, 1], inset=1),
         _region(_square, *_points, exclude=[2, 4, 2, 0], move=[1, 0]),
         _region(_square, *_points, exclude=[4, 2, 1, 2], inset=1, move=[-1, 0])],
        [_region(_square, *_points, near=[4, 4]), _region(_square, *_points, near=[2, 1]),
         _region(_square, (3, 2), (1, 2), (2, 3), (2, 2), near=[2, 2]),
         _region(_square, *_points, near=[2, 2], move=[-1, -1]),
         _region(_square, *_points, near=[3, 2], exclude=[3, 2, 3, 2], inset=1),
         _region(_square, *_points, near=[1, 1], inset=1, move=[-1, 0], exclude=[0, 1, 0, 2])],
    ],
)


def _paint(height, width, stamps, style):
    canvas = [[0] * width for _ in range(height)]
    for r, c, patch in stamps:
        for y, row in enumerate(patch):
            for x, color in enumerate(reversed(row) if style.get('mirror') else row):
                if color == style.get('clear'):
                    continue
                i, j = r + y, c + x
                if style.get('wrap'):
                    i, j = i % height, j % width
                if 0 <= i < height and 0 <= j < width:
                    if style.get('add'):
                        color = min(9, canvas[i][j] + color)
                    canvas[i][j] = color
    return canvas


def _print_at(h, w, *stamps, **style):
    return h, w, [[r, c, [list(map(int, row)) for row in texture.split('/')]]
                  for r, c, texture in stamps], style


_patch = (0, 0, '12/34')
_stripe = (0, 0, '478')

_task(
    'pixel-stamps',
    'Paint a zero-filled canvas of positive height and width. stamps is an ordered list '
    'of [row, col, patch], each patch a nonempty rectangular grid of digits (integers 0..9). '
    'Place its top left at zero-based row and col, possibly negative. Copy pixels in row-major '
    'order, replacing prior values. Ignore off-canvas pixels. Return the grid. style starts empty.',
    '''def solve(height, width, stamps, style):
    canvas = [[0] * width for _ in range(height)]
    for r, c, patch in stamps:
        for y, row in enumerate(patch):
            for x, color in enumerate(row):
                if 0 <= r+y < height and 0 <= c+x < width:
                    canvas[r+y][c+x] = color
    return canvas
''',
    [
        'If style has key clear, skip pixels with that exact digit, leaving the canvas '
        'untouched at those locations. By default no digit is transparent.',
        'If style.add is 1, add each nontransparent pixel to the current canvas value '
        'and clamp the sum to 9, instead of replacing it.',
        'If style.wrap is 1, use row and column modulo canvas height and width instead '
        'of clipping. Preserve stamp and row-major order even for repeated visits.',
        'If style.mirror is 1, first reverse each row in each patch. The top-left anchor '
        'is unchanged. Apply all other rules to the mirrored patches.',
    ], _paint, [
        [_print_at(1, 1), _print_at(1, 1, _patch), _print_at(2, 2, _patch),
         _print_at(3, 4, _stripe), _print_at(2, 2, (1, 1, '9')), _print_at(2, 2, (-1, 0, '12/34')),
         _print_at(2, 2, (0, -1, '12/34')), _print_at(1, 1, (-1, -1, '12/34')),
         _print_at(2, 1, (2, 0, '7')), _print_at(1, 2, (0, 2, '3')),
         _print_at(2, 2, _patch, (0, 0, '0')), _print_at(2, 3, _stripe, _patch)],
        [_print_at(2, 2, _patch, clear=n) for n in (1, 4, 5)] +
        [_print_at(2, 2, _patch, (0, 1, '0/7'), clear=0),
         _print_at(1, 3, _stripe, (0, 0, '000'), clear=7),
         _print_at(1, 1, _patch, (-1, -1, '99/99'), clear=9)],
        [_print_at(2, 2, _patch, _patch, add=1), _print_at(1, 3, _stripe, _stripe, add=1),
         _print_at(1, 3, _stripe, (0, 0, '000'), add=1), _print_at(1, 2, _stripe, _patch, add=1, clear=2),
         _print_at(1, 1, _patch, (-1, -1, '11/12'), add=1), _print_at(2, 3, _patch, _stripe, add=0)],
        [_print_at(1, 1, _patch, wrap=1), _print_at(2, 2, (-1, -1, '12/34'), wrap=1),
         _print_at(1, 2, _stripe, wrap=1), _print_at(1, 1, _patch, add=1, wrap=1),
         _print_at(1, 1, _patch, wrap=1, clear=4), _print_at(2, 3, (5, -4, '11/12'), wrap=1, add=1)],
        [_print_at(2, 2, _patch, mirror=1), _print_at(1, 2, _stripe, mirror=1),
         _print_at(1, 2, (0, -1, '123'), mirror=1, clear=1),
         _print_at(2, 2, _patch, _stripe, add=1, mirror=1, clear=7),
         _print_at(1, 2, _stripe, mirror=1, wrap=1),
         _print_at(1, 2, _patch, mirror=1, wrap=1, add=1, clear=3)],
    ],
)


def _peaks(nums, radius, rules):
    def distance(a, b):
        d = abs(a-b)
        return min(d, len(nums)-d) if rules.get('ring') else d

    active = [i for i in range(len(nums)) if i not in rules.get('skip', [])]
    peaks = []
    for i in active:
        neighbors = [nums[j] for j in active if j != i and distance(i, j) <= radius]
        if not neighbors or nums[i] > max(neighbors) or (not rules.get('strict') and nums[i] == max(neighbors)):
            peaks.append(i)
    chosen = []
    for i in sorted(peaks, key=lambda j: (-nums[j], j)):
        if all(distance(i, j) >= rules.get('gap', 0) for j in chosen):
            chosen.append(i)
    return sorted(chosen)


_ridge = [6, 1, 4, 0, 7, 2, 6]

_task(
    'peak-indices',
    'Return in ascending order the zero-based indices i whose integer nums[i] is at '
    'least as large as every neighbor. A neighbor is another index at absolute distance '
    'at most radius, a nonnegative integer. With no neighbors an index qualifies. rules starts empty.',
    '''def solve(nums, radius, rules):
    result = []
    for i, v in enumerate(nums):
        window = nums[max(0, i-radius):i+radius+1]
        if v == max(window):
            result.append(i)
    return result
''',
    [
        'If rules.strict is 1, require a strictly greater value than every neighbor. '
        'An isolated index still qualifies.',
        'If rules.ring is 1, replace absolute distance d with min(d, len(nums)-d). '
        'Never count an index as its own neighbor, even for large radii.',
        'If rules has skip, ignore the listed indices both as candidates and as neighbors. '
        'Do not renumber indices or shorten distances.',
        'Allow gap in rules, a nonnegative integer. Consider qualifying peaks by decreasing '
        'value, earlier index first on ties. Keep one only if its distance from every already '
        'kept peak is at least gap, using ring distance when active. Return kept indices sorted ascending.',
    ], _peaks, [
        [(a, r, {}) for a, r in [([], 1), ([5], 2), ([1, 1], 1), ([2, 1], 1), ([1, 2], 1),
                                ([-2, -1, -3], 1), ([3, 3, 1, 3], 1), ([1, 2, 1], 0),
                                ([1, 3, 2, 5], 2), (_ridge, 1), (_ridge, 3), (_ridge, 10)]],
        [(a, r, {'strict': 1}) for a, r in [([1], 1), ([2, 2], 1), ([1, 2, 2, 1], 1),
                                           ([-2, -2, -1], 1), ([1, 1], 0), ([4, 1, 4], 2)]],
        [([1, 0, 3], 1, {'ring': 1}), ([3, 0, 1], 1, {'ring': 1}),
         (_ridge, 1, {'ring': 1, 'strict': 1}), ([2], 4, {'ring': 1, 'strict': 1}),
         ([5, 1, 0, 7, 1], 2, {'ring': 1}), ([], 2, {'ring': 1})],
        [(_ridge, 1, {'skip': [4]}), (_ridge, 2, {'skip': [1, 2, 4], 'ring': 1}),
         ([7, 8, 9], 1, {'skip': [1]}), ([7, 8], 1, {'skip': [0, 1]}),
         ([4, 4, 4], 1, {'skip': [1], 'strict': 1}), ([4, 4, 4], 1, {'skip': [1], 'strict': 1, 'ring': 1})],
        [(_ridge, 1, {'gap': 3}), (_ridge, 1, {'gap': 3, 'ring': 1}),
         ([1, 2, 3, 4], 0, {'gap': 2}), ([7, 7, 7, 7], 1, {'gap': 2}),
         ([4, 1, 4], 1, {'gap': 3, 'strict': 1}), (_ridge, 1, {'gap': 4, 'skip': [4], 'ring': 1})],
    ],
)


def _walk(board, moves):
    cells = {(r, c): ch for r, row in enumerate(board) for c, ch in enumerate(row)}
    start = pos = next(p for p, char in cells.items() if char == 'S')
    badge = False
    for command in moves:
        if command == '!':
            pos, badge = start, False
            continue
        dr, dc = {'U': (-1, 0), 'D': (1, 0), 'L': (0, -1), 'R': (0, 1)}[command]
        while True:
            dest = pos[0] + dr, pos[1] + dc
            tile = cells.get(dest, '#')
            if tile == '#' or (tile == 'G' and not badge):
                break
            pos = dest
            if tile.isdigit():
                pos = next(p for p, ch in cells.items() if ch == tile and p != dest)
            if tile == 'k':
                badge = True
            if tile != '~':
                break
    return list(pos)


def _walks(*cases):
    return [(text.split('/'), moves) for text, moves in cases]


_task(
    'ice-walk',
    'board is a rectangular list of strings with exactly one start S. Dots are floor and '
    '# are walls. Execute the moves string one character at a time. U D L R each move '
    'one square up, down, left or right. Ignore steps outside the board or into walls. '
    'S is also floor. Return final [row, col] counting from [0,0] at top left.',
    '''def solve(board, moves):
    for r, line in enumerate(board):
        if 'S' in line:
            c = line.index('S')
            break
    for cmd in moves:
        dr, dc = {'U':(-1,0),'D':(1,0),'L':(0,-1),'R':(0,1)}[cmd]
        y, x = r + dr, c + dc
        if 0 <= y < len(board) and 0 <= x < len(board[0]) and board[y][x] != '#':
            r, c = y, x
    return [r, c]
''',
    [
        'Allow ice ~. After entering ice, keep stepping in the same direction until '
        'reaching a non-ice tile or blocked. When blocked, stay on the last reached ice '
        'square. A new command can change direction there.',
        'Allow digit portals. Each used digit occurs exactly twice. Entering one, including '
        'by sliding, ends that command at its partner. Do not immediately teleport back.',
        'Allow badges k and gates G. Start without a badge. Entering k gives a reusable '
        'badge. A gate acts like a wall without a badge and like floor with one.',
        'Allow command ! to return immediately to S without a badge. The board itself '
        'never changes. Badges can be collected again.',
    ], _walk, [
        _walks(('S', ''), ('S', 'UDLR'), ('S.', 'R'), ('.S', 'L'), ('S/.', 'D'), ('./S', 'U'),
               ('S#/.#', 'RDR'), ('..#/.S.', 'UR'), ('S..', 'RRRL'), ('..S', 'LLRR'),
               ('S./..', 'DRUL'), ('S.#/...', 'RRDRU')),
        _walks(('S~~.', 'R'), ('S~~#', 'R'), ('S/~/~/.', 'D'), ('.~~S', 'L'),
               ('S~~/...', 'RD'), ('S~/~~/..', 'RD'), ('S~.~~', 'RL')),
        _walks(('S0.0', 'R'), ('S~1/1..', 'RR'), ('3../.S3', 'RD'), ('S00', 'RL'),
               ('S01/10.', 'RL'), ('S~9/..9', 'RL')),
        _walks(('SG.', 'RR'), ('SkGG.', 'RRRR'), ('kSG', 'LRR'), ('S~~G', 'R'),
               ('S~kG', 'RR'), ('S0G/k0.', 'RLURR'), ('kS~G', 'LRR')),
        _walks(('S.', 'R!'), ('kSG', 'L!R'), ('kSG', 'L!LRR'), ('S~0/..0', 'R!D'),
               ('S~~#', 'R!!'), ('SkG', 'RR!R'), ('S~G/k..', 'DUR!R')),
    ],
)


def _pivot(entries, rules):
    row_names = list(dict.fromkeys(r for r, c, v in entries))
    col_names = list(dict.fromkeys(c for r, c, v in entries))
    if rules.get('sort'):
        row_names.sort()
        col_names.sort()
    totals = [0] * len(col_names)
    result = [[''] + col_names]
    for row in row_names:
        cells = [row]
        for i, col in enumerate(col_names):
            vals = [v for r, c, v in entries if r == row and c == col]
            if not vals:
                cells.append(rules.get('fill', 0))
                continue
            value = {'last': vals[-1], 'max': max(vals), 'sum': sum(vals)}[rules.get('combine', 'sum')]
            cells.append(value)
            totals[i] += value
        result.append(cells)
    if rules.get('totals'):
        result.append(['*'] + totals)
    return result


def _table(text, **rules):
    return [[entry[0], entry[1], int(entry[2:])] for entry in text.split()], rules


_task(
    'cross-table',
    'Convert entries [row name, column name, signed integer] into a list of rows. Names are '
    'nonempty strings of letters. First row is an empty string then the unique column names. '
    'Each remaining row starts with a unique row name followed by one cell per column. '
    'Use first-seen order independently on each axis. Sum repeated values at a cell, using '
    '0 for absent cells. With no entries return [[""]]. rules starts empty.',
    '''def solve(entries, rules):
    rows, columns, data = [], [], {}
    for row, col, value in entries:
        if row not in rows:
            rows.append(row)
        if col not in columns:
            columns.append(col)
        key = (row, col)
        data[key] = data.get(key, 0) + value
    result = [[""] + columns]
    for row in rows:
        result.append([row] + [data.get((row, c), 0) for c in columns])
    return result
''',
    [
        'Allow rules.fill, a signed integer to display in absent cells only. A present '
        'cell totaling zero remains zero.',
        'Allow rules.combine to be "last" or "max" to take the last input value or the '
        'maximum input value per present cell instead of the sum. Default is "sum".',
        'If rules.sort is 1, sort row and column names independently in ascending Python '
        'string order. Leave the header first and retain original input order when combining.',
        'If rules.totals is 1, append a final row starting with "*" and then column totals. '
        'Sum the combined values of present cells only, excluding fill values. With no entries '
        'still append ["*"].',
    ], _pivot, [
        [_table(t) for t in ('', 'ax1', 'aa0', 'ay-2 ax3', 'ax4 bx1', 'by2 ax3', 'ax2 ax-2',
                             'cx3 bx1 cy4', 'bx2 ax3 bx-5 ay-8', 'Ax2 ax3 aX1', 'ab1 ba4 bb4', 'cy0 ay6 cx0 az8')],
        [_table(t, fill=-4) for t in ('ax1 by2', 'ax0 by0', 'by1 ax-2 ax2', 'ax2 ay3', 'ax-4 by1')] +
        [_table('cx1 zy-3 cx2', fill=10)],
        [_table(t, combine=m) for t in ('ax4 ax2', 'by-3 by-5 ax4', 'ay7 ax1 ay0 ay-3')
         for m in ('last', 'max')] + [_table('ay-4 ax2 bx3 ay-1', combine='max', fill=8)],
        [_table(t, sort=1) for t in ('by5 ax4', 'cx1 bx2 ax3', 'ax3 aB0', 'zy3 zx-1 by0')] +
        [_table('cy2 ax1 cy-3', combine='last', fill=8, sort=1), _table('cx2 bx1 cx3', combine='max', sort=1)],
        [_table('', totals=1), _table('ax1 bx2', totals=1), _table('bx1 ay2', fill=-5, totals=1),
         _table('ax5 ax1 bx2', combine='last', totals=1), _table('bx-2 ay3 ax2', totals=1, sort=1, fill=9),
         _table('cy-1 bx2 cy-3 cx2', combine='max', sort=1, totals=1, fill=4)],
    ],
)


def _distances(n, edges, start, rules):
    blocked = set(rules.get('blocked', []))
    best = [0 if i not in blocked and (i == start or i in rules.get('also', [])) else -1 for i in range(n)]
    arcs = []
    for a, b, *extra in edges:
        if a in blocked or b in blocked:
            continue
        cost = extra[0] if extra else 1
        arcs.append((a, b, cost))
        if rules.get('both'):
            arcs.append((b, a, cost))
    for _ in range(n - 1):
        for a, b, cost in arcs:
            if best[a] >= 0 and (best[b] == -1 or best[a] + cost < best[b]):
                best[b] = best[a] + cost
    return best


def _graph(n, text, start, **rules):
    return n, [list(map(int, edge.split(','))) for edge in text.split()], start, rules


_chain = '0,1 1,2 2,3'
_cycle = '0,1 1,2 2,0 2,3'

_task(
    'network-distance',
    'There are n vertices numbered 0 through n-1, with n positive. Each edge [a,b] allows '
    'travel from a to b at cost 1. Repeats and self-loops are allowed. Return a list of '
    'minimum travel costs from start in vertex order. Use 0 at start and -1 for unreachable '
    'vertices. All vertex IDs are valid. rules starts empty.',
    '''def solve(n, edges, start, rules):
    adj = [[] for _ in range(n)]
    for a, b in edges:
        adj[a].append(b)
    distances = [-1] * n
    distances[start] = 0
    queue = [start]
    for a in queue:
        for b in adj[a]:
            if distances[b] == -1:
                distances[b] = distances[a] + 1
                queue.append(b)
    return distances
''',
    [
        'If rules.both is 1, every edge is usable in both directions at the same cost.',
        'Allow rules.blocked, a list of forbidden vertices. Do not enter, leave, or start '
        'at them. Their own entries are -1, even if start is blocked.',
        'An edge may now be [a,b,w] with nonnegative integer cost w, including zero. '
        'Two-item edges still cost 1. Minimize total cost, even if it takes more edges.',
        'Allow rules.also, a list of additional starting vertices. Return the minimum '
        'cost from any allowed starting vertex, ignoring blocked sources independently.',
    ], _distances, [
        [_graph(1, '', 0), _graph(2, '', 1), _graph(2, '0,1', 0), _graph(2, '0,1', 1),
         _graph(3, '2,2', 2), _graph(4, _chain, 0), _graph(4, _chain, 1), _graph(4, _chain, 3),
         _graph(4, _cycle, 1), _graph(3, '1,2 0,1 0,2', 0), _graph(5, '0,1 0,1 2,1 3,4', 0),
         _graph(5, '3,4 2,3 1,2 0,1', 0)],
        [_graph(4, _chain, source, both=1) for source in (1, 3)] +
        [_graph(4, _cycle, 3, both=1), _graph(2, '1,0', 0, both=1),
         _graph(5, '0,1 2,1 2,3', 0, both=1), _graph(3, '0,0 0,1 0,1', 1, both=1)],
        [_graph(4, _chain, 0, blocked=bad) for bad in ([1], [0], [2, 3])] +
        [_graph(4, _cycle, 0, blocked=[1], both=1), _graph(4, _chain, 3, both=1, blocked=[2]),
         _graph(4, '0,1 0,2 1,3 2,3', 0, blocked=[1])],
        [_graph(3, '0,1,8 0,2 2,1,2', 0), _graph(2, '0,1,0', 0),
         _graph(4, '0,1,5 0,1,2 1,2 2,3,0', 0), _graph(3, '1,2,0 2,1,0 0,1,3', 2, both=1),
         _graph(3, '0,2,9 0,1 1,2', 0, blocked=[1]), _graph(4, '0,3,7 1,0,2 1,3,1', 0, both=1)],
        [_graph(4, _chain, 0, also=[2]), _graph(4, _chain, 3, also=[0], both=1),
         _graph(4, _chain, 0, blocked=[0], also=[1]), _graph(4, _chain, 1, also=[0, 1], blocked=[0, 1]),
         _graph(5, '1,2,3 3,2 1,0,0', 1, also=[3, 3], both=1, blocked=[4]),
         _graph(4, '1,2,0 2,3,2 0,3,1', 0, also=[1])],
    ],
)


def _rays(board, rules):
    height, width = len(board), len(board[0])
    r, c = next((i, row.index('R')) for i, row in enumerate(board) if 'R' in row)
    result = []
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if (dr == dc == 0) or (dr and dc and not rules.get('diag')):
                continue
            remaining = rules.get('pierce', 0)
            for distance in range(1, rules.get('range', max(height, width)) + 1):
                y, x = r + dr*distance, c + dc*distance
                if not (0 <= y < height and 0 <= x < width) or board[y][x] == '#':
                    break
                result.append([y, x])
                if board[y][x] == 'x':
                    if not remaining:
                        break
                    remaining -= 1
    return sorted(result)


def _ray_cases(*texts, **rules):
    return [(text.split('/'), rules) for text in texts]


_task(
    'sight-lines',
    'Return all squares visible from R on a rectangular board of strings with exactly one R. '
    'Look horizontally and vertically to the edges without wrapping. A wall # is invisible and '
    'blocks further sight along that ray. All other squares are dots. Exclude R itself. '
    'Return a list of zero-based [row,col] pairs sorted by row then column. rules starts empty.',
    '''def solve(board, rules):
    r, c = next((i, line.index('R')) for i, line in enumerate(board) if 'R' in line)
    squares = []
    for dy, dx in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        y, x = r + dy, c + dx
        while 0 <= y < len(board) and 0 <= x < len(board[0]):
            if board[y][x] == '#':
                break
            squares.append([y, x])
            y += dy
            x += dx
    return sorted(squares)
''',
    [
        'Allow x as a target. The first target along a ray is itself visible but blocks '
        'further sight on that ray.',
        'If rules.diag is 1, also trace the four 45-degree diagonal rays. Only squares on '
        'the ray itself can obstruct it.',
        'Allow rules.pierce, a nonnegative integer N. On each ray separately see through '
        'the first N targets. The next target is still visible but stops the ray. Walls '
        'remain opaque. N defaults to zero.',
        'Allow rules.range, a nonnegative integer. Look at most that many steps along each '
        'ray. Each adjacent square on that ray costs one step, including diagonals and targets.',
    ], _rays, [
        _ray_cases('R', 'R.', '.R', 'R#.', '..R..', '.#R#.', 'R/./.', '#/R/.', '././R',
                   '.../.R./...', 'R./..', '.#./#R#/...'),
        _ray_cases('Rx.', '.xR', 'R/x/.', 'Rx#x', 'x.xRxx', '.x./xRx/.x.'),
        _ray_cases('R./..', 'R#/#.', '.../.R./...', 'R../.x./...', '..R/.#./x..', '.x./xRx/.x.', diag=1),
        _ray_cases('Rxx.', '.xRx.', 'Rx#.', 'x/x/R/x/.', pierce=1) +
        _ray_cases('Rxxx.', pierce=2) + _ray_cases('R../.x./..x', pierce=1, diag=1),
        _ray_cases('R..', range=0) + _ray_cases('...R..', 'R.x', range=1) +
        _ray_cases('R../.x./...', range=1, diag=1, pierce=1) +
        _ray_cases('Rxx.', 'R.x./.#../..x./....', range=2, diag=1, pierce=2),
    ],
)


def _matrix(grid, commands):
    rows = [row[:] for row in grid]
    for cmd in commands:
        if cmd == 'H':
            rows = [row[::-1] for row in rows]
        elif cmd == 'V':
            rows.reverse()
        elif cmd == 'R':
            rows = [list(col) for col in zip(*reversed(rows))]
        elif cmd == 'C' and min(len(rows), len(rows[0])) >= 3:
            rows = [row[1:-1] for row in rows[1:-1]]
        elif cmd == 'D':
            rows = [[sum(sum(line[x:x+2]) for line in rows[y:y+2])
                     for x in range(0, len(rows[0]), 2)] for y in range(0, len(rows), 2)]
        elif cmd == 'P':
            rows = [[row[0], *row, row[-1]] for row in rows]
            rows = [rows[0][:], *rows, rows[-1][:]]
    return rows


def _matrices(grid, *commands):
    return [(grid, cmd) for cmd in commands]


_rect = [[1, 2, -3], [4, 5, 6]]
_big = [[1, 2, 3, 4], [5, -6, 7, 8], [9, 10, 11, -12]]
_col = [[1], [2], [3]]

_task(
    'matrix-editor',
    'Given a nonempty rectangular grid of integers with at least one column, execute '
    'the commands string left to right on the current grid. H reverses the columns '
    'within each row. V reverses the order of the rows. Return the final list of lists.',
    '''def solve(grid, commands):
    rows = [r[:] for r in grid]
    for cmd in commands:
        if cmd == 'H':
            rows = [r[::-1] for r in rows]
        elif cmd == 'V':
            rows = rows[::-1]
    return rows
''',
    [
        'Add R to rotate the current grid clockwise by 90 degrees, swapping its dimensions.',
        'Add C to remove the outermost row and column on each side. If height or width '
        'is below 3, ignore the entire command.',
        'Add D to partition the current grid into nonoverlapping 2 by 2 blocks starting at '
        'the top left. Replace each block by its sum in a smaller grid. Include incomplete '
        'blocks at the bottom and right, summing only existing entries.',
        'Add P to extend the grid on all four sides by one cell, including corners. Each '
        'new cell copies its nearest existing cell, so edges and corner values repeat.',
    ], _matrix, [
        _matrices(_rect, '', 'H', 'V', 'HV', 'VHH', 'HHVV') +
        _matrices(_col, 'V', 'H') + _matrices([[0]], 'HV') +
        _matrices([[2, 5, -1]], 'H', 'V') + _matrices(_big, 'VHV'),
        _matrices(_rect, 'R', 'RR', 'HR', 'RH') + _matrices(_col, 'R') + _matrices(_big, 'RRRHV'),
        _matrices(_rect, 'C', 'RC') + _matrices(_big, 'C', 'CC', 'HCR', 'RCV') +
        _matrices([[1, 2, 3], [4, 5, 6], [7, 8, 9]], 'C'),
        _matrices(_rect, 'D', 'HD') + _matrices(_col, 'D') + _matrices(_big, 'D', 'DD', 'RDC', 'CD'),
        _matrices([[9]], 'P') + _matrices(_col, 'PR') + _matrices(_rect, 'P', 'PHC') +
        _matrices(_big, 'DP', 'RPD', 'CDPV'),
    ],
)
