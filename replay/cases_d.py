"""Eight original holdout tasks for small Python utilities.

Each change enables one new option. Earlier inputs never contain that option.
The seed is the initial implementation. The independent final oracle is used
only to construct test expectations.
"""

import json

TASKS = []


def _batch(options, *examples):
    """Add options as the last positional argument to each example."""
    return [[*(case if isinstance(case, tuple) else (case,)), dict(options)] for case in examples]


def _task(name, base, seed, changes, oracle, groups):
    assert len(changes) == 4 and len(groups) == 5
    tests, seen, allowed = [], set(), set()
    for stage, group in enumerate(groups):
        if stage:
            allowed.add(changes[stage - 1][0])
        assert len(group) >= (6 if stage else 12)
        tests.append([])
        for args in group:
            assert set(args[-1]) <= allowed
            if stage:
                assert changes[stage - 1][0] in args[-1]
            identity = json.dumps(args, sort_keys=True)
            assert identity not in seen, (name, args)
            seen.add(identity)
            tests[-1].append((args, oracle(*args)))
    TASKS.append(dict(id=name, base=base, seed=seed,
                      steps=[description for _, description in changes], tests=tests))


def _phone(text, options):
    if options.get('extension'):
        text = text.partition('x')[0].partition('X')[0]
    digits = ''.join(c for c in text if '0' <= c <= '9')
    if not digits:
        return ''
    plus = options.get('keep_plus') and text.lstrip().startswith('+')
    if not plus:
        digits = options.get('prefix', '') + digits
    if options.get('mask'):
        digits = '*' * max(0, len(digits) - 4) + digits[-4:]
    return ('+' if plus else '') + digits


_task(
    'phone-clean',
    'Extract only the ASCII digits 0 through 9 from a phone number string in order. '
    'Keep leading zeros. If no digits remain return an empty string. Initially options is {}.',
    '''def solve(text, options):
    result = ""
    for char in text:
        if char in "0123456789":
            result += char
    return result
''',
    [
        ('keep_plus', 'If keep_plus is true, preserve one leading + when the first non-whitespace '
         'character is + and at least one digit remains.'),
        ('extension', 'If extension is true, remove everything from the first x or X onward '
         'before cleaning the number.'),
        ('prefix', 'If prefix is supplied, prepend this string of ASCII digits to any nonempty '
         'cleaned number without a preserved +. Always prepend even if the digits already match.'),
        ('mask', 'If mask is true, replace every digit except the last four with *, after all '
         'other operations. A preserved + is never masked.'),
    ], _phone,
    [
        _batch({}, '', '0', '+', '001', 'call 8', '(123) 00-45', '2.4.6', '123x45', '12X3',
               '+1 (0)2', '  + 00', '1+2', '7２３', '  --  '),
        _batch({'keep_plus': True}, '+1', '  +00-12', '++44', '(+)2', ' + ', '1+2', '+abc34'),
        _batch({'extension': True}, '00x12', '7X34', 'x123', '12X3x4', '9-8') +
        _batch({'extension': True, 'keep_plus': True}, '+12x56', ' +X89'),
        _batch({'prefix': '01'}, '01', '+55', 'abc', '0') +
        _batch({'prefix': '5', 'keep_plus': True}, '+42', '4+2') +
        _batch({'prefix': '91', 'extension': True}, '012x2'),
        _batch({'mask': True}, '', '17', '1234', '12345', '123 456 789') +
        _batch({'mask': True, 'prefix': '08'}, '1234') +
        _batch({'mask': True, 'keep_plus': True, 'prefix': '9', 'extension': True},
               '+123456x78', '1234X021'),
    ],
)


def _nearest(values, target, options):
    eligible = []
    for i, value in enumerate(values):
        if i in options.get('skip', []):
            continue
        if options.get('side') == 'below' and value > target:
            continue
        if options.get('side') == 'above' and value < target:
            continue
        distance = abs(value - target)
        if 'limit' in options and distance > options['limit']:
            continue
        eligible.append((distance, -i if options.get('last') else i, i))
    return min(eligible)[2] if eligible else -1


_task(
    'nearest-index',
    'Given an unsorted list of integers and an integer target, return the zero-based index '
    'of a value with minimum absolute distance to target. Break ties by lowest index. '
    'Return -1 if no candidate exists. Initially options is {}.',
    '''def solve(values, target, options):
    best = -1
    for i, value in enumerate(values):
        if best == -1 or abs(value - target) < abs(values[best] - target):
            best = i
    return best
''',
    [
        ('side', 'Optional side restricts candidates. "below" permits values <= target and '
         '"above" permits values >= target. Omitted means either side.'),
        ('skip', 'Optional skip lists original zero-based indices to ignore. Do not renumber '
         'the remaining entries. Out-of-range indices have no effect.'),
        ('limit', 'Optional limit is a nonnegative integer. Reject candidates whose absolute '
         'distance from target exceeds limit.'),
        ('last', 'When last is true, break minimum-distance ties by the highest original '
         'index among eligible candidates.'),
    ], _nearest,
    [
        _batch({}, ([], 0), ([1], 0), ([3], 3), ([-5, -1], -2), ([7, 2, 8], 5),
               ([2, 0], 1), ([0, 2], 1), ([4, 4, 4], 4), ([8, 6, 2], 1),
               ([-9, 8], 0), ([10, 1, 10], 10), ([8, 2, 1, 4], 3)),
        _batch({'side': 'below'}, ([1, 4], 3), ([2, 3], 1), ([3, 3, 2], 3)) +
        _batch({'side': 'above'}, ([-1, 2], 0), ([-5, -1], 0), ([0, -1], 0)),
        _batch({'skip': [0]}, ([2, 0], 2), ([4], 4), ([7, 5, 5], 5)) +
        _batch({'skip': [9]}, ([-1, 0], 0)) +
        _batch({'skip': [1], 'side': 'above'}, ([0, 2, 4], 1), ([0, 3], 2)),
        _batch({'limit': 0}, ([1, 2], 2), ([2, 4], 3)) +
        _batch({'limit': 2}, ([-2, 2], 0), ([], 1)) +
        _batch({'side': 'below', 'limit': 1}, ([0, 3], 2)) +
        _batch({'skip': [0], 'limit': 2}, ([3, 5], 3)),
        _batch({'last': True}, ([3, 3, 3], 3), ([-1, 1], 0), ([2, 7, 8], 1), ([], 5)) +
        _batch({'last': True, 'side': 'below'}, ([-1, 1], 0)) +
        _batch({'last': True, 'skip': [2], 'limit': 1}, ([0, 0, 2], 1), ([5, 5, 1], 1)),
    ],
)


def _timer(seconds, options):
    minutes, sec = divmod(abs(seconds), 60)
    units = [minutes, sec]
    if options.get('hours'):
        hours, minutes = divmod(minutes, 60)
        units = [hours, minutes, sec]
    parts = [str(n).zfill(2 if i or options.get('pad') else 1) for i, n in enumerate(units)]
    sign = '-' if seconds < 0 else '+' if seconds and options.get('plus') else ''
    return sign + options.get('sep', ':').join(parts)


_task(
    'timer-label',
    'Format signed integer seconds as M:SS using the absolute duration. Minutes are unpadded '
    'and unbounded. Seconds have two digits. Prefix a minus sign only for negative values. '
    'Initially options is {}.',
    '''def solve(seconds, options):
    duration = abs(seconds)
    text = str(duration // 60) + ":" + str(duration % 60).zfill(2)
    return "-" + text if seconds < 0 else text
''',
    [
        ('hours', 'When hours is true use H:MM:SS even for durations below one hour. '
         'Hours are unpadded and unbounded.'),
        ('pad', 'When pad is true, zero-pad the first numeric field to at least two digits. '
         'The sign stays outside the padding.'),
        ('sep', 'Use the optional string sep instead of every colon. It may be empty.'),
        ('plus', 'If plus is true, prefix positive values with +. Keep zero unsigned.'),
    ], _timer,
    [
        _batch({}, 0, 1, -1, 9, 10, 59, 60, -61, 3599, 3600, -3601, 6000, 86400),
        _batch({'hours': True}, 0, 1, 60, 3599, 3600, -3661, 90061),
        _batch({'pad': True}, 0, 60, -59, 6000) +
        _batch({'pad': True, 'hours': True}, 59, -3600, 360000),
        _batch({'sep': ''}, 0, 61) + _batch({'sep': ' / '}, -10, 3601) +
        _batch({'sep': '.', 'hours': True}, 3662) +
        _batch({'sep': '::', 'hours': True, 'pad': True}, -3600),
        _batch({'plus': True}, 0, 1, -1, 6000) +
        _batch({'plus': True, 'hours': True}, 60, -61) +
        _batch({'plus': True, 'hours': True, 'pad': True, 'sep': '-'}, 3601, 0),
    ],
)


