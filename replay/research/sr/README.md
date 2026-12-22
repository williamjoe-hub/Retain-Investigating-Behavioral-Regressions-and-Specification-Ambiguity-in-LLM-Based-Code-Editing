# External check on three SR-Eval tasks

This small independent check uses the Python function split from the
[SR-Eval authors' repository](https://github.com/AjaxZhan/SR-Eval/tree/6cf948d69427687bf61042640223d5b318f7bc4c).
The upstream task source is BigCodeBench. See [Zhan et al., SR-Eval](https://arxiv.org/abs/2509.18808)
for the original benchmark and its evaluation protocol. The protocol here starts
with the supplied first-round solution and tests preservation across edits.
Its results cannot be compared directly with published SR-Eval scores.

## Rebuild locally

From the project root with Python 3.11, run `python sr_cases.py`. The adapter only
downloads, verifies and parses data. The resulting JSON contains executable Python
source from an external repository. Run any solutions and tests only in the
project's isolated evaluator. Static import screening does not isolate code.

| Artifact | SHA-256 |
| --- | --- |
| [python_function.jsonl](https://raw.githubusercontent.com/AjaxZhan/SR-Eval/6cf948d69427687bf61042640223d5b318f7bc4c/dataset/python_function.jsonl) | `942220372faa71a256a22982db92cedb527fed6dc5c2acf3a80a16c80f482b4b` |
| tasks.json | `29f5484881408b4bc300be490ddbd5d5db284e1c6e7201969902a73478dc6a38` |

The pinned repository did not specify a license for redistribution. Keep both
files, raw model requests and any material reproducing upstream text private.
Share the adapter, upstream link, task IDs and aggregate observations instead.

## Selection

The 142 tasks contain 560 rounds and 1,790 test methods. We parsed import
statements in every reference implementation and test suite. Of these tasks,
34 used only Python 3.11 standard-library modules. We excluded tasks importing
`os`, `socket`, `smtplib`, `ftplib`, `http`, `tempfile`, `subprocess`, `shutil`
or `threading` to avoid file, network, process and threading dependencies.
The three remaining contracts were checked by an AI assistant. This is a narrow convenience sample.
It cannot establish performance on other SR-Eval tasks.

Each test method is one check. The adapter keeps all original instructions,
solutions and suites, including the literal escaped line breaks in the first
instruction for 928. The label prefixes distinguish methods sharing a name.
Each check instantiates the original test class with a single method name
and calls `.debug()` so test failures propagate.

| Upstream ID | Local ID | Tests introduced by round | Compatible historical checks per edit |
| --- | --- | --- | --- |
| BigCodeBench/854 | sr-854 | 1, 3, 1 | 1, 4 |
| BigCodeBench/928 | sr-928 | 4, 2, 1 | 0, 2 |
| BigCodeBench/990 | sr-990 | 5, 3, 4, 4, 5 | 0, 3, 6, 10 |

## Contract changes

Version zero denotes the supplied first round. A check introduced at version
`i` is eligible for historical replay at version `j` when
`i < j <= until`. The following retirements are specified from the original
requirements and test assertions, independently of any model output.

- **854** retains every earlier test. Later versions add empty-input behavior
  and exceptions without changing the positive example.
- **928** retires all four first-round tests after version zero. The second
  round explicitly switches from sparse counts to a complete dictionary.
  The third round adds a key order while retaining the full counts.
- **990** retires all five first-round tests after version zero because the
  return type changes from text to a dictionary. At version three the request
  adds another key, so the earlier check for exactly four keys expires after
  version two. The other checks for existing fields remain applicable.

The eight requested edits yield six opportunities with compatible history
and 26 candidate historical check executions per model, before requiring a
passing prior result. Exclude edits with no eligible checks from regression
detection denominators. Keep any subsequent reference or runtime failures
separate from failures caused by changed model code.
