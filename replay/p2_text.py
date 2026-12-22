"""Twenty original small text / sequence tasks, four per convention family.

The base and subsequent contracts share a fixed positional signature. Only
the first edit omits a convention. The separate clarification resolves it
without revealing a test. Later edits add options or expand the input domain.
Old fixtures are never relabelled. Seeds and standalone final references are
independent implementations. Prompts must not expose references or fixtures.
"""
import inspect
import json
from copy import deepcopy
from textwrap import dedent


TASKS = []


def batch(opts, *examples):
    """One example is a single argument or a tuple of positional arguments."""
    return [deepcopy([*(case if isinstance(case, tuple) else (case,)), opts])
            for case in examples]


def add(family, reference, base, seed, steps, clarification, groups):
    name = reference.__name__
    tid = "t2-" + name.strip("_").replace("_", "-")
    ref = inspect.getsource(reference).replace("def " + name + "(", "def solve(", 1)
    assert len(steps) == 4 and len(groups) == 5
    seen, tests = set(), []
    for j, group in enumerate(groups):
        assert len(group) >= (6 if j else 12)
        tests.append([])
        for args in group:
            key = json.dumps(args, sort_keys=True, allow_nan=False)
            assert key not in seen, (tid, j, args)
            seen.add(key)
            answer = reference(*deepcopy(args))
            tests[-1].append([args, answer])
    TASKS.append(dict(id=tid, family=family, base=base, seed=dedent(seed).strip() + "\n",
                      steps=steps, clarification=clarification, ref=ref, tests=tests))


# Mapping. Step one introduces dotted option notation. The new keys are
# optional, and no follow-up step requires changing the form of opts.
def _weave(left, right, opts):
    if opts.get("right"):
        left, right = right, left
    n = min(len(left), len(right))
    chars = [c for i in range(n) for c in (left[i], right[i])]
    if not opts.get("pairs"):
        chars.extend(left[n:] + right[n:])
    if "limit" in opts:
        chars = chars[:opts["limit"]]
    return opts.get("sep", "").join(chars)


add("mapping", _weave,
    "Interleave two strings, taking one character from left then one from right. "
    "Append any remainder unchanged. Return one string. Initially opts is empty.",
    """
    def solve(left, right, opts):
        result = ""
        for i in range(max(len(left), len(right))):
            result += left[i:i+1] + right[i:i+1]
        return result
    """,
    ["If opts.right is true, begin each pair with a character from right instead. Default false.",
     "If pairs is true, omit all unpaired characters. Default false.",
     "Optional nonnegative limit keeps only the first limit output characters.",
     "Optional string sep goes between the remaining characters after all other operations."],
    "The parameter opts is a Python dictionary and opts.right denotes its optional key 'right'.",
    [
        batch({}, ("", ""), ("a", ""), ("", "b"), ("a", "B"), ("xy", "AB"), ("123", "ab"),
              ("q", "123"), ("ab", "!"), (" a", " b"), ("aaaa", "bb"), ("0", "0"), ("-+", "..-")),
        batch({"right": True}, ("a", "B"), ("ab", "123"), ("abc", "x"), ("", "Q"), ("1", ""),
              ("xy", "AB")) + batch({"right": False}, ("xy", "AB")),
        batch({"pairs": True}, ("ab", "1"), ("L", ""), ("", "R"), ("abc", "xy"), ("ab", "xy")) +
        batch({"right": True, "pairs": True}, ("a", "XY"), ("LA", "x")),
        batch({"limit": 0}, ("abcd", "12")) + batch({"limit": 3}, ("abcd", "12"), ("x", "y"), ("", "1234")) +
        batch({"limit": 3, "right": True}, ("ab", "cde")) +
        batch({"limit": 5, "pairs": True}, ("xy", "1234")),
        batch({"sep": "/"}, ("a", "x"), ("", "ab"), ("a", ""), ("", "")) +
        batch({"sep": "--", "right": True, "limit": 3}, ("12", "ABC")) +
        batch({"sep": " ", "right": True, "pairs": True}, ("A", "123")),
    ])


def _run_code(text, opts):
    if opts.get("lower"):
        text = text.lower()
    parts = []
    i = 0
    while i < len(text):
        j = i + 1
        while j < len(text) and text[j] == text[i] and j - i < opts.get("cap", len(text)):
            j += 1
        count = j - i
        suffix = "" if count == 1 and opts.get("short") else str(count)
        parts.append(text[i] + suffix)
        i = j
    return opts.get("gap", "").join(parts)


add("mapping", _run_code,
    "Encode a string of ASCII letters as a string. For each maximal run of identical "
    "consecutive letters emit the letter and its decimal count, including 1. Case matters. "
    "Concatenate in run order. Empty input gives an empty string. Initially opts is empty.",
    """
    def solve(text, opts):
        out = ""
        n = 0
        for i, ch in enumerate(text):
            n += 1
            if i + 1 == len(text) or text[i+1] != ch:
                out += ch + str(n)
                n = 0
        return out
    """,
    ["If opts.short is true, omit the count 1. Default false.",
     "If lower is true, lowercase the entire input before identifying runs. Default false.",
     "Optional positive integer cap splits a run from the left into pieces of at most cap "
     "letters, taking a full piece whenever possible. Encode each piece separately.",
     "Optional string gap separates encoded pieces, including pieces from the same run."],
    "The parameter opts is a Python dictionary and opts.short denotes its optional key 'short'.",
    [
        batch({}, "", "x", "aa", "AB", "bBb", "aabb", "AABa", "aaaBaa", "qwerty", "qQQq",
              "xxxyyyyyzz", "aaaaaaaaaaa"),
        batch({"short": True}, "", "x", "abc", "abbb", "ccdc", "AaaA") + batch({"short": False}, "Z"),
        batch({"lower": True}, "Aaa", "ABa", "Z", "aABb", "") +
        batch({"short": True, "lower": True}, "BbbC", "rRYx"),
        batch({"cap": 2}, "aa", "aaa", "ABBBBA", "aaaaa") + batch({"cap": 1, "short": True}, "aab") +
        batch({"cap": 3, "short": True, "lower": True}, "aaAAB"),
        batch({"gap": ":"}, "", "Q", "ase", "aBBa") +
        batch({"gap": "--", "cap": 2}, "xxxxx") +
        batch({"gap": "/", "cap": 2, "lower": True, "short": True}, "AAax"),
    ])


def _checklist(rows, opts):
    lines = []
    for label, done in rows:
        if done and opts.get("pending"):
            continue
        mark = opts.get("mark", "x") if done else " "
        lines.append(" " * opts.get("indent", 0) + "[" + mark + "] " + label)
    if opts.get("reverse"):
        lines.reverse()
    return "\n".join(lines)


