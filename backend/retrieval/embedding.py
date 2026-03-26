from __future__ import annotations

import hashlib
import math


def _hash_to_unit_interval(token: str, salt: int) -> float:
    payload = f"{salt}:{token}".encode("utf-8")
    digest = hashlib.sha256(payload).digest()
    value = int.from_bytes(digest[:8], byteorder="big", signed=False)
    return (value / float(2**64 - 1)) * 2.0 - 1.0


def embed_text(text: str, *, dimensions: int = 256) -> list[float]:
    if dimensions <= 0:
        raise ValueError("dimensions must be > 0")

    tokens = [token for token in text.lower().split() if token]
    if not tokens:
        return [0.0] * dimensions

    vec = [0.0] * dimensions
    for token in tokens:
        for i in range(dimensions):
            vec[i] += _hash_to_unit_interval(token, i)

    norm = math.sqrt(sum(x * x for x in vec))
    if norm == 0:
        return [0.0] * dimensions
    return [x / norm for x in vec]
