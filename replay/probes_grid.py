"""Small random probes of the original contracts, without any later options.

Draw short integer lists and rectangles, clipped or overlapping patches, sparse
tables, boards at several wall densities, and directed graphs with or without
a planted path. Use the caller's RNG only. The caller deduplicates complete
argument lists against all frozen examples and earlier draws.

These are post-hoc probes. Distinct inputs need not exercise distinct behavior.
For instance, H/V sequences reduce to four orientations, walls can make moves
ineffective, and a network may have unreachable edges. Empty option dictionaries
leave all later feature interactions untested.
"""


def _grid(rng, rows, cols, lo, hi):
    return [[rng.randint(lo, hi) for _ in range(cols)] for _ in range(rows)]


def _board(rng, marker):
    h, w = rng.randint(1, 5), rng.randint(1, 5)
    walls = rng.choice((0, 1, 2))
    cells = ['#' if rng.randrange(4) < walls else '.' for _ in range(h * w)]
    cells[rng.randrange(h * w)] = marker
    return [''.join(cells[i:i+w]) for i in range(0, h * w, w)]


def _commands(rng, alphabet, longest):
    return ''.join(rng.choice(alphabet) for _ in range(rng.randint(0, longest)))


def sample(task_id, rng):
    """Return one JSON argument list for the task's seed function."""
    if task_id == 'point-window':
        box = [rng.randint(-4, 4) for _ in range(4)]
        points = []
        for _ in range(rng.randint(1, 6)):
            # Draw from the box, its corners, or a slightly wider region.
            mode = rng.randrange(3)
            if mode == 0:
                points.append([rng.randint(-5, 5), rng.randint(-5, 5)])
            elif mode == 1:
                points.append([rng.choice(box[::2]), rng.choice(box[1::2])])
            else:
                points.append([rng.randint(*sorted(box[k::2])) for k in (0, 1)])
        return [points, box, {}]

    if task_id == 'pixel-stamps':
        h, w = rng.randint(1, 4), rng.randint(1, 4)
        stamps = []
        for _ in range(rng.randint(1, 3)):
            patch = _grid(rng, rng.randint(1, 3), rng.randint(1, 3), 0, 9)
            if rng.randrange(2):
                r, c = rng.randrange(h), rng.randrange(w)
            else:
                r, c = rng.randint(-1, h), rng.randint(-1, w)
            stamps.append([r, c, patch])
        return [h, w, stamps, {}]

    if task_id == 'peak-indices':
        n = rng.randint(1, 9)
        nums = [rng.randint(-2, 3) for _ in range(n)]
        radius = rng.choice((0, 1, 2, rng.randint(1, n + 1)))
        return [nums, radius, {}]

    if task_id == 'ice-walk':
        return [_board(rng, 'S'), _commands(rng, 'UDLR', 10)]

    if task_id == 'cross-table':
        rows = ('A', 'b', 'bb')
        cols = ('x', 'Y', 'zz')
        entries = [[rng.choice(rows), rng.choice(cols), rng.randint(-5, 5)]
                   for _ in range(rng.randint(1, 8))]
        return [entries, {}]

    if task_id == 'network-distance':
        n = rng.randint(1, 7)
        start = rng.randrange(n)
        edges = [[rng.randrange(n), rng.randrange(n)] for _ in range(rng.randint(0, n + 2))]
        if n > 1 and rng.randrange(2):
            others = [i for i in range(n) if i != start]
            path = [start] + rng.sample(others, rng.randint(1, n - 1))
            edges.extend([[a, b] for a, b in zip(path, path[1:])])
            rng.shuffle(edges)
        return [n, edges, start, {}]

    if task_id == 'sight-lines':
        return [_board(rng, 'R'), {}]

    if task_id == 'matrix-editor':
        grid = _grid(rng, rng.randint(1, 4), rng.randint(1, 4), -5, 5)
        return [grid, _commands(rng, 'HV', 6)]

    raise KeyError(task_id)