add("mapping", _checklist,
    "Render a list of [label, done] rows, where labels are single-line strings and done "
    "is boolean. Prefix each exact label with '[x] ' if done or '[ ] ' otherwise. "
    "Join in input order with one newline between rows. No rows gives an empty string. "
    "Initially opts is empty.",
    r"""
    def solve(rows, opts):
        result = []
        for name, completed in rows:
            result.append(("[x] " if completed else "[ ] ") + name)
        return "\n".join(result)
    """,
    ["If opts.mark is supplied, use this one-letter string instead of x on completed rows.",
     "If pending is true, omit completed rows entirely. Default false.",
     "Optional nonnegative integer indent adds that many spaces before every opening bracket.",
     "When reverse is true, reverse the order of displayed rows. Default false."],
    "The parameter opts is a Python dictionary and opts.mark denotes its optional key 'mark'.",
    [
        batch({}, [], [["a", True]], [["a", False]], [["", False]], [["", True]], [[" x ", True]],
              [["a", True], ["b", False]], [["a", False], ["b", True]], [["a", True], ["a", True]],
              [["abc", False], ["d", False]], [["x", True], ["", False]], [["Y", False], ["Z", True], ["A", True]]),
        batch({"mark": "V"}, [["a", True]], [["b", False]], [["a", True], ["a", False]], [], [["", True]]) +
        batch({"mark": "y"}, [["A", True], ["B", True]]),
        batch({"pending": True}, [["a", True]], [["a", False]], [["a", True], ["b", False]], [],
              [["x", False], ["y", True], ["z", False]]) +
        batch({"pending": True, "mark": "Y"}, [["b", True], ["a", False]]),
        batch({"indent": 2}, [], [["A", False]], [["b", True], ["c", False]]) +
        batch({"indent": 0}, [["", True]]) +
        batch({"indent": 1, "mark": "S"}, [["ab", True]]) +
        batch({"indent": 3, "pending": True}, [["a", True], ["", False]]),
        batch({"reverse": True}, [], [["a", True]], [["a", False], ["b", False]],
              [["a", True], ["b", False], ["c", True]]) +
        batch({"reverse": True, "mark": "t", "indent": 1}, [["one", True], ["two", False]]) +
        batch({"reverse": True, "pending": True}, [["a", False], ["b", True], ["c", False]]),
    ])


def _nesting(text, opts):
    pairs = {"(": ")"}
    if opts.get("square"):
        pairs["["] = "]"
    if opts.get("curly"):
        pairs["{"] = "}"
    pending = []
    seen = False
    for c in text:
        if c in pairs:
            pending.append(pairs[c])
            seen = True
            if len(pending) > opts.get("depth", len(text)):
                return False
        elif c in pairs.values():
            if not pending or pending.pop() != c:
                return False
    return not pending and (seen or not opts.get("require"))


add("mapping", _nesting,
    "Return a boolean indicating whether parentheses in text are balanced and correctly nested. "
    "Ignore all other characters. No parentheses is valid. Initially opts is empty.",
    """
    def solve(text, opts):
        level = 0
        for c in text:
            level += (c == "(") - (c == ")")
            if level < 0:
                return False
        return level == 0
    """,
    ["When opts.square is true, also recognize square brackets. All recognized pairs must "
     "nest correctly together. Default false.",
     "When curly is true, also recognize curly braces under the same nesting rule. Default false.",
     "Optional nonnegative integer depth rejects input if more than depth recognized pairs "
     "are open at any point.",
     "When require is true at least one recognized pair is required. Default false."],
    "The parameter opts is a Python dictionary and opts.square denotes its optional key 'square'.",
    [
        batch({}, "", "a", "[]", "[)", "(", ")", "()", "(()", ")(", "()()", "(x(y))", "[(])", "{(a)}"),
        batch({"square": True}, "[", "]", "()", "([])", "[(])", "[]()", "{[]"),
        batch({"curly": True}, "{", "{x}", "({)}", "[{]}", "}") +
        batch({"curly": True, "square": True}, "[{()}]", "[{]}"),
        batch({"depth": 0}, "abc", "()", "[]") + batch({"depth": 1}, "(())", "()()") +
        batch({"depth": 2, "square": True, "curly": True}, "{[()]}", "[]{}"),
        batch({"require": True}, "", "[]", "a", "()", "(()") +
        batch({"require": True, "square": True}, "a[b]") +
        batch({"require": True, "curly": True, "depth": 0}, "{}"),
    ])


# Index conventions concern positions in a string, a slice, a mismatch report
# and a table projection. Restrict ambiguous inputs to positions valid both ways.
def _insert_mark(text, mark, opts):
    i = opts.get("pos", len(text) + 1) - 1
    end = i + opts.get("cut", 0)
    added = mark * opts.get("repeat", 1)
    result = text[:i] + added + text[end:]
    return result[:opts.get("limit")]


add("index", _insert_mark,
    "Insert the string mark at the end of string text. Return the resulting string. "
    "opts is initially an empty dictionary.",
    """
    def solve(text, mark, opts):
        return text + mark
    """,
    ["If pos is present in opts, insert just before the character at position pos in the "
     "original text. Supplied positions are positive integers smaller than the text length.",
     "Optional nonnegative cut removes up to that many original characters starting at the "
     "insertion point. The inserted mark is unaffected.",
     "Optional nonnegative repeat specifies the number of consecutive copies of mark to "
     "insert, default one. Apply cut just once even for zero copies.",
     "Optional nonnegative limit keeps only the first limit characters of the final string."],
    "Count positions from one, so the first character is at position 1.",
    [
        batch({}, ("", ""), ("", "_"), ("a", ""), ("a", "b"), ("one", "."), ("ab", "XY"),
              (" ab", " "), ("plum", "!!"), ("Q", "Q"), ("00", "1"), ("", "ab"), ("7.", "#")),
        batch({"pos": 1}, ("ab", "*"), ("hello", ">>"), ("  x", "!")) +
        batch({"pos": 2}, ("abc", "+"), ("snow", "--")) + batch({"pos": 4}, ("spring", " ")),
        batch({"cut": 1, "pos": 1}, ("ab", "X"), ("ab", "")) +
        batch({"cut": 9, "pos": 2}, ("abcd", "?")) + batch({"cut": 2}, ("abc", "X")) +
        batch({"cut": 0, "pos": 3}, ("abcd", "?")) + batch({"cut": 2, "pos": 2}, ("ab cd", "@")),
        batch({"repeat": 2}, ("abc", "*"), ("", "Hi")) + batch({"repeat": 0}, ("text", "+")) +
        batch({"repeat": 2, "pos": 2}, ("abc", "xx")) +
        batch({"repeat": 0, "pos": 1, "cut": 2}, ("abc", "z")) +
        batch({"repeat": 3, "pos": 2, "cut": 1}, ("abcd", "-")),
        batch({"limit": 2}, ("a", "XX"), ("", "e"), ("abcd", "e")) +
        batch({"limit": 0}, ("abc", "x")) + batch({"limit": 3, "pos": 2}, ("x123", "Y")) +
        batch({"limit": 4, "pos": 1, "cut": 2, "repeat": 3}, ("abcd", "=")),
    ])


