"""Independent REPAIR.md checks. Synthetic histories only, no GPU, guest or disk runs."""

from copy import deepcopy
from itertools import combinations
from pathlib import Path
import unittest
from unittest.mock import patch

import generate
import repair


OLD = "def solve(x):\n    if x:\n        return x\n    return 2\n"
EDIT = "def solve(x):\n    if not x:\n        return 3\n    return 4\n"
ACTIVE = {"other", "keep", "target", "tail", "oldbad", "fixed", "new_ok", "new_bad"}
LOST = {"other", "target", "tail"}
PRESERVE = {"keep", "fixed", "new_ok"}


def check(label, until=2):
    # Distinct sentinels make accidental disclosure in either prompt observable.
    return dict(label=label, until=until, args=["INPUT_" + label],
                expected=["CORRECT_" + label])


def snapshot(code, coverage, passing):
    cases = {}
    for key, lines in coverage.items():
        cases[key] = dict(ok=key in passing, lines=lines)
        if key not in passing:
            cases[key]["got"] = repr("OBSERVED_" + key)
    return dict(code=code, cases=cases, stop="stop", error=None)


def fixture():
    task = dict(
        id="example", base="INITIAL_RULE", seed=OLD,
        steps=["CURRENT_EXTENSION", "UNSEEN_EXTENSION"],
        tests=[
            [check(k) for k in ("other", "keep", "target", "tail", "oldbad", "fixed")]
            + [check("retired", until=0)],
            [check("new_ok"), check("new_bad")],
            [check("future")],
        ],
    )
    # keep reaches two changed lines, then target reaches one that keep missed.
    # other is first in the input order but not the first lost test in the ranking.
    old = snapshot(OLD, {"other": [2], "keep": [2, 3], "target": [2, 4],
                         "tail": [2], "oldbad": [2, 3, 4], "fixed": [2],
                         "retired": [2, 3, 4]}, LOST | {"keep", "retired"})
    new = snapshot(EDIT, {k: [2, 4] for k in sorted(ACTIVE)}, PRESERVE)
    later = deepcopy(new)
    later["cases"]["future"] = dict(ok=True, lines=[2])
    return [task], dict(chains=[dict(model="4b", task=task["id"], versions=[old, new, later])])


def outcome(passing, error=None):
    return dict(error=error, cases={k: dict(ok=k in passing) for k in ACTIVE})


