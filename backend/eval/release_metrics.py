from __future__ import annotations

from dataclasses import dataclass
import math


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    if p <= 0:
        return min(values)
    if p >= 100:
        return max(values)

    ordered = sorted(values)
    k = (len(ordered) - 1) * (p / 100.0)
    floor_idx = math.floor(k)
    ceil_idx = math.ceil(k)
    if floor_idx == ceil_idx:
        return ordered[floor_idx]
    weight = k - floor_idx
    return ordered[floor_idx] * (1 - weight) + ordered[ceil_idx] * weight


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, math.ceil(len(text) / 4))


@dataclass(frozen=True)
class CostRates:
    input_per_1k_tokens: float
    output_per_1k_tokens: float


def estimate_request_cost_usd(input_tokens: int, output_tokens: int, rates: CostRates) -> float:
    input_cost = (input_tokens / 1000.0) * rates.input_per_1k_tokens
    output_cost = (output_tokens / 1000.0) * rates.output_per_1k_tokens
    return round(input_cost + output_cost, 8)