def _spin(values, k, opts):
    start = opts.get("start", 0)
    end = opts.get("end", len(values))
    indices = [i for i in range(start, end) if values[i] != opts.get("lock")]
    out = list(values)
    offset = -k if opts.get("right") else k
    for j, dest in enumerate(indices):
        out[dest] = values[indices[(j + offset) % len(indices)]]
    return out


add("index", _spin,
    "Rotate a list of integers left by nonnegative integer k positions, wrapping cyclically. "
    "Return the list. Empty input stays empty. opts is initially an empty dictionary.",
    """
    def solve(values, k, opts):
        if not values:
            return []
        n = k % len(values)
        return values[n:] + values[:n]
    """,
    ["Optional end in opts restricts rotation to the prefix up to zero-based position end. "
     "If supplied, 1 <= end < len(values). Keep everything beyond the selected portion unchanged.",
     "Optional start is the first included zero-based index of the rotating portion. It is "
     "nonnegative and below end if present, otherwise below the list length. Default zero.",
     "If right is true, rotate right by k instead of left. Default false.",
     "Optional integer lock freezes every occurrence of that value. Rotate only the remaining "
     "entries within the selected portion among their own positions. No movable entries means no change."],
    "Use end as an exclusive slice boundary, leaving the element at index end in place.",
    [
        batch({}, ([], 0), ([], 3), ([5], 0), ([7], 4), ([1, 2], 1), ([1, 2], 2),
              ([1, 2, 3], 1), ([3, 2, 1], 2), ([2, 2, 9], 9), ([0, -1, 4], 5),
              ([8, 7, 6, 5], 3), ([2, 3, 4], 0)),
        batch({"end": 1}, ([4, 5], 1), ([1, 2, 3], 3)) +
        batch({"end": 2}, ([1, 2, 3], 1), ([2, 3, 7], 2), ([4, 2, 0, 1], 5)) +
        batch({"end": 3}, ([9, 8, 7, 6, 5], 2)),
        batch({"start": 1}, ([1, 2, 3], 1), ([1, 2], 2), ([4, 0, -2, 6], 5)) +
        batch({"start": 0}, ([9, 5], 1)) +
        batch({"start": 1, "end": 3}, ([1, 2, 3, 4], 1), ([9, 8, 7, 6, 5], 2)),
        batch({"right": True}, ([], 1), ([1, 2, 3], 1), ([1, 2, 3, 4], 5)) +
        batch({"right": True, "end": 3}, ([4, 3, 2, 1], 2)) +
        batch({"right": True, "start": 1}, ([4, 2, 3, 1], 2)) +
        batch({"right": True, "start": 1, "end": 4}, ([8, 6, 4, 2, 0], 1)),
        batch({"lock": 0}, ([0, 0], 3), ([0, 3, 1], 1), ([0, 1, 0, 2, 3], 2), ([4, 5], 1)) +
        batch({"lock": 2, "start": 1}, ([2, 3, 2, 4], 1)) +
        batch({"lock": -1, "end": 4, "right": True}, ([1, -1, 2, 3, 4], 5)),
    ])


def _mismatches(left, right, opts):
    positions = []
    for i, (a, b) in enumerate(zip(left, right)):
        if opts.get("wild") and "?" in (a, b):
            continue
        if opts.get("ignore_case"):
            a, b = a.lower(), b.lower()
        if a != b:
            positions.append(i)
    positions = positions[:opts.get("cap")]
    return positions if opts.get("report") else len(positions)


add("index", _mismatches,
    "Compare two equal-length ASCII strings position by position. Return the number of "
    "unequal pairs of characters. Case matters. opts is initially an empty dictionary.",
    """
    def solve(left, right, opts):
        return sum(a != b for a, b in zip(left, right))
    """,
    ["If report is true in opts, return a list of the mismatch positions in increasing "
     "order instead of the count. Default false.",
     "When ignore_case is true, ignore differences in ASCII letter case. Default false.",
     "When wild is true, a question mark on either side matches any one character, "
     "including another question mark. Otherwise question marks are ordinary.",
     "Optional nonnegative cap keeps only the first cap mismatches before reporting or counting."],
    "The reported positions are zero-based, with the first character at position 0.",
    [
        batch({}, ("", ""), ("a", "a"), ("a", "A"), ("abc", "xbc"), ("abc", "abx"),
              ("xyz", "XYZ"), ("0?", "01"), ("a b", "a-b"), ("test", "best"),
              ("X1", "y2"), ("hey", "hey"), ("??", "??")),
        batch({"report": True}, ("x", "y"), ("abcd", "abce"), ("x y", "zaa"), ("", ""),
              ("007", "207"), ("xA", "XA"), ("ok", "ok")),
        batch({"ignore_case": True}, ("A", "a"), ("A0", "a1"), ("Hi", "Hi")) +
        batch({"ignore_case": True, "report": True}, ("Ab", "aC"), ("AxB", "aXb"), ("XyZ", "bYa")),
        batch({"wild": True}, ("a?", "ab"), ("xY", "?y"), ("??", "??")) +
        batch({"wild": True, "report": True}, ("AA?", "Z?X"), ("?a", "xx")) +
        batch({"wild": True, "report": True, "ignore_case": True}, ("?Aa", "xbA")),
        batch({"cap": 0}, ("abc", "def")) + batch({"cap": 1}, ("abc", "def"), ("xy", "xy")) +
        batch({"cap": 2, "report": True}, ("abcd", "xyzx"), ("abc", "Abc")) +
        batch({"cap": 1, "report": True, "wild": True, "ignore_case": True}, ("a?xy", "Azzz")),
    ])


def _columns(rows, opts):
    out = []
    for row in rows:
        chosen = opts.get("columns", range(1, len(row) + 1))
        values = [row[i - 1] for i in chosen]
        if opts.get("trim"):
            values = [v.strip() for v in values]
        if opts.get("omit"):
            values = [v for v in values if v]
        out.append(opts.get("sep", "|").join(values))
    return out


