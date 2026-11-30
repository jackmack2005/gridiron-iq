
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Integer,
    String,
    func,
    text
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column
)

from app.db.base import Base


class SeasonImport(Base):

    __tablename__ = "season_imports"

    __table_args__ = (

        CheckConstraint(
            "season >= 1999",
            name="valid_season"
        ),

        CheckConstraint(
            "record_count >= 0",
            name="valid_record_count"
        ),

        CheckConstraint(
            "player_count >= 0",
            name="valid_player_count"
        )
    )

    season: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    record_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    player_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    data_source: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="nflverse",
        server_default=text("'nflverse'")
    )

    def __repr__(self) -> str:

        return (
            f"SeasonImport("
            f"season={self.season}, "
            f"record_count={self.record_count}, "
            f"player_count={self.player_count}"
            f")"
        )
