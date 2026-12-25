from sqlalchemy import (
    String,
    Integer,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    func,
)

from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Prediction(Base):

    __tablename__ = "predictions"

    __table_args__ = (

        UniqueConstraint(
            "user_id",
            "match_id",
            "cycle_id",
            "innings",
            "over",
            name="uq_user_match_cycle_innings_over",
        ),

        CheckConstraint(
            "bucket IN ('0-5', '6-10', '11+')",
            name="ck_prediction_bucket",
        ),

        CheckConstraint(
            "innings IN (1, 2)",
            name="ck_prediction_innings",
        ),

        CheckConstraint(
            "over >= 1 AND over <= 20",
            name="ck_prediction_over",
        ),

        CheckConstraint(
            "cycle_id > 0",
            name="ck_prediction_cycle",
        ),

        CheckConstraint(
            "status IN ('pending', 'settled', 'void')",
            name="ck_prediction_status",
        ),

        CheckConstraint(
            "points IN (0, 3, 10)",
            name="ck_prediction_points",
        ),

        CheckConstraint(
            "actual_runs IS NULL OR actual_runs >= 0",
            name="ck_prediction_actual_runs",
        ),

    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    match_id: Mapped[str] = mapped_column(
        String(50),
        ForeignKey("matches.id"),
        nullable=False,
        index=True,
    )

    cycle_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    innings: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    over: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    bucket: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
        server_default="pending",
    )

    points: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    actual_runs: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    settled_at = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )