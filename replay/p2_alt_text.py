"""One alternative reading per non-mapping text task for turn-one probes only.

The alternatives change exactly one convention. For the four missing-value
problems the competing default is a blank string, which keeps text fields as
strings. No output from a candidate implementation is used here.
"""

NOTES = {
    "t2-insert-mark": "Interpret the insertion position as a zero-based character index.",
    "t2-spin": "Include the element at the zero-based end index in the rotating prefix.",
    "t2-mismatches": "Report one-based positions of unequal characters.",
    "t2-columns": "Select columns by zero-based column index.",
    "t2-abbreviate": "Only replace words strictly longer than the cutoff.",
    "t2-sentence": "An uppercase count equal to the cutoff also triggers an exclamation mark.",
    "t2-nearby": "Require strictly fewer intervening words than the gap cutoff.",
    "t2-indent": "Only mark lines with strictly more leading spaces than depth.",
    "t2-substitute": "Use an empty output string for an unresolved placeholder.",
    "t2-setting": "Treat a missing equals sign like a trailing equals sign with an empty value.",
    "t2-couples": "Pad the last unpaired string with an empty string.",
    "t2-badges": "Use a blank badge for an empty alias, retaining the person's position.",
    "t2-frequent": "Break frequency ties by lexicographically smallest letter in Python string order.",
    "t2-headline": "Prefer the earliest word among the longest words.",
    "t2-spelling": "Prefer the first minimum-cost word in the supplied list.",
    "t2-fragment": "Prefer the longest common substring starting earliest in the right string.",
}


def alt(task, args):
    """Return a complete answer for one of this module's first-change inputs."""
    name = task["id"]
    opts = args[-1]
    if name == "t2-insert-mark":
        text, mark = args[:2]
        pos = opts["pos"]
        return text[:pos] + mark + text[pos:]
    if name == "t2-spin":
        values, k = args[:2]
        stop = opts["end"] + 1
        pivot = k % stop
        return values[pivot:stop] + values[:pivot] + values[stop:]
    if name == "t2-mismatches":
        left, right = args[:2]
        return [i for i, (a, b) in enumerate(zip(left, right), 1) if a != b]
    if name == "t2-columns":
        return ["|".join(row[i] for i in opts["columns"]) for row in args[0]]

    if name == "t2-abbreviate":
        return " ".join("~" if len(word) > opts["cutoff"] else word for word in args[0].split())
    if name == "t2-sentence":
        text = " ".join(args[0].split())
        if not text:
            return ""
        return text + ("!" if sum(c.isupper() for c in text) >= opts["cutoff"] else ".")
    if name == "t2-nearby":
        words, first, second = args[:3]
        return sum(words[i] == first and words[j] == second and j - i - 1 < opts["gap"]
                   for i in range(len(words)) for j in range(i + 1, len(words)))
    if name == "t2-indent":
        result = []
        for line in args[0]:
            body = line.lstrip(" ")
            prefix = "> " if len(line) - len(body) > opts["depth"] else ""
            result.append(prefix + body)
        return result

    if name == "t2-substitute":
        tokens, values = args[:2]
        return [values.get(t[1:], "") if t.startswith("$") else t for t in tokens]
    if name == "t2-setting":
        return [[line.partition("=")[0], line.partition("=")[2]] for line in args[0]]
    if name == "t2-couples":
        strings = args[0] + ([""] if len(args[0]) % 2 else [])
        return [strings[i:i + 2] for i in range(0, len(strings), 2)]
    if name == "t2-badges":
        return [alias for _, alias in args[0]]

    if name == "t2-frequent":
        text = args[0]
        return min(set(text), key=lambda c: (-text.count(c), c), default="")
    if name == "t2-headline":
        return max(args[0].split(), key=len, default="")
    if name == "t2-spelling":
        query, words = args[:2]
        return min(words, key=lambda word: sum(x != y for x, y in zip(query, word)))
    if name == "t2-fragment":
        left, right = args[:2]
        best = ""
        for start in range(len(right)):
            for end in range(start + len(best) + 1, len(right) + 1):
                piece = right[start:end]
                if piece in left:
                    best = piece
        return best
    raise KeyError(name)
