from datetime import datetime

from sqlalchemy import (
    String,
    Integer,
    BigInteger,
    DateTime,
    CheckConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Match(Base):
    __tablename__ = "matches"

    __table_args__ = (
        CheckConstraint(
            "innings IN (1, 2)",
            name="ck_matches_innings",
        ),
        CheckConstraint(
            "wickets BETWEEN 0 AND 10",
            name="ck_matches_wickets",
        ),
        CheckConstraint(
            "runs >= 0 AND legal_balls >= 0",
            name="ck_matches_score",
        ),
        CheckConstraint(
            "status IN ('live', 'completed')",
            name="ck_matches_status",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(50), primary_key=True
    )

    team_a: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    team_b: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    total_overs: Mapped[int] = mapped_column(
        Integer, default=20, nullable=False
    )

    cycle_id: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False
    )

    innings: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False
    )

    runs: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )

    wickets: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )

    legal_balls: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )

    first_innings_runs: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    first_innings_wickets: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    first_innings_legal_balls: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    target: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    last_seq: Mapped[int] = mapped_column(
        BigInteger, default=0, nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20), default="live", nullable=False
    )

    result: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )