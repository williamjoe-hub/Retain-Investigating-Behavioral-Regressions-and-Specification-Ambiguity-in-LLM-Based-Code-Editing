"""Original, deterministic maintenance tasks. No imports or files needed by the seeds.

The seed contains the initial working version only. Private oracles calculate all
expected results, including for the seed, from fixed independently specified inputs.
Only pass base, seed and the current cumulative requirements to a model.
"""

TASKS = []


def _task(name, base, seed, steps, oracle, rounds):
    assert len(steps) == 4 and len(rounds) == 5
    tests = [[(list(args), oracle(*args)) for args in group] for group in rounds]
    TASKS.append(dict(id=name, base=base, seed=seed, steps=steps, tests=tests))


def _single(*groups):
    return [[(arg,) for arg in group] for group in groups]


def _fields(text):
    fields, current = [], []
    quoted = escaped = False
    level = 0
    for char in text:
        if escaped:
            current.append(char)
            escaped = False
        elif char == '\\':
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif quoted:
            current.append(char)
        elif char == '#' and not level:
            break
        elif char == ',' and not level:
            fields.append(''.join(current).strip())
            current.clear()
        else:
            if char == '(':
                level += 1
            elif char == ')' and level:
                level -= 1
            current.append(char)
    if escaped:
        current.append('\\')
    return fields + [''.join(current).strip()]


_task(
    'field-scan',
    'Parse a single comma-separated line. Strip whitespace from each decoded field. '
    'Keep empty fields, even at both ends. Empty input gives one empty field. '
    'Initially input excludes double quotes, backslashes, # and parentheses.',
    '''def solve(text):
    fields = []
    for part in text.split(","):
        fields.append(part.strip())
    return fields
''',
    [
        'Allow double quotes. Each toggles quoting, anywhere in a field, and is removed. '
        'Commas inside quotes are literal. An unclosed quote runs to end of line.',
        'Allow backslash. Anywhere it removes itself and copies the next character literally '
        'without changing parser state. Keep a final dangling backslash.',
        'Allow #. An unescaped # outside quotes ends the input immediately. Still emit the current field.',
        'Allow nested parentheses. Outside quotes, unescaped ( opens and ) closes a level. '
        'Keep both characters, including stray ). While depth is positive, comma and # are data. '
        'Quotes and escapes still work. An open level can run to end of input.',
    ], _fields,
    _single(
        ['', 'x', '  ', ',', ',,', 'a,b', 'x , y ', ' x  y,z ', 'a,', ',b', ' ,a,, b, ',
         'a,  , c', 'a\t, b\t c', '冬,春'],
        ['"a,b",c', 'a"b,c"d,e', '"",a,""', '" x , y "', 'head,"tail,end', 'a,"b""c,d",e'],
        [r'a\,b,c', r'a\"b,c', r'"a\",b",c', r'x\\,z', 'end\\', 'a,\\,b,\\'],
        ['a,b # x,y', '#ignored', 'a,#rest', '"a#b",c#', r'\#,d#e', r'"a\",#b",c#t'],
        ['(a,b),c', 'a(b,(#d,e))f,g#x', '),a,(b,c', 'a,"(",b', r'\(a,b),c',
         r'(a,\),#b),c', '(a,"),",b),z#k', 'a(),(,x),'],
    ),
)


def _notes(ops):
    past, future = [], []
    initial = None
    text = ''
    for cmd in ops:
        if cmd == 'undo':
            if past:
                future.append(text)
                text = past.pop()
        elif cmd == 'redo':
            if future:
                past.append(text)
                text = future.pop()
        elif cmd == 'begin':
            initial = text
        elif cmd == 'end':
            if text != initial:
                past.append(initial)
                future.clear()
            initial = None
        elif cmd == 'cancel':
            text, initial = initial, None
        else:
            if cmd.startswith('add:'):
                updated = text + cmd[4:]
            elif cmd == 'back':
                updated = text[:-1]
            else:
                n = int(cmd[5:])
                updated = text[:max(0, len(text) - n)]
            if initial is None and text != updated:
                past.append(text)
                future.clear()
            text = updated
    return text