def _hits(text, needle, options):
    if options.get('ignore_case'):
        text, needle = text.lower(), needle.lower()
    result = []
    cursor = options.get('start', 0)
    while True:
        i = text.find(needle, cursor)
        if i < 0:
            return result
        end = i + len(needle)
        adjacent = text[i - 1:i] + text[end:end + 1]
        if options.get('whole') and any(c.isalnum() or c == '_' for c in adjacent):
            cursor = i + 1
            continue
        result.append(i)
        cursor = end if options.get('disjoint') else i + 1


_task(
    'substring-hits',
    'For ASCII strings text and nonempty needle, return a list of all zero-based start '
    'indices at which the literal needle occurs in text, in ascending order. Matches are '
    'case sensitive and may overlap. Initially options is {}.',
    '''def solve(text, needle, options):
    result = []
    for index in range(len(text)):
        if text.startswith(needle, index):
            result.append(index)
    return result
''',
    [
        ('ignore_case', 'If ignore_case is true, ignore ASCII letter case in both strings.'),
        ('whole', 'If whole is true reject a match when the character immediately before or '
         'after it is a letter, digit or underscore. String edges are valid boundaries.'),
        ('start', 'Optional start is a nonnegative minimum match index. Still check whole '
         'boundaries against the original text, and return original indices.'),
        ('disjoint', 'If disjoint is true, take valid matches greedily left to right. After '
         'accepting one, skip any matches overlapping it. Rejected matches do not block others.'),
    ], _hits,
    [
        _batch({}, ('', 'x'), ('x', 'x'), ('a', 'A'), ('xy', 'abc'), ('aaaa', 'aa'),
               ('ababa', 'aba'), ('A.a.', '.'), (' x ', ' '), ('a+a', 'a+'),
               ('12312', '12'), ('x x x', 'x'), ('aaaa', 'b')),
        _batch({'ignore_case': True}, ('AaA', 'aa'), ('ABAba', 'AbA'), ('A', 'a'),
               ('xYz', 'YZ'), ('a1A1', 'a1'), ('bb', 'A')),
        _batch({'whole': True}, ('cat!', 'cat'), ('cats cat', 'cat'), ('a_ a a2', 'a'),
               ('z.a.b', 'a'), ('a', 'a'), ('a-a', '-')) +
        _batch({'whole': True, 'ignore_case': True}, ('DOG dog _dog dog!', 'Dog')),
        _batch({'start': 2}, ('aaaa', 'aa'), ('xy', 'x'), ('a', 'a'), ('abaca', 'a')) +
        _batch({'start': 1, 'whole': True}, ('xa a', 'a')) +
        _batch({'start': 2, 'ignore_case': True}, ('aBAba', 'ab')),
        _batch({'disjoint': True}, ('aaaaa', 'aa'), ('ababa', 'aba'), ('aa', 'a'), ('x', 'y')) +
        _batch({'disjoint': True, 'start': 1}, ('aaaaaa', 'aa')) +
        _batch({'disjoint': True, 'whole': True}, ('a---', '--')) +
        _batch({'disjoint': True, 'ignore_case': True, 'start': 1, 'whole': True},
               ('a Aa AA', 'aa')),
    ],
)


def _filter(values, lo, hi, options):
    bounds = options.get('bounds', '[]')
    lower = lo + (bounds[0] == '(')
    upper = hi - (bounds[1] == ')')
    result = []
    for i, x in enumerate(values):
        inside = lower <= x <= upper
        if inside == options.get('outside', False):
            continue
        if x % options.get('multiple', 1):
            continue
        result.append(i if options.get('indices') else x)
    return result


