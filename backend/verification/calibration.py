from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CalibrationBin:
    start: float
    end: float
    count: int
    avg_confidence: float
    accuracy: float


@dataclass(frozen=True)
class CalibrationReport:
    sample_count: int
    accuracy: float
    brier_score: float
    ece: float
    bins: list[CalibrationBin]


def compute_calibration_report(
    confidences: list[float],
    correct: list[int],
    *,
    bin_count: int = 10,
) -> CalibrationReport:
    if len(confidences) != len(correct):
        raise ValueError("confidences and correct labels must have the same length")
    if not confidences:
        return CalibrationReport(
            sample_count=0,
            accuracy=0.0,
            brier_score=0.0,
            ece=0.0,
            bins=[],
        )

    n = len(confidences)
    clipped = [min(1.0, max(0.0, c)) for c in confidences]
    acc = sum(correct) / n
    brier = sum((c - y) ** 2 for c, y in zip(clipped, correct)) / n

    bins: list[CalibrationBin] = []
    ece = 0.0
    for i in range(bin_count):
        start = i / bin_count
        end = (i + 1) / bin_count
        in_bin = [j for j, c in enumerate(clipped) if start <= c < end or (i == bin_count - 1 and c == 1.0)]
        if not in_bin:
            bins.append(CalibrationBin(start=start, end=end, count=0, avg_confidence=0.0, accuracy=0.0))
            continue

        bin_confs = [clipped[j] for j in in_bin]
        bin_correct = [correct[j] for j in in_bin]
        avg_conf = sum(bin_confs) / len(bin_confs)
        bin_acc = sum(bin_correct) / len(bin_correct)
        weight = len(in_bin) / n
        ece += abs(avg_conf - bin_acc) * weight

        bins.append(
            CalibrationBin(
                start=start,
                end=end,
                count=len(in_bin),
                avg_confidence=avg_conf,
                accuracy=bin_acc,
            )
        )

    return CalibrationReport(
        sample_count=n,
        accuracy=acc,
        brier_score=brier,
        ece=ece,
        bins=bins,
    )