_task(
    'note-history',
    'Return the final text after editing an initially empty note. Each command is a string. '
    'add:TEXT appends the exact suffix, back removes the last character if present, '
    'undo restores the previous text-changing edit, doing nothing if unavailable. '
    'An edit with no effect never changes history.',
    '''def solve(ops):
    text = ""
    history = []
    for op in ops:
        if op.startswith("add:") and op[4:]:
            history.append(text)
            text += op[4:]
        elif op == "back" and text:
            history.append(text)
            text = text[:-1]
        elif op == "undo" and history:
            text = history.pop()
    return text
''',
    [
        'Add redo to restore the most recently undone edit. A fresh text-changing edit clears '
        'all redo history. Unavailable undo and redo remain no-ops.',
        'Add trim:N for nonnegative decimal N. Delete up to N trailing characters in one edit. '
        'If N is zero or text is empty, do nothing.',
        'Add begin and end to group edits. A complete group counts as one edit only when its '
        'net effect changes text. Otherwise preserve both history stacks. Groups are balanced, '
        'never nested and contain no undo or redo.',
        'Allow cancel in place of end. It restores text, undo and redo to the pre-group state.',
    ], _notes,
    _single(
        [[], ['back'], ['undo'], ['add:'], ['add:abc'], ['back', 'add:ab', 'back'], ['add::a:'],
         ['add:x', 'add:y', 'undo'], ['add:x', 'back', 'undo'], ['add:y', 'undo', 'undo'],
         ['add:ab', 'add:', 'undo'], ['add: ', 'add:β'], ['add:12', 'back', 'back', 'undo', 'undo']],
        [['redo'], ['add:p', 'undo', 'redo'], ['add:q', 'undo', 'add:r', 'redo'],
         ['add:1', 'add:2', 'undo', 'undo', 'redo'], ['add:ab', 'back', 'undo', 'redo'],
         ['add:z', 'undo', 'back', 'add:', 'redo']],
        [['add:abc', 'trim:2'], ['add:xy', 'trim:9'], ['add:ab', 'trim:0', 'undo'],
         ['add:12', 'trim:2', 'undo'], ['add:x', 'undo', 'trim:4', 'redo'],
         ['add:xyz', 'trim:2', 'undo', 'redo']],
        [['begin', 'add:x', 'add:y', 'end', 'undo'], ['add:xyz', 'begin', 'trim:1', 'add:X', 'end'],
         ['add:abc', 'begin', 'back', 'back', 'end', 'undo'], ['add:x', 'begin', 'end', 'undo'],
         ['add:s', 'undo', 'begin', 'add:X', 'back', 'end', 'redo'],
         ['add:a', 'begin', 'add:b', 'add:c', 'end', 'undo', 'redo']],
        [['begin', 'add:a', 'cancel'], ['add:ab', 'begin', 'back', 'cancel'],
         ['add:p', 'undo', 'begin', 'add:q', 'cancel', 'redo'],
         ['add:hi', 'begin', 'trim:2', 'cancel', 'undo'], ['begin', 'cancel', 'add:Z'],
         ['begin', 'add:y', 'end', 'begin', 'add:s', 'cancel', 'undo', 'redo']],
    ),
)


def _workdays(start, offset, calendar):
    def opened(day):
        if day in calendar.get('open', []):
            return True
        if day in calendar.get('closed', []):
            return False
        return day % 7 in calendar.get('week', [0, 1, 2, 3, 4])

    day = start
    step = 1 if offset >= 0 else -1
    count = abs(offset)
    if calendar.get('inclusive') and count and opened(day):
        count -= 1
    while count:
        day += step
        if opened(day):
            count -= 1
    return day


