from app.models import Match, Ball

from app.schemas.match import MatchResponse, BallResponse

from app.services.cricket_engine import (
    format_overs,
    calculate_run_rate,
)


def calculate_required_run_rate(
    match: Match,
) -> float | None:

    if (
        match.innings != 2
        or match.target is None
        or match.status != "live"
    ):
        return None

    runs_required = max(0, match.target - match.runs)

    balls_remaining = (
        match.total_overs * 6 - match.legal_balls
    )

    if balls_remaining <= 0:
        return None

    return round(
        runs_required * 6 / balls_remaining,
        2,
    )


def serialize_match(match: Match) -> MatchResponse:
    return MatchResponse(
        id=match.id,
        team_a=match.team_a,
        team_b=match.team_b,
        batting_team=(
            match.team_a
            if match.innings == 1
            else match.team_b
        ),
        total_overs=match.total_overs,
        cycle_id=match.cycle_id,
        innings=match.innings,
        runs=match.runs,
        wickets=match.wickets,
        legal_balls=match.legal_balls,
        overs=format_overs(match.legal_balls),
        run_rate=calculate_run_rate(
            match.runs,
            match.legal_balls,
        ),
        first_innings_runs=match.first_innings_runs,
        first_innings_wickets=match.first_innings_wickets,
        first_innings_legal_balls=match.first_innings_legal_balls,
        target=match.target,
        required_run_rate=calculate_required_run_rate(match),
        last_seq=match.last_seq,
        status=match.status,
        result=match.result,
        updated_at=match.updated_at,
    )


def serialize_ball(ball: Ball) -> BallResponse:
    return BallResponse(
        type="ball",
        match_id=ball.match_id,
        seq=ball.seq,
        cycle_id=ball.cycle_id,
        innings=ball.innings,
        over=ball.over,
        ball_number=ball.ball_number,
        batting_team=ball.batting_team,
        runs=ball.runs,
        extras=ball.extras,
        extra_type=ball.extra_type,
        is_wicket=ball.is_wicket,
        is_legal=ball.is_legal,
        total_runs=ball.total_runs,
        total_wickets=ball.total_wickets,
        legal_balls=ball.legal_balls,
        overs=format_overs(ball.legal_balls),
        run_rate=calculate_run_rate(
            ball.total_runs,
            ball.legal_balls,
        ),
        commentary=ball.commentary,
        created_at=ball.created_at,
    )