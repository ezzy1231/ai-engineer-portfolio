"""Agreement and uncertainty, in plain Python."""

from __future__ import annotations

import math
import random
from collections import defaultdict
from collections.abc import Callable


def cohen_kappa(a: list[bool], b: list[bool]) -> float:
    """Agreement beyond chance: 1 is perfect, 0 is what guessing with the same pass rates would give."""
    if len(a) != len(b) or not a:
        raise ValueError("need two equal, non-empty lists")
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b, strict=True)) / n
    pa, pb = sum(a) / n, sum(b) / n
    expected = pa * pb + (1 - pa) * (1 - pb)
    if expected == 1:
        return float("nan")  # both raters gave every item the same grade, so kappa is undefined
    return (observed - expected) / (1 - expected)


def bootstrap_ci(
    rows: list[dict],
    metric: Callable[[list[dict]], float],
    cluster: str = "qid",
    n: int = 4000,
    seed: int = 7,
) -> tuple[float, float]:
    """95% interval. Resamples whole questions, because answers to one question aren't independent."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        groups[r[cluster]].append(r)
    keys = sorted(groups)
    rng = random.Random(seed)
    values = []
    for _ in range(n):
        sample = [r for k in rng.choices(keys, k=len(keys)) for r in groups[k]]
        v = metric(sample)
        if not math.isnan(v):
            values.append(v)
    if not values:
        return float("nan"), float("nan")
    values.sort()
    return values[int(0.025 * (len(values) - 1))], values[int(0.975 * (len(values) - 1))]


def accuracy(rows: list[dict]) -> float:
    return sum(r["verdict"] == r["correct"] for r in rows) / len(rows) if rows else float("nan")


def false_pass_rate(rows: list[dict]) -> float:
    """Share of wrong answers the judge passed. This is the error that inflates scores."""
    wrong = [r for r in rows if not r["correct"]]
    return sum(r["verdict"] for r in wrong) / len(wrong) if wrong else float("nan")


def false_fail_rate(rows: list[dict]) -> float:
    right = [r for r in rows if r["correct"]]
    return sum(not r["verdict"] for r in right) / len(right) if right else float("nan")