_task(
    'range-filter',
    'Given integer values and integer endpoints lo <= hi, return all values in the inclusive '
    'range [lo, hi] as a list. Preserve duplicates and input order. Initially options is {}.',
    '''def solve(values, lo, hi, options):
    kept = []
    for value in values:
        if lo <= value <= hi:
            kept.append(value)
    return kept
''',
    [
        ('bounds', 'Optional bounds is one of "[]", "[)", "(]" or "()". A square bracket '
         'includes that endpoint and a parenthesis excludes it. The default remains "[]".'),
        ('outside', 'If outside is true, keep the values outside the specified interval '
         'instead, respecting its endpoint rules.'),
        ('multiple', 'If multiple is supplied, additionally require exact divisibility by '
         'this positive integer. This also applies in outside mode.'),
        ('indices', 'If indices is true return original zero-based positions of the selected '
         'entries in place of their values.'),
    ], _filter,
    [
        _batch({}, ([], 0, 0), ([1], 0, 0), ([0], 0, 0), ([3, 3, 2], 2, 3),
               ([0, 1, 2, 3], 1, 2), ([1, 0, -2], -1, 1), ([-4, -3, -2], -4, -3),
               ([2, 1], 3, 5), ([5, 4], 0, 2), ([2, 1, 2], 2, 2),
               ([9, 1, 0, -7], -10, 10), ([-2, 0, -2, 2], -2, 0)),
        _batch({'bounds': '[)'}, ([1, 2, 3], 1, 3), ([2], 2, 2)) +
        _batch({'bounds': '(]'}, ([1, 2, 3], 1, 3), ([-3, -1], -3, -1)) +
        _batch({'bounds': '()'}, ([1, 2, 3], 1, 3), ([1, 2], 1, 1)) +
        _batch({'bounds': '[]'}, ([1, 2, 3], 1, 3)),
        _batch({'outside': True}, ([1, 2, 3], 2, 2), ([-2, -1, 0], -2, 0), ([], 1, 2)) +
        _batch({'outside': True, 'bounds': '()'}, ([0, 1, 2], 0, 2), ([1, 1], 1, 1)) +
        _batch({'outside': True, 'bounds': '[)'}, ([1, 2, 3], 1, 3)),
        _batch({'multiple': 2}, ([-3, -2, 0, 1, 2], -3, 2), ([3, 5], 1, 6)) +
        _batch({'multiple': 3, 'outside': True}, ([-6, -1, 0, 3, 5], 0, 1), ([0, 1], 1, 2)) +
        _batch({'multiple': 2, 'bounds': '(]'}, ([2, 4, 5, 6], 2, 6)) +
        _batch({'multiple': 1}, ([2, 2, 1], 2, 3)),
        _batch({'indices': True}, ([7, 1, 7], 7, 7), ([], 1, 1), ([2, 0, 4, 3], 1, 3)) +
        _batch({'indices': True, 'outside': True}, ([-1, 0, 1], 0, 1)) +
        _batch({'indices': True, 'multiple': 2}, ([4, 6, 7, 8], 5, 8)) +
        _batch({'indices': True, 'bounds': '()', 'outside': True, 'multiple': 2},
               ([0, 1, 2, 3, 4, 6], 0, 4)),
    ],
)


def _initials(name, options):
    words = [word for word in name.split() if word not in options.get('ignore', [])]
    if options.get('last_first') and words:
        words.insert(0, words.pop())
    letters = []
    for word in words:
        c = word[0]
        letters.append(c.upper() if options.get('upper') else c)
    return options.get('join', '').join(letters)


_task(
    'name-initials',
    'Split an ASCII name on whitespace. Concatenate the first character of each word '
    'without changing case or removing punctuation. Return an empty string for a blank '
    'name. Initially options is {}.',
    '''def solve(name, options):
    result = ""
    for part in name.split():
        result += part[0]
    return result
''',
    [
        ('ignore', 'Optional ignore is a list of whole words to omit before any other '
         'processing. Match each word exactly and case sensitively.'),
        ('upper', 'If upper is true, uppercase each selected initial.'),
        ('last_first', 'If last_first is true, move the final retained initial to the front, '
         'preserving the order of the others. An empty result stays empty.'),
        ('join', 'Optional join is a string to insert between consecutive initials. Do not '
         'change the separator itself or add it at the ends.'),
    ], _initials,
    [
        _batch({}, '', ' ', 'anna', 'Ada Byron', 'bill J Smith', '  mr   Green   ',
               'Anne-Marie de G', "O'Hara", 'K K K', '2 fast', '. test', 'A\tb\nc'),
        _batch({'ignore': ['de']}, 'Ana de Silva', 'de', 'De de', 'del de la', 'de de Rene') +
        _batch({'ignore': ['Mr.', 'Jr.']}, 'Mr. John White Jr.'),
        _batch({'upper': True}, 'ada', 'a B c', '', '! fast', 'a-b lower') +
        _batch({'upper': True, 'ignore': ['dr']}, 'dr Dr d'),
        _batch({'last_first': True}, 'Ada', 'a b', 'a b c d', ' ') +
        _batch({'last_first': True, 'ignore': ['jr']}, 'Eli Lee jr', 'jr jr') +
        _batch({'last_first': True, 'upper': True}, 'de silva'),
        _batch({'join': '.'}, '', 'joe', 'f Scott fitzgerald') +
        _batch({'join': 'x', 'upper': True}, 'Abe cole') +
        _batch({'join': ' - ', 'last_first': True}, 'a b c') +
        _batch({'join': ' + ', 'last_first': True, 'upper': True, 'ignore': ['van']},
               'anna van la cruz', 'van'),
    ],
)


def _order(rows, options):
    accepted = [(n, s) for n, s in rows if 'floor' not in options or s >= options['floor']]
    if options.get('name_ties'):
        accepted.sort(key=lambda item: item[0])
    accepted.sort(key=lambda item: item[1], reverse=not options.get('ascending'))
    cap = options.get('limit', len(accepted))
    if 0 < cap < len(accepted):
        while cap < len(accepted) and accepted[cap][1] == accepted[cap - 1][1]:
            cap += 1
    return [name for name, _ in accepted[:cap]]


_task(
    'score-order',
    'Given a list of [name, score] rows where names are ASCII strings and scores are signed '
    'integers, return a list of the names sorted by decreasing score. Keep input order for '
    'equal scores and retain repeated names. Initially options is {}.',
    '''def solve(rows, options):
    ordered = sorted(rows, key=lambda row: -row[1])
    return [row[0] for row in ordered]
''',
    [
        ('floor', 'Optional floor is an integer. Exclude scores strictly below it before sorting.'),
        ('name_ties', 'If name_ties is true, order equal scores by ascending case-sensitive '
         'name instead of input position.'),
        ('ascending', 'If ascending is true, sort by increasing score. Keep the current '
         'tie-breaking rule unchanged.'),
        ('limit', 'Optional limit is a nonnegative integer. After sorting, keep the first '
         'limit rows plus any remaining rows tied on score with the last kept row. '
         'A zero limit always returns an empty list.'),
    ], _order,
    [
        _batch({}, [], [['M', 0]], [['A', -1]], [['B', 1], ['A', 1]], [['A', 1], ['B', 2]],
               [['a', -3], ['b', -1]], [['', 4], ['a', 2]], [['b', 2], ['b', 2]],
               [['L', 3], ['M', 2], ['L', 1]], [['A', 0], ['B', -2], ['C', 4]],
               [['x', 2], ['b', 0], ['a', 2]], [['Z', -2], ['Y', -2], ['X', -2]]),
        _batch({'floor': 0}, [], [['b', -1], ['a', 0]], [['a', -2]], [['p', 0], ['q', 1]]) +
        _batch({'floor': -3}, [['b', -4], ['c', -3], ['a', -2]]) +
        _batch({'floor': 3}, [['b', 3], ['a', 3], ['c', 0]]),
        _batch({'name_ties': True}, [['b', 1], ['a', 1]], [['a', 1], ['B', 1]], [],
               [['z', 2], ['b', 1], ['a', 1]], [['aa', -1], ['a', -1]]) +
        _batch({'name_ties': True, 'floor': 0}, [['y', -1], ['c', 0], ['a', 0]]),
        _batch({'ascending': True}, [], [['b', 1], ['a', 1]], [['z', 1], ['y', 0], ['x', -2]]) +
        _batch({'ascending': True, 'name_ties': True}, [['b', 3], ['a', 3], ['z', 1]],
               [['a', 2], ['Z', 2]]) +
        _batch({'ascending': True, 'floor': 1}, [['A', 2], ['B', -1], ['C', 1]]),
        _batch({'limit': 0}, [['z', 1]]) +
        _batch({'limit': 1}, [], [['c', 0], ['b', 1], ['a', 1]], [['z', 2], ['y', 1]]) +
        _batch({'limit': 4}, [['b', 2], ['a', 9]]) +
        _batch({'limit': 2, 'name_ties': True, 'ascending': True, 'floor': 0},
               [['z', -2], ['a', 4], ['y', 2], ['x', 2], ['d', 0], ['k', 2]]),
    ],
)


