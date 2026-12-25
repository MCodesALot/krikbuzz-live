from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


PredictionBucket = Literal["0-5", "6-10", "11+"]


class PredictionRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    innings: int = Field(ge=1, le=2)

    over: int = Field(ge=1, le=20)

    bucket: PredictionBucket


class PredictionResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int

    user_id: int

    match_id: str

    cycle_id: int

    innings: int

    over: int

    bucket: PredictionBucket

    status: Literal["pending", "settled", "void"]

    points: int

    actual_runs: int | None

    created_at: datetime

    settled_at: datetime | None


class LeaderboardEntry(BaseModel):

    rank: int

    user_id: int

    name: str

    points: int

    total_predictions: int

    correct_predictions: int


class LeaderboardResponse(BaseModel):

    match_id: str

    cycle_id: int

    leaderboard: list[LeaderboardEntry]