
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    String,
    func
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.db.base import Base


if TYPE_CHECKING:
    from app.db.models.weekly_stats import (
        WeeklyPlayerStats
    )


class Player(Base):

    __tablename__ = "players"

    player_id: Mapped[str] = mapped_column(
        String(32),
        primary_key=True
    )

    player_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        index=True
    )

    position: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        index=True
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    weekly_stats: Mapped[list[WeeklyPlayerStats]] = (
        relationship(
            back_populates="player",
            cascade="all, delete-orphan",
            passive_deletes=True
        )
    )

    def __repr__(self) -> str:

        return (
            f"Player("
            f"player_id={self.player_id!r}, "
            f"player_name={self.player_name!r}, "
            f"position={self.position!r}"
            f")"
        )
