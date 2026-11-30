
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    text
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.db.base import Base


if TYPE_CHECKING:
    from app.db.models.player import Player


class WeeklyPlayerStats(Base):

    __tablename__ = "weekly_player_stats"

    __table_args__ = (

        CheckConstraint(
            "season >= 1999",
            name="valid_season"
        ),

        CheckConstraint(
            "week >= 1 AND week <= 18",
            name="valid_week"
        ),

        CheckConstraint(
            "season_type = 'REG'",
            name="regular_season_only"
        ),

        Index(
            "ix_weekly_stats_season_week",
            "season",
            "week"
        ),

        Index(
            "ix_weekly_stats_season_position",
            "season",
            "position"
        )
    )

    # Composite primary key

    player_id: Mapped[str] = mapped_column(
        String(32),
        ForeignKey(
            "players.player_id",
            ondelete="CASCADE"
        ),
        primary_key=True
    )

    season: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    week: Mapped[int] = mapped_column(
        SmallInteger,
        primary_key=True
    )

    # Historical identity information

    player_display_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    position: Mapped[str] = mapped_column(
        String(10),
        nullable=False
    )

    season_type: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        server_default=text("'REG'")
    )

    opponent_team: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True
    )

    # Passing statistics

    passing_yards: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    passing_tds: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    passing_interceptions: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    passing_2pt_conversions: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    # Rushing statistics

    rushing_yards: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    rushing_tds: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    rushing_fumbles_lost: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    rushing_2pt_conversions: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    # Receiving statistics

    receiving_yards: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    receiving_tds: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    receptions: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    receiving_fumbles_lost: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    receiving_2pt_conversions: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    # Additional scoring statistics

    sack_fumbles_lost: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    special_teams_tds: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0")
    )

    # Relationship to the player table

    player: Mapped[Player] = relationship(
        back_populates="weekly_stats"
    )

    def __repr__(self) -> str:

        return (
            f"WeeklyPlayerStats("
            f"player_id={self.player_id!r}, "
            f"season={self.season}, "
            f"week={self.week}"
            f")"
        )
