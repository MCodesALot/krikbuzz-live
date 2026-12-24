import random
from dataclasses import dataclass
from app.models.match import Match
from app.models.ball import Ball

@dataclass(frozen=True)
class DeliveryOutcome:
    runs: int = 0
    extras: int = 0
    extra_type: str = "none"
    is_wicket: bool = False
    is_legal: bool = True

    @property
    def total_runs(self) -> int:
        return self.runs + self.extras


DELIVERY_OUTCOMES = (
    DeliveryOutcome(runs=0),
    DeliveryOutcome(runs=1),
    DeliveryOutcome(runs=2),
    DeliveryOutcome(runs=3),
    DeliveryOutcome(runs=4),
    DeliveryOutcome(runs=6),
    DeliveryOutcome(is_wicket=True),
    DeliveryOutcome(
        extras=1,
        extra_type="wide",
        is_legal=False,
    ),
    DeliveryOutcome(
        extras=1,
        extra_type="no_ball",
        is_legal=False,
    ),
)


DELIVERY_WEIGHTS = (
    29,  # Dot ball
    31,  # Single
    10,  # Double
    2,   # Triple
    14,  # Four
    5,   # Six
    5,   # Wicket
    3,   # Wide
    1,   # No-ball
)


def generate_delivery() -> DeliveryOutcome:
    return random.choices(
        DELIVERY_OUTCOMES,
        weights=DELIVERY_WEIGHTS,
        k=1,
    )[0]


def format_overs(legal_balls: int) -> str:
    return f"{legal_balls // 6}.{legal_balls % 6}"


def calculate_run_rate(
    runs: int,
    legal_balls: int,
) -> float:
    if legal_balls == 0:
        return 0.0

    return round((runs * 6) / legal_balls, 2)

def apply_delivery(
    match: Match,
    outcome: DeliveryOutcome,
) -> Ball:
    if match.status != "live":
        raise ValueError("Match is not live")

    if (
        match.legal_balls >= match.total_overs * 6
        or match.wickets >= 10
        or (
            match.innings == 2
            and match.target is not None
            and match.runs >= match.target
        )
    ):
        raise ValueError("Innings has already ended")

    if outcome not in DELIVERY_OUTCOMES:
        raise ValueError("Unsupported delivery outcome")

    # Determine the delivery position before updating the score.
    over = (match.legal_balls // 6) + 1
    ball_number = (match.legal_balls % 6) + 1

    batting_team = (
        match.team_a
        if match.innings == 1
        else match.team_b
    )

    # Update the scoreboard.
    match.runs += outcome.total_runs

    if outcome.is_wicket:
        match.wickets += 1

    if outcome.is_legal:
        match.legal_balls += 1

    # Every delivery receives a unique sequence number.
    match.last_seq += 1

    # Capture the scoreboard immediately after this delivery.
    ball = Ball(
        match_id=match.id,
        seq=match.last_seq,
        cycle_id=match.cycle_id,
        innings=match.innings,
        over=over,
        ball_number=ball_number,
        batting_team=batting_team,
        runs=outcome.runs,
        extras=outcome.extras,
        extra_type=outcome.extra_type,
        is_wicket=outcome.is_wicket,
        is_legal=outcome.is_legal,
        total_runs=match.runs,
        total_wickets=match.wickets,
        legal_balls=match.legal_balls,
    )

    return ball

def is_innings_complete(match: Match) -> bool:
    return (
        match.legal_balls >= match.total_overs * 6
        or match.wickets >= 10
    )


def handle_match_progression(match: Match) -> None:
    if match.status != "live":
        return

    if match.innings == 1:
        if is_innings_complete(match):
            # Preserve the first innings scoreboard.
            match.first_innings_runs = match.runs
            match.first_innings_wickets = match.wickets
            match.first_innings_legal_balls = match.legal_balls

            # Set the target for the chasing team.
            match.target = match.runs + 1

            # Start the second innings.
            match.innings = 2
            match.runs = 0
            match.wickets = 0
            match.legal_balls = 0

        return

    if match.target is None:
        raise ValueError("Second innings target is missing")

    # Check whether the chasing team has won.
    if match.runs >= match.target:
        wickets_remaining = 10 - match.wickets

        match.status = "completed"
        match.result = (
            f"{match.team_b} won by "
            f"{wickets_remaining} wickets"
        )

        return

    # Check whether the second innings has ended.
    if is_innings_complete(match):
        match.status = "completed"

        if match.runs == match.target - 1:
            match.result = "Match tied"

        else:
            margin = match.target - 1 - match.runs

            match.result = (
                f"{match.team_a} won by {margin} runs"
            )


def reset_completed_match(match: Match) -> None:
    if match.status != "completed":
        raise ValueError("Cannot reset an ongoing match")

    match.cycle_id += 1

    match.innings = 1
    match.runs = 0
    match.wickets = 0
    match.legal_balls = 0

    match.first_innings_runs = None
    match.first_innings_wickets = None
    match.first_innings_legal_balls = None

    match.target = None
    match.result = None
    match.status = "live"

    # Do not reset last_seq.
    # Existing ball history must remain intact.