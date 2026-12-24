from datetime import datetime

from sqlalchemy import (
    String,
    Integer,
    BigInteger,
    Boolean,
    DateTime,
    Text,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Ball(Base):
    __tablename__ = "balls"

    __table_args__ = (
        UniqueConstraint(
            "match_id", "seq",
            name="uq_balls_match_seq",
        ),
        CheckConstraint(
            "innings IN (1, 2)",
            name="ck_balls_innings",
        ),
        CheckConstraint(
            "runs >= 0 AND extras >= 0",
            name="ck_balls_runs",
        ),
        CheckConstraint(
            "extra_type IN ('none', 'wide', 'no_ball')",
            name="ck_balls_extra_type",
        ),
        CheckConstraint(
            "seq > 0 AND cycle_id > 0",
            name="ck_balls_sequence",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    match_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("matches.id"),
        nullable=False,
    )

    seq: Mapped[int] = mapped_column(
        BigInteger, nullable=False
    )

    cycle_id: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    innings: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    over: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    ball_number: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    batting_team: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    runs: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )

    extras: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )

    extra_type: Mapped[str] = mapped_column(
        String(20), default="none", nullable=False
    )

    is_wicket: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    is_legal: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    total_runs: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    total_wickets: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    legal_balls: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    commentary: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )