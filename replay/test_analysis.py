"""Protocol checks on synthetic histories. No model files or inference required."""

import unittest
from itertools import combinations
from random import Random

import analysis


def version(outcomes, *, code="pass", traces=None, error=None, infra=False, stop="stop"):
    """A replay snapshot in which passing, failing and absent tests are distinct."""
    cases = {
        label: {"ok": passed, "lines": (traces or {}).get(label, [])}
        for label, passed in outcomes.items()
    }
    return dict(cases=cases, code=code, error=error, infra=infra, stop=stop)


def replay(groups, versions):
    task = dict(id="toy", steps=["change"] * (len(groups) - 1), tests=groups)
    chain = dict(model="small", task=task["id"], versions=versions)
    return analysis.transitions([task], {"chains": [chain]})


def labels(names, until):
    return [dict(label=name, until=until) for name in names]


class LineSelectionTests(unittest.TestCase):
    def test_replacements_and_deletions_use_old_line_numbers(self):
        old = "a\nb\nc\nd\ne\nf\n"
        new = "a\nB1\nB2\nc\ne\nF"
        self.assertEqual(analysis.changed_lines(old, new), {2, 4, 6})
        self.assertEqual(analysis.changed_lines(old, ""), set(range(1, 7)))
        self.assertEqual(analysis.changed_lines(old, old.rstrip()), set())

    def test_insertions_touch_only_existing_neighbors(self):
        for old, new, expected in [
            ("", "a", set()),
            ("a\nb", "x\na\nb", {1}),
            ("a\nb", "a\nb\nx", {2}),
            ("a\nb\nc", "a\nx\ny\nb\nc", {1, 2}),
            ("a\nb\nc\nd", "x\na\nb\nc\ny\nd", {1, 3, 4}),
        ]:
            with self.subTest(old=old, new=new):
                self.assertEqual(analysis.changed_lines(old, new), expected)

    def test_new_coverage_before_path_diversity_then_stable_ties(self):
        history = {
            "old": dict(birth=0, ordinal=0, lines=[1, 2, 4]),
            "next": dict(birth=1, ordinal=1, lines=[1, 5, 6]),
            "first": dict(birth=1, ordinal=0, lines=[1, 5, 6]),
            "other": dict(birth=0, ordinal=1, lines=[3, 3]),
        }
        picks = analysis.select(history, {1, 2, 3})
        self.assertEqual(picks["recent"], ["first", "next", "old", "other"])
        self.assertEqual(picks["impact"], ["old", "first", "next", "other"])
        self.assertEqual(picks["diverse"], ["old", "other", "first", "next"])
        # Even with no diff, the greedy selector favors *additional* path coverage.
        unchanged = analysis.select(history, set())
        self.assertEqual(unchanged["impact"], picks["recent"])
        self.assertEqual(unchanged["diverse"], ["first", "old", "other", "next"])

    def test_selector_cannot_learn_from_new_coverage_or_outcomes(self):
        groups = [labels("abc", 1), labels("d", 1)]
        prior = version(dict(a=True, b=True, c=True), code="one\ntwo\nthree",
                        traces=dict(a=[1], b=[2], c=[3]))
        edits = [
            version(dict(a=False, b=True, c=True, d=True), code="one\nnew\nthree",
                    traces=dict(a=[2], b=[3], c=[1])),
            version(dict(a=True, b=False, c=True, d=False), code="one\nnew\nthree",
                    traces=dict(a=[], b=[], c=[2])),
        ]
        first, second = [replay(groups, [prior, edit])[0] for edit in edits]
        self.assertEqual(first["picks"], second["picks"])
        self.assertEqual(first["picks"]["impact"][0], "b")
        self.assertEqual(first["hit"]["1"]["impact"], 0)
        self.assertEqual(second["hit"]["1"]["impact"], 1)