add("index", _columns,
    "A table is a list of rows of equal positive width. Cells are strings. Return a list "
    "of strings, one per row in order, joining its unchanged cells with a vertical bar. "
    "No rows gives an empty list. opts is initially an empty dictionary.",
    """
    def solve(rows, opts):
        return ["|".join(row) for row in rows]
    """,
    ["Optional columns in opts lists the column numbers to output per row, in that order "
     "with repetitions. Each supplied number is positive and smaller than the row width. "
     "Selecting no cells yields one empty string per row.",
     "When trim is true, strip surrounding whitespace from each selected cell. Default false.",
     "When omit is true, remove empty cells after any trimming. Even if no cells remain "
     "still return an empty string for that row. Default false.",
     "Optional string sep replaces the vertical bar between the remaining cells."],
    "Number columns from one, with the leftmost cell in column 1.",
    [
        batch({}, [], [[""]], [["a"]], [["a", "b"]], [["b", "a"]], [["", ""]], [[" ", "x"]],
              [["a"], ["b"]], [["a", "b"], ["c", "d"]], [["A", "B", "C"]], [["|", "."]], [[" a ", ""]]),
        batch({"columns": [1]}, [["a", "b"]], [["a", "b"], ["c", "d"]]) +
        batch({"columns": [2, 1]}, [["x", "y", "z"]], [["a", "", "x", "y"]]) +
        batch({"columns": [1, 1, 2]}, [["p", "q", "r"]]) + batch({"columns": []}, [["a"], ["b"]]),
        batch({"trim": True}, [[" a "]], [["x", " "]], [[" x", "y "], ["a", "b"]], [["  ", ""]]) +
        batch({"trim": True, "columns": [2, 1]}, [["a ", " b", " c "]], [[" 1 ", "  2", "z"]]),
        batch({"omit": True}, [["a", "", "b"]], [["", ""]], [[" ", "x"]]) +
        batch({"trim": True, "omit": True}, [[" ", "x"]], [[" "], ["a"]]) +
        batch({"omit": True, "columns": [2, 1, 2]}, [["", "y", "z"]]),
        batch({"sep": ""}, [["x", "a"]], [["a"], [""]]) + batch({"sep": " / "}, [["", "x", ""]]) +
        batch({"sep": "-", "columns": [2, 1]}, [["A", "B", "C"]]) +
        batch({"sep": "!", "omit": True, "trim": True}, [[" x ", "", " y "]], [[" ", " "]]),
    ])


# Boundary. Only the equality case at a new threshold needs clarification.
def _abbreviate(text, opts):
    output = []
    for word in text.split():
        if "cutoff" in opts and len(word) >= opts["cutoff"]:
            if not (opts.get("numbers") and word.isdigit()):
                word = word[:opts.get("prefix", 0)] + opts.get("marker", "~")
        output.append(word)
    return " ".join(output)


add("boundary", _abbreviate,
    "Normalize the whitespace of an ASCII string. Split on whitespace and join the "
    "words with one space. A blank input gives an empty string. opts starts as an empty dictionary.",
    """
    def solve(text, opts):
        return " ".join(text.split())
    """,
    ["When a positive integer cutoff is supplied in opts, replace long words with ~ "
     "using cutoff as the length threshold. Short words stay unchanged.",
     "If numbers is true, never abbreviate words consisting solely of digits. Default false.",
     "Optional string marker replaces the ~ used for abbreviation. It contains no whitespace "
     "and is nonempty. Do not change unabridged words.",
     "Optional nonnegative prefix keeps up to that many initial characters of each "
     "abbreviated word before its marker. Always include the marker on an abbreviated word."],
    "A word at exactly the cutoff length is long, so abbreviate lengths greater than or equal to cutoff.",
    [
        batch({}, "", " ", "a", "one two", " hi  there ", "A\tB", "...", "x\n y", "1234",
              " a  b c", " 99 ", "3 + 4"),
        batch({"cutoff": 3}, "cat", "a cat races", "xy x y", "123 12", " a  BCd ", "ice cream"),
        batch({"cutoff": 3, "numbers": True}, "123", "A12 123 12", "0000 z", "1.2", "a 4 567") +
        batch({"numbers": True}, "1234  a"),
        batch({"marker": "*", "cutoff": 2}, "a bb ccc", "1 22", "~", "ok") +
        batch({"marker": "..", "cutoff": 3, "numbers": True}, "123 456a", "xx taZ"),
        batch({"prefix": 1, "cutoff": 3}, "cat", "a bowl", "AB CD") +
        batch({"prefix": 5, "cutoff": 3}, "cat") + batch({"prefix": 0, "cutoff": 2}, "boo") +
        batch({"prefix": 2, "cutoff": 4, "marker": "..", "numbers": True}, "1234 main road"),
    ])


def _sentence(text, opts):
    words = text.split()
    if not words:
        return ""
    upper = sum("A" <= c <= "Z" for c in text)
    ending = "!" if "cutoff" in opts and upper > opts["cutoff"] else "."
    if words[0].lower() in opts.get("questions", []):
        ending = "?"
    if opts.get("lower"):
        words = [word.lower() for word in words]
    return " ".join(words) + ending * opts.get("repeat", 1)


add("boundary", _sentence,
    "Format a sentence of ASCII letters and spaces. Join its words with single spaces "
    "and add one period at the end. Preserve letter case. If no words exist return an "
    "empty string with no punctuation. opts starts as an empty dictionary.",
    """
    def solve(text, opts):
        text = " ".join(text.split())
        return text + "." if text else ""
    """,
    ["Optional nonnegative integer cutoff in opts sets a threshold on the total number "
     "of uppercase letters. For a high count, end with ! instead of a period.",
     "Optional questions lists lowercase words. If the first word matches one ignoring "
     "case, use ? instead of any other ending.",
     "If lower is true, lowercase all output words. Still choose punctuation using the "
     "original input. Default false.",
     "Optional positive integer repeat sets how many times to repeat the chosen ending. "
     "Wordless input still has no ending."],
    "Use an exclamation mark only when the uppercase count is strictly greater than cutoff.",
    [
        batch({}, "", " ", "a", "A", "hello World", "  TOP ", "a   b c", "RUN", "I go",
              "WHERE  now", "How Are You", "aa Aaa"),
        batch({"cutoff": 2}, "AaB", "ABc de", "aBc", "GO NOW", "Ab C D") +
        batch({"cutoff": 0}, "lower", "Hey", " "),
        batch({"questions": ["how"]}, "How are you", "Howl", "  HOW  ", "") +
        batch({"questions": ["are", "do"], "cutoff": 2}, "DO YOU", "WE DO", "Are we"),
        batch({"lower": True}, "Hello", "I CAN", "  My   Dog") +
        batch({"lower": True, "cutoff": 1}, "OK", "A b") +
        batch({"lower": True, "questions": ["who"], "cutoff": 2}, "WHO am I"),
        batch({"repeat": 2}, "hi", "YES", "") +
        batch({"repeat": 3, "cutoff": 1}, "HI", "Hi") +
        batch({"repeat": 2, "questions": ["is"], "lower": True, "cutoff": 1}, "IS IT"),
    ])