_task(
    'workdays',
    'Shift integer day start by signed integer offset working days. Day 0 is Monday, '
    'days repeat every 7 including negatives. Monday through Friday are working days. '
    'Exclude start when counting. Return start unchanged for zero. calendar is initially {}.',
    '''def solve(start, offset, calendar):
    day = start
    delta = -1 if offset < 0 else 1
    remaining = abs(offset)
    while remaining:
        day += delta
        if day % 7 < 5:
            remaining -= 1
    return day
''',
    [
        'calendar may contain closed, a list of absolute days to treat as non-working.',
        'calendar may contain week, a nonempty list of working weekday indices 0 through 6, '
        'replacing the default. Explicit closed days still take precedence.',
        'calendar may contain open, a list of absolute days that always count, overriding '
        'even closed and week.',
        'If calendar has inclusive set to true and offset is nonzero, count start as the '
        'first day when it is working. This applies in both directions.',
    ], _workdays,
    [
        [(s, n, {}) for s, n in [(0, 0), (0, 1), (0, -1), (0, 5), (4, 1), (5, -1), (6, 0),
                                 (6, 1), (7, -6), (-7, -5), (-2, 3), (3, 12), (-9, -3), (2, -2)]],
        [(0, 1, {'closed': [1]}), (7, -1, {'closed': [4, 3]}), (2, 0, {'closed': [2]}),
         (4, 2, {'closed': [5, 7]}), (-1, -2, {'closed': [-3]}), (1, 2, {'closed': [1, 3, 4]})],
        [(0, 2, {'week': [5]}), (6, -1, {'week': [6]}), (1, 1, {'week': [1, 5], 'closed': [5]}),
         (0, -2, {'week': [0, 2, 6]}), (-4, 4, {'week': [4, 5]}), (5, 0, {'week': [3]})],
        [(4, 1, {'open': [5]}), (0, 1, {'closed': [1], 'open': [1]}), (0, -1, {'open': [-1]}),
         (-1, 2, {'week': [0], 'open': [1]}), (6, 0, {'open': [8]}),
         (8, -2, {'open': [6], 'closed': [6, 7], 'week': [1, 5]})],
        [(1, 1, {'inclusive': True}), (4, -3, {'inclusive': True}), (6, 1, {'inclusive': True}),
         (-1, -1, {'open': [-1], 'inclusive': True}), (5, 0, {'inclusive': True}),
         (2, 2, {'closed': [2], 'inclusive': True}), (2, 1, {'inclusive': False}),
         (0, 3, {'week': [0, 5], 'closed': [0], 'open': [0], 'inclusive': True})],
    ],
)


def _alert(topic, level, rules):
    candidates = []
    for i, rule in enumerate(rules):
        prefix = rule['prefix']
        if not topic.startswith(prefix) or level < rule.get('min', 0):
            continue
        if any(topic.startswith(skip) for skip in rule.get('except', [])):
            continue
        candidates.append((rule.get('priority', 0), len(prefix), -i, rule['to']))
    return max(candidates)[-1] if candidates else None


def _rule(prefix, dest, **extra):
    return dict(prefix=prefix, to=dest, **extra)


def _skip(prefix, dest, exclusions, **extra):
    return _rule(prefix, dest, **{'except': exclusions}, **extra)


_all = _rule('', 'default')
_sys = _rule('sys', 'ops')
_db = _rule('sys.db', 'db')
_slow = _rule('sys.db.slow', 'perf')

