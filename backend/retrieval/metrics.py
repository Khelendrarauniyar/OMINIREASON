from __future__ import annotations

import math


def recall_at_k(results: list[list[str]], gold: list[set[str]], k: int) -> float:
    if k <= 0:
        raise ValueError("k must be > 0")
    if not results or not gold:
        return 0.0
    if len(results) != len(gold):
        raise ValueError("results and gold length must match")

    hits = 0
    for predicted, truth in zip(results, gold):
        topk = predicted[:k]
        if any(item in truth for item in topk):
            hits += 1
    return hits / len(results)


def ndcg_at_k(results: list[list[str]], gold_ranked: list[list[str]], k: int) -> float:
    if k <= 0:
        raise ValueError("k must be > 0")
    if not results or not gold_ranked:
        return 0.0
    if len(results) != len(gold_ranked):
        raise ValueError("results and gold_ranked length must match")

    def dcg(items: list[str], ideal: list[str]) -> float:
        score = 0.0
        for idx, item in enumerate(items[:k], start=1):
            rel = 1.0 if item in ideal else 0.0
            score += rel / math.log2(idx + 1)
        return score

    total = 0.0
    for predicted, ideal in zip(results, gold_ranked):
        ideal_score = dcg(ideal, ideal)
        if ideal_score == 0:
            continue
        total += dcg(predicted, ideal) / ideal_score

    return total / len(results)