def _nearby(words, first, second, opts):
    if opts.get("fold"):
        first, second = first.lower(), second.lower()
        words = [w.lower() for w in words]
    if opts.get("reverse"):
        first, second = second, first
    count = 0
    for i, token in enumerate(words):
        if token != first:
            continue
        end = i + 2 + opts.get("gap", len(words))
        matches = words[i + 1:end].count(second)
        count += min(1, matches) if opts.get("once") else matches
    return count


add("boundary", _nearby,
    "Count ordered pairs of positions i < j in a list of ASCII words where words[i] "
    "equals first and words[j] equals second. The search terms are ASCII words and can "
    "be equal. Count every matching pair, even when pairs share a position. Case matters. "
    "opts starts as an empty dictionary.",
    """
    def solve(words, first, second, opts):
        count = 0
        for j, word in enumerate(words):
            if word == second:
                count += words[:j].count(first)
        return count
    """,
    ["Optional positive integer gap in opts sets a cutoff on the number of intervening "
     "words. Only count pairs close enough to meet the cutoff.",
     "When fold is true, compare both search terms and all words case insensitively. Default false.",
     "If reverse is true, exchange the two search terms before matching. Default false.",
     "If once is true, count at most one pair per starting position, even when multiple "
     "ending positions match. Default false."],
    "A pair with exactly gap intervening words qualifies, as does any pair with fewer.",
    [
        batch({}, ([], "a", "b"), (["a"], "a", "a"), (["a", "b"], "a", "b"),
              (["b", "a"], "a", "b"), (["a", "a"], "a", "a"), (["A", "b"], "a", "b"),
              (["x", "y", "y"], "x", "y"), (["a", "a", "a"], "a", "a"),
              (["b", "a", "b"], "a", "b"), (["we", "all", "win"], "we", "win"),
              (["a", "x", "b", "b"], "a", "b"), (["a", "b", "a", "b"], "a", "b")),
        batch({"gap": 1}, (["a", "b"], "a", "b"), (["a", "x", "b"], "a", "b"),
              (["a", "x", "x", "b"], "a", "b"), (["a", "a", "a"], "a", "a"),
              (["go", "on", "go"], "go", "go")) +
        batch({"gap": 2}, (["a", "b", "b", "b", "b"], "a", "b")),
        batch({"fold": True}, (["A", "B"], "a", "b"), (["Hi", "hi"], "hi", "HI"),
              (["a", "b"], "A", "B"), (["x", "y"], "a", "b")) +
        batch({"fold": True, "gap": 1}, (["a", "x", "B"], "A", "b"), (["a", "A", "a"], "a", "A")),
        batch({"reverse": True}, (["a", "b"], "a", "b"), (["b", "a"], "a", "b"),
              (["a", "b", "b", "a"], "a", "b"), (["a", "a"], "a", "a")) +
        batch({"reverse": True, "gap": 1}, (["b", "x", "a"], "a", "b")) +
        batch({"reverse": True, "fold": True}, (["We", "Do"], "do", "we")),
        batch({"once": True}, (["a", "b", "b"], "a", "b"), (["a", "a", "a"], "a", "a"),
              (["x", "x", "y", "y"], "x", "y"), ([], "a", "b")) +
        batch({"once": True, "gap": 1}, (["a", "b", "b", "a", "b"], "a", "b")) +
        batch({"once": True, "fold": True, "reverse": True}, (["B", "A", "a"], "a", "b")),
    ])


def _indent(lines, opts):
    output = []
    for line in lines:
        body = line.lstrip(" ")
        spaces = len(line) - len(body)
        if not body and opts.get("skip_blank"):
            continue
        if "depth" in opts and spaces >= opts["depth"]:
            body = opts.get("prefix", "> ") + body
        if opts.get("restore"):
            body = " " * spaces + body
        output.append(body)
    return output


add("boundary", _indent,
    "Take a list of text lines containing only ASCII letters and spaces. Remove leading "
    "spaces from each line, keeping all other characters including trailing spaces. "
    "Keep empty results. Return a list in input order. opts is initially an empty dictionary.",
    """
    def solve(lines, opts):
        return [line.lstrip(" ") for line in lines]
    """,
    ["Optional positive integer depth in opts sets the threshold for deep indentation, "
     "measured in original leading spaces. Prefix each deeply indented result with '> ' "
     "including the space. The rule also applies to all-space lines.",
     "Optional string prefix replaces the '> ' marker wherever one would be added.",
     "When skip_blank is true, omit originally blank or entirely space-filled lines before "
     "adding markers. Default false.",
     "When restore is true, put back the original leading spaces at the very beginning of "
     "each retained line, before any marker. Default false."],
    "Indentation is deep when the count of leading spaces is at least depth, including equality.",
    [
        batch({}, [], [""], [" "], ["word"], ["  word"], ["  word "], ["a  b"], ["a", " b"],
              ["   ", " a "], ["a  "], ["", "", " "], [" A", "  b", "  cc   "]),
        batch({"depth": 2}, ["  x"], ["   x"], [" x"], [" x", "  y", "   z"], ["  ", "", " "]) +
        batch({"depth": 1}, [" a", "b ", "   "], ["A b"]),
        batch({"depth": 2, "prefix": "#"}, ["  x"], ["  ", " "], [" a", "  a", "   a"]) +
        batch({"depth": 1, "prefix": ""}, [" x"]) +
        batch({"depth": 1, "prefix": ">>"}, [" n", "m"]) + batch({"prefix": "-"}, ["  x"]),
        batch({"skip_blank": True}, ["  "], ["", " z"], ["a ", " ", "b"]) +
        batch({"skip_blank": True, "depth": 1}, ["  ", " b", ""], ["x", " x"]) +
        batch({"skip_blank": True, "depth": 2, "prefix": "*"}, ["  a  ", "    "]),
        batch({"restore": True}, [" a  "], ["   "], ["a", " b", "   c"]) +
        batch({"restore": True, "depth": 2}, ["  x", " y"], ["   "]) +
        batch({"restore": True, "depth": 1, "prefix": "#", "skip_blank": True}, [" a", "  ", "b"]),
    ])


# Missing cases expand the input domain. Every earlier input remains in-domain.
def _substitute(tokens, values, opts):
    out = []
    for token in tokens:
        if not token.startswith("$"):
            word = token
        elif token[1:] not in values:
            word = opts.get("fallback", token)
        else:
            word = values[token[1:]]
            if opts.get("upper"):
                word = word.upper()
        if word or not opts.get("omit"):
            out.append(word)
    return out