def _username(text, options):
    if not options.get('min_length', 3) <= len(text) <= 12:
        return False
    letters = 'abcdefghijklmnopqrstuvwxyz'
    if options.get('upper'):
        letters += letters.upper()
    if text[0] not in letters or text.endswith('_') or '__' in text:
        return False
    allowed = letters + '0123456789' + ('_' if options.get('underscore') else '')
    if any(ch not in allowed for ch in text):
        return False
    return text.lower() not in [word.lower() for word in options.get('reserved', [])]


_task(
    'username-check',
    'Return a boolean for whether a username string is valid. Length must be 3 to 12 '
    'characters inclusive. The first character must be an ASCII lowercase letter. '
    'The remaining characters must be ASCII lowercase letters or ASCII digits. '
    'Initially options is {}.',
    '''def solve(text, options):
    if len(text) < 3 or len(text) > 12:
        return False
    if not ("a" <= text[0] <= "z"):
        return False
    for ch in text[1:]:
        if not ("a" <= ch <= "z" or "0" <= ch <= "9"):
            return False
    return True
''',
    [
        ('upper', 'If upper is true, also accept ASCII uppercase letters anywhere a '
         'lowercase letter is allowed.'),
        ('underscore', 'If underscore is true, also permit single underscores inside the '
         'name. Never allow an underscore at either end or two adjacent underscores.'),
        ('reserved', 'Optional reserved lists ASCII names to disallow. Compare the whole '
         'name case insensitively regardless of the upper option.'),
        ('min_length', 'Optional min_length is an integer from 1 through 12 that replaces '
         'the minimum length. Keep all other checks, including the maximum of 12.'),
    ], _username,
    [
        _batch({}, '', 'a', 'ab', 'abc', 'ab1', 'a12', '9ab', 'Ada', 'abcD', 'a-b', 'a_b',
               'abc ', 'abcdefghijkl', 'abcdefghijklm', 'éab', 'a２b'),
        _batch({'upper': True}, 'ABC', 'Ab2', 'aB4', 'ab', '1Ac', 'A_B', 'Éva'),
        _batch({'underscore': True}, 'a_b', 'a__b', 'ab_', '_ab', 'a_2_b', 'a_B') +
        _batch({'underscore': True, 'upper': True}, 'A_B'),
        _batch({'reserved': ['ADMIN']}, 'admin', 'admin2', 'ada', 'Ada') +
        _batch({'reserved': ['root', 'sys'], 'upper': True}, 'Root', 'sYs', 'Abc'),
        _batch({'min_length': 1}, '', 'a', '1', 'A', 'abcdefghijklm') +
        _batch({'min_length': 2, 'upper': True, 'reserved': ['ab']}, 'AB', 'Ax') +
        _batch({'min_length': 12}, 'abcdefghijk', 'abcdefghijkl') +
        _batch({'min_length': 1, 'underscore': True}, 'a_', '_'),
    ],
)
