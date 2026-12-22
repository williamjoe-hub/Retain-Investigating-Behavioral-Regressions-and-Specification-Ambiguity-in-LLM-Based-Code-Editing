"""Integration tests using the pinned CPython WebAssembly module."""
import json
import unittest

from sandbox import MEMORY_BYTES, OUTPUT_BYTES, run


class GuestTests(unittest.TestCase):
    def test_coverage_and_stdlib(self):
        guest = """import json, re, datetime, unittest, sys
lines = []
def trace(frame, event, arg):
    frame.f_trace_lines = True
    if event == "line" and frame.f_code.co_filename == "candidate.py":
        lines.append(frame.f_lineno)
    return trace
code = compile("def f(x):\\n    if x:\\n        return 2\\n    return 3", "candidate.py", "exec")
namespace = {}
exec(code, namespace)
sys.settrace(trace)
result = namespace["f"](True)
sys.settrace(None)
unittest.TestCase().assertEqual(result, 2)
print(json.dumps(lines))
"""
        self.assertEqual(json.loads(run(guest)), [2, 3])

    def test_long_source_and_unicode(self):
        self.assertEqual(run("#" + "a" * 150_000 + "\nprint('芝加哥')"), "芝加哥\n")
        with self.assertRaisesRegex(RuntimeError, "NUL"):
            run("print(1)\x00print(2)")

    def test_fresh_state(self):
        run("import builtins; builtins.retain_marker = 1")
        self.assertEqual(run("import builtins; print(hasattr(builtins, 'retain_marker'))"), "False\n")

    def test_environment_and_stdin(self):
        output = run("import os, sys, json; print(json.dumps([dict(os.environ), sys.stdin.read()]))")
        self.assertEqual(json.loads(output), [{"PYTHONHASHSEED": "0"}, ""])

    def test_host_capabilities(self):
        for src in [
            "open('sandbox.py').read()",
            "import os; os.listdir('/')",
            "import socket; socket.socket()",
            "import time; time.sleep(0.1)",
        ]:
            with self.subTest(source=src), self.assertRaises(RuntimeError):
                run(src)

    def test_bounded_failure_detail(self):
        with self.assertRaisesRegex(RuntimeError, "ZeroDivisionError") as context:
            run("import sys; print('a' * 5000, file=sys.stderr); 1/0")
        self.assertLess(len(str(context.exception)), 2100)

    def test_combined_output_cap(self):
        half = OUTPUT_BYTES // 2
        with self.assertRaisesRegex(RuntimeError, "output limit"):
            run(f"import sys; print('a'*{half}); print('b'*{half}, file=sys.stderr)")
        self.assertEqual(run("print(42)"), "42\n")

    def test_memory_cap(self):
        with self.assertRaisesRegex(RuntimeError, "MemoryError"):
            run(f"buf = bytearray({MEMORY_BYTES})")

    def test_instruction_cap(self):
        with self.assertRaisesRegex(RuntimeError, "fuel"):
            run("while True: pass")


if __name__ == "__main__":
    unittest.main()