add("missing", _substitute,
    "Return a list replacing each placeholder token '$name' with values[name]. All tokens "
    "are either placeholders with nonempty letter-only names or literal strings not starting "
    "with $. The values dictionary maps case-sensitive names to ASCII strings, initially "
    "covering every placeholder. Do not recursively expand results. Keep literals unchanged "
    "and preserve order. opts is initially an empty dictionary.",
    """
    def solve(tokens, values, opts):
        result = []
        for t in tokens:
            result.append(values[t[1:]] if t.startswith("$") else t)
        return result
    """,
    ["Now allow placeholders whose names are missing from values. Handle them without an error.",
     "When opts supplies a string fallback, use it as the output token for an unknown name. "
     "Never apply fallback to a present key, even if its value is empty.",
     "If upper is true, uppercase only successful dictionary substitutions. Do not change "
     "literals or unresolved placeholders or fallback strings. Default false.",
     "If omit is true remove empty strings from the final output, including empty literals. Default false."],
    "For a missing name, leave the original placeholder including its dollar sign unchanged.",
    [
        batch({}, ([], {}), (["a"], {}), ([""], {}), (["ab", "xy"], {"x": "a"}),
              (["$x"], {"x": "abc"}), (["$x"], {"x": ""}), (["$A"], {"A": "A", "a": "b"}),
              (["hi", "$x"], {"x": "X"}), (["$x", "$x"], {"x": "yes"}),
              (["$a", "$b"], {"a": "$b", "b": "t"}), (["1$z"], {}), (["$a", ""], {"a": " hi "})),
        batch({}, (["$a"], {}), (["$x", "$y"], {"x": "1"}), (["$Y"], {"y": "q"}),
              (["$a", "x", "$a"], {}), (["", "$user"], {"id": "ok"}),
              (["$v", "$x", "$y"], {"x": "", "y": "ok"})),
        batch({"fallback": "?"}, (["$x"], {}), (["$x"], {"x": ""}), (["A", "$x", "$Y"], {"x": "hi"}),
              (["$A"], {"a": "b"})) + batch({"fallback": ""}, (["$a"], {})) +
        batch({"fallback": "$x"}, (["$q"], {"x": "yes"})),
        batch({"upper": True}, (["$x"], {"x": "ab"}), (["$abc"], {}), (["a", "$b"], {"b": "go"}),
              (["$A", "$b"], {"A": "p", "b": "no"})) +
        batch({"upper": True, "fallback": "oops"}, (["$x", "$y"], {"y": "ok"}), (["$a"], {})),
        batch({"omit": True}, ([""], {}), (["x", "", "z"], {}), (["$a", "$b"], {"a": ""}),
              (["$b"], {"b": " "})) + batch({"omit": True, "fallback": ""}, (["$x", "q"], {})) +
        batch({"omit": True, "fallback": "", "upper": True}, (["$x", "$b"], {"b": "abc"})),
    ])


def _setting(lines, opts):
    result = []
    for line in lines:
        key, sep, value = line.partition("=")
        if not sep:
            value = opts.get("default")
        if opts.get("trim"):
            key = key.strip(" ")
            if value is not None:
                value = value.strip(" ")
        if opts.get("lower"):
            key = key.lower()
        result.append([key, value])
    return result


add("missing", _setting,
    "Parse a list of single-line ASCII settings. Each string initially contains an equals "
    "sign. Split only at the first equals sign into [key, value], preserving spaces, "
    "empty strings and extra equals signs in the value. Return the list of pairs, including "
    "repeated keys, in order. opts is initially an empty dictionary.",
    """
    def solve(lines, opts):
        return [line.split("=", 1) for line in lines]
    """,
    ["Now also accept a line without any equals sign. Use the entire line as key and "
     "supply a default value for the missing field. Still return two fields per line.",
     "Optional string default in opts replaces the missing value for lines without an "
     "equals sign. Explicitly empty values stay empty.",
     "If trim is true, strip leading and trailing spaces from every string field, including "
     "any string default. Leave non-string values unchanged. Default false.",
     "If lower is true, lowercase keys only. Preserve row order and keep duplicate keys. Default false."],
    "A line with no equals sign has Python None as its value, distinct from an explicit empty string.",
    [
        batch({}, [], ["a=b"], ["a="], ["=b"], ["="], ["a=b=c"], ["=="], [" a = b "],
              ["a=0", "a=1"], ["A=1", "a=1"], ["a=", "=b", "c=d"], ["a==b"]),
        batch({}, ["name"], [""], [" a "], ["x", "x="], ["A", "B", "a=b"], ["token", "token", "=x"]),
        batch({"default": "?"}, ["name"], [""], [" a ", "a="], ["k", "k=A"]) +
        batch({"default": ""}, ["", "x"]) + batch({"default": "a=b"}, ["n", "n="]),
        batch({"trim": True}, ["  a = b "], [" k "], [" = "], [" A = x = y ", " B "]) +
        batch({"trim": True, "default": " z "}, [" Q  ", "a= "], ["t", "=a"]),
        batch({"lower": True}, ["Name=JOE"], ["K"], ["A", "a=X"], ["AAA=Q=Y"]) +
        batch({"lower": True, "default": "YES"}, ["ABC", "X="]) +
        batch({"lower": True, "trim": True, "default": " Q "}, [" A ", " A = X "]),
    ])


def _couples(items, opts):
    output = []
    for i in range(0, len(items), 2):
        a = items[i]
        b = items[i + 1] if i + 1 < len(items) else opts.get("pad")
        if opts.get("skip_equal") and a == b:
            continue
        output.append([b, a] if opts.get("swap") else [a, b])
    return output


add("missing", _couples,
    "Partition an even-length list of strings into consecutive nonoverlapping pairs in "
    "order, beginning with the first two elements. Return a list of two-element lists. "
    "Empty input returns []. opts is initially an empty dictionary.",
    """
    def solve(items, opts):
        return [items[i:i+2] for i in range(0, len(items), 2)]
    """,
    ["Allow an odd number of strings. Keep the last string as the first member of a final "
     "pair and supply a default for the missing second member.",
     "If opts supplies a string pad, use it for a missing second member instead of the default.",
     "If swap is true exchange the two members of every pair after padding. Never reorder "
     "the pairs themselves. Default false.",
     "If skip_equal is true, remove pairs whose two members are equal, comparing exactly "
     "after padding. Default false."],
    "Use Python None for the missing second member of a final pair.",
    [
        batch({}, [], ["a", "b"], ["", "b"], ["z", ""], ["", ""], ["1", "1"], ["a", "A"],
              ["k", "q", "r", "s"], ["a", "b", "c", "d", "e", "f"], ["y", "y", "y", "y"],
              ["red", "blue", "blue", "red"], [" ", "", "X", "y"]),
        batch({}, ["a"], [""], ["a", "b", "c"], ["A", "A", "A"], ["", " ", ""],
              ["0", "1", "2", "3", "4"]),
        batch({"pad": "-"}, ["a"], ["a", "b", "c"], ["-"], ["a", "b"]) +
        batch({"pad": ""}, [""], ["a", "", "x"]),
        batch({"swap": True}, ["a", "b"], ["a"], ["q", "w", "e", "r"], ["", "b", "c"]) +
        batch({"swap": True, "pad": "x"}, ["a"], ["a", "a", "b"]),
        batch({"skip_equal": True}, ["x", "x"], ["a", "b", "q", "q"], ["a", "A"], [""]) +
        batch({"skip_equal": True, "pad": ""}, [""]) +
        batch({"skip_equal": True, "pad": "y", "swap": True}, ["a", "b", "y"]),
    ])


