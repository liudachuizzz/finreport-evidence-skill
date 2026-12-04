"""Recount the published 24-company comparison using only the Python standard library."""

import csv
import random
from collections import defaultdict
from decimal import Decimal
from pathlib import Path


BASELINE = "hybrid_scope_filter"
FULL = "strong_scope"
MODELS = {"deepseek": "DeepSeek Flash", "zhipu": "GLM 5.3 Flash", "gpt": "GPT-6.1-sol"}


def correct(row):
    if row["system_status"] != "answer" or row["system_unit"] != row["expected_unit"]:
        return False
    # All released system values and references were already rounded to two places.
    references = {Decimal(value) for value in row["accepted_values"].split("|")}
    return Decimal(row["system_answer"]) in references


def interval(company_deltas):
    """Use the archived scorer's cluster order, seed and percentile interpolation."""
    means = [sum(ds) / len(ds) for _, ds in sorted(company_deltas.items())]
    rng = random.Random(20261116)
    samples = sorted(
        100 * sum(rng.choice(means) for _ in means) / len(means)
        for _ in range(10000)
    )
    bounds = []
    for percentile in (0.025, 0.975):
        position = (len(samples) - 1) * percentile
        lower = int(position)
        bounds.append(samples[lower] + (samples[lower + 1] - samples[lower]) * (position - lower))
    return bounds


def main():
    pairs = defaultdict(dict)
    with Path(__file__).with_name("core-results.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            pair = pairs[row["provider"], row["case_id"]]
            if row["method"] in pair:
                raise ValueError(f"Duplicate method for {row['provider']} / {row['case_id']}")
            pair[row["method"]] = row

    for provider, name in MODELS.items():
        results = [pair for (model, _), pair in pairs.items() if model == provider]
        deltas = defaultdict(list)
        baseline = full = repaired = regressed = 0
        confirmed_n = confirmed_baseline = confirmed_full = 0
        strict_baseline = strict_full = 0
        for pair in results:
            old, new = pair[BASELINE], pair[FULL]
            a, b = correct(old), correct(new)
            baseline += a
            full += b
            repaired += b and not a
            regressed += a and not b
            deltas[new["company_code"]].append(int(b) - int(a))
            strict_baseline += int(old["strict_source_correct"])
            strict_full += int(new["strict_source_correct"])
            if new["all_refs_confirmed"] == "1":
                confirmed_n += 1
                confirmed_baseline += a
                confirmed_full += b
        if len(deltas) != 24 or any(len(items) != 6 for items in deltas.values()):
            raise ValueError(f"Incomplete 24-company comparison for {name}")
        lo, hi = interval(deltas)
        print(name)
        print(f"  Final correct (n={len(results)}): {baseline} -> {full}")
        print(f"  Repaired / regressed: {repaired} / {regressed}")
        print(f"  Paired change: {100 * (full - baseline) / len(results):.2f} pp (95% CI {lo:.2f}, {hi:.2f})")
        print(f"  All references confirmed (n={confirmed_n}): {confirmed_baseline} -> {confirmed_full}")
        print(f"  Strict source correct (archived labels): {strict_baseline} -> {strict_full}")


if __name__ == "__main__":
    main()
