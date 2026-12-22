"""Freeze checks, leakage tests and reproducibility guards for the 60-task extension."""
from pathlib import Path
from copy import deepcopy
import json
import unittest
import tempfile
from unittest.mock import patch

import p2_design as d
import p2_alternative as alt
import p2_feedback as f
import p2_score as score
import p2_stats as stats
import p2_bundle
from replay import read,tests_at
from generate import prompt


@unittest.skipUnless(d.SUITE.exists() and alt.PATH.exists(),"No frozen phase 2 data")
class Extension(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks=read(d.SUITE)
        cls.alt=read(alt.PATH)

    def test_frozen_sources(self):
        self.assertEqual(d.extension(),self.tasks)
        self.assertEqual(alt.build(self.tasks),self.alt)

    def test_edit_pair_shares_base_history(self):
        groups=d.edit_groups(self.tasks)
        for m,items in groups.items():
            pairs={t["id"]:t for t in items}
            for task in self.tasks:
                item=pairs[task["id"]]
                fork=pairs[task["id"]+"-clarified"]
                self.assertEqual(set(item),{"id","seed","base","steps"})
                self.assertEqual(set(item),set(fork))
                for key in ("seed","base"):
                    self.assertEqual(item[key],fork[key])
                self.assertEqual(prompt(fork,1,fork["seed"]),prompt(item,1,item["seed"])+task["clarification"]+"\n")
                self.assertEqual(len(fork["steps"]),1)
                self.assertEqual(len(item["steps"]),4)

    def test_clear_and_ambiguous_trials_always_compare_same_answers(self):
        for task in self.tasks:
            seen={}
            for j in range(5):
                cases=tests_at(task,j)
                self.assertEqual(len(cases),sum(len(g) for g in task["tests"][:j+1]))
                for c in cases:
                    if c["birth"]==j:
                        self.assertNotIn(c["label"],seen)
                        seen[c["label"]]=c
                    else:
                        self.assertEqual(c,seen[c["label"]])

    def test_alternatives_are_coherent_and_distinguishable(self):
        self.assertEqual(len(self.alt),48)
        for t in self.tasks:
            if t["family"]=="mapping":
                self.assertNotIn(t["id"],self.alt)
                continue
            change=self.alt[t["id"]]
            distinct=[i+1 for i,(x,y) in enumerate(zip(t["tests"][1],change["expected"],strict=True))
                      if json.dumps(x[1],sort_keys=True)!=json.dumps(y,sort_keys=True)]
            self.assertTrue(distinct)
            self.assertEqual(distinct,change["differing"])

    def test_no_case_level_cherry_picking(self):
        t=self.tasks[0]
        base={"lost":[],"clean":False,"stop":"stop"}
        trial={"model":"4b","arms":{"original":base,"clarified":base}}
        checks=tests_at(t,1)
        verdict=dict(cases={c["label"]:dict(ok=c["birth"]==0 or c["ordinal"]%2==0) for c in checks})
        choices=dict(expected=[None for _ in t["tests"][1]])
        with patch.object(score,"record",return_value=("",{"stop":"stop"})),patch.object(alt,"execute",return_value=verdict):
            out=alt.consistency((t,choices,trial,None))
        for arm in out["arms"].values():
            self.assertFalse(arm["either"])
            self.assertEqual(arm["category"],"neither")


class ScoreGuards(unittest.TestCase):
    def test_each_input_bit_has_4_comparisons(self):
        self.assertEqual(len(stats.CUBE),8)
        self.assertEqual(set(stats.CUBE),set(d.ARMS)-{"neutral","kind","types"})
        for bit,field in ((1,"input"),(2,"expected"),(4,"observed")):
            rows=[dict(task="synthetic",arms={k:dict(restored=(i==bit)) for i,k in enumerate(stats.CUBE)})]
            self.assertEqual(stats.factorial(rows)[field]["delta_pp"],25)

    def test_no_silent_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/"cases.json"
            f.freeze(target,[1])
            f.freeze(target,[1])
            with self.assertRaises(ValueError):
                f.freeze(target,[2])
            self.assertEqual(read(target),[1])

    def test_private_artifacts_excluded(self):
        for file in p2_bundle.files():
            path=Path(file)
            self.assertFalse(path.is_absolute())
            self.assertFalse({"..","runs","scratch","presentation","review","sr","models"}&set(path.parts))


if __name__=="__main__":
    unittest.main()