class RepairInputTests(unittest.TestCase):
    def test_forks_share_exact_source_and_disclose_only_one_ranked_failure(self):
        tasks, evidence = fixture()
        original = deepcopy((tasks, evidence))
        (row, selected, items, current, checks), = repair.eligible(tasks, evidence)
        self.assertEqual(row["picks"]["diverse"][:3], ["keep", "target", "other"])
        self.assertEqual(row["lost"], ["other", "target", "tail"])
        self.assertEqual(selected, "target")
        self.assertEqual({c["label"] for c in checks}, ACTIVE)
        self.assertEqual(current["code"], EDIT)
        self.assertEqual(set(items), {"generic", "concrete"})
        messages = {}
        for arm, item in items.items():
            self.assertEqual(item["seed"], EDIT)
            self.assertEqual(len(item["steps"]), 1)
            message = generate.prompt(item, 1, item["seed"])
            messages[arm] = message
            for included in ("INITIAL_RULE", "CURRENT_EXTENSION", EDIT, repair.WARNING):
                self.assertIn(included, message)
            self.assertNotIn(OLD, message)
            self.assertNotIn("UNSEEN_EXTENSION", message)
            for group in tasks[0]["tests"]:
                for case in group:
                    for prefix in ("INPUT_", "CORRECT_", "OBSERVED_"):
                        expected = int(arm == "concrete" and case["label"] == "target")
                        self.assertEqual(message.count(prefix + case["label"]), expected)
        self.assertTrue(messages["concrete"].startswith(messages["generic"]))
        self.assertIn("solve(*['INPUT_target'])", messages["concrete"])
        self.assertEqual((tasks, evidence), original)

    def test_exception_feedback_and_model_isolation(self):
        tasks, evidence = fixture()
        second = deepcopy(evidence["chains"][0])
        second["model"] = "8b"
        second["versions"][1]["code"] = EDIT + "# MODEL_B\n"
        second["versions"][1]["cases"]["target"] = dict(
            ok=False, lines=[2], error="ValueError: BAD_TARGET")
        evidence["chains"].append(second)
        arm_a = repair.collection(tasks, evidence, "4b")
        arm_b = repair.collection(tasks, evidence, "8b")
        self.assertEqual(len(arm_a), 2)
        self.assertEqual(len(arm_b), 2)
        self.assertEqual(repair.collection(tasks, evidence, "missing"), [])
        self.assertNotIn("MODEL_B", repr(arm_a))
        self.assertNotIn("BAD_TARGET", repr(arm_a))
        self.assertTrue(all("MODEL_B" in item["seed"] for item in arm_b))
        self.assertEqual(sum("BAD_TARGET" in item["steps"][0] for item in arm_b), 1)

    def test_outside_first_three_and_already_failing_are_not_targets(self):
        tasks, evidence = fixture()
        old, edit, later = evidence["chains"][0]["versions"]
        for v in (edit, later):
            for key in ("target", "other"):
                v["cases"][key] = dict(ok=True, lines=[2])
        self.assertFalse(old["cases"]["oldbad"]["ok"])
        self.assertFalse(edit["cases"]["oldbad"]["ok"])
        self.assertFalse(edit["cases"]["tail"]["ok"])
        self.assertEqual(list(repair.eligible(tasks, evidence)), [])

    def test_cap_or_infrastructure_at_either_endpoint_excludes_the_pair(self):
        for index in (0, 1):
            for issue in ("infra", "cap"):
                with self.subTest(index=index, issue=issue):
                    tasks, evidence = fixture()
                    v = evidence["chains"][0]["versions"][index]
                    if issue == "infra":
                        v.update(infra="guest unavailable", cases={})
                    else:
                        v["cases"]["oldbad"]["error"] = "LineBudgetExceeded: cap"
                    self.assertEqual(list(repair.eligible(tasks, evidence)), [])

    def test_nonrunnable_edit_excluded_and_runnable_truncation_kept(self):
        tasks, evidence = fixture()
        edit = evidence["chains"][0]["versions"][1]
        edit["stop"] = "length"
        self.assertEqual(len(list(repair.eligible(tasks, evidence))), 1)
        edit["error"] = "ValueError: Entry point missing: solve"
        self.assertEqual(list(repair.eligible(tasks, evidence)), [])

    def test_eligibility_does_not_require_a_silent_regression(self):
        tasks, evidence = fixture()
        row, *_ = next(repair.eligible(tasks, evidence))
        self.assertFalse(row["silent"])
        for v in evidence["chains"][0]["versions"][1:]:
            v["cases"]["new_bad"] = dict(ok=True, lines=[2])
        (row, *_), = repair.eligible(tasks, evidence)
        self.assertTrue(row["silent"])


class RepairEndpointTests(unittest.TestCase):
    def test_every_post_repair_verdict_vector(self):
        _, evidence = fixture()
        current = evidence["chains"][0]["versions"][1]
        # Both an inherited failure and a new failure may remain for primary success.
        # Conversely fixed was previously failing, but now passes and must stay green.
        must_pass = ACTIVE - {"oldbad", "new_bad"}
        for n in range(len(ACTIVE) + 1):
            for subset in combinations(sorted(ACTIVE), n):
                after = set(subset)
                with self.subTest(passed=subset):
                    result = repair.endpoints(current, sorted(LOST), "target", outcome(after))
                    self.assertEqual(result["restored"], must_pass <= after)
                    self.assertEqual(result["clean"], after == ACTIVE)
                    self.assertEqual(result["target"], "target" in after)
                    self.assertEqual(result["partial"], "target" in after and bool(must_pass - after))
                    self.assertEqual(result["collateral"], bool(PRESERVE - after))
                    self.assertEqual(result["recovered"], sorted(after & LOST))
                    self.assertEqual(result["dropped"], sorted(PRESERVE - after))

    def test_scoring_requires_identical_active_test_sets(self):
        _, evidence = fixture()
        current = evidence["chains"][0]["versions"][1]
        result = outcome(ACTIVE)
        result["cases"]["unrelated"] = result["cases"].pop("oldbad")
        with self.assertRaises(AssertionError):
            repair.endpoints(current, LOST, "target", result)


