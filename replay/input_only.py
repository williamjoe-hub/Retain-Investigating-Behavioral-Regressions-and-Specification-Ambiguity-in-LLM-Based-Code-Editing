"""Third feedback condition on the original detected regressions."""
import argparse
from pathlib import Path
import subprocess
import sys

from analysis import write_json
from evidence import pack
from expand import REGISTRY
from generate import digest, extract, prompt, PARAMS, save
from repair import eligible, endpoints, differences
from replay import execute, read

BASE = Path("runs/input-only")
ARCH = Path("data/input-only.zip")
DEST = Path("results/feedback")
ARMS = ("generic", "input_only", "concrete")


def cases(tasks, evidence):
    for row, key, arms, current, checks in eligible(tasks, evidence):
        item = arms["generic"].copy()
        item["id"] = f"{row['task']}-v{row['turn']}-input"
        check = next(c for c in checks if c["label"] == key)
        message = item["steps"][0] + f"\nOne previous test: solve(*{check['args']!r})."
        assert arms["concrete"]["steps"][0].startswith(message + " Expected ")
        item["steps"] = [message]
        yield row, key, item, current, checks


def grouped(tasks, evidence):
    groups = {m: [] for m in sorted(REGISTRY)}
    for row, _, item, _, _ in cases(tasks, evidence):
        groups[row["model"]].append(item)
    return groups


def generate(groups):
    BASE.mkdir(parents=True, exist_ok=True)
    for m, items in groups.items():
        path = BASE / (m + ".json")
        if not path.exists():
            save(path, items)
        if read(path) != items:
            raise ValueError("Input-only protocol drift")
        if not (BASE / m / "complete.json").exists():
            subprocess.run([sys.executable, "-B", "-u", "expand.py", str(path), str(BASE), m], check=True)
        if read(BASE / m / "config.json")["tasks_sha256"] != digest(path):
            raise ValueError("Input checksum mismatch")
    if not ARCH.exists():
        pack(BASE, groups, ARCH, groups)


def compare(tasks, evidence, pairs, folder):
    table = {(p["task"], p["turn"], p["model"]): p for p in pairs}
    assert len(table) == len(pairs)
    for m, items in grouped(tasks, evidence).items():
        cfg = read(folder / m / "config.json")
        assert cfg["model_sha256"] == REGISTRY[m][1]
        assert cfg["task_ids"] == [i["id"] for i in items]
        assert read(folder / m / "complete.json")["answers"] == len(items)
    rows = []
    for row, key, item, current, checks in cases(tasks, evidence):
        m = row["model"]
        pair = table.pop((row["task"], row["turn"], m))
        assert pair["target_id"] == key and pair["lost"] == row["lost"] and not pair["infra"]
        record = read(folder / m / item["id"] / "1.json")
        expected = dict(messages=[dict(role="user", content=prompt(item, 1, item["seed"]))], **PARAMS)
        assert record["request"] == expected
        choice = record["response"]["choices"][0]
        result = execute(extract(choice["message"]["content"] or ""), checks)
        candidate = endpoints(current, row["lost"], key, result)
        candidate["stop"] = choice["finish_reason"]
        candidate["lines_exceeded"] = sum(c.get("error", "").startswith("LineBudgetExceeded:")
                                          for c in result["cases"].values())
        enriched = {**pair, "input_only": candidate}
        remaining = set(row["lost"]) - {key}
        for arm in ARMS:
            r = enriched[arm]
            other_ok = remaining.issubset(r["recovered"]) and not r["dropped"]
            enriched[arm] = dict(r, other_restored=other_ok if remaining else None)
        rows.append(enriched)
    assert not table
    return rows


def summarize(rows):
    multiple = [r for r in rows if len(r["lost"]) > 1]
    out = dict(n=len(rows), single_loss=len(rows)-len(multiple), multiple_loss=len(multiple),
               tasks=len({r["task"] for r in rows}))
    for field in ("restored", "other_restored", "target", "clean", "collateral"):
        subset = multiple if field == "other_restored" else rows
        item = dict(n=len(subset), tasks=len({r["task"] for r in subset}),
                    counts={k: sum(r[k][field] for r in subset) for k in ARMS})
        if field in ("restored", "other_restored") and subset:
            for high, low in [("concrete", "input_only"), ("input_only", "generic"), ("concrete", "generic")]:
                mapped = [dict(task=r["task"], generic=r[low], concrete=r[high]) for r in subset]
                diff = differences(mapped, field)
                item[high+"_minus_"+low] = dict(delta_pp=diff["delta_pp"], ci95_pp=diff["ci95_pp"],
                                                wins=diff["concrete_only"], losses=diff["generic_only"],
                                                ties=diff["ties"])
        out[field] = item
    return out


def publish(rows, dest):
    dest.mkdir(parents=True, exist_ok=True)
    write_json(dest / "triples.json", rows)
    write_json(dest / "summary.json", summarize(rows))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--generate", action="store_true")
    args = p.parse_args()
    tasks = read(Path("runs/all-tasks.json"))
    evidence = read(Path("runs/all.json"))
    assert digest(Path("runs/all-tasks.json")) == evidence["tasks_sha256"]
    if args.generate:
        generate(grouped(tasks, evidence))
    rows = compare(tasks, evidence, read(Path("results/repair/pairs.json")), BASE)
    publish(rows, DEST)
    print(summarize(rows))
