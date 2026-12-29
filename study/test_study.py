"""Unit checks for scoring, selection, the archive and the historical join."""
import hashlib
import unittest

from analyze import DATA, compute, grade, read, rows, verify_inputs
from replay_synthetic import records, tests
from selection import CONSTRUCTED, HISTORY, select


def example(*values):
    return dict(scope="history", paths=[[1, 2], [2], [3, 4]],
                candidates=dict(zip(HISTORY, values, strict=True)))


class PolicyTests(unittest.TestCase):
    def test_one_accepted_has_priority(self):
        r = example([0, 0, 0], [1, 1, 1], [0, 0, 0], [0, 0, 0])
        picks, cells, _ = select(r)
        self.assertEqual(picks["guard"], "minimal")
        self.assertEqual(cells["011"], "direct")

    def test_no_acceptance_keeps_whole_pool(self):
        r = example([0, 1, 1], [0, 0, 0], [0, 0, 0], [0, 1, 0])
        picks, cells, _ = select(r)
        self.assertEqual(picks["acceptance"], "direct")
        self.assertEqual(picks["guard"], "minimal")
        self.assertEqual(cells["100"], "minimal")

    def test_tie_break_is_fixed_not_json_key_order(self):
        r = example(*([[1, 0, 0]] * 4))
        r["candidates"] = dict(reversed(list(r["candidates"].items())))
        self.assertEqual(set(select(r)[1].values()), {"direct"})

    def test_unavailable_results_never_vote(self):
        r = example([1, -1, 0], [1, -1, 0], [1, -1, 0], [1, 0, 0])
        self.assertEqual(select(r)[1]["110"], "alternative")
        for arm in HISTORY[:3]:
            r["candidates"][arm][1] = 1
        self.assertEqual(select(r)[1]["110"], "direct")
        self.assertEqual(select(r)[1]["111"], "alternative")

    def test_retry_requires_strict_improvement_without_new_loss(self):
        r = dict(scope="a", paths=[[1], [1], [2]],
                 candidates={a: [0, 0, 0] for a in CONSTRUCTED},
                 retries=dict(neutral=[0, 0, 0], case=[1, 1, 0], trace=[1, 0, 0]))
        picks, _, trigger = select(r)
        self.assertEqual(trigger, "acceptance")
        self.assertEqual(picks["neutral_checked"], "plain-shared")
        self.assertEqual(picks["case_checked"], "plain-shared")
        self.assertEqual(picks["trace_checked"], "trace")


class ScoringTests(unittest.TestCase):
    def test_no_required_changes_is_not_stale(self):
        self.assertFalse(grade("RU", "PO", [1]).all_old)
        self.assertTrue(grade("RU", "PO", [1]).complete)

    def test_complete_update_with_loss(self):
        verdict = grade("RUS", "PNX")
        self.assertTrue(verdict.sibling and verdict.loss and verdict.masked)
        self.assertFalse(verdict.complete or verdict.all_old)

    def test_preserving_every_old_output(self):
        verdict = grade("RUS", "POP")
        self.assertTrue(verdict.all_old)
        self.assertFalse(verdict.complete or verdict.loss)

    def test_failed_new_output_is_not_necessarily_old(self):
        self.assertFalse(grade("RU", "PX").all_old)
        with self.assertRaises(ValueError):
            grade("RU", "PP")

    def test_synthetic_payload(self):
        prompts = dict(records("prompts"))
        for key, prompt in prompts.items():
            self.assertEqual(hashlib.sha256(prompt.encode()).hexdigest()[:20], key)
        expected = {(r["task"], r["scope"], r["model"], r["arm"])
                    for r in rows(DATA / "p7-verdicts.csv") if r["scope"] != "history"}
        for t, s, m, arm, prompt, source in records("sources"):
            expected.remove((t, s, m, arm))
            self.assertIn(prompt, prompts)
            self.assertIsInstance(source, str)
        self.assertFalse(expected)
        for entry in rows(DATA / "p7-tests.csv"):
            if entry["scope"] == "history":
                continue
            suite = tests(entry["task"], entry["scope"])
            self.assertEqual(len(suite), 80 + entry["roles"].count("U"))
            self.assertEqual({c["label"][4:] for c in suite[80:]},
                             {c["label"] for c, r in zip(suite[:80], entry["roles"]) if r == "U"})

    def test_release(self):
        verify_inputs()
        result = compute()
        self.assertEqual(result, read(DATA.parent / "results.json"))
        diagnostic = result["phase7"]["historical"]["guard_vs_acceptance"]["prevented"]
        self.assertEqual(diagnostic["all_old_and_no_acceptance"], 40)
        self.assertEqual(diagnostic["pools"], 50)


if __name__ == "__main__":
    unittest.main()