_task(
    'alert-rules',
    'Select a destination for an alert. topic is a string, level a nonnegative integer. '
    'Each rule is a dict with string prefix and string to. A prefix matches a case-sensitive '
    'start of topic, even if empty. Return to from the longest matching prefix, breaking '
    'ties by earliest rule order. Return None if no rule matches.',
    '''def solve(topic, level, rules):
    winner = None
    for rule in rules:
        if not topic.startswith(rule["prefix"]):
            continue
        if winner is None or len(rule["prefix"]) > len(winner["prefix"]):
            winner = rule
    return None if winner is None else winner["to"]
''',
    [
        'A rule may set min, a nonnegative integer. Skip it when level is below min.',
        'A rule may set signed integer priority, default 0. Highest priority wins before '
        'the existing longest-prefix and earliest-rule tie breakers.',
        'A rule may set except, a list of string prefixes. If any matches the start of '
        'the full topic, skip that rule alone, regardless of priority.',
        'A rule may now set to to None. Such a matching rule competes normally and silences '
        'the alert only if it wins. There is no fallback after a silencing win.',
    ], _alert,
    [
        [('other', 0, []), ('', 2, [_sys]), ('', 0, [_all]), ('sys', 1, [_sys]),
         ('SYS', 5, [_sys]), ('sys.db', 2, [_sys, _db]), ('sys.db', 4, [_db, _sys]),
         ('sys.db.slow', 0, [_db, _slow, _sys]), ('sys.net', 0, [_db, _all, _sys]),
         ('syslog', 1, [_sys, _rule('sys', 'backup')]), ('db', 0, [_db, _all]),
         ('sys.db', 2, [_rule('sys.db', ''), _db]), ('sys', 3, [_rule('sys.', 'dot'), _all])],
        [('sys', 1, [_rule('sys', 'filtered', min=2), _all]),
         ('sys', 2, [_rule('sys', 'same', min=2)]), ('', 0, [_rule('', 'x', min=1)]),
         ('sys.db', 4, [_sys, _rule('sys.db', 'x', min=5)]),
         ('sys', 1, [_rule('sys', 'x', min=2), _sys]), ('a', 3, [_rule('', 'x', min=0)])],
        [('sys.db', 2, [_db, _rule('', 'x', priority=1)]),
         ('sys', 1, [_rule('sys', 'x', priority=-2), _all]),
         ('a', 1, [_rule('', 'x', priority=-8), _rule('a', 'y', priority=-8)]),
         ('sys', 2, [_sys, _rule('', 'x', min=4, priority=3)]),
         ('a', 1, [_rule('', 'x', priority=2), _rule('', 'y', priority=2)]),
         ('sys', 1, [_rule('n', 'x', priority=20), _all])],
        [('sys.db', 2, [_skip('sys', 'x', ['sys.db'], priority=3), _db]),
         ('sys.db', 0, [_skip('sys', 'x', ['db']), _all]),
         ('a', 1, [_skip('', 'x', [''])]), ('sys', 1, [_skip('sys', 'x', [], min=1)]),
         ('sys.db', 3, [_skip('', 'x', ['a', 'sys'], priority=5), _sys]),
         ('abc', 1, [_skip('a', 'x', ['ab']), _rule('a', 'y')])],
        [('sys', 1, [_rule('sys', None), _all]), ('sys', 2, [_rule('', None), _sys]),
         ('sys', 0, [_rule('sys', None, min=1), _sys]), ('sys.db', 3, [_db, _rule('', None, priority=1)]),
         ('a', 3, [_skip('', None, ['a'], priority=3), _all]),
         ('a', 2, [_rule('', None), _all]), ('x', 3, [_all, _rule('', None)])],
    ],
)