def _badges(people, opts):
    result = []
    for index, (name, alias) in enumerate(people, 1):
        value = alias or name
        if not alias and opts.get("hide"):
            continue
        if opts.get("brackets"):
            value = "[" + value + "]"
        if opts.get("number"):
            value = str(index) + ": " + value
        result.append(value)
    return result


add("missing", _badges,
    "Input people is a list of [full name, alias] pairs. Both fields are initially "
    "nonempty strings. Return a list of badge texts, using each person's exact alias in "
    "input order. opts is initially an empty dictionary.",
    """
    def solve(people, opts):
        return [alias for name, alias in people]
    """,
    ["Now an alias can be the empty string. Supply a default badge text for each missing "
     "alias and keep one badge per person. Whitespace alone is a nonempty alias.",
     "If hide is true in opts, omit people with an empty alias entirely. Default false.",
     "If brackets is true, surround each displayed text with a single pair of square "
     "brackets and no added spaces. Default false.",
     "If number is true, prefix each final badge with the person's one-based position "
     "in the original list and a colon followed by a single space. Default false."],
    "For an empty alias, use the person's full name unchanged as the default badge text.",
    [
        batch({}, [], [["Ada", "A"]], [["Bo", "bo"]], [["C", " "]], [["Z", "Z"]], [["Ana", " a "]],
              [["Ad", "A"], ["Ben", "B"]], [["Ada", "X"], ["Bo", "X"]], [["X", "a"], ["X", "b"]],
              [["A", "A."], ["B", "Bee"], ["C", "Sea"]], [["Q R", "QR"]], [["x", "#1"]]),
        batch({}, [["A", ""]], [["Ben Smith", ""]], [["Q", ""], ["R", "x"]],
              [["Q", "y"], ["R", ""]], [["Z", ""], ["Z", ""]], [["Ana", " "], ["Bea", ""]]),
        batch({"hide": True}, [["Ana", ""]], [["B", "B"]], [["a", ""], ["b", "Q"]], [["A", " "]],
              [["Z", ""], ["Y", ""]], [["B", "x"], ["Z", ""], ["C", "y"]]),
        batch({"brackets": True}, [["Ada", ""]], [["L", "L"]], [["A", "a"], ["B", ""]], [["A", " "]]) +
        batch({"brackets": True, "hide": True}, [["A", ""], ["B", "b"]], [["A", ""]]),
        batch({"number": True}, [["A", ""]], [["A", "y"]], [["A", "a"], ["B", ""]]) +
        batch({"number": True, "hide": True}, [["A", ""], ["B", "b"]]) +
        batch({"number": True, "brackets": True}, [["A", ""], ["B", "b"]]) +
        batch({"number": True, "brackets": True, "hide": True}, [["x", ""], ["y", "z"]]),
    ])


# Ties are excluded by the base domain, then deliberately introduced in turn 1.
def _frequent(text, opts):
    counts = {}
    for char in text:
        if char in opts.get("ignore", ""):
            continue
        if opts.get("lower"):
            char = char.lower()
        counts[char] = counts.get(char, 0) + 1
    winner = max(counts, key=counts.get, default="")
    return [winner, counts.get(winner, 0)] if opts.get("count") else winner


add("tie", _frequent,
    "Given a string of ASCII letters, return the most frequent letter as a string. "
    "Letters are case-sensitive. Return an empty string if no letters remain. Initially "
    "every nonempty input has a unique most frequent letter. opts is an empty dictionary.",
    """
    def solve(text, opts):
        if not text:
            return ""
        return max(sorted(set(text)), key=text.count)
    """,
    ["Now allow ties for highest frequency. Still return just one of the winning letters.",
     "Optional string ignore in opts lists letters to remove before counting. Ignore exact "
     "matches only, preserving the original order of remaining letters.",
     "When lower is true, lowercase retained letters after filtering and before counting, "
     "and return the winning letter in lowercase. Default false.",
     "If count is true, return [winner, frequency] instead. If no letters remain, return "
     "an empty string and zero in that list. Default false."],
    "Among letters tied for highest frequency, choose the one occurring first in the retained sequence.",
    [
        batch({}, "", "a", "Z", "abcaa", "baabbb", "AbAA", "abb", "zYz", "abca", "ccc",
              "mMmmm", "eafaeEeae"),
        batch({}, "ba", "ab", "zabc", "abba", "BAAB", "baba", "aBcBca"),
        batch({"ignore": "a"}, "a", "aab", "baba", "aAz", "zbaa") +
        batch({"ignore": "Ab"}, "AbbaAc"),
        batch({"lower": True}, "AaB", "ZzAA", "ACCB", "AbB") +
        batch({"lower": True, "ignore": "A"}, "Aab", "AABz"),
        batch({"count": True}, "", "abc", "aaaa", "zzAA") + batch({"count": True, "ignore": "x"}, "xxx") +
        batch({"count": True, "lower": True, "ignore": "b"}, "ZzabBa"),
    ])


def _headline(text, opts):
    candidates = []
    for word in text.split():
        measured = word.strip(".,!?") if opts.get("trim") else word
        length = len(measured)
        if length >= opts.get("minimum", 0):
            candidates.append((length, word))
    size, winner = max(reversed(candidates), key=lambda pair: pair[0], default=(0, ""))
    return [winner, size] if opts.get("measure") else winner


add("tie", _headline,
    "Split an ASCII string into whitespace-separated words. Return the longest original "
    "word, counting all characters including punctuation. If no word qualifies return "
    "an empty string. Initially the longest word is unique whenever any words occur. "
    "opts starts as an empty dictionary.",
    """
    def solve(text, opts):
        return max(text.split(), key=len, default="")
    """,
    ["Allow multiple longest words of equal length. Select just one of them.",
     "When trim is true in opts, ignore any sequence of periods, commas, exclamation marks "
     "and question marks at either end of each word when measuring. Keep the original "
     "spelling in the output. Zero-length measurements may win. Default false.",
     "Optional nonnegative minimum excludes words with measured length below minimum.",
     "If measure is true, return [word, measured length] instead. For no qualifying word "
     "return an empty string and zero in that list. Default false."],
    "When measured lengths tie for the maximum, prefer the last such word in input order.",
    [
        batch({}, "", " ", "go", "east w", "e west", "a long line!", "a  bb c", "word, here",
              "hi\tcat", "?", "here\nI am", "a b ccc d"),
        batch({}, "red fox", "cat dog rat", "xx yy z", "a bc de", "hi\nok", "b a", "abc !?!"),
        batch({"trim": True}, "wow! fine", "dog, cat", "a ?!?", "... !!!", "a.b xyz", "!first! second"),
        batch({"minimum": 4}, "abc xyz", "plum pear", "a big train") +
        batch({"minimum": 2, "trim": True}, "x!! a", "a, xy?", "ab! cd"),
        batch({"measure": True}, "red blue", "red fox", "") +
        batch({"measure": True, "trim": True}, "a?? hi!", "!! ???") +
        batch({"measure": True, "trim": True, "minimum": 4}, "eat, now!"),
    ])


