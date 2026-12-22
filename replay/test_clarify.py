"""Audit the wording comparison using published requirements and synthetic verdicts.

No model replies are opened or executed. All scorer reads and calls to the guest
are replaced with in-memory fixtures.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import unittest
from unittest.mock import patch

import analysis
import clarify
import generate
import replay


DATA = Path(__file__).resolve().parent / "data"
MODELS = {"4b", "7b", "8b", "9b", "14b", "phi"}
FIRST = {
    "line-score": (1, "rules", "size"),
    "pixel-stamps": (2, "style", "add"),
    "peak-indices": (1, "rules", "strict"),
    "cross-table": (1, "rules", "fill"),
    "network-distance": (1, "rules", "both"),
    "sight-lines": (2, "rules", "diag"),
}


def tasks():
    return (json.loads((DATA / "tasks.json").read_bytes())
            + json.loads((DATA / "holdout.json").read_bytes()))


def snapshot(task, model, turn, failed=()):
    cases = {
        c["label"]: dict(ok=c["label"] not in failed, lines=[1])
        for c in replay.tests_at(task, turn)
    }
    return dict(code=f"# frozen {model} {task['id']} {turn}\n",
                stop="stop", error=None, cases=cases)


def history(suite):
    chains = []
    for task in suite:
        if task["id"] not in FIRST:
            continue
        turn, _, _ = FIRST[task["id"]]
        for model in sorted(MODELS):
            versions = [snapshot(task, model, i) for i in range(turn + 1)]
            chains.append(dict(task=task["id"], model=model, versions=versions))
    return {"chains": chains}


class PromptTests(unittest.TestCase):
    def test_frozen_suite_uses_first_appearance_per_task_for_every_model(self):
        suite = tasks()
        self.assertEqual(len(suite), 40)
        occurrences = [(t["id"], i) for t in suite for i, step in enumerate(t["steps"], 1)
                       if re.search(r"\b(?:rules|style)\.[A-Za-z_]\w*", step)]
        self.assertEqual(len(occurrences), 16)
        self.assertEqual({name for name, _ in occurrences}, set(FIRST))
        groups = clarify.prompts(suite, history(suite))
        self.assertEqual(set(groups), MODELS)
        self.assertEqual(sum(map(len, groups.values())), 36)
        for items in groups.values():
            self.assertCountEqual([(r["id"], r["turn"]) for r in items],
                                  [(name, FIRST[name][0]) for name in FIRST])

    def test_append_only_change_to_exact_pre_edit_prompt(self):
        suite = tasks()
        evidence = history(suite)
        by_id = {t["id"]: t for t in suite}
        for model, items in clarify.prompts(suite, evidence).items():
            for item in items:
                name = item["id"]
                turn, field, key = FIRST[name]
                previous = f"# frozen {model} {name} {turn - 1}\n"
                original = generate.prompt(by_id[name], turn, previous)
                self.assertEqual(item["seed"], previous)
                self.assertEqual(item["steps"], [by_id[name]["steps"][turn - 1]])
                self.assertEqual(item["full"], original +
                                 f"{field} is a Python dictionary that can be empty. "
                                 f"The notation {field}.{key} refers to the optional dictionary key '{key}'.\n")

    def test_sampling_and_prompts_ignore_current_answer_tests_and_later_changes(self):
        suite = tasks()
        evidence = history(suite)
        expected = clarify.prompts(suite, evidence)
        for chain in evidence["chains"]:
            chain["versions"][-1]["code"] = "DO_NOT_SHOW_CURRENT_ANSWER"
            for version in chain["versions"]:
                version["cases"] = {"hidden_verdict": {"ok": False}}
        for task in suite:
            task["tests"] = [["DO_NOT_SHOW_ORACLE"]]
            if task["id"] in FIRST:
                task["steps"][-1] = "DO_NOT_SHOW_FUTURE rules.later"
        self.assertEqual(clarify.prompts(suite, evidence), expected)


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.suite = tasks()
        self.evidence = history(self.suite)
        self.groups = clarify.prompts(self.suite, self.evidence)
        self.by_id = {t["id"]: t for t in self.suite}
        self.records, self.answers, self.configs = {}, {}, {}
        for model, items in self.groups.items():
            self.configs[model] = dict(model_sha256=clarify.REGISTRY[model][1],
                                       params=generate.PARAMS, task_ids=[t["id"] for t in items])
            for item in items:
                name = item["id"]
                self.records[model, name] = dict(
                    request=dict(messages=[dict(role="user", content=item["full"])], **generate.PARAMS),
                    response=dict(choices=[dict(message=dict(content=f"# {model} {name}"),
                                                finish_reason="stop")]))
        for i, chain in enumerate(self.evidence["chains"]):
            model, name = chain["model"], chain["task"]
            versions = chain["versions"]
            turn = len(versions) - 1
            # One pre-edit failure, plus one version with no eligible old tests.
            if turn == 2:
                versions[-2]["cases"]["0.01"]["ok"] = False
                if (name, model) == ("sight-lines", "4b"):
                    for case in versions[-2]["cases"].values():
                        case["ok"] = False
            wrong = {"0.01", "0.02"} if i % 2 else set()
            if i % 3:
                wrong.add(f"{turn}.01")
            versions[-1] = snapshot(self.by_id[name], model, turn, wrong)
            corrected = {"0.01"} if i % 4 else {"0.02", f"{turn}.02"}
            self.answers[model, name] = snapshot(self.by_id[name], model, turn, corrected)

    def compare(self):
        def read(path):
            if path.name == "config.json":
                return self.configs[path.parent.name]
            if path.name == "complete.json":
                return dict(answers=len(self.groups[path.parent.name]))
            self.assertEqual(path.name, "1.json")
            return self.records[path.parent.parent.name, path.parent.name]

        def verdict(source, checks):
            _, model, name = source.split()
            self.assertEqual(checks, replay.tests_at(self.by_id[name], FIRST[name][0]))
            return self.answers[model, name]

        with patch.object(clarify, "read", side_effect=read), \
                patch.object(clarify, "execute", side_effect=verdict) as execute, \
                patch.object(replay, "run", side_effect=AssertionError("guest not allowed")):
            result = clarify.compare(self.suite, self.evidence, self.groups, Path("synthetic"))
            self.assertEqual(execute.call_count, 36)
            return result

    def test_both_arms_match_main_scorer_including_zero_eligible_history(self):
        result = self.compare()
        self.assertEqual((result["n"], result["eligible"]), (36, 35))
        alternative = deepcopy(self.evidence)
        for chain in alternative["chains"]:
            chain["versions"][-1] = self.answers[chain["model"], chain["task"]]
        for arm, evidence in (("original", self.evidence), ("clarified", alternative)):
            main = {(r["model"], r["task"], r["turn"]): r
                    for r in analysis.transitions(self.suite, evidence)}
            expected = []
            for row in result["rows"]:
                r = main[row["model"], row["task"], row["turn"]]
                self.assertEqual((row["eligible"], row["added"]), (r["eligible"], r["new"]))
                record = dict(old_lost=len(r["lost"]), new_pass=r["new"] - r["new_fail"],
                              new_ok=r["new_ok"], regressed=r["regressed"], clean=r["clean"])
                expected.append(record)
                for metric, value in record.items():
                    self.assertEqual(row[arm][metric], value)
            for metric in expected[0]:
                self.assertEqual(result["totals"][arm][metric], sum(v[metric] for v in expected))

    def test_matching_is_by_task_model_and_turn_independent_of_input_order(self):
        original = self.compare()
        self.suite.reverse()
        self.evidence["chains"].reverse()
        self.groups = dict(reversed(list(clarify.prompts(self.suite, self.evidence).items())))
        for model, items in self.groups.items():
            self.configs[model]["task_ids"] = [row["id"] for row in items]
        shuffled = self.compare()
        self.assertEqual(original["totals"], shuffled["totals"])
        self.assertCountEqual(original["rows"], shuffled["rows"])

    def test_non_runnable_answer_is_counted_as_a_failure(self):
        result = self.answers["7b", "cross-table"]
        result["error"] = "SyntaxError"
        for case in result["cases"].values():
            case["ok"] = False
        row, = [r for r in self.compare()["rows"]
                if (r["model"], r["task"]) == ("7b", "cross-table")]
        self.assertEqual(row["clarified"]["old_lost"], row["eligible"])
        self.assertEqual(row["clarified"]["new_pass"], 0)
        self.assertFalse(row["clarified"]["clean"])
        self.assertTrue(row["clarified"]["regressed"])

    def test_infrastructure_failure_or_incomplete_verdict_rejects_comparison(self):
        chain = next(c for c in self.evidence["chains"]
                     if (c["model"], c["task"]) == ("4b", "pixel-stamps"))
        versions = dict(before=chain["versions"][-2], original=chain["versions"][-1],
                        clarified=self.answers["4b", "pixel-stamps"])
        for side, version in versions.items():
            incomplete = version["cases"].copy()
            incomplete.pop("0.02")
            for issue in ({"infra": "guest unavailable"}, {"cases": incomplete}, {"cases": {}}):
                with self.subTest(side=side, issue=list(issue)), patch.dict(version, issue):
                    with self.assertRaisesRegex(ValueError, "Missing verdict in 4b pixel-stamps turn 2"):
                        self.compare()

    def test_retired_pass_removed_from_denominator_and_both_loss_counts(self):
        baseline = self.compare()
        task = self.by_id["pixel-stamps"]
        args, expected = task["tests"][0][1]
        task["tests"][0][1] = dict(label="0.02", until=1, args=args, expected=expected)
        for chain in self.evidence["chains"]:
            if chain["task"] != task["id"]:
                continue
            self.assertTrue(chain["versions"][1]["cases"]["0.02"]["ok"])
            del chain["versions"][2]["cases"]["0.02"]
            del self.answers[chain["model"], task["id"]]["cases"]["0.02"]
        result = self.compare()
        main = {r["model"]: r for r in analysis.transitions(self.suite, self.evidence)
                if r["task"] == task["id"] and r["turn"] == 2}
        original = {r["model"]: r for r in baseline["rows"] if r["task"] == task["id"]}
        for row in result["rows"]:
            if row["task"] == task["id"]:
                model = row["model"]
                self.assertEqual(row["eligible"], original[model]["eligible"] - 1)
                self.assertEqual(row["eligible"], main[model]["eligible"])
                # The other previously failed check (0.01) is still ineligible.
                for arm in ("original", "clarified"):
                    self.assertEqual(row[arm]["old_lost"], 0)
                    self.assertFalse(row[arm]["regressed"])

    def test_mismatched_checkpoint_or_decode_or_prompt_is_rejected(self):
        records = deepcopy(self.records)
        configs = deepcopy(self.configs)
        for field in ("hash", "seed", "prompt"):
            with self.subTest(field=field):
                self.records, self.configs = deepcopy(records), deepcopy(configs)
                request = self.records["4b", "line-score"]["request"]
                if field == "hash":
                    self.configs["4b"]["model_sha256"] = self.configs["8b"]["model_sha256"]
                elif field == "seed":
                    request["seed"] += 1
                else:
                    request["messages"][0]["content"] = "substituted request"
                with self.assertRaises((ValueError, AssertionError)):
                    self.compare()


if __name__ == "__main__":
    unittest.main()