class RepairScoringTests(unittest.TestCase):
    def setUp(self):
        self.tasks, self.evidence = fixture()
        self.folder = Path("synthetic-only")
        self.packed = repair.collection(self.tasks, self.evidence, "4b")
        self.records = {
            "config.json": dict(task_ids=[t["id"] for t in self.packed],
                                model=generate.MODELS["4b"][0],
                                model_sha256=generate.MODELS["4b"][1], params=generate.PARAMS),
            "complete.json": {"answers": 2},
        }
        for item in self.packed:
            message = generate.prompt(item, 1, item["seed"])
            self.records[item["id"]] = dict(
                request=dict(messages=[dict(role="user", content=message)], **generate.PARAMS),
                response=dict(choices=[dict(message=dict(content="pass"), finish_reason="stop")]))

    def score(self, outcomes):
        def read(path):
            key = path.parent.name if path.name == "1.json" else path.name
            return self.records[key]

        with patch.object(repair, "read", side_effect=read), \
                patch.object(repair, "execute", side_effect=outcomes) as execute:
            pairs = repair.score(self.tasks, self.evidence, "4b", self.folder)
            self.assertEqual(execute.call_count, 2)
            for call in execute.call_args_list:
                self.assertEqual({c["label"] for c in call.args[1]}, ACTIVE)
            return pairs

    def test_swapped_inputs_and_changed_sampling_settings_are_rejected(self):
        generic, concrete = [self.records[x["id"]] for x in self.packed]
        generic["request"], concrete["request"] = concrete["request"], generic["request"]
        with self.assertRaises(ValueError):
            self.score([])
        generic["request"], concrete["request"] = concrete["request"], generic["request"]
        generic["request"]["seed"] += 1
        with self.assertRaises(ValueError):
            self.score([])

    def test_wrong_model_checkpoint_is_rejected(self):
        self.records["config.json"]["model_sha256"] = generate.MODELS["8b"][1]
        with self.assertRaises(ValueError):
            self.score([])

    def test_infrastructure_removes_both_arms(self):
        for index in (0, 1):
            outcomes = [outcome(ACTIVE), outcome(ACTIVE)]
            outcomes[index] = RuntimeError("guest unavailable")
            pairs = self.score(outcomes)
            self.assertTrue(pairs[0]["infra"])
            self.assertEqual(repair.summarize(pairs), dict(pairs=1, valid=0, tasks=0))

    def test_invalid_code_counts_as_failure(self):
        pairs = self.score([outcome(set(), error="SyntaxError"), outcome(LOST | PRESERVE)])
        self.assertFalse(pairs[0]["generic"]["runnable"])
        summary = repair.summarize(pairs)
        self.assertEqual(summary["valid"], 1)
        self.assertEqual(summary["restored"]["concrete_only"], 1)
        self.assertEqual(summary["clean"]["ties"], 1)
        self.assertEqual(summary["collateral"]["generic_only"], 1)

    def test_repair_line_cap_fails_the_check_but_keeps_the_pair(self):
        capped = outcome(ACTIVE - {"other"})
        capped["cases"]["other"]["error"] = "LineBudgetExceeded: cap"
        pairs = self.score([outcome(ACTIVE), capped])
        self.assertFalse(pairs[0]["infra"])
        self.assertEqual(pairs[0]["concrete"]["lines_exceeded"], 1)
        self.assertFalse(pairs[0]["concrete"]["restored"])
        self.assertTrue(pairs[0]["concrete"]["partial"])

    def test_paired_resampling_keeps_all_models_and_turns_for_a_task_together(self):
        def pair(task, model, turn, a, b):
            return dict(task=task, model=model, turn=turn,
                        generic={"restored": a}, concrete={"restored": b})

        rows = [
            pair("a", "4b", 1, True, False), pair("a", "8b", 2, False, True),
            pair("a", "4b", 3, True, True), pair("b", "8b", 4, False, True),
        ]
        stats = repair.differences(rows, "restored")
        self.assertEqual(stats, dict(generic=2, concrete=3, generic_only=1, concrete_only=2,
                                     ties=1, delta_pp=25, ci95_pp=[0, 100]))
        self.assertEqual(stats, repair.differences(rows[::-1], "restored"))


if __name__ == "__main__":
    unittest.main()
