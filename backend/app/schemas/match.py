from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    team_a: str
    team_b: str
    batting_team: str

    total_overs: int
    cycle_id: int
    innings: int

    runs: int
    wickets: int
    legal_balls: int
    overs: str
    run_rate: float

    first_innings_runs: int | None
    first_innings_wickets: int | None
    first_innings_legal_balls: int | None

    target: int | None
    required_run_rate: float | None

    last_seq: int
    status: str
    result: str | None

    updated_at: datetime


class BallResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    type: str = "ball"

    match_id: str
    seq: int
    cycle_id: int
    innings: int

    over: int
    ball_number: int
    batting_team: str

    runs: int
    extras: int
    extra_type: str

    is_wicket: bool
    is_legal: bool

    total_runs: int
    total_wickets: int
    legal_balls: int

    overs: str
    run_rate: float

    commentary: str | None
    created_at: datetime


class MatchListResponse(BaseModel):
    matches: list[MatchResponse]


class BallHistoryResponse(BaseModel):
    balls: list[BallResponse]