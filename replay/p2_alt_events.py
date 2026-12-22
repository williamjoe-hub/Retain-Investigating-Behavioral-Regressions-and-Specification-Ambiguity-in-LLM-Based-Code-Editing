"""Alternative readings for the first added tests in p2_events, excluding mapping.

These functions implement one plausible competing convention per task. They
apply only to first-change inputs. Later edits can introduce unrelated rules.
No model answers, generated solutions or main references are consulted.
"""


NOTES = {
    'e2-gate': 'Process the event at end as the last included event.',
    'e2-circle': 'Use zero-based positions for the initial player.',
    'e2-banner': 'The upper row index hi is exclusive, as in a Python slice.',
    'e2-mail': 'Number days starting at one.',
    'e2-turns': 'Retain only differences strictly larger in magnitude than the threshold.',
    'e2-admission': 'Admit requests when the elapsed time equals the cooldown.',
    'e2-mines': 'A mine must be strictly closer than the radius to count.',
    'e2-parcels': 'Allow a batch total equal to capacity.',
    'e2-drums': 'Each omitted duration defaults to a single beat independently.',
    'e2-meter': 'Treat every missing reading as a zero reading.',
    'e2-relay': 'A missing destination sends the baton to the starting runner.',
    'e2-fares': 'Charge a flat one unit for each unlisted leg.',
    'e2-duels': 'Award a tied round to A.',
    'e2-desks': 'Break a minimum-load tie by choosing the highest desk index.',
    'e2-merge': 'Emit A before B when the timestamps match.',
    'e2-descent': 'Choose the left child when both values are equal.',
}


def alt(task, args):
    """Return the alternative expected value without changing the input."""
    name, options = task['id'], args[-1]
    if name == 'e2-gate':
        active = set()
        for event in args[0][:options['end']+1]:
            if event[0] == '+':
                active.add(event[1])
            else:
                active.discard(event[1])
        return ''.join(sorted(active))
    if name == 'e2-circle':
        names, k, _ = args
        i = options['start']
        ring = names[i:] + names[:i]
        while len(ring) > 1:
            last = (k - 1) % len(ring)
            ring = ring[last+1:] + ring[:last]
        return ring
    if name == 'e2-banner':
        rows, shift, _ = args
        out = rows[:]
        for i in range(options['lo'], options['hi']):
            cut = -shift % len(rows[i])
            out[i] = rows[i][cut:] + rows[i][:cut]
        return out
    if name == 'e2-mail':
        return len(args[0][options['day']-1])
    if name == 'e2-turns':
        values = args[0]
        changes = [b-a for a, b in zip(values, values[1:]) if abs(b-a) > options['threshold']]
        return sum(a*b < 0 for a, b in zip(changes, changes[1:]))
    if name == 'e2-admission':
        result = []
        for current in args[0]:
            if not result or current >= result[-1] + options['cooldown']:
                result.append(current)
        return result
    if name == 'e2-mines':
        board = args[0]
        hazards = [(r, c) for r, row in enumerate(board) for c, ch in enumerate(row) if ch == '*']
        return sum(any(abs(r-y)+abs(c-x) < options['radius'] for y, x in hazards)
                   for r, row in enumerate(board) for c, ch in enumerate(row) if ch == '.')
    if name == 'e2-parcels':
        batches = []
        for size in args[0]:
            if not batches or size + batches[-1] > options['capacity']:
                batches.append(0)
            batches[-1] += size
        return batches
    if name == 'e2-drums':
        return ''.join(note[0] * (note[1] if len(note) == 2 else 1) for note in args[0])
    if name == 'e2-meter':
        values = [0] + [v if v is not None else 0 for v in args[0]]
        return sum(b if b < a else b-a for a, b in zip(values, values[1:]))
    if name == 'e2-relay':
        return 'a' + ''.join(leg.get('to', 'a') for leg in args[0])
    if name == 'e2-fares':
        route, fares, _ = args
        return sum(fares.get(route[i:i+2], 1) for i in range(len(route)-1))
    if name == 'e2-duels':
        return ''.join('A' if a >= b else 'B' for a, b in args[0])
    if name == 'e2-desks':
        loads, jobs, _ = args
        busy = loads[:]
        assignments = []
        for duration in jobs:
            chosen = max(i for i, load in enumerate(busy) if load == min(busy))
            assignments.append(chosen)
            busy[chosen] += duration
        return assignments
    if name == 'e2-merge':
        a, b, _ = args
        arrivals = [(time, 'A') for time in a] + [(time, 'B') for time in b]
        return ''.join(source for time, source in sorted(arrivals))
    if name == 'e2-descent':
        visited = [0]
        for row in args[0][1:]:
            c = visited[-1]
            visited.append(c + int(row[c+1] < row[c]))
        return visited
    raise KeyError(name)
