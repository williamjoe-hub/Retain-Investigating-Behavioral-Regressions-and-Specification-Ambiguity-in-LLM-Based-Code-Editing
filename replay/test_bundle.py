"""Research archive and optional annotation checks."""
import json
from pathlib import Path
import unittest

from bundle import paths
from evidence import check_paths
from review import validate, questions


class ArchiveTests(unittest.TestCase):
    def test_no_raw_data_or_working_dirs(self):
        for path in paths():
            self.assertFalse(path.is_absolute())
            self.assertFalse(set(path.parts)&{"..","runs","presentation","scratch","web",".venv",".runtime"})
            if path.parts[:2]==("research","sr"):
                self.assertEqual(path.name,"README.md")
            if path.parts[:2]==("results","sr"):
                self.assertEqual(path.name,"summary.json")
            if path.parts[:2]==("research","review"):
                self.assertEqual(path.name,"README.md")

    def test_paths_in_nested_strings_rejected(self):
        for value in [r"C:\Users\demo\project", "/home/guest/file", "D:/work/a", "mathdb"]:
            with self.assertRaises(RuntimeError):
                check_paths({"answer":[{"path":value}]})

    def test_timing_is_not_a_path(self):
        check_paths({"rate":42.9146017854054,"timestamp":"2026-12-21T08:15:01.12345Z"})

    def test_optional_review_covers_all_silent_edits(self):
        load=lambda p:json.loads(Path(p).read_bytes())
        tasks=load("data/tasks.json")+load("data/holdout.json")
        rows=load("results/all/transitions.json")
        form,key=questions(tasks,rows)
        self.assertEqual(len(form),10)
        self.assertEqual(validate(form,form)["pending"],10)
        self.assertCountEqual([(i["task"],i["turn"],m) for i in key for m in i["models"]],
                              [(r["task"],r["turn"],r["model"]) for r in rows if r["silent"]])
        for item in form:
            self.assertNotIn("model",item)
        for k,v in (("args",["fake"]),("verdict","assume")):
            with self.assertRaises(ValueError):
                validate(form,[{**form[0],k:v}]+form[1:])