def _calc(tokens):
    stack = []
    registers = {}
    try:
        for token in tokens:
            if token in ('+', '-', '*', '/'):
                b, a = stack.pop(), stack.pop()
                if token == '/':
                    result = (abs(a) // abs(b)) * (-1 if (a < 0) != (b < 0) else 1)
                else:
                    result = {'+': a + b, '-': a - b, '*': a * b}[token]
                stack.append(result)
            elif token == 'dup':
                stack.append(stack[-1])
            elif token == 'swap':
                stack[-2], stack[-1] = stack[-1], stack[-2]
            elif token.startswith('set:'):
                registers[token[4:]] = stack.pop()
            elif token.startswith('get:'):
                stack.append(registers[token[4:]])
            elif token == '?':
                no, yes, test = stack.pop(), stack.pop(), stack.pop()
                stack.append(yes if test else no)
            else:
                stack.append(int(token))
    except (IndexError, ZeroDivisionError, KeyError):
        return None
    return stack[0] if len(stack) == 1 else None


_task(
    'stack-calc',
    'Evaluate a postfix expression, a list of string tokens. Signed decimal integers '
    'push their values. Operators + - * pop right then left and push left op right. '
    'Return the only final value, or None on any stack underflow or wrong final depth. '
    'Only specified token types occur.',
    '''def solve(tokens):
    stack = []
    for token in tokens:
        if token in ("+", "-", "*"):
            if len(stack) < 2:
                return None
            right = stack.pop()
            left = stack.pop()
            if token == "+":
                stack.append(left + right)
            elif token == "-":
                stack.append(left - right)
            else:
                stack.append(left * right)
        else:
            stack.append(int(token))
    return stack[0] if len(stack) == 1 else None
''',
    [
        'Add / for integer division truncated toward zero. A zero divisor immediately returns None.',
        'Add dup to push a copy of the top, and swap to exchange the top two. '
        'Insufficient operands still cause immediate failure.',
        'Add set:NAME to pop and save a value, and get:NAME to push its latest value. '
        'Names are nonempty letters, case sensitive and local to one call. Unset reads return None.',
        'Add ?. Pop false value, true value, then condition. Push the true value if condition '
        'is nonzero, otherwise the false value. Do not skip evaluation of earlier tokens.',
    ], _calc,
    _single(*[[expr.split() for expr in group] for group in [
        ['', '4', '-5', '+3', '1 2', '2 3 -', '-1 -2 *', '3 2 + 4 *', '2 4 3 * -',
         '1 +', '- 1', '2 1 - 0 *', '2 3 + 4', '4 2 + 3 -'],
        ['7 2 /', '-7 2 /', '7 -2 /', '-7 -2 /', '0 1 /', '2 0 /', '1 /', '1 3 / 2 +'],
        ['dup', '3 dup *', '2 swap', '8 2 swap -', '-7 2 swap /', '5 dup 2 * +', '2 dup'],
        ['get:a', 'set:a 2', '3 set:a get:a', '9 set:x 5 set:x get:x',
         '7 set:x get:X', '2 dup set:k get:k +', '-5 2 / set:t get:t dup *'],
        ['1 3 4 ?', '0 3 4 ?', '-2 3 4 ?', '2 3 ?', '0 1 0 / 3 ?',
         '2 set:a get:a 4 1 ? 2 /', '5 2 dup 7 ? -', '1 0 2 ? 8 9 ?'],
    ]]),
)


def _captions(time, clips, options):
    visible = []
    for i, (start, end, text, *extra) in enumerate(clips):
        channel = extra[0] if extra else 'main'
        delay = options.get('delay', 0) + options.get('shift', {}).get(channel, 0)
        if start + delay <= time < end + delay and channel not in options.get('muted', []):
            visible.append((start + delay, i, channel, text))
    visible.sort()
    if options.get('latest'):
        winners = {channel: i for _, i, channel, _ in visible}
        visible = [row for row in visible if winners[row[2]] == row[1]]
    return [row[-1] for row in visible]


_a, _b, _c = [0, 4, 'A'], [2, 6, 'B'], [2, 5, 'C']
_alt, _fx = [1, 6, 'D', 'alt'], [2, 5, 'E', 'fx']

_task(
    'caption-track',
    'Return a list of visible subtitle strings at integer time. clips are unsorted '
    '[start, end, text] lists with integer times. Start is inclusive, end exclusive. '
    'Sort by start ascending, breaking ties by input order. Keep empty text and duplicates. '
    'options is initially {}.',
    '''def solve(time, clips, options):
    active = []
    for start, end, text in clips:
        if start <= time < end:
            active.append((start, text))
    active.sort(key=lambda item: item[0])
    return [text for start, text in active]
''',
    [
        'Optional options key delay is a signed integer added to both endpoints of every clip.',
        'Clips may have a fourth item, channel string, default main. Optional options key shift '
        'maps channels to signed extra delays. Missing delays are zero. Sort by shifted start.',
        'Optional options key muted lists channels to hide completely, including main if specified.',
        'When options key latest is true, keep only the visible clip with the latest shifted '
        'start within each channel. On ties the later input wins. Sort survivors as before.',
    ], _captions,
    [
        [(t, clips, {}) for t, clips in [(0, []), (-1, [_a]), (0, [_a]), (4, [_a]),
                                        (3, [_c, _b, _a]), (2, [_b, _c]), (2, [_c, _b]),
                                        (4, [_a, _b]), (5, [_c, _b]), (0, [_a, _a]),
                                        (-1, [[-1, 0, '']]), (1, [[1, 1, 'Z']]), (8, [_a, _b, _c])]],
        [(t, [_c, _a], {'delay': d}) for t, d in [(0, 1), (1, 1), (5, 1), (-1, -2), (3, -2), (8, 5)]],
        [(2, [_a, _alt], {'shift': {'alt': -2}}), (2, [_b, _fx], {'shift': {'main': 1}}),
         (2, [_alt, _a, _fx], {'shift': {'alt': 2}, 'delay': -1}), (1, [_fx], {}),
         (3, [_alt, _fx, _a], {'shift': {'main': 3, 'fx': -1}}),
         (3, [[2, 4, 'Y', 'main'], _b], {'shift': {'main': -1}})],
        [(2, [_a, _alt, _fx], {'muted': muted}) for muted in
         [[], ['fx'], ['main'], ['alt', 'main'], ['other'], ['main', 'alt', 'fx']]],
        [(2, [_a, _b, _c], {'latest': True}), (2, [_b, _a, _alt], {'latest': True}),
         (2, [_b, _c, _fx], {'latest': False}), (5, [_b, _c], {'latest': True}),
         (3, [_alt, _b, _fx, _a], {'latest': True, 'muted': ['alt'], 'shift': {'main': 1}}),
         (3, [_alt, _a, [0, 4, 'X', 'alt']], {'latest': True, 'delay': -1}),
         (1, [_a, _a, _alt], {'latest': True, 'muted': ['main']})],
    ],
)


def _wrap(text, width, options):
    result = []
    for paragraph in text.split('\n'):
        first_line = True
        line = ''
        margin = 0
        words = paragraph.split()
        if not words:
            if '\n' in text:
                result.append('')
            continue
        for word in words:
            if line and len(line) + 1 + len(word) <= width - margin:
                line += ' ' + word
                continue
            if line:
                result.append(' ' * margin + line)
                first_line = False
            margin = 0 if first_line else options.get('indent', 0)
            if options.get('cut'):
                while len(word) > width - margin:
                    take = width - margin
                    result.append(' ' * margin + word[:take])
                    word = word[take:]
                    margin = options.get('indent', 0)
                    first_line = False
            line = word
        result.append(' ' * margin + line)
    limit = options.get('limit')
    if limit is not None and len(result) > limit:
        result = result[:limit]
        result[-1] = result[-1][:width - 1].rstrip() + '~'
    return result


_task(
    'word-wrap',
    'Wrap a single line into a list of strings, counting one character per column. '
    'Split on whitespace and greedily fit whole words into positive width with one space between '
    'words. Put an oversized word alone. Blank input returns []. options is initially {}.',
    '''def solve(text, width, options):
    lines = []
    current = ""
    for word in text.split():
        if current and len(current) + len(word) + 1 > width:
            lines.append(current)
            current = word
        elif current:
            current += " " + word
        else:
            current = word
    if current:
        lines.append(current)
    return lines
''',
    [
        'Allow newline characters. Split on each newline and wrap each paragraph independently. '
        'In multiline input every blank paragraph yields one empty line, including at either end.',
        'When options key cut is true, start oversized words on a fresh line and split them into '
        'width-sized chunks. The last chunk may share its line with following words as usual.',
        'Optional options key indent is a nonnegative integer below width. Prefix that many spaces '
        'to every continuation line within each paragraph. Subtract indentation from available '
        'width, including when cutting words. Never indent a blank line.',
        'Optional options key limit is a positive line count. If more lines would be produced, '
        'keep only the first limit lines. Replace the last kept line with its first width minus '
        'one characters, right-trimmed, followed by ~. No marker unless lines were discarded.',
    ], _wrap,
    [
        [(s, w, {}) for s, w in [('', 3), (' ', 4), ('a', 1), ('a b', 1), ('a b', 3), ('a b c', 4),
                                ('a  bc', 4), ('longer', 4), ('a longer b', 3), ('   ab  cd ', 4),
                                ('ab\tcd e', 5), ('冬 夏 春', 3), ('ab cd e fg', 4)]],
        [(s, 3, {}) for s in ['\n', 'a\nb', 'a\n', '\na', 'a b c\n \nxyz', 'a\n\n\nb']],
        [(s, 3, {'cut': True}) for s in ['abcd', 'a abcdef', 'abcd z', 'abcdef g', 'abcdefg a', 'a\nabcd']],
        [('ab c d e', 4, {'indent': 1}), ('a b\nc d', 2, {'indent': 1}),
         ('ab def ghi', 4, {'indent': 2}), ('ab def ghi', 4, {'indent': 2, 'cut': True}),
         ('abcdefg h', 3, {'indent': 1, 'cut': True}), ('abc x\n\nzzz', 3, {'indent': 2})],
        [('a b c', 3, {'limit': 1}), ('a b', 3, {'limit': 1}), ('a b', 1, {'limit': 1}),
         ('abc\n\nd', 3, {'limit': 2}), ('longword b', 4, {'limit': 1}),
         ('abcdefghi', 4, {'indent': 1, 'cut': True, 'limit': 2}),
         ('a bc de', 3, {'limit': 4})],
    ],
)


def _frames(chunks, options):
    results, chars = [], None
    escape = overflow = False
    for ch in ''.join(chunks):
        if escape:
            escape = False
        elif ch == '<':
            chars = []
            overflow = False
            continue
        elif chars is None:
            continue
        elif ch == '>':
            if not overflow and (chars or options.get('empty', True)):
                results.append(''.join(chars))
            chars = None
            continue
        elif ch == '\\':
            escape = True
            continue
        elif ch == '!':
            chars = None
            continue
        chars.append(ch)
        if 'max' in options and len(chars) > options['max']:
            overflow = True
    return results


_task(
    'line-protocol',
    'Decode a stream given as a list of string chunks. Reading continues across chunk '
    'boundaries. Each < starts a new frame, discarding any unfinished one. > closes an '
    'active frame. Return a list of completed payload strings without delimiters, including '
    'empty payloads. Ignore outside text and unfinished frames. Initially no backslash or ! '
    'occurs. options is initially {}.',
    '''def solve(chunks, options):
    frames = []
    current = None
    for chunk in chunks:
        for char in chunk:
            if char == "<":
                current = ""
            elif current is not None:
                if char == ">":
                    frames.append(current)
                    current = None
                else:
                    current += char
    return frames
''',
    [
        'Allow backslash. Only inside a frame, backslash removes itself and quotes the next '
        'character literally, even across chunks. Outside a frame it has no effect.',
        'Allow !. Inside a frame an unescaped ! abandons it immediately, ignoring further '
        'characters until another < starts a frame.',
        'Optional options key max is a nonnegative payload length limit. Omit an entire '
        'oversized frame, counting decoded characters. Continue recognizing escapes and '
        'unescaped restart markers inside oversized frames.',
        'Optional options key empty defaults to true. When false, omit zero-length payloads '
        'but keep whitespace-only payloads unless oversized.',
    ], _frames,
    [
        [(chunks, {}) for chunks in [[], [''], ['abc'], ['<>'], ['< a >'], ['<a><b>'], ['>xx<a'],
                                     ['<', 'ab', '>'], ['<x<y>z>'], ['<x', '<', 'a>b'], ['<a>', '<b'],
                                     ['<<>>'], ['<a>', '', '<a>']]],
        [(chunks, {}) for chunks in [[r'<a\>b>'], [r'<a\<b>'], [r'\<abc>'], [r'<a\\>'],
                                     ['<x\\', '>', '>'], ['<a>','<b\\']]],
        [(chunks, {}) for chunks in [['<a!b>'], ['<!<b>'], [r'<a\!>'], ['!<>'], ['<a', '!', '><b>'],
                                     ['<a\\', '!>']]],
        [(['<abc><ab>'], {'max': 2}), (['<><a>'], {'max': 0}), ([r'<\<>'], {'max': 1}),
         (['<abc<x>'], {'max': 1}), ([r'<abc\<x><y>'], {'max': 1}), (['<a', 'bc!<>'], {'max': 1})],
        [(['<>'], {'empty': False}), (['< >'], {'empty': False}), (['<><a>'], {'empty': True}),
         (['<><a>'], {'max': 0, 'empty': False}), ([r'<\!><<>'], {'max': 1, 'empty': False}),
         (['<abc!><>', '<a>'], {'empty': False, 'max': 1})],
    ],
)
