"""Unit tests for scoring engine behavior."""

from app.scoring.engine import ScoringEngine


def test_calculate_returns_expected_breakdown_keys():
    engine = ScoringEngine()

    score, breakdown = engine.calculate(
        skills_percentage=80.0,
        experience_score=70.0,
        project_score=60.0,
        transferable_score=0.5,
        domain_match_score=75.0,
        risk_score=20.0,
    )

    assert 0.0 <= score <= 10.0
    assert breakdown["skills"] >= 0.0
    assert breakdown["experience"] >= 0.0
    assert breakdown["project"] >= 0.0
    assert breakdown["transferable"] >= 0.0
    assert breakdown["domain"] >= 0.0
    assert breakdown["total"] == round(score, 2)


def test_risk_penalty_increases_with_risk_score():
    engine = ScoringEngine()

    low_risk_score, _ = engine.calculate(
        skills_percentage=70.0,
        experience_score=70.0,
        risk_score=20.0,
    )
    high_risk_score, _ = engine.calculate(
        skills_percentage=70.0,
        experience_score=70.0,
        risk_score=90.0,
    )

    assert high_risk_score < low_risk_score


def test_calculate_clamps_output_between_zero_and_ten():
    engine = ScoringEngine()

    # Intentionally extreme values to verify clamping
    score, _ = engine.calculate(
        skills_percentage=999.0,
        experience_score=999.0,
        project_score=999.0,
        transferable_score=9.0,
        domain_match_score=999.0,
        risk_score=0.0,
    )
    assert score <= 10.0

    score_low, _ = engine.calculate(
        skills_percentage=0.0,
        experience_score=0.0,
        project_score=0.0,
        transferable_score=0.0,
        domain_match_score=0.0,
        risk_score=100.0,
    )
    assert score_low >= 0.0
