import pytest

from app.models import Match
from app.services.cricket_engine import (
    DeliveryOutcome,
    DELIVERY_OUTCOMES,
    DELIVERY_WEIGHTS,
    generate_delivery,
    format_overs,
    calculate_run_rate,
    apply_delivery,
    handle_match_progression,
    reset_completed_match,
)


@pytest.fixture
def match():
    return Match(
        id="test",
        team_a="Bengaluru",
        team_b="Mumbai",
        total_overs=20,
        cycle_id=1,
        innings=1,
        runs=0,
        wickets=0,
        legal_balls=0,
        last_seq=0,
        status="live",
    )


def test_delivery_generation():
    assert sum(DELIVERY_WEIGHTS) == 100

    for _ in range(100):
        assert generate_delivery() in DELIVERY_OUTCOMES


def test_format_overs():
    assert format_overs(0) == "0.0"
    assert format_overs(5) == "0.5"
    assert format_overs(6) == "1.0"
    assert format_overs(29) == "4.5"
    assert format_overs(120) == "20.0"


def test_run_rate():
    assert calculate_run_rate(85, 63) == 8.1
    assert calculate_run_rate(0, 0) == 0.0
    assert calculate_run_rate(12, 6) == 12.0


@pytest.mark.parametrize("runs", [0, 1, 2, 3, 4, 6])
def test_legal_delivery(match, runs):
    ball = apply_delivery(
        match,
        DeliveryOutcome(runs=runs),
    )

    assert match.runs == runs
    assert match.legal_balls == 1
    assert match.wickets == 0
    assert match.last_seq == 1

    assert ball.seq == 1
    assert ball.total_runs == runs
    assert ball.over == 1
    assert ball.ball_number == 1
    assert ball.is_legal is True


def test_wicket(match):
    ball = apply_delivery(
        match,
        DeliveryOutcome(is_wicket=True),
    )

    assert match.wickets == 1
    assert match.legal_balls == 1
    assert match.runs == 0
    assert ball.is_wicket is True
    assert ball.total_wickets == 1


@pytest.mark.parametrize("extra_type", ["wide", "no_ball"])
def test_illegal_delivery(match, extra_type):
    ball = apply_delivery(
        match,
        DeliveryOutcome(
            extras=1,
            extra_type=extra_type,
            is_legal=False,
        ),
    )

    assert match.runs == 1
    assert match.legal_balls == 0
    assert match.last_seq == 1
    assert ball.is_legal is False
    assert ball.extra_type == extra_type


def test_over_completion(match):
    for _ in range(6):
        ball = apply_delivery(
            match,
            DeliveryOutcome(runs=1),
        )

    assert match.runs == 6
    assert match.legal_balls == 6
    assert format_overs(match.legal_balls) == "1.0"
    assert ball.over == 1
    assert ball.ball_number == 6

    next_ball = apply_delivery(
        match,
        DeliveryOutcome(runs=0),
    )

    assert next_ball.over == 2
    assert next_ball.ball_number == 1


def test_sequence_with_extras(match):
    outcomes = [
        DeliveryOutcome(runs=4),
        DeliveryOutcome(
            extras=1,
            extra_type="wide",
            is_legal=False,
        ),
        DeliveryOutcome(runs=1),
    ]

    balls = [
        apply_delivery(match, outcome)
        for outcome in outcomes
    ]

    assert [ball.seq for ball in balls] == [1, 2, 3]
    assert match.runs == 6
    assert match.legal_balls == 2

    assert balls[1].ball_number == balls[2].ball_number


def test_first_innings_overs_complete(match):
    match.runs = 165
    match.wickets = 6
    match.legal_balls = 119
    match.last_seq = 124

    ball = apply_delivery(
        match,
        DeliveryOutcome(runs=0),
    )

    handle_match_progression(match)

    assert match.innings == 2
    assert match.first_innings_runs == 165
    assert match.first_innings_wickets == 6
    assert match.first_innings_legal_balls == 120
    assert match.target == 166

    assert match.runs == 0
    assert match.wickets == 0
    assert match.legal_balls == 0
    assert match.last_seq == 125

    # Final delivery must retain first innings data.
    assert ball.innings == 1
    assert ball.total_runs == 165
    assert ball.legal_balls == 120


def test_first_innings_all_out(match):
    match.runs = 110
    match.wickets = 9
    match.legal_balls = 95

    apply_delivery(
        match,
        DeliveryOutcome(is_wicket=True),
    )

    handle_match_progression(match)

    assert match.innings == 2
    assert match.first_innings_wickets == 10
    assert match.target == 111


def test_successful_run_chase(match):
    match.innings = 2
    match.target = 166
    match.runs = 164
    match.wickets = 4
    match.legal_balls = 109

    apply_delivery(
        match,
        DeliveryOutcome(runs=4),
    )

    handle_match_progression(match)

    assert match.status == "completed"
    assert match.result == "Mumbai won by 6 wickets"


def test_first_team_wins(match):
    match.innings = 2
    match.target = 166
    match.runs = 150
    match.wickets = 7
    match.legal_balls = 119

    apply_delivery(
        match,
        DeliveryOutcome(runs=0),
    )

    handle_match_progression(match)

    assert match.status == "completed"
    assert match.result == "Bengaluru won by 15 runs"


def test_match_tie(match):
    match.innings = 2
    match.target = 166
    match.runs = 164
    match.legal_balls = 119

    apply_delivery(
        match,
        DeliveryOutcome(runs=1),
    )

    handle_match_progression(match)

    assert match.status == "completed"
    assert match.result == "Match tied"


def test_second_innings_all_out(match):
    match.innings = 2
    match.target = 166
    match.runs = 140
    match.wickets = 9
    match.legal_balls = 100

    apply_delivery(
        match,
        DeliveryOutcome(is_wicket=True),
    )

    handle_match_progression(match)

    assert match.status == "completed"
    assert match.result == "Bengaluru won by 25 runs"


def test_match_reset_preserves_sequence(match):
    match.status = "completed"
    match.innings = 2
    match.runs = 168
    match.wickets = 4
    match.legal_balls = 110
    match.last_seq = 240
    match.target = 166
    match.first_innings_runs = 165
    match.result = "Mumbai won by 6 wickets"

    reset_completed_match(match)

    assert match.cycle_id == 2
    assert match.innings == 1
    assert match.runs == 0
    assert match.wickets == 0
    assert match.legal_balls == 0
    assert match.last_seq == 240
    assert match.status == "live"
    assert match.target is None
    assert match.result is None
    assert match.first_innings_runs is None

    ball = apply_delivery(
        match,
        DeliveryOutcome(runs=1),
    )

    assert ball.seq == 241
    assert ball.cycle_id == 2


def test_reject_delivery_after_completion(match):
    match.status = "completed"

    with pytest.raises(ValueError):
        apply_delivery(
            match,
            DeliveryOutcome(runs=1),
        )


def test_reject_delivery_after_innings_end(match):
    match.legal_balls = 120

    with pytest.raises(ValueError):
        apply_delivery(
            match,
            DeliveryOutcome(runs=1),
        )


def test_reject_reset_of_live_match(match):
    with pytest.raises(ValueError):
        reset_completed_match(match)


def test_reject_invalid_delivery(match):
    with pytest.raises(ValueError):
        apply_delivery(
            match,
            DeliveryOutcome(runs=-1),
        )