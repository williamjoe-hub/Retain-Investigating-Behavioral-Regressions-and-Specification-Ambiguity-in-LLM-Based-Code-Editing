"""Synthetic follow-up checks. No inference, archive reads or candidate execution."""
import unittest
from pathlib import Path
from unittest.mock import patch

import diagnosis
import input_only
import probes
import repair


def fixture(first="Earlier change", second="Current change", future="Future rules.key"):
    def test(key):
        return dict(label=key, until=3, args=["input_" + key], expected="oracle_" + key)

    def version(code, passed, failed=()):
        checks = {k: dict(ok=True, lines=[1]) for k in passed}
        checks.update({k: dict(ok=False, lines=[1], got="observed_" + k) for k in failed})
        return dict(code=code, cases=checks, stop="stop", error=None)

    task = dict(id="tiny", base="Base contract", steps=[first, second, future],
                tests=[[test(k) for k in group] for group in ("ab", "cde", "fg", "h")])
    versions = [
        version("seed", "ab"),
        version("previous", "abc", "de"),
        version("# rules.decoy", "bef", "acdg"),
    ]
    evidence = dict(chains=[dict(task="tiny", model="4b", versions=versions)])
    return [task], evidence


class InputOnlyTests(unittest.TestCase):
    def test_only_the_ranked_input_is_added_without_oracle_or_observation(self):
        data = fixture()
        row, key, item, current, _ = next(input_only.cases(*data))
        generic = next(repair.eligible(*data))[2]["generic"]
        self.assertEqual(row["lost"], ["a", "c"])
        self.assertEqual(key, "c")
        self.assertEqual(item["seed"], current["code"])
        self.assertEqual(item["base"], generic["base"])
        self.assertEqual(item["steps"], [repair.WARNING + "\nOne previous test: solve(*['input_c'])."])
        message = input_only.prompt(item, 1, item["seed"])
        for secret in ("oracle_", "observed_", "input_a", "input_g", "Future"):
            self.assertNotIn(secret, message)

    def test_other_losses_use_undisclosed_checks_and_preserve_current_passes(self):
        data = fixture()
        row, key, item, current, _ = next(input_only.cases(*data))

        def verdict(passes):
            return dict(error=None, cases={k: dict(ok=k in passes) for k in current["cases"]})

        def endpoint(passes):
            return repair.endpoints(current, row["lost"], key, verdict(passes))

        pair = dict(task="tiny", turn=2, model="4b", target_id=key, lost=row["lost"],
                    infra=False, generic=endpoint("abef"), concrete=endpoint("abcf"))
        request = dict(messages=[dict(role="user", content=input_only.prompt(item, 1, item["seed"]))],
                       **input_only.PARAMS)
        answer = dict(request=request, response=dict(choices=[
            dict(message=dict(content="# synthetic"), finish_reason="stop")]))
        files = {"config.json": dict(model_sha256=input_only.REGISTRY["4b"][1],
                                    task_ids=[item["id"]], params=input_only.PARAMS),
                 "complete.json": {"answers": 1}, "1.json": answer}
        with patch.object(input_only, "REGISTRY", {"4b": input_only.REGISTRY["4b"]}), \
                patch.object(input_only, "read", side_effect=lambda p: files[p.name]), \
                patch.object(input_only, "execute", return_value=verdict("abcef")):
            result, = input_only.compare(*data, [pair], Path("synthetic"))
        self.assertTrue(result["generic"]["other_restored"])
        self.assertFalse(result["generic"]["restored"])  # c still fails
        self.assertTrue(result["input_only"]["restored"])
        self.assertFalse(result["input_only"]["clean"])  # d and g were already failing
        self.assertFalse(result["concrete"]["other_restored"])  # dropped e, a current pass


class DiagnosisTests(unittest.TestCase):
    def test_exposure_uses_current_and_earlier_requirements_only(self):
        for first, second, name in [
            ("Use rules.mode", "Keep behavior", "rules"),
            ("Initial", "Add style.color", "style"),
            ("Initial", "No special notation", None),
            ("Initial", "Other notation options.format", None),
        ]:
            with self.subTest(first=first, second=second):
                _, _, tagged, _, _ = next(diagnosis.cases(*fixture(first, second)))
                self.assertEqual(set(tagged), {"generic", "concrete"} if name else set())
                for arm in tagged.values():
                    self.assertIn(name + " is a Python dictionary", arm["steps"][0])

    def test_identical_dictionary_note_for_both_feedback_arms(self):
        data = fixture("Use rules.a", "Add rules.b")
        original = next(repair.eligible(*data))[2]
        revised = next(diagnosis.cases(*data))[2]
        notes = []
        for arm in ("generic", "concrete"):
            self.assertEqual(revised[arm]["seed"], original[arm]["seed"])
            self.assertEqual(revised[arm]["base"], original[arm]["base"])
            old, new = original[arm]["steps"][0], revised[arm]["steps"][0]
            self.assertTrue(new.startswith(old))
            notes.append(new[len(old):])
        self.assertEqual(notes[0], notes[1])
        self.assertEqual(notes[0].count("Python dictionary"), 1)
        self.assertNotIn("oracle_", revised["generic"]["steps"][0])


class ProbeTests(unittest.TestCase):
    def test_no_overlap_with_any_previous_or_future_test_or_duplicate_input(self):
        task = fixture()[0][0]

        def draw():
            stream = iter([["input_h"], ["input_b"], [1], [1]] +
                          [[i] for i in range(2, probes.SIZE + 1)])
            return probes.arguments(task, lambda tid, rng: next(stream))

        self.assertEqual(draw(), [[i] for i in range(1, probes.SIZE + 1)])

    def test_inherited_failure_and_later_relapse(self):
        rows = [dict(task="toy", model="m", turn=i, clean=True, new_ok=True, regressed=False)
                for i in range(1, 5)]
        failed = [["x"], ["x", "y"], ["y"], ["x"]]
        verdicts = {("m", "toy", i, "edit"): dict(failed=f, capped=0)
                    for i, f in enumerate(failed, 1)}
        edits = probes.edits(rows, verdicts)
        self.assertEqual([e["lost"] for e in edits], [["x"], ["y"], [], ["x"]])
        self.assertEqual([e["eligible"] for e in edits],
                         [probes.SIZE - n for n in (0, 1, 2, 1)])

    def test_strict_recovery_requires_every_probe_green_in_either_version(self):
        row = dict(task="toy", model="m", turn=2)
        row.update({arm: {"restored": True} for arm in probes.ARMS})
        # x failed both times, y was lost, z was fixed in the edit.
        failures = {(1, "edit"): ["x", "z"], (2, "edit"): ["x", "y"],
                    (2, "generic"): ["x"], (2, "concrete"): ["y"],
                    (2, "input_only"): ["z", "w"]}
        verdicts = {("m", "toy", j, arm): {"failed": f} for (j, arm), f in failures.items()}
        result, = probes.fixes([row], verdicts)
        self.assertEqual(result["common_failures"], ["x"])
        self.assertTrue(result["generic"]["strict_augmented"])
        self.assertEqual(result["concrete"]["missing"], ["y"])
        self.assertEqual(result["input_only"]["missing"], ["w", "z"])
        self.assertFalse(result["input_only"]["strict_augmented"])
        row["generic"]["restored"] = False
        self.assertFalse(probes.fixes([row], verdicts)[0]["generic"]["strict_augmented"])


if __name__ == "__main__":
    unittest.main()