class TransitionTests(unittest.TestCase):
    def test_retirement_prior_failure_recovery_and_silent_loss(self):
        # x remains valid for the first edit only. b fails twice, recovers, then fails.
        groups = [labels("ab", 4) + labels("x", 1)] + [labels(s, 4) for s in "cdef"]
        versions = [
            version(dict(a=True, b=True, x=True)),
            version(dict(a=True, b=False, x=True, c=True)),
            version(dict(a=True, b=False, c=True, d=True)),
            version(dict(a=True, b=True, c=False, d=True, e=False)),
            version(dict(a=True, b=False, c=True, d=True, e=False, f=True)),
        ]
        rows = replay(groups, versions)
        self.assertEqual([set(r["prior_pass"]) for r in rows],
                         [set("abx"), set("ac"), set("acd"), set("abd")])
        self.assertEqual([r["lost"] for r in rows], [["b"], [], ["c"], ["b"]])
        self.assertEqual([r["regressed"] for r in rows], [True, False, True, True])
        self.assertEqual([r["silent"] for r in rows], [True, False, False, True])
        self.assertEqual([r["new_ok"] for r in rows], [True, True, False, True])
        self.assertFalse(any(r["clean"] for r in rows))
        # An inherited failure is neither a new loss nor a reason to reject silent status.
        self.assertEqual(analysis.curve(rows)["silent"]["n"], 2)
        self.assertEqual(analysis.counts(rows)["prior"], 11)
        self.assertEqual(analysis.counts(rows)["lost"], 3)

    def test_no_surviving_history(self):
        groups = [labels("a", 0), labels("b", 1)]
        rows = replay(groups, [version({"a": True}), version({"b": True})])
        row = rows[0]
        self.assertEqual(row["eligible"], 0)
        self.assertTrue(row["clean"])
        self.assertFalse(row["regressed"])
        self.assertTrue(all(not p for p in row["picks"].values()))
        self.assertTrue(all(not any(h.values()) for h in row["hit"].values()))
        self.assertEqual(analysis.counts(rows)["eligible"], 0)
        self.assertIsNone(analysis.bootstrap(rows, "diverse", "random"))

    def test_silent_requires_every_new_test_to_pass(self):
        groups = [labels("a", 1), labels("bc", 1)]
        rows = replay(groups, [version(dict(a=True)), version(dict(a=False, b=True, c=False))])
        self.assertTrue(rows[0]["regressed"])
        self.assertFalse(rows[0]["silent"])
        self.assertEqual(analysis.counts(rows)["newpass"], 1)
        self.assertEqual(analysis.curve(rows)["silent"]["n"], 0)

    def test_truncation_and_bad_code_count_but_infrastructure_is_separate(self):
        groups = [labels(c, 4) for c in "abcde"]
        rows = replay(groups, [
            version(dict(a=True)),
            version(dict(a=False, b=False), code="if", error="SyntaxError", stop="length"),
            version({}, infra=True, error="unavailable"),
            version(dict(a=True, b=True, c=True, d=True)),
            version(dict(a=True, b=True, c=False, d=True, e=True)),
        ])
        # Both comparisons with an unavailable endpoint must be excluded.
        self.assertEqual([r["infra"] for r in rows], [False, True, True, False])
        stats = analysis.summarize(rows)
        total = stats["total"]
        self.assertEqual((total["edits"], total["infrastructure"]), (4, 2))
        self.assertEqual((total["truncated"], total["invalid"]), (1, 1))
        self.assertEqual((total["regressed"], total["silent"]), (2, 1))
        self.assertEqual(stats["detection"]["regressed"]["n"], 2)
        self.assertEqual(stats["bias_check"]["regressed"]["n"], 1)
        self.assertEqual(stats["cost"]["3"], 4)

    def test_default_labels_and_duplicate_rejection(self):
        task = dict(steps=["edit"], tests=[[([], 1), ([], 2)], [([], 3)]])
        timeline = analysis.timeline(task)
        self.assertEqual(set(timeline), {"0.01", "0.02", "1.01"})
        self.assertEqual(timeline["0.02"], dict(birth=0, ordinal=1, until=1))
        task["tests"] = [labels("a", 1), labels("a", 1)]
        with self.assertRaises(ValueError):
            analysis.timeline(task)


