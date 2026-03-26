from __future__ import annotations

from backend.verification.calibration import compute_calibration_report


def test_compute_calibration_report_basic() -> None:
    confidences = [0.9, 0.8, 0.2, 0.1]
    correct = [1, 1, 0, 0]
    report = compute_calibration_report(confidences, correct, bin_count=5)

    assert report.sample_count == 4
    assert 0.0 <= report.accuracy <= 1.0
    assert 0.0 <= report.ece <= 1.0


def test_compute_calibration_report_empty() -> None:
    report = compute_calibration_report([], [], bin_count=5)
    assert report.sample_count == 0
    assert report.ece == 0.0
