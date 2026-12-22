"""Phase 2 contract tests. Synthetic controls plus checks on the immutable research data."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

import p2_feedback as f
import p2_design as design
import p2_stats as stats
import p2_score as score
import generate
from replay import read
from test_repair import fixture


class Conditions(unittest.TestCase):
    def test_all_eight_cells_have_exact_fields(self):
        ts,ev=fixture()
        row,key,arms,v,checks=next(design.repair_cohort(ts,ev,False))
        self.assertEqual(key,"target")
        self.assertEqual(len(arms),11)
        self.assertEqual(len(set(i["id"] for i in arms.values())),11)
        for code,k in enumerate(stats.CUBE):
            req=generate.prompt(arms[k],1,arms[k]["seed"])
            for mask,word in enumerate(("INPUT_target","CORRECT_target","OBSERVED_target")):
                self.assertEqual(req.count(word), (code>>mask)&1, k)
            for banned in ("INPUT_other","CORRECT_other","UNSEEN_EXTENSION","retired","INPUT_new_bad"):
                self.assertNotIn(banned,req)
            self.assertEqual(arms[k]["seed"],v["code"])
            self.assertTrue(arms[k]["steps"][0].startswith(f.WARNING))
        self.assertEqual(len(arms["neutral"]["steps"][0]),len(arms["concrete"]["steps"][0]))
        self.assertIn("incorrect return value",arms["kind"]["steps"][0])

    def test_type_class_and_control_isolation(self):
        msgs=f.variants(dict(args=[8,"HIDDEN",{},[]],expected=["HIDDEN_VALUE"]),
                        {"error":"AttributeError: object HIDDEN_TOKEN"})
        self.assertIn("int, str, dict, list",msgs["types"])
        self.assertIn("AttributeError",msgs["kind"])
        for k in ("generic","types","kind","neutral"):
            self.assertNotIn("HIDDEN",msgs[k])
        self.assertIn("HIDDEN_TOKEN",msgs["observed"])
        self.assertNotIn("HIDDEN_VALUE",msgs["observed"])

    def test_unique_case_ids_and_replay_parity(self):
        tasks=read(Path("data/tasks.json"))+read(Path("data/holdout.json"))
        self.assertEqual(len({t["id"] for t in tasks}),40)
        rr=read(Path("results/feedback/triples.json"))
        self.assertEqual(len({f.identity(x) for x in rr}),126)

    def test_new_suite_first_fork_not_leaking_other_requirements(self):
        tasks=[dict(id=f"tid{i}",base="BASE",seed="SEED",ref="FORBIDDEN_REF",tests=["FORBIDDEN_TEST"],
                    steps=["ADD","NEXT","LATER","LAST"],clarification="CONVENTION") for i in range(60)]
        groups=design.edit_groups(tasks)
        for model,items in groups.items():
            self.assertEqual(len(items),120)
            self.assertEqual(sum(len(i["steps"]) for i in items),300)
            for item in items:
                self.assertNotIn("FORBIDDEN",json.dumps(item))
                first=generate.prompt(item,1,item["seed"])
                self.assertNotIn("NEXT",first)
                self.assertEqual("CONVENTION" in first,item["id"].endswith("-clarified"))

    def test_fresh_selection_prefers_earliest_and_is_order_independent(self):
        ts,ev=fixture()
        ts[0]["clarification"]="Independent rule"
        results=list(f.eligible(ts,ev))
        row,key,arms,current,checks=results[0]
        variants=[(dict(row,model=m,turn=j),key,arms,current,checks) for m,j in
                  (("phi",2),("8b",1),("4b",1))]
        def pick(xs):
            with patch.object(f,"eligible",return_value=xs):
                return list(design.repair_cohort(ts,ev,True))
        a,b=pick(variants),pick(variants[::-1])
        self.assertEqual(a,b)
        self.assertEqual(len(a),1)
        self.assertEqual(a[0][0]["turn"],1)
        self.assertIn("Independent rule",a[0][2]["clarification"]["steps"][0])
        self.assertNotIn("Independent rule",a[0][2]["generic"]["steps"][0])

    def test_neutral_character_length(self):
        for n in range(12,1000):
            self.assertEqual(n,len(f.padding(n)))

    def test_prompt_mismatch_rejected_before_execution(self):
        with TemporaryDirectory() as td:
            path=Path(td)/"4b"/"task"
            path.mkdir(parents=True)
            generate.save(path/"1.json",dict(request={"messages":[]}))
            with self.assertRaises(ValueError):
                score.record(Path(td),"4b",dict(id="task",base="base",steps=["x"]),1,"src")


class PairedMetrics(unittest.TestCase):
    def test_factorial_main_effect_is_mean_of_four_pairs(self):
        rows=[dict(task="a",arms={k:dict(restored=bool(i&4)) for i,k in enumerate(stats.CUBE)})]
        effects=stats.factorial(rows)
        self.assertEqual(effects["observed"]["delta_pp"],100)
        self.assertEqual(effects["expected"]["delta_pp"],0)
        self.assertEqual(effects["input"]["delta_pp"],0)
        self.assertIsNone(effects["observed"]["ci95_pp"])

    def test_cluster_bootstrap_repeats_whole_tasks(self):
        rows=[dict(task="base"),dict(task="base"),dict(task="other")]
        result=stats.interval(rows,[1,-1,1])
        self.assertEqual(result["tasks"],2)
        self.assertEqual(result["delta_pp"],33.333)
        self.assertEqual(result["ci95_pp"],[0,100])
        self.assertEqual(result,stats.interval(rows[::-1],[1,-1,1]))
        self.assertIsNone(stats.interval([],[]))

    def test_clean_and_regression_disjoint(self):
        task={"tests":[[[[1],1]],[[[2],2]]]}
        v=dict(cases={"0.01":dict(ok=False),"1.01":dict(ok=True)},stop="stop",tokens=1,prompt_tokens=2,error=None)
        rec=score.v1_outcome(task,v)
        self.assertTrue(rec["silent"])
        self.assertFalse(rec["clean"])
        self.assertTrue(rec["new_ok"])
        self.assertEqual(rec["lost"],["0.01"])


class TransferGuest(unittest.TestCase):
    def test_transfer_rng_resets_per_candidate_only(self):
        import random
        import replay
        from p2_run import init_transfer_guest
        rng=random.Random(2027)
        tests=[dict(label=str(i),args=[],expected=rng.getrandbits(32)) for i in range(6)]
        code="import random\ndef solve():\n    return random.getrandbits(32)\n"
        with patch.object(replay,"GUEST",replay.GUEST):
            init_transfer_guest()
            one=replay.execute(code,tests)
            self.assertTrue(all(r["ok"] for r in one["cases"].values()))
            self.assertEqual(one,replay.execute(code,tests))
            state=replay.execute("def solve():\n    return random.random()\n",tests[:1])
            self.assertTrue(state["cases"]["0"]["error"].startswith("NameError:"))


if __name__=="__main__":
    unittest.main()