class BudgetTests(unittest.TestCase):
    def test_exact_random_probability_against_exhaustive_subsets(self):
        for n in range(9):
            for budget in range(n + 3):
                samples = list(combinations(range(n), min(n, budget)))
                for losses in range(n + 1):
                    hits = sum(any(i < losses for i in chosen) for chosen in samples)
                    self.assertAlmostEqual(analysis.probability(n, losses, budget),
                                           hits / len(samples), places=14,
                                           msg=f"{n=} {losses=} {budget=}")

    def test_hit_is_per_edit_cost_is_capped_and_new_tests_are_excluded(self):
        groups = [labels("abcdef", 1), labels("gh", 1)]
        rows = replay(groups, [
            version(dict.fromkeys("abcdef", True)),
            version(dict(a=True, b=True, c=True, d=True, e=False, f=False, g=True, h=True)),
        ])
        stats = analysis.summarize(rows)
        self.assertEqual(stats["cost"], {"1": 1, "3": 3, "5": 5, "10": 6})
        self.assertEqual(stats["total"]["lost"], 2)
        for condition in ("regressed", "silent"):
            curve = stats["detection"][condition]
            self.assertEqual(curve["n"], 1)
            hits = curve["budgets"]
            self.assertEqual(hits["3"]["recent"], 0)
            self.assertEqual(hits["3"]["random"], .8)
            self.assertEqual(hits["5"]["recent"], 1)
            self.assertEqual(hits["1"]["all"], 1)
            self.assertEqual(set(hits["10"].values()), {1})


class BootstrapTests(unittest.TestCase):
    def test_percentiles_are_not_resample_extrema(self):
        # Ten equally sized tasks, five +1 and five -1. Under block resampling,
        # positive draws follow Binomial(10, 0.5), with 2.5% and 97.5% quantiles 2 and 8.
        rows = [dict(task=str(i), regressed=True,
                     hit={"3": {"diverse": int(i < 5), "impact": int(i >= 5)}})
                for i in range(10)]
        result = analysis.bootstrap(rows, "diverse", "impact")
        self.assertEqual(result["delta_pp"], 0)
        self.assertEqual(result["ci95_pp"], [-60, 60])

    def test_paired_whole_task_resampling_and_empty_draws(self):
        # The first task has opposite model effects that cancel only when kept together.
        # The second loses once. The third contributes no events. A row-wise bootstrap
        # would allow positive draws and task-averaging would distort the point estimate.
        def event(task, model, turn, a, b, silent):
            return dict(task=task, model=model, turn=turn, silent=silent, regressed=True,
                        hit={"3": {"diverse": a, "impact": b}})

        rows = [
            event("a", "small", 1, 1, 0, True),
            event("a", "large", 1, 0, 1, False),
            event("a", "large", 2, 1, 1, False),
            event("b", "small", 1, 0, 1, False),
            dict(task="c", model="small", turn=1, regressed=False, silent=False),
        ]
        paired = analysis.bootstrap(rows, "diverse", "impact")
        self.assertEqual((paired["clusters"], paired["affected_clusters"]), (3, 2))
        self.assertEqual(paired["delta_pp"], -25)
        self.assertEqual(paired["ci95_pp"], [-100, 0])
        rng = Random(2027)
        samples = [[rng.randrange(3) for _ in range(3)] for _ in range(10000)]
        self.assertEqual(paired["replicates"], sum(min(draw) < 2 for draw in samples))
        self.assertEqual(paired, analysis.bootstrap(rows[::-1], "diverse", "impact"))
        silent = analysis.bootstrap(rows, "diverse", "impact", condition="silent")
        self.assertEqual(silent["affected_clusters"], 1)
        self.assertEqual(silent["ci95_pp"], [100, 100])
        self.assertEqual(silent["replicates"], sum(0 in draw for draw in samples))


if __name__ == "__main__":
    unittest.main()