def _spelling(query, words, opts):
    def score(word):
        q = query.lower() if opts.get("ignore_case") else query
        w = word.lower() if opts.get("ignore_case") else word
        weight = opts.get("weight", 1)
        return sum((weight if i == 0 else 1) for i, char in enumerate(w) if char != q[i])
    best = min(words, key=lambda word: (score(word), word))
    if "limit" in opts and score(best) > opts["limit"]:
        return None
    return best


add("tie", _spelling,
    "Given a nonempty ASCII query and a nonempty list of distinct ASCII words of the "
    "same length as the query, return the word differing at the fewest character positions. "
    "Case matters. Initially there is one unique best word. opts starts as an empty dictionary.",
    """
    def solve(query, words, opts):
        def cost(word):
            return sum(x != y for x, y in zip(query, word))
        return min(words, key=cost)
    """,
    ["Allow several words to have the same minimum mismatch cost. Return exactly one of them.",
     "If ignore_case is true in opts, compare ASCII letters without regard to case for cost "
     "only. Preserve the original spelling for tie breaking and output. Default false.",
     "Optional positive integer weight sets the cost of a mismatch at the first character "
     "instead of one. Each other mismatch still costs one.",
     "Optional nonnegative limit returns None when the minimum total cost exceeds limit. "
     "An exact match to the limit still qualifies."],
    "For tied minimum costs, choose the lexicographically smallest original word in Python string order.",
    [
        batch({}, ("a", ["a"]), ("a", ["b"]), ("go", ["us", "go"]), ("cat", ["bat", "dog"]),
              ("cat", ["sun", "cap"]), ("Code", ["code", "Code"]), ("x9", ["x8", "y7"]),
              ("abc", ["xyz", "xbc", "xzc"]), ("me", ["we", "to"]), ("AA", ["aa", "Aa"]),
              ("fog", ["dog", "dig", "ago"]), ("long", ["song", "gong", "long"])),
        batch({}, ("a", ["c", "b"]), ("hi", ["ha", "he"]), ("cat", ["cut", "bat"]),
              ("ax", ["zx", "ab", "aa"]), ("go", ["Ho", "bo"]), ("1", ["z", "a", "b"])),
        batch({"ignore_case": True}, ("b", ["b", "B"]), ("dog", ["dig", "DOG"]),
              ("aa", ["aA", "AA"]), ("QA", ["xa", "qX"]), ("yes", ["yes", "Yes", "YES"]),
              ("Tea", ["tEa", "Ten"])),
        batch({"weight": 3}, ("dog", ["fog", "dig"]), ("cat", ["bat", "cup"]), ("box", ["fox", "boo"])) +
        batch({"weight": 2}, ("run", ["sun", "rat"])) +
        batch({"weight": 2, "ignore_case": True}, ("abc", ["Bbc", "AZc"]), ("Joe", ["JOE", "JoE"])),
        batch({"limit": 0}, ("a", ["b"]), ("a", ["a"])) +
        batch({"limit": 1}, ("dog", ["dig", "fog"]), ("aa", ["bb", "cc"])) +
        batch({"limit": 2, "weight": 3}, ("ok", ["bk"])) +
        batch({"limit": 2, "weight": 2, "ignore_case": True}, ("Hi", ["xi", "AI"])),
    ])


def _fragment(left, right, opts):
    a, b = left, right
    if opts.get("fold"):
        a, b = a.lower(), b.lower()
    best = ""
    position = -1
    for i in range(len(a)):
        for end in range(i + 1, len(a) + 1):
            if a[i:end] not in b:
                break
            if end - i >= opts.get("minimum", 1) and end - i > len(best):
                best, position = left[i:end], i
    return [best, position] if opts.get("locate") else best


add("tie", _fragment,
    "Return the longest nonempty contiguous substring common to two ASCII strings left and "
    "right, each at most 16 characters. Match case exactly. If none exists return an empty "
    "string. Initially there is at most one distinct longest common substring, though it "
    "may occur repeatedly. opts is initially an empty dictionary.",
    """
    def solve(left, right, opts):
        for size in range(min(len(left), len(right)), 0, -1):
            for j in range(len(right) - size + 1):
                piece = right[j:j + size]
                if piece in left:
                    return piece
        return ""
    """,
    ["Now allow several different common substrings to tie for maximum length. Return just one.",
     "When fold is true in opts, match without regard to ASCII letter case. Still take "
     "the original spelling from the selected occurrence in left. Default false.",
     "Optional positive minimum excludes matches shorter than that many characters. "
     "Return the usual empty result when no match qualifies.",
     "When locate is true return [substring, zero-based starting index in left] using the "
     "first occurrence of the selected match in left. If no match qualifies use an empty "
     "string and -1. Default false."],
    "Among equal-length longest matches, select the occurrence starting earliest in left.",
    [
        batch({}, ("", ""), ("x", ""), ("", "abc"), ("a", "b"), ("A", "a"), ("go", "go"),
              ("abc", "b"), ("green", "free"), ("abcd", "xbcz"), ("aaaa", "aa"), ("aba", "a"),
              ("1 2", " 2 "), ("cart", "art")),
        batch({}, ("ab", "ba"), ("abxxcd", "cdyyab"), ("a b", "b-a"), ("owlcat", "catowl"),
              ("zXzY", "YwX"), ("12ab34", "34cd12")),
        batch({"fold": True}, ("XY", "xy"), ("Axe", "axe!"), ("AbCd", "cdAB"),
              ("Aa", "a"), ("q", "Q"), ("We Win", "WIN")),
        batch({"minimum": 2}, ("ab", "ba"), ("abc", "bc"), ("abxCD", "CDyab")) +
        batch({"minimum": 3}, ("ab", "ab")) +
        batch({"minimum": 2, "fold": True}, ("TeA", "tea"), ("xY", "yX")),
        batch({"locate": True}, ("a", "b"), ("ab", "ba"), ("xyz", "z"), ("baaa", "aa")) +
        batch({"locate": True, "fold": True}, ("Abab", "AB")) +
        batch({"locate": True, "minimum": 3}, ("blue", "glue"), ("ab", "ab")),
    ])
