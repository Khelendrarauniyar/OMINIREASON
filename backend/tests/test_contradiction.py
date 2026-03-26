from __future__ import annotations

from backend.verification.contradiction import contradiction_found, detect_contradiction_signals


def test_detect_contradiction_signals_antonym() -> None:
    claim = "Wind can increase evaporation"
    evidence = "Wind can decrease evaporation"
    signals = detect_contradiction_signals(claim, evidence)

    assert any(signal.startswith("antonym") for signal in signals)


def test_contradiction_found_negation_mismatch() -> None:
    claim = "Evaporation does not increase"
    evidence = ["Evaporation increases with temperature"]

    found, signals = contradiction_found(claim, evidence)
    assert found is True
    assert "negation_mismatch" in signals
